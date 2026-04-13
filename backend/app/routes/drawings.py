from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.core.database import get_db
from app.core.auth import get_current_user
from app.models.models import User, Drawing, BOM
from app.schemas.schemas import DrawingCreate, DrawingUpdate, DrawingResponse, DrawingWithBOMs
from app.services.services import DrawingService, ValidationService

router = APIRouter(prefix="/drawings", tags=["Drawings"])


@router.post("/", response_model=DrawingResponse, status_code=status.HTTP_201_CREATED)
def create_drawing(drawing: DrawingCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    result = DrawingService.create_drawing(db, drawing)
    ValidationService.log_validation(db, result.id, "create_drawing", "Drawing created successfully")
    return result


@router.get("/", response_model=list[DrawingResponse])
def get_drawings(skip: int = 0, limit: int = 100, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return DrawingService.get_drawings(db, skip, limit)


@router.get("/summary")
def get_dashboard_summary(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    total_drawings = db.query(Drawing).count()
    total_boms = db.query(BOM).count()
    
    validated_count = db.query(Drawing).filter(Drawing.status == "validated").count()
    rejected_count = db.query(Drawing).filter(Drawing.status == "rejected").count()
    pending_count = db.query(Drawing).filter(Drawing.status == "pending").count()
    
    recent_drawings = db.query(Drawing).order_by(Drawing.created_at.desc()).limit(5).all()
    
    recent_list = []
    for d in recent_drawings:
        bom_count = db.query(BOM).filter(BOM.drawing_id == d.id).count()
        created_at_val = d.created_at.isoformat() if d.created_at else None
        
        errors_found = 0
        if d.validation_result:
            try:
                import json
                val_result = json.loads(d.validation_result)
                if isinstance(val_result, dict) and 'errors' in val_result:
                    errors_found = val_result['errors'].get('total_errors', 0)
            except:
                pass
        
        recent_list.append({
            "id": d.id,
            "file_name": d.file_name,
            "created_at": created_at_val,
            "status": d.status,
            "errors_found": errors_found,
            "bom_count": bom_count
        })
    
    all_drawings_with_errors = db.query(Drawing).filter(Drawing.validation_result != None).all()
    
    missing_dimensions = 0
    incorrect_materials = 0
    label_issues = 0
    other_errors = 0
    
    for drawing in all_drawings_with_errors:
        try:
            import json
            val_result = json.loads(drawing.validation_result)
            if isinstance(val_result, dict) and 'errors' in val_result:
                errors_list = val_result['errors'].get('errors', [])
                for err in errors_list:
                    err_type = err.get('type', '').lower()
                    if 'dimension' in err_type:
                        missing_dimensions += 1
                    elif 'material' in err_type:
                        incorrect_materials += 1
                    elif 'label' in err_type:
                        label_issues += 1
                    else:
                        other_errors += 1
        except:
            pass
    
    error_breakdown = [
        {"name": "Missing Dimensions", "count": missing_dimensions, "color": "#ef4444"},
        {"name": "Incorrect Materials", "count": incorrect_materials, "color": "#f97316"},
        {"name": "Label Issues", "count": label_issues, "color": "#eab308"},
        {"name": "Other Errors", "count": other_errors, "color": "#6b7280"}
    ]
    
    materials_stats = db.query(
        BOM.material,
        func.count(BOM.id).label('count')
    ).group_by(BOM.material).all()
    
    bom_highlights = []
    for mat, cnt in materials_stats:
        if mat and cnt > 0:
            bom_highlights.append({"name": mat, "count": cnt})
    
    if not bom_highlights:
        bom_highlights = [
            {"name": "No materials yet", "count": 0}
        ]
    
    return {
        "total_drawings": total_drawings,
        "total_boms": total_boms,
        "errors_detected": rejected_count,
        "validated": validated_count,
        "pending": pending_count,
        "rejected": rejected_count,
        "recent_drawings": recent_list,
        "error_breakdown": error_breakdown,
        "bom_highlights": bom_highlights
    }


@router.get("/stats")
def get_drawing_stats(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Get detailed statistics for dashboard"""
    
    total_drawings = db.query(Drawing).count()
    validated = db.query(Drawing).filter(Drawing.status == "validated").count()
    rejected = db.query(Drawing).filter(Drawing.status == "rejected").count()
    pending = db.query(Drawing).filter(Drawing.status == "pending").count()
    
    total_boms = db.query(BOM).count()
    
    materials_stats = db.query(
        BOM.material,
        func.count(BOM.id).label('count')
    ).group_by(BOM.material).all()
    
    material_counts = {mat: cnt for mat, cnt in materials_stats if mat}
    
    return {
        "total_drawings": total_drawings,
        "validated": validated,
        "rejected": rejected,
        "pending": pending,
        "total_boms": total_boms,
        "material_counts": material_counts,
        "error_counts": {
            "rejected": rejected
        }
    }


@router.get("/recent")
def get_recent_drawings(
    limit: int = 10,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get recent drawings with error count"""
    
    drawings = db.query(Drawing).order_by(Drawing.created_at.desc()).limit(limit).all()
    
    result = []
    for d in drawings:
        errors_found = 0
        if d.validation_result:
            try:
                import json
                val_result = json.loads(d.validation_result)
                if isinstance(val_result, dict) and 'errors' in val_result:
                    errors_found = val_result['errors'].get('total_errors', 0)
            except:
                pass
        
        result.append({
            "id": d.id,
            "file_name": d.file_name,
            "created_at": d.created_at.isoformat() if d.created_at else None,
            "status": d.status,
            "errors_found": errors_found
        })
    
    return result


@router.get("/dashboard-summary")
def get_dashboard_summary_alias(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Dashboard summary endpoint (alias for /summary)"""
    total_drawings = db.query(Drawing).count()
    total_boms = db.query(BOM).count()
    
    validated_count = db.query(Drawing).filter(Drawing.status == "validated").count()
    rejected_count = db.query(Drawing).filter(Drawing.status == "rejected").count()
    pending_count = db.query(Drawing).filter(Drawing.status == "pending").count()
    
    recent_drawings = db.query(Drawing).order_by(Drawing.created_at.desc()).limit(5).all()
    
    recent_list = []
    for d in recent_drawings:
        bom_count = db.query(BOM).filter(BOM.drawing_id == d.id).count()
        created_at_val = d.created_at.isoformat() if d.created_at else None
        
        errors_found = 0
        if d.validation_result:
            try:
                import json
                val_result = json.loads(d.validation_result)
                if isinstance(val_result, dict) and 'errors' in val_result:
                    errors_found = val_result['errors'].get('total_errors', 0)
            except:
                pass
        
        recent_list.append({
            "id": d.id,
            "file_name": d.file_name,
            "created_at": created_at_val,
            "status": d.status,
            "errors_found": errors_found,
            "bom_count": bom_count
        })
    
    all_drawings_with_errors = db.query(Drawing).filter(Drawing.validation_result != None).all()
    
    missing_dimensions = 0
    incorrect_materials = 0
    label_issues = 0
    other_errors = 0
    
    for drawing in all_drawings_with_errors:
        try:
            import json
            val_result = json.loads(drawing.validation_result)
            if isinstance(val_result, dict) and 'errors' in val_result:
                errors_list = val_result['errors'].get('errors', [])
                for err in errors_list:
                    err_type = err.get('type', '').lower()
                    if 'dimension' in err_type:
                        missing_dimensions += 1
                    elif 'material' in err_type:
                        incorrect_materials += 1
                    elif 'label' in err_type:
                        label_issues += 1
                    else:
                        other_errors += 1
        except:
            pass
    
    error_breakdown = [
        {"name": "Missing Dimensions", "count": missing_dimensions, "color": "#ef4444"},
        {"name": "Incorrect Materials", "count": incorrect_materials, "color": "#f97316"},
        {"name": "Label Issues", "count": label_issues, "color": "#eab308"},
        {"name": "Other Errors", "count": other_errors, "color": "#6b7280"}
    ]
    
    materials_stats = db.query(
        BOM.material,
        func.count(BOM.id).label('count')
    ).group_by(BOM.material).all()
    
    bom_highlights = []
    for mat, cnt in materials_stats:
        if mat and cnt > 0:
            bom_highlights.append({"name": mat, "count": cnt})
    
    if not bom_highlights:
        bom_highlights = [
            {"name": "No materials yet", "count": 0}
        ]
    
    return {
        "total_drawings": total_drawings,
        "total_boms": total_boms,
        "errors_detected": rejected_count,
        "validated": validated_count,
        "pending": pending_count,
        "rejected": rejected_count,
        "recent_drawings": recent_list,
        "error_breakdown": error_breakdown,
        "bom_highlights": bom_highlights
    }


@router.get("/error-stats")
def get_error_stats(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Get error statistics breakdown"""
    
    all_drawings_with_errors = db.query(Drawing).filter(Drawing.validation_result != None).all()
    
    missing_dimensions = 0
    incorrect_materials = 0
    label_issues = 0
    other_errors = 0
    
    for drawing in all_drawings_with_errors:
        try:
            import json
            val_result = json.loads(drawing.validation_result)
            if isinstance(val_result, dict) and 'errors' in val_result:
                errors_list = val_result['errors'].get('errors', [])
                for err in errors_list:
                    err_type = err.get('type', '').lower()
                    if 'dimension' in err_type:
                        missing_dimensions += 1
                    elif 'material' in err_type:
                        incorrect_materials += 1
                    elif 'label' in err_type:
                        label_issues += 1
                    else:
                        other_errors += 1
        except:
            pass
    
    return {
        "Missing Dimensions": missing_dimensions,
        "Incorrect Materials": incorrect_materials,
        "Label Issues": label_issues,
        "Other Errors": other_errors
    }


@router.get("/bom-stats")
def get_bom_stats(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Get BOM statistics by material/component"""
    
    materials_stats = db.query(
        BOM.material,
        func.count(BOM.id).label('count')
    ).group_by(BOM.material).all()
    
    material_counts = {}
    for mat, cnt in materials_stats:
        if mat and cnt > 0:
            material_counts[mat] = cnt
    
    parts_stats = db.query(
        BOM.part_name,
        func.count(BOM.id).label('count')
    ).group_by(BOM.part_name).all()
    
    part_counts = {}
    for part, cnt in parts_stats:
        if part and cnt > 0:
            part_counts[part] = cnt
    
    return {
        "materials": material_counts,
        "components": part_counts,
        "total_items": db.query(BOM).count()
    }


@router.get("/recent-drawings")
def get_recent_drawings_list(
    limit: int = 10,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get recent drawings list with errors count"""
    
    drawings = db.query(Drawing).order_by(Drawing.created_at.desc()).limit(limit).all()
    
    result = []
    for d in drawings:
        errors_found = 0
        if d.validation_result:
            try:
                import json
                val_result = json.loads(d.validation_result)
                if isinstance(val_result, dict) and 'errors' in val_result:
                    errors_found = val_result['errors'].get('total_errors', 0)
            except:
                pass
        
        result.append({
            "file_name": d.file_name,
            "date": d.created_at.isoformat() if d.created_at else None,
            "errors_count": errors_found,
            "status": d.status
        })
    
    return result


@router.get("/{drawing_id}", response_model=DrawingWithBOMs)
def get_drawing(drawing_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    drawing = DrawingService.get_drawing(db, drawing_id)
    if not drawing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Drawing not found")
    return drawing


@router.put("/{drawing_id}", response_model=DrawingResponse)
def update_drawing(drawing_id: int, drawing: DrawingUpdate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    result = DrawingService.update_drawing(db, drawing_id, drawing)
    if not result:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Drawing not found")
    ValidationService.log_validation(db, drawing_id, "update_drawing", "Drawing updated successfully")
    return result


@router.delete("/{drawing_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_drawing(drawing_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    result = DrawingService.delete_drawing(db, drawing_id)
    if not result:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Drawing not found")
    ValidationService.log_validation(db, drawing_id, "delete_drawing", "Drawing deleted successfully")