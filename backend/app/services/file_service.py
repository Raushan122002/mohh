import os
import uuid
import aiofiles
from datetime import datetime
from typing import Optional
from fastapi import UploadFile, HTTPException
from app.core.config import settings


class FileService:
    def __init__(self):
        self.upload_dir = settings.UPLOAD_DIR
        self.max_file_size = settings.MAX_FILE_SIZE
        self.allowed_extensions = settings.ALLOWED_EXTENSIONS
        self._ensure_upload_dir()
    
    def _ensure_upload_dir(self):
        if not os.path.exists(self.upload_dir):
            os.makedirs(self.upload_dir)
    
    def validate_file(self, file: UploadFile) -> bool:
        file_ext = os.path.splitext(file.filename)[1].lower()
        if file_ext not in self.allowed_extensions:
            raise HTTPException(
                status_code=400,
                detail=f"File type not allowed. Allowed types: {', '.join(self.allowed_extensions)}"
            )
        return True
    
    async def save_file(self, file: UploadFile) -> dict:
        try:
            file_ext = os.path.splitext(file.filename)[1].lower()
            
            if file_ext not in self.allowed_extensions:
                raise HTTPException(
                    status_code=400,
                    detail=f"File type not allowed. Allowed types: {', '.join(self.allowed_extensions)}"
                )
            
            unique_filename = f"{uuid.uuid4()}{file_ext}"
            file_path = os.path.join(self.upload_dir, unique_filename)
            
            async with aiofiles.open(file_path, 'wb') as f:
                content = await file.read()
                
                if len(content) > self.max_file_size:
                    raise HTTPException(
                        status_code=400,
                        detail=f"File too large. Max size: {self.max_file_size / 1024 / 1024}MB"
                    )
                
                await f.write(content)
            
            return {
                "success": True,
                "filename": unique_filename,
                "original_filename": file.filename,
                "file_path": file_path,
                "file_size": len(content),
                "file_type": file_ext,
                "message": "File uploaded successfully"
            }
            
        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(
                status_code=500,
                detail=f"Error saving file: {str(e)}"
            )
    
    def delete_file(self, file_path: str) -> bool:
        try:
            if os.path.exists(file_path):
                os.remove(file_path)
                return True
            return False
        except Exception:
            return False
    
    def get_file_path(self, filename: str) -> str:
        return os.path.join(self.upload_dir, filename)


file_service = FileService()