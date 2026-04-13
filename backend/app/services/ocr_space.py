import os
import json
import logging
import aiohttp
from typing import Optional

logger = logging.getLogger(__name__)


class OCRSpaceService:
    def __init__(self):
        self.api_key = None
        self.base_url = "https://api.ocr.space/parse/image"
        self._initialized = False
    
    def _ensure_initialized(self):
        """Initialize API key from config."""
        if self._initialized:
            return
        
        try:
            from app.core.config import settings
            self.api_key = settings.OCR_SPACE_API_KEY or "K85065418888957"
            if self.api_key:
                print(f"OCR.space API initialized with key: {self.api_key[:5]}...")
                self._initialized = True
            else:
                print("⚠️  OCR.space API key not configured")
        except Exception as e:
            print(f"Error loading OCR.space config: {e}")
            self.api_key = "K85065418888957"
            self._initialized = True
    
    async def extract_text_from_image(self, image_path: str) -> dict:
        self._ensure_initialized()
        
        if not self.api_key:
            return {
                "success": False,
                "text": "",
                "message": "OCR.space API key not configured"
            }
        
        try:
            if not os.path.exists(image_path):
                return {
                    "success": False,
                    "text": "",
                    "message": f"File not found: {image_path}"
                }
            
            with open(image_path, 'rb') as f:
                image_data = f.read()
            
            async with aiohttp.ClientSession() as session:
                form = aiohttp.FormData()
                form.add_field('apikey', self.api_key)
                form.add_field('file', image_data, filename=os.path.basename(image_path), content_type='application/octet-stream')
                form.add_field('language', 'eng')
                form.add_field('isOverlayRequired', 'false')
                form.add_field('detectOrientation', 'true')
                form.add_field('scale', 'true')
                form.add_field('OCREngine', '2')
                
                async with session.post(self.base_url, data=form) as response:
                    result = await response.json()
            
            if result.get('IsErroredOnProcessing'):
                error_msg = result.get('ErrorMessage', ['Unknown error'])
                return {
                    "success": False,
                    "text": "",
                    "message": f"OCR API error: {error_msg}"
                }
            
            parsed_results = result.get('ParsedResults', [])
            if not parsed_results:
                return {
                    "success": False,
                    "text": "",
                    "message": "No text found in image"
                }
            
            full_text = ""
            for pr in parsed_results:
                text = pr.get('ParsedText', '')
                full_text += text + "\n"
            
            full_text = full_text.strip()
            
            if not full_text:
                return {
                    "success": False,
                    "text": "",
                    "message": "No text could be extracted from the image"
                }
            
            return {
                "success": True,
                "text": full_text,
                "message": "Text extracted successfully",
                "data": {
                    "full_text": full_text,
                    "page_count": len(parsed_results)
                }
            }
            
        except aiohttp.ClientError as e:
            logger.error(f"OCR.space HTTP error: {e}")
            return {
                "success": False,
                "text": "",
                "message": f"OCR HTTP error: {str(e)}"
            }
        except Exception as e:
            logger.error(f"OCR.space error: {e}")
            return {
                "success": False,
                "text": "",
                "message": f"OCR processing error: {str(e)}"
            }
    
    async def extract_text_from_pdf(self, pdf_path: str) -> dict:
        """For PDFs, first try OCR.space API, then fallback to PyPDF2."""
        self._ensure_initialized()
        
        if not self.api_key:
            return {
                "success": False,
                "text": "",
                "message": "OCR.space API key not configured"
            }
        
        try:
            if not os.path.exists(pdf_path):
                return {
                    "success": False,
                    "text": "",
                    "message": f"PDF file not found: {pdf_path}"
                }
            
            # First try: Send PDF to OCR.space API
            try:
                with open(pdf_path, 'rb') as f:
                    pdf_data = f.read()
                
                async with aiohttp.ClientSession() as session:
                    form = aiohttp.FormData()
                    form.add_field('apikey', self.api_key)
                    form.add_field('file', pdf_data, filename=os.path.basename(pdf_path), content_type='application/pdf')
                    form.add_field('language', 'eng')
                    form.add_field('isOverlayRequired', 'false')
                    form.add_field('detectOrientation', 'true')
                    form.add_field('scale', 'true')
                    form.add_field('OCREngine', '2')
                    
                    async with session.post(self.base_url, data=form) as response:
                        result = await response.json()
                
                if not result.get('IsErroredOnProcessing'):
                    parsed_results = result.get('ParsedResults', [])
                    if parsed_results:
                        full_text = ""
                        for pr in parsed_results:
                            text = pr.get('ParsedText', '')
                            full_text += text + "\n"
                        full_text = full_text.strip()
                        if full_text:
                            return {
                                "success": True,
                                "text": full_text,
                                "page_count": len(parsed_results),
                                "message": f"Text extracted from {len(parsed_results)} pages via OCR"
                            }
            except Exception as e:
                logger.warning(f"OCR.space PDF extraction failed: {e}")
            
            # Second try: Fallback to PyPDF2
            try:
                import PyPDF2
                with open(pdf_path, 'rb') as pdf_file:
                    reader = PyPDF2.PdfReader(pdf_file)
                    text_parts = []
                    for page in reader.pages:
                        text = page.extract_text()
                        if text and text.strip():
                            text_parts.append(text)
                    
                    if text_parts:
                        full_text = "\n".join(text_parts)
                        return {
                            "success": True,
                            "text": full_text,
                            "page_count": len(text_parts),
                            "message": f"Text extracted from {len(text_parts)} pages"
                        }
            except Exception as e:
                logger.warning(f"PyPDF2 extraction failed: {e}")
            
            return {
                "success": False,
                "text": "",
                "message": "Could not extract text from PDF. PDF may contain only images. Please convert to PNG/JPG and try again."
            }
            
        except Exception as e:
            logger.error(f"PDF processing error: {e}")
            return {
                "success": False,
                "text": "",
                "message": f"PDF processing error: {str(e)}"
            }
    
    async def extract_text_from_bytes(self, content: bytes, filename: str = "image.png") -> dict:
        """Extract text from image bytes using OCR.space."""
        self._ensure_initialized()
        
        if not self.api_key:
            return {
                "success": False,
                "text": "",
                "message": "OCR.space API key not configured"
            }
        
        try:
            async with aiohttp.ClientSession() as session:
                form = aiohttp.FormData()
                form.add_field('apikey', self.api_key)
                form.add_field('file', content, filename=filename, content_type='application/octet-stream')
                form.add_field('language', 'eng')
                form.add_field('isOverlayRequired', 'false')
                form.add_field('detectOrientation', 'true')
                form.add_field('scale', 'true')
                form.add_field('OCREngine', '2')
                
                async with session.post(self.base_url, data=form) as response:
                    result = await response.json()
            
            if result.get('IsErroredOnProcessing'):
                error_msg = result.get('ErrorMessage', ['Unknown error'])
                return {
                    "success": False,
                    "text": "",
                    "message": f"OCR API error: {error_msg}"
                }
            
            parsed_results = result.get('ParsedResults', [])
            if not parsed_results:
                return {
                    "success": False,
                    "text": "",
                    "message": "No text found"
                }
            
            full_text = ""
            for pr in parsed_results:
                text = pr.get('ParsedText', '')
                full_text += text + "\n"
            
            full_text = full_text.strip()
            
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


ocr_space_service = OCRSpaceService()