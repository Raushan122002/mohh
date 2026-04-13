from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.auth import get_current_user
from app.models.models import User
from app.schemas.schemas import BOMCreate, BOMUpdate, BOMResponse
from app.services.services import BOMService, ValidationService

router = APIRouter(prefix="/boms", tags=["BOMs"])


@router.post("/", response_model=BOMResponse, status_code=status.HTTP_201_CREATED)
def create_bom(bom: BOMCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return BOMService.create_bom(db, bom)


@router.get("/", response_model=list[BOMResponse])
def get_boms(skip: int = 0, limit: int = 100, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return BOMService.get_all_boms(db, skip, limit)


@router.get("/drawing/{drawing_id}", response_model=list[BOMResponse])
def get_boms_by_drawing(drawing_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return BOMService.get_boms_by_drawing(db, drawing_id)


@router.get("/{bom_id}", response_model=BOMResponse)
def get_bom(bom_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    bom = BOMService.get_bom(db, bom_id)
    if not bom:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="BOM not found")
    return bom


@router.put("/{bom_id}", response_model=BOMResponse)
def update_bom(bom_id: int, bom: BOMUpdate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    result = BOMService.update_bom(db, bom_id, bom)
    if not result:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="BOM not found")
    ValidationService.log_validation(db, result.drawing_id, "update_bom", f"BOM {bom_id} updated")
    return result


@router.delete("/{bom_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_bom(bom_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    bom = BOMService.get_bom(db, bom_id)
    if not bom:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="BOM not found")
    drawing_id = bom.drawing_id
    BOMService.delete_bom(db, bom_id)
    ValidationService.log_validation(db, drawing_id, "delete_bom", f"BOM {bom_id} deleted")