from pydantic import BaseModel, EmailStr, ConfigDict
from datetime import datetime
from typing import Optional


class UserBase(BaseModel):
    name: str
    email: EmailStr


class UserCreate(UserBase):
    password: str
    role: Optional[str] = "user"


class UserUpdate(BaseModel):
    name: Optional[str] = None
    role: Optional[str] = None
    is_active: Optional[bool] = None
    password: Optional[str] = None


class UserResponse(UserBase):
    id: int
    role: str
    is_active: bool
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)


class LoginRequest(BaseModel):
    email: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


class BOMBase(BaseModel):
    part_number: str
    part_name: str
    quantity: float = 1
    material: Optional[str] = None
    unit: str = "pcs"
    notes: Optional[str] = None


class BOMCreate(BOMBase):
    drawing_id: int


class BOMUpdate(BaseModel):
    part_number: Optional[str] = None
    part_name: Optional[str] = None
    quantity: Optional[float] = None
    material: Optional[str] = None
    unit: Optional[str] = None
    notes: Optional[str] = None
    is_validated: Optional[bool] = None


class BOMResponse(BOMBase):
    id: int
    drawing_id: int
    is_validated: bool
    created_at: datetime
    updated_at: datetime
    model_config = ConfigDict(from_attributes=True)


class DrawingBase(BaseModel):
    file_name: str
    file_url: Optional[str] = None


class DrawingCreate(DrawingBase):
    pass


class DrawingUpdate(BaseModel):
    status: Optional[str] = None
    validation_result: Optional[str] = None


class DrawingResponse(DrawingBase):
    id: int
    status: str
    validation_result: Optional[str]
    created_at: datetime
    updated_at: datetime
    model_config = ConfigDict(from_attributes=True)


class DrawingWithBOMs(DrawingResponse):
    boms: list[BOMResponse] = []


class ValidationLogBase(BaseModel):
    drawing_id: Optional[int] = None
    action: str
    details: Optional[str] = None
    status: str = "success"


class ValidationLogCreate(ValidationLogBase):
    pass


class ValidationLogResponse(ValidationLogBase):
    id: int
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)