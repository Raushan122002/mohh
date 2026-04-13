import os
import json
import logging
from typing import Optional
from pathlib import Path

logger = logging.getLogger(__name__)


def get_creds_path() -> str:
    """Get credentials path - imported here to avoid circular imports."""
    from app.core.config import get_credentials_path
    return get_credentials_path()


class OCRService:
    def __init__(self):
        self.client = None
        self.enabled = False
        self._initialized = False
    
    def _ensure_client(self):
        """Initialize client on first use."""
        if self._initialized:
            return
        
        creds_path = get_creds_path()
        
        if not creds_path:
            print("⚠️  Google Cloud credentials not configured")
            self._initialized = True
            return
        
        path = Path(creds_path)
        if not path.exists():
            print(f"⚠️  Credentials file not found: {creds_path}")
            self._initialized = True
            return
        
        try:
            os.environ['GOOGLE_APPLICATION_CREDENTIALS'] = str(path.absolute())
            
            from google.cloud import vision_v1
            
            self.client = vision_v1.ImageAnnotatorClient()
            self.enabled = True
            print("OCR initialized")
                
        except ImportError as e:
            print(f"Import error: {e}")
        except Exception as e:
            print(f"Init error: {e}")
        
        self._initialized = True
    
    def _test_connection(self) -> bool:
        """Test OCR connection with a simple request."""
        try:
            from google.cloud.vision_v1 import types
            test_image = types.Image(content=b'test')
            self.client.text_detection(image=test_image)
            return True
        except Exception as e:
            logger.warning(f"OCR test failed: {e}")
            return False
    
    async def extract_text_from_image(self, image_path: str) -> dict:
        self._ensure_client()
        
        if not self.enabled:
            return {
                "success": False,
                "text": "",
                "message": "OCR not configured - Google Cloud credentials required. Place your vision-key.json at backend/config/vision-key.json"
            }
        
        try:
            from google.cloud import vision_v1
            from google.cloud.vision_v1 import types
            
            with open(image_path, 'rb') as image_file:
                content = image_file.read()
            
            image = types.Image(content=content)
            response = self.client.text_detection(image=image)
            
            texts = response.text_annotations
            
            if not texts:
                return {
                    "success": False,
                    "text": "",
                    "message": "No text found in image"
                }
            
            full_text = texts[0].description if texts else ""
            
            extracted_data = {
                "full_text": full_text,
                "texts": [text.description for text in texts[1:]] if len(texts) > 1 else [],
                "page_count": 1
            }
            
            return {
                "success": True,
                "text": full_text,
                "data": extracted_data,
                "message": "Text extracted successfully"
            }
            
        except FileNotFoundError:
            return {
                "success": False,
                "text": "",
                "message": f"File not found: {image_path}"
            }
        except Exception as e:
            return {
                "success": False,
                "text": "",
                "message": f"OCR processing error: {str(e)}"
            }
    
    async def extract_text_from_bytes(self, content: bytes) -> dict:
        self._ensure_client()
        
        if not self.enabled:
            return {
                "success": False,
                "text": "",
                "message": "OCR not configured"
            }
        
        try:
            from google.cloud import vision_v1
            from google.cloud.vision_v1 import types
            
            image = types.Image(content=content)
            response = self.client.text_detection(image=image)
            
            texts = response.text_annotations
            
            if not texts:
                return {
                    "success": False,
                    "text": "",
                    "message": "No text found in image"
                }
            
            full_text = texts[0].description if texts else ""
            
            return {
                "success": True,
                "text": full_text,
                "message": "Text extracted successfully"
            }
            
        except Exception as e:
            return {
                "success": False,
                "text": "",
                "message": f"OCR processing error: {str(e)}"
            }
    
    async def extract_structured_data(self, image_path: str) -> dict:
        self._ensure_client()
        
        if not self.enabled:
            return {
                "success": False,
                "message": "OCR not configured"
            }
        
        try:
            from google.cloud import vision_v1
            from google.cloud.vision_v1 import types
            
            with open(image_path, 'rb') as image_file:
                content = image_file.read()
            
            image = types.Image(content=content)
            
            text_response = self.client.text_detection(image=image)
            label_response = self.client.label_detection(image=image)
            object_response = self.client.object_localization(image=image)
            
            result = {
                "text": text_response.text_annotations[0].description if text_response.text_annotations else "",
                "labels": [
                    {"description": label.description, "score": label.score}
                    for label in label_response.label_annotations[:5]
                ],
                "objects": [
                    {"name": obj.name, "confidence": obj.score}
                    for obj in object_response.localized_object_annotations[:5]
                ]
            }
            
            return {
                "success": True,
                "data": result,
                "message": "Structured data extracted successfully"
            }
            
        except Exception as e:
            return {
                "success": False,
                "message": f"Error extracting structured data: {str(e)}"
            }
    
    async def extract_text_from_pdf(self, pdf_path: str) -> dict:
        self._ensure_client()
        
        if not self.enabled:
            return {
                "success": False,
                "text": "",
                "message": "OCR not configured - Google Cloud credentials required"
            }
        
        try:
            if not os.path.exists(pdf_path):
                return {
                    "success": False,
                    "text": "",
                    "message": f"PDF file not found: {pdf_path}"
                }
            
            text_parts = []
            
            try:
                import PyPDF2
                with open(pdf_path, 'rb') as pdf_file:
                    reader = PyPDF2.PdfReader(pdf_file)
                    for page in reader.pages:
                        text = page.extract_text()
                        if text and text.strip():
                            text_parts.append(text)
            except Exception:
                pass
            
            if text_parts:
                full_text = "\n".join(text_parts)
                return {
                    "success": True,
                    "text": full_text,
                    "page_count": len(text_parts),
                    "message": f"Text extracted from {len(text_parts)} pages"
                }
            
            return {
                "success": False,
                "text": "",
                "message": "Your PDF appears to be a scanned image. Please convert to PNG/JPG and upload as an image instead."
            }
            
        except Exception as e:
            return {
                "success": False,
                "text": "",
                "message": f"PDF processing error: {str(e)}"
            }


ocr_service = OCRService()