from pydantic_settings import BaseSettings
from functools import lru_cache
import os
from pathlib import Path


class Settings(BaseSettings):
    DATABASE_HOST: str = "localhost"
    DATABASE_PORT: int = 3306
    DATABASE_USER: str = "root"
    DATABASE_PASSWORD: str = "Krsona@7909"
    DATABASE_NAME: str = "bom_system"
    
    MYSQL_HOST: str = "localhost"
    MYSQL_PORT: int = 3306
    MYSQL_USER: str = "root"
    MYSQL_PASSWORD: str = "Krsona@7909"
    MYSQL_DATABASE: str = "bom_system"
    
    SECRET_KEY: str = "your-secret-key-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    
    APP_NAME: str = "AI Drawing Validation & BOM System"
    DEBUG: bool = True

    UPLOAD_DIR: str = "backend/uploads"
    MAX_FILE_SIZE: int = 10485760
    ALLOWED_EXTENSIONS: list = [".pdf", ".png", ".jpg", ".jpeg", ".tiff", ".bmp"]
    
    GOOGLE_APPLICATION_CREDENTIALS: str = "backend/config/vision-key.json"
    
    ANTHROPIC_API_KEY: str = ""
    ANTHROPIC_MODEL: str = "claude-3-sonnet-20240229"
    
    OCR_SPACE_API_KEY: str = "K85065418888957"
    OPENROUTER_API_KEY: str = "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"
    USE_OLLAMA: bool = False

    class Config:
        env_file = ".env"
        case_sensitive = True
        extra = "allow"


def get_credentials_path() -> str:
    """Get absolute path to Google credentials file."""
    creds = settings.GOOGLE_APPLICATION_CREDENTIALS
    if not creds:
        return ""
    
    path = Path(creds)
    if path.is_absolute():
        return str(path)
    
    base_dir = Path(__file__).parent.parent.parent.parent
    return str(base_dir / path)


def validate_google_credentials() -> bool:
    """Validate Google Cloud credentials file exists and is readable."""
    creds_path = get_credentials_path()
    if not creds_path:
        return False
    
    path = Path(creds_path)
    if not path.exists():
        return False
    
    try:
        import json
        with open(path) as f:
            data = json.load(f)
            return "private_key" in data and "client_email" in data
    except:
        return False


@lru_cache()
def get_settings():
    return Settings()


settings = get_settings()