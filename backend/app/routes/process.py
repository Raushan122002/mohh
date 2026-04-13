"""
PROCESS FLOW - Backend Route
=============================

Flow: Frontend sends file_id → Load file → OCR → AI Processing → Decision → Response

Steps:
1. Receive file_id (drawing_id) from frontend
2. Load file from storage using file_id
3. Send to OCR.space API - extract text
4. Clean and preprocess text
5. Send to OpenRouter API for AI analysis
6. AI Decision:
   - IF errors found → return status: "error", errors: [...]
   - IF valid → return status: "success", bom: [...]
7. Save result to database
8. Return response to frontend

Response Format:
{
  status: "error" | "success",
  message: "...",
  errors: { errors: [...], total_errors: N },
  bom: { items: [...], total_items: N }
}
"""

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.auth import get_current_user
from app.models.models import User, Drawing, BOM
from app.services.ai_service import ai_service
from app.services.openrouter_ai import openrouter_ai_service
from app.services.excel_export import excel_export_service
from pydantic import BaseModel
from typing import Optional
import io
import logging
import json
from datetime import datetime

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/process", tags=["Process"])


@router.get("/test")
async def test_process():
    return {"message": "Process route working"}


class ProcessByFileIdRequest(BaseModel):
    """Request to process by file_id (drawing_id)"""
    drawing_id: int


class ProcessOCRRequest(BaseModel):
    text: str


class ProcessResponse(BaseModel):
    """Standard process response format"""
    status: str  # "error" or "success"
    message: str
    errors: dict = {"errors": [], "total_errors": 0}
    bom: dict = {"items": [], "total_items": 0, "total_quantity": 0}


@router.post("", response_model=ProcessResponse)
async def process_by_file_id(
    request: ProcessByFileIdRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Process by File ID
    ==================
    1. Load Drawing record from database using drawing_id
    2. Get file_path from Drawing record
    3. Send to OCR.space API to extract text
    4. Send extracted text to OpenRouter AI
    5. AI decides: error or success
    6. Save results to database
    7. Return response to frontend
    """
    logger.info(f"Process request for drawing_id: {request.drawing_id}")
    
    drawing = db.query(Drawing).filter(Drawing.id == request.drawing_id).first()
    if not drawing:
        logger.error(f"Drawing not found: {request.drawing_id}")
        raise HTTPException(status_code=404, detail="Drawing not found")
    
    logger.info(f"Drawing found: {drawing.file_name}, file_url: {drawing.file_url}")
    
    file_path = str(drawing.file_url) if drawing.file_url else ""
    file_ext = str(drawing.file_name).rsplit('.', 1)[-1].lower() if '.' in str(drawing.file_name) else ""
    
    logger.info(f"Extracting text from: {file_path}, ext: {file_ext}")
    
    ocr_result = await ai_service.extract_text(file_path, file_ext)
    logger.info(f"OCR result: success={ocr_result.get('success')}, text_length={len(ocr_result.get('text', ''))}")
    
    if not ocr_result.get('success'):
        logger.error(f"OCR failed: {ocr_result.get('message')}")
        return ProcessResponse(
            status="error",
            message=ocr_result.get('message', 'OCR failed'),
            errors={
                "errors": [{
                    "type": "OCR Error",
                    "description": ocr_result.get('message', 'Failed to extract text'),
                    "severity": "High",
                    "suggestion": "Make sure the file is a valid image or PDF"
                }],
                "total_errors": 1
            }
        )
    
    ocr_text = ocr_result.get('text', '')
    if not ocr_text or len(ocr_text.strip()) < 5:
        logger.error(f"No text extracted from file")
        return ProcessResponse(
            status="error",
            message="No text could be extracted from the file. The PDF may contain scanned images without text layer.",
            errors={
                "errors": [{
                    "type": "No Text Found",
                    "description": "The file does not contain extractable text. Please use a PDF with text layer or convert to image.",
                    "severity": "High"
                }],
                "total_errors": 1
            }
        )
    
    logger.info(f"OCR extracted {len(ocr_text)} chars, sending to AI...")
    logger.info(f"OCR text preview: {ocr_text[:200]}...")
    
    ai_result = await openrouter_ai_service.generate_bom_from_drawing(ocr_text)
    logger.info(f"AI result: success={ai_result.get('success')}")
    
    if not ai_result.get('success'):
        logger.error(f"AI processing failed: {ai_result.get('message')}")
        return ProcessResponse(
            status="error",
            message=ai_result.get('message', 'AI processing failed'),
            errors={
                "errors": [{
                    "type": "AI Error",
                    "description": ai_result.get('message', 'Failed to analyze drawing'),
                    "severity": "High"
                }],
                "total_errors": 1
            }
        )
    
    data = ai_result.get('data', {})
    ai_status = data.get('status', 'error')
    logger.info(f"AI status: {ai_status}")
    
    # Handle both dict and list formats from AI
    bom_raw = data.get('bom', [])
    errors_raw = data.get('errors', [])
    
    if isinstance(bom_raw, list):
        bom_data = {"items": bom_raw, "total_items": len(bom_raw), "total_quantity": sum(item.get('quantity', 0) for item in bom_raw)}
    else:
        bom_data = bom_raw
    
    if isinstance(errors_raw, list):
        errors_data = {"errors": errors_raw, "total_errors": len(errors_raw)}
    else:
        errors_data = errors_raw
    
    drawing_status = "validated" if ai_status == "success" else "rejected"
    drawing.status = drawing_status
    drawing.validation_result = json.dumps(data)
    drawing.updated_at = datetime.utcnow()
    db.commit()
    logger.info(f"Drawing status updated to: {drawing_status}")
    
    if ai_status == "success":
        db.query(BOM).filter(BOM.drawing_id == drawing.id).delete()
        for item in bom_data.get('items', []):
            bom = BOM(
                drawing_id=drawing.id,
                part_number=item.get('code', f"PART-{bom_data['items'].index(item)+1}"),
                part_name=item.get('component', item.get('part_name', 'Unknown')),
                quantity=item.get('quantity', 1),
                material=item.get('material', ''),
                unit=item.get('unit', 'pcs'),
                is_validated=True
            )
            db.add(bom)
        db.commit()
        logger.info(f"BOM items saved: {len(bom_data.get('items', []))}")
    
    logger.info(f"Processing complete: status={ai_status}")
    
    return ProcessResponse(
        status=ai_status,
        message=data.get("message", ""),
        errors=errors_data,
        bom=bom_data
    )


class ProcessOCRRequest(BaseModel):
    text: str


class ProcessOCRResponse(BaseModel):
    status: str
    message: str
    bom: dict
    errors: dict
    drawing_info: Optional[dict] = None


@router.post("/ocr", response_model=ProcessOCRResponse)
async def process_ocr_text(
    request: ProcessOCRRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    logger.info(f"Process OCR request from user: {current_user.email}")
    
    if not request.text or len(request.text.strip()) < 10:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Insufficient text for analysis (minimum 10 characters required)"
        )
    
    ai_result = await openrouter_ai_service.generate_bom_from_drawing(request.text)
    
    if not ai_result.get('success'):
        return ProcessOCRResponse(
            status="error",
            message=ai_result.get('message', 'AI processing failed'),
            bom={"items": [], "total_items": 0, "total_quantity": 0},
            errors={
                "errors": [{
                    "type": "AI Error",
                    "description": ai_result.get('message', 'Failed to process drawing'),
                    "severity": "High",
                    "suggestion": "Try again with a clearer drawing image"
                }],
                "total_errors": 1
            }
        )
    
    data = ai_result.get('data', {})
    return ProcessOCRResponse(
        status=data.get("status", "error"),
        message=data.get("message", ""),
        bom=data.get("bom", {"items": [], "total_items": 0, "total_quantity": 0}),
        errors=data.get("errors", {"errors": [], "total_errors": 0}),
        drawing_info=data.get("drawing_info")
    )


@router.post("/file", response_model=ProcessOCRResponse)
async def process_file_with_ocr(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    logger.info(f"Process file request: {file.filename}")
    
    filename = file.filename or ""
    file_ext = (filename.rsplit('.', 1)[1].lower() if '.' in filename else '') if filename else ""
    
    allowed_image_exts = ['png', 'jpg', 'jpeg', 'tiff', 'bmp']
    allowed_pdf_exts = ['pdf']
    allowed_exts = allowed_image_exts + allowed_pdf_exts
    
    if file_ext not in allowed_exts:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type. Supported: {', '.join(allowed_exts)}"
        )
    
    from app.services.file_service import file_service
    save_result = await file_service.save_file(file)
    
    ocr_result = await ai_service.extract_text(save_result['file_path'], file_ext)
    
    if not ocr_result.get('success'):
        return ProcessOCRResponse(
            status="error",
            message=ocr_result.get('message', 'OCR failed'),
            bom={"items": [], "total_items": 0, "total_quantity": 0},
            errors={
                "errors": [{
                    "type": "OCR Error",
                    "description": ocr_result.get('message', 'Failed to extract text'),
                    "severity": "High",
                    "suggestion": "Make sure the file is a valid image or PDF with readable text"
                }],
                "total_errors": 1
            }
        )
    
    ocr_text = ocr_result.get('text', '')
    
    if not ocr_text or len(ocr_text.strip()) < 5:
        return ProcessOCRResponse(
            status="error",
            message="No text could be extracted from the file",
            bom={"items": [], "total_items": 0, "total_quantity": 0},
            errors={
                "errors": [{
                    "type": "No Text Found",
                    "description": "The file does not contain extractable text",
                    "severity": "High",
                    "suggestion": "Use a clear image/PDF with readable text"
                }],
                "total_errors": 1
            }
        )
    
    logger.info(f"OCR extracted {len(ocr_text)} characters, now calling AI...")
    
    ai_result = await openrouter_ai_service.generate_bom_from_drawing(ocr_text)
    
    if not ai_result.get('success'):
        return ProcessOCRResponse(
            status="error",
            message=ai_result.get('message', 'AI processing failed'),
            bom={"items": [], "total_items": 0, "total_quantity": 0},
            errors={
                "errors": [{
                    "type": "AI Error",
                    "description": ai_result.get('message', 'Failed to analyze drawing'),
                    "severity": "High",
                    "suggestion": "Try again or use a clearer image"
                }],
                "total_errors": 1
            }
        )
    
    data = ai_result.get('data', {})
    ai_status = data.get('status', 'error')
    
    bom_raw = data.get('bom', {})
    errors_raw = data.get('errors', {})
    
    if isinstance(bom_raw, list):
        bom_data = {"items": bom_raw, "total_items": len(bom_raw)}
    else:
        bom_data = bom_raw
    
    if isinstance(errors_raw, list):
        errors_data = {"errors": errors_raw, "total_errors": len(errors_raw)}
    else:
        errors_data = errors_raw
    
    drawing_status = "validated" if ai_status == "success" and errors_data.get('total_errors', 0) == 0 else "rejected"
    
    existing_drawing = db.query(Drawing).filter(Drawing.file_name == filename).first()
    if existing_drawing:
        existing_drawing.status = drawing_status
        existing_drawing.validation_result = json.dumps({
            "status": ai_status,
            "message": data.get("message", ""),
            "bom": bom_data,
            "errors": errors_data
        })
        existing_drawing.updated_at = datetime.utcnow()
        db.commit()
        
        db.query(BOM).filter(BOM.drawing_id == existing_drawing.id).delete()
        
        drawing = existing_drawing
    else:
        drawing = Drawing(
            file_name=filename,
            file_url=save_result['file_path'],
            status=drawing_status,
            validation_result=json.dumps({
                "status": ai_status,
                "message": data.get("message", ""),
                "bom": bom_data,
                "errors": errors_data
            }),
            created_by=current_user.id
        )
        db.add(drawing)
        db.commit()
        db.refresh(drawing)
    
    bom_items = bom_data.get('items', [])
    for item in bom_items:
        bom = BOM(
            drawing_id=drawing.id,
            part_number=item.get('code', f"PART-{bom_items.index(item)+1}"),
            part_name=item.get('component', item.get('part_name', 'Unknown')),
            quantity=item.get('quantity', 1),
            material=item.get('material', ''),
            unit=item.get('unit', 'pcs'),
            is_validated=(ai_status == "success")
        )
        db.add(bom)
    
    db.commit()
    
    logger.info(f"AI processing complete: status={ai_status}, bom_items={len(bom_data.get('items', []))}, errors={errors_data.get('total_errors', 0)}")
    
    return ProcessOCRResponse(
        status=ai_status,
        message=data.get("message", ""),
        bom=bom_data,
        errors=errors_data,
        drawing_info=data.get("drawing_info")
    )


@router.post("/export/excel")
async def export_excel(
    success: str = "false",
    bom_items: Optional[str] = "",
    errors_list: Optional[str] = "",
    message: str = "",
    status: str = "UNKNOWN",
    drawing_info: Optional[str] = "",
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    success_bool = success.lower() == 'true' if success else False
    
    bom_data = {"items": [], "total_items": 0, "total_quantity": 0}
    if bom_items:
        try:
            bom_data = json.loads(bom_items)
        except:
            pass
    
    errors_data = {"errors": [], "total_errors": 0}
    if errors_list:
        try:
            errors_data = json.loads(errors_list)
        except:
            pass
    
    drawing_info_dict = {}
    if drawing_info:
        try:
            drawing_info_dict = json.loads(drawing_info)
        except:
            pass
    
    if success_bool:
        excel_data = excel_export_service.create_bom_excel(bom_data)
        filename = "bom_report.xlsx"
    else:
        excel_data = excel_export_service.create_errors_excel(errors_data)
        filename = "errors_report.xlsx"
    
    return StreamingResponse(
        io.BytesIO(excel_data),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )


class ExportReviewReportRequest(BaseModel):
    result_json: str


@router.post("/export/review-report")
async def export_review_report(
    request: ExportReviewReportRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Export comprehensive Drawing Review Report matching sample format"""
    try:
        result_data = json.loads(request.result_json)
    except:
        result_data = {}
    
    excel_data = excel_export_service.create_review_report(result_data)
    
    return StreamingResponse(
        io.BytesIO(excel_data),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=Drawing_Review_Report.xlsx"}
    )


@router.get("/download/{drawing_id}")
async def download_bom(
    drawing_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    drawing = db.query(Drawing).filter(Drawing.id == drawing_id).first()
    
    if not drawing:
        raise HTTPException(status_code=404, detail="Drawing not found")
    
    boms = db.query(BOM).filter(BOM.drawing_id == drawing_id).all()
    
    bom_data = {
        "items": [
            {
                "material": b.material or "N/A",
                "component": b.part_name,
                "quantity": b.quantity,
                "unit": b.unit
            }
            for b in boms
        ],
        "total_items": len(boms),
        "total_quantity": sum(b.quantity for b in boms)
    }
    
    excel_data = excel_export_service.create_bom_excel(bom_data)
    
    return StreamingResponse(
        io.BytesIO(excel_data),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename=bom_{drawing.file_name}.xlsx"}
    )