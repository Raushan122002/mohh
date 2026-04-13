import logging
import os

logger = logging.getLogger(__name__)


class AIService:
    def __init__(self):
        self.ocr_service = None
        self.openrouter_ai = None
        self._initialized = False
    
    def _ensure_initialized(self):
        if self._initialized:
            return
        
        try:
            from app.services.ocr_space import ocr_space_service
            self.ocr_service = ocr_space_service
            logger.info("OCR.space service initialized")
        except ImportError as e:
            logger.warning(f"OCR.space service not available: {e}")
        
        try:
            from app.services.openrouter_ai import openrouter_ai_service
            self.openrouter_ai = openrouter_ai_service
            logger.info("OpenRouter AI service initialized")
        except ImportError as e:
            logger.warning(f"OpenRouter AI not available: {e}")
        
        self._initialized = True
    
    async def extract_text(self, file_path: str, file_ext: str) -> dict:
        self._ensure_initialized()
        
        if not self.ocr_service:
            return {
                "success": False,
                "text": "",
                "message": "OCR service not available"
            }
        
        if file_ext == 'pdf':
            result = await self.ocr_service.extract_text_from_pdf(file_path)
            return result
        else:
            result = await self.ocr_service.extract_text_from_image(file_path)
            return result
    
    async def analyze_drawing(self, ocr_text: str) -> dict:
        self._ensure_initialized()
        
        if not self.openrouter_ai:
            return {
                "success": False,
                "message": "AI service not available"
            }
        
        result = await self.openrouter_ai.analyze_drawing(ocr_text)
        return result


ai_service = AIService()