from sqlalchemy.orm import Session
from app.models.models import Drawing, BOM, ValidationLog
from app.schemas.schemas import DrawingCreate, DrawingUpdate, BOMCreate, BOMUpdate
from typing import Optional


class DrawingService:
    @staticmethod
    def create_drawing(db: Session, drawing_data: DrawingCreate) -> Drawing:
        drawing = Drawing(**drawing_data.model_dump())
        db.add(drawing)
        db.commit()
        db.refresh(drawing)
        return drawing
    
    @staticmethod
    def get_drawing(db: Session, drawing_id: int) -> Optional[Drawing]:
        return db.query(Drawing).filter(Drawing.id == drawing_id).first()
    
    @staticmethod
    def get_drawings(db: Session, skip: int = 0, limit: int = 100) -> list[Drawing]:
        return db.query(Drawing).offset(skip).limit(limit).all()
    
    @staticmethod
    def update_drawing(db: Session, drawing_id: int, drawing_data: DrawingUpdate) -> Optional[Drawing]:
        drawing = db.query(Drawing).filter(Drawing.id == drawing_id).first()
        if not drawing:
            return None
        for key, value in drawing_data.model_dump(exclude_unset=True).items():
            setattr(drawing, key, value)
        db.commit()
        db.refresh(drawing)
        return drawing
    
    @staticmethod
    def delete_drawing(db: Session, drawing_id: int) -> bool:
        drawing = db.query(Drawing).filter(Drawing.id == drawing_id).first()
        if not drawing:
            return False
        db.delete(drawing)
        db.commit()
        return True


class BOMService:
    @staticmethod
    def create_bom(db: Session, bom_data: BOMCreate) -> BOM:
        bom = BOM(**bom_data.model_dump())
        db.add(bom)
        db.commit()
        db.refresh(bom)
        return bom
    
    @staticmethod
    def get_bom(db: Session, bom_id: int) -> Optional[BOM]:
        return db.query(BOM).filter(BOM.id == bom_id).first()
    
    @staticmethod
    def get_boms_by_drawing(db: Session, drawing_id: int) -> list[BOM]:
        return db.query(BOM).filter(BOM.drawing_id == drawing_id).all()
    
    @staticmethod
    def get_all_boms(db: Session, skip: int = 0, limit: int = 100) -> list[BOM]:
        return db.query(BOM).offset(skip).limit(limit).all()
    
    @staticmethod
    def update_bom(db: Session, bom_id: int, bom_data: BOMUpdate) -> Optional[BOM]:
        bom = db.query(BOM).filter(BOM.id == bom_id).first()
        if not bom:
            return None
        for key, value in bom_data.model_dump(exclude_unset=True).items():
            setattr(bom, key, value)
        db.commit()
        db.refresh(bom)
        return bom
    
    @staticmethod
    def delete_bom(db: Session, bom_id: int) -> bool:
        bom = db.query(BOM).filter(BOM.id == bom_id).first()
        if not bom:
            return False
        db.delete(bom)
        db.commit()
        return True


class ValidationService:
    @staticmethod
    def log_validation(db: Session, drawing_id: Optional[int], action: str, details: Optional[str] = None, status: str = "success") -> ValidationLog:
        log = ValidationLog(drawing_id=drawing_id, action=action, details=details, status=status)
        db.add(log)
        db.commit()
        db.refresh(log)
        return log
    
    @staticmethod
    def get_validation_logs(db: Session, drawing_id: Optional[int] = None, skip: int = 0, limit: int = 100) -> list[ValidationLog]:
        query = db.query(ValidationLog)
        if drawing_id:
            query = query.filter(ValidationLog.drawing_id == drawing_id)
        return query.offset(skip).limit(limit).all()