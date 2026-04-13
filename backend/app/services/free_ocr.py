import os
import logging
from pathlib import Path

logger = logging.getLogger(__name__)


class FreeOCRService:
    def __init__(self):
        self.reader = None
        self.enabled = False
        self._initialized = False
    
    def _ensure_reader(self):
        if self._initialized:
            return
        
        try:
            import easyocr
            self.reader = easyocr.Reader(['en'], gpu=False, verbose=False)
            self.enabled = True
            logger.info("EasyOCR initialized successfully")
        except ImportError as e:
            logger.warning(f"EasyOCR not installed: {e}")
        except Exception as e:
            logger.warning(f"EasyOCR init error: {e}")
        
        self._initialized = True
    
    async def extract_text_from_image(self, image_path: str) -> dict:
        self._ensure_reader()
        
        if not self.enabled:
            return {
                "success": False,
                "text": "",
                "message": "EasyOCR not installed. Run: pip install easyocr"
            }
        
        try:
            if not os.path.exists(image_path):
                return {
                    "success": False,
                    "text": "",
                    "message": f"File not found: {image_path}"
                }
            
            results = self.reader.readtext(image_path)
            
            if not results:
                return {
                    "success": False,
                    "text": "",
                    "message": "No text found in image"
                }
            
            full_text = "\n".join([text[1] for text in results])
            
            return {
                "success": True,
                "text": full_text,
                "message": "Text extracted successfully",
                "data": {
                    "full_text": full_text,
                    "texts": [text[1] for text in results],
                    "page_count": 1
                }
            }
            
        except Exception as e:
            return {
                "success": False,
                "text": "",
                "message": f"OCR processing error: {str(e)}"
            }
    
    async def extract_text_from_pdf(self, pdf_path: str) -> dict:
        self._ensure_reader()
        
        if not self.enabled:
            return {
                "success": False,
                "text": "",
                "message": "EasyOCR not installed"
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
                "message": "PDF appears to be scanned. Use convert to images first."
            }
            
        except Exception as e:
            return {
                "success": False,
                "text": "",
                "message": f"PDF processing error: {str(e)}"
            }


free_ocr_service = FreeOCRService()