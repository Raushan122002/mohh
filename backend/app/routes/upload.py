"""
UPLOAD FLOW - Backend Route
===========================

Flow: User Upload → Backend Store → Return file_id (drawing_id)

Steps:
1. Accept file from frontend
2. Validate file type (PDF/Image)
3. Save file to temporary storage
4. (Optional) Run OCR to extract text
5. Create Drawing record in database
6. Return drawing_id (file_id) to frontend

Response:
{
  success: true,
  drawing_id: 123,           <-- FILE_ID for process API
  file_path: "/uploads/...",
  message: "File uploaded successfully"
}
"""

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, status
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.auth import get_current_user
from app.models.models import User, Drawing
from app.services.file_service import file_service
from app.services.ocr_space import ocr_space_service
from pydantic import BaseModel
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/upload", tags=["Upload"])


class UploadResponse(BaseModel):
    success: bool
    filename: str
    original_filename: str
    file_path: str
    file_size: int
    file_type: str
    extracted_text: str = ""
    message: str
    drawing_id: int = 0


@router.post("")
async def upload_file(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Upload File Endpoint
    =====================
    1. Receives file from frontend
    2. Saves file to storage
    3. Runs OCR (optional - extracts text for preview)
    4. Creates Drawing record with status='pending'
    5. Returns drawing_id (file_id) to frontend
    """
    logger.info(f"Upload request: {file.filename}")
    try:
        filename = file.filename or ""
        file_ext = ""
        if filename:
            parts = filename.rsplit('.', 1)
            if len(parts) > 1:
                file_ext = parts[1].lower()
        
        if file_ext not in ['pdf', 'png', 'jpg', 'jpeg', 'tiff', 'bmp']:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"File type not allowed. Allowed: pdf, png, jpg, jpeg, tiff, bmp"
            )
        
        save_result = await file_service.save_file(file)
        
        extracted_text = ""
        
        image_exts = ['png', 'jpg', 'jpeg', 'tiff', 'bmp']
        
        if file_ext in image_exts:
            ocr_result = await ocr_space_service.extract_text_from_image(save_result['file_path'])
            if ocr_result.get('success'):
                extracted_text = ocr_result.get('text', '')
        elif file_ext == 'pdf':
            ocr_result = await ocr_space_service.extract_text_from_pdf(save_result['file_path'])
            if ocr_result.get('success'):
                extracted_text = ocr_result.get('text', '')
        
        drawing = Drawing(
            file_name=filename,
            file_url=save_result['file_path'],
            status='pending'
        )
        db.add(drawing)
        db.commit()
        db.refresh(drawing)
        
        return UploadResponse(
            success=True,
            filename=save_result['filename'],
            original_filename=save_result['original_filename'],
            file_path=save_result['file_path'],
            file_size=save_result['file_size'],
            file_type=save_result['file_type'],
            extracted_text=extracted_text,
            message="File uploaded successfully",
            drawing_id=drawing.id
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Upload error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error processing file: {str(e)}"
        )


@router.post("/ocr")
async def process_ocr(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    try:
        filename = file.filename or ""
        file_ext = (filename.rsplit('.', 1)[1].lower() if '.' in filename else '') if filename else ""
        
        if file_ext not in ['png', 'jpg', 'jpeg', 'tiff', 'bmp']:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="OCR only supports images: png, jpg, jpeg, tiff, bmp"
            )
        
        save_result = await file_service.save_file(file)
        
        ocr_result = await ocr_space_service.extract_text_from_image(save_result['file_path'])
        
        return {
            "success": ocr_result.get('success', False),
            "filename": save_result['filename'],
            "file_path": save_result['file_path'],
            "extracted_text": ocr_result.get('text', ''),
            "message": ocr_result.get('message', '')
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error processing OCR: {str(e)}"
        )


@router.delete("/{filename}")
async def delete_uploaded_file(
    filename: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    file_path = file_service.get_file_path(filename)
    deleted = file_service.delete_file(file_path)
    
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="File not found"
        )
    
    return {"success": True, "message": "File deleted successfully"}