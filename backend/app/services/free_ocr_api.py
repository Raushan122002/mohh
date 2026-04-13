import base64
import logging

logger = logging.getLogger(__name__)


class FreeOCRAPI:
    def __init__(self):
        self.api_key = None
        self.api_url = "https://api.ocr.space/parse/image"
        self._initialized = False
    
    def _ensure_initialized(self):
        if self._initialized:
            return
        
        try:
            from app.core.config import settings
            self.api_key = settings.OCR_SPACE_KEY
        except Exception:
            self.api_key = "helloworld"
        
        if self.api_key:
            self.enabled = True
            logger.info("OCR.space API configured")
        
        self._initialized = True
    
    @property
    def enabled(self):
        return getattr(self, '_enabled', False)
    
    @enabled.setter
    def enabled(self, value):
        self._enabled = value
    
    async def extract_text_from_image(self, image_path: str) -> dict:
        self._ensure_initialized()
        
        if not self.enabled:
            return {
                "success": False,
                "text": "",
                "message": "OCR.space not configured"
            }
        
        try:
            import requests
            
            with open(image_path, 'rb') as f:
                files = {'file': f}
                data = {
                    "language": "eng",
                    "isOverlayRequired": "false",
                    "detectOrientation": "true",
                    "scale": "true",
                    "OCREngine": "2"
                }
                headers = {"apikey": self.api_key}
                
                response = requests.post(
                    self.api_url,
                    files=files,
                    data=data,
                    headers=headers,
                    timeout=30
                )
            
            if response.status_code != 200:
                return {
                    "success": False,
                    "text": "",
                    "message": f"OCR API error: {response.status_code} - {response.text[:200]}"
                }
            
            result = response.json()
            
            if result.get("ParsedResults"):
                full_text = "\n".join([
                    p.get("ParsedText", "") 
                    for p in result["ParsedResults"]
                ])
                return {
                    "success": True,
                    "text": full_text,
                    "message": "Text extracted"
                }
            
            return {
                "success": False,
                "text": "",
                "message": result.get("ErrorMessage", "No text found")
            }
            
        except Exception as e:
            return {
                "success": False,
                "text": "",
                "message": f"Error: {str(e)}"
            }
    
    async def extract_text_from_bytes(self, content: bytes) -> dict:
        self._ensure_initialized()
        
        if not self.enabled:
            return {
                "success": False,
                "text": "",
                "message": "OCR.space not configured"
            }
        
        try:
            import requests
            
            files = {'file': content}
            data = {
                "language": "eng",
                "isOverlayRequired": "false",
                "detectOrientation": "true",
                "scale": "true",
                "OCREngine": "2"
            }
            headers = {"apikey": self.api_key}
            
            response = requests.post(
                self.api_url,
                files=files,
                data=data,
                headers=headers,
                timeout=30
            )
            
            if response.status_code != 200:
                return {
                    "success": False,
                    "text": "",
                    "message": f"OCR API error: {response.status_code}"
                }
            
            result = response.json()
            
            if result.get("ParsedResults"):
                full_text = "\n".join([
                    p.get("ParsedText", "") 
                    for p in result["ParsedResults"]
                ])
                return {
                    "success": True,
                    "text": full_text,
                    "message": "Text extracted"
                }
            
            return {
                "success": False,
                "text": "",
                "message": "No text found"
            }
            
        except Exception as e:
            return {
                "success": False,
                "text": "",
                "message": f"Error: {str(e)}"
            }
    
    async def extract_text_from_pdf(self, pdf_path: str) -> dict:
        try:
            import PyPDF2
            
            with open(pdf_path, 'rb') as f:
                reader = PyPDF2.PdfReader(f)
                all_text = []
                
                for page in reader.pages:
                    text = page.extract_text()
                    if text and text.strip():
                        all_text.append(text)
            
            if all_text:
                full_text = "\n".join(all_text)
                if len(full_text.strip()) > 20:
                    return {
                        "success": True,
                        "text": full_text,
                        "message": f"Extracted from {len(all_text)} pages (local)",
                        "page_count": len(all_text)
                    }
            
            return await self.extract_text_from_image(pdf_path)
            
        except Exception as e:
            return await self.extract_text_from_image(pdf_path)


free_ocr_api = FreeOCRAPI()