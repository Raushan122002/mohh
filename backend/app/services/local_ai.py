import logging
import json
from typing import Optional

logger = logging.getLogger(__name__)


class LocalAIService:
    def __init__(self):
        self.base_url = "http://localhost:11434"
        self.model = "llama3.2"
        self.enabled = False
        self._checked = False
    
    async def check_connection(self) -> bool:
        if self._checked:
            return self.enabled
        
        try:
            import requests
            response = requests.get(f"{self.base_url}/api/tags", timeout=5)
            if response.status_code == 200:
                self.enabled = True
                logger.info("Ollama connection successful")
            else:
                logger.warning(f"Ollama returned status: {response.status_code}")
        except ImportError:
            logger.warning("requests library not installed")
        except Exception as e:
            logger.warning(f"Ollama not available: {e}")
        
        self._checked = True
        return self.enabled
    
    async def generate(self, prompt: str, system_prompt: Optional[str] = None) -> dict:
        if not await self.check_connection():
            return {
                "success": False,
                "message": "Ollama not running. Start with: ollama serve"
            }
        
        try:
            import requests
            
            messages = []
            if system_prompt:
                messages.append({"role": "system", "content": system_prompt})
            messages.append({"role": "user", "content": prompt})
            
            payload = {
                "model": self.model,
                "messages": messages,
                "stream": False
            }
            
            response = requests.post(
                f"{self.base_url}/api/chat",
                json=payload,
                timeout=120
            )
            
            if response.status_code != 200:
                return {
                    "success": False,
                    "message": f"Ollama error: {response.status_code}"
                }
            
            result = response.json()
            return {
                "success": True,
                "text": result.get("message", {}).get("content", ""),
                "message": "Generated successfully"
            }
            
        except Exception as e:
            return {
                "success": False,
                "message": f"AI generation error: {str(e)}"
            }
    
    async def analyze_drawing(self, ocr_text: str) -> dict:
        system_prompt = """You are a technical drawing analysis AI. Analyze the extracted text from engineering drawings and BOMs.
        
        Analyze and respond with this JSON structure only (no.other text):
        {
            "status": "success" or "error",
            "message": "Analysis summary",
            "bom": {
                "items": [{"part_number": "", "part_name": "", "quantity": 0, "material": "", "unit": "", "notes": ""}],
                "total_items": 0,
                "total_quantity": 0
            },
            "errors": {
                "errors": [{"type": "", "description": "", "severity": "High/Medium/Low", "suggestion": ""}],
                "total_errors": 0,
                "by_severity": {"high": 0, "medium": 0, "low": 0},
                "by_type": {}
            },
            "drawing_info": {"drawing_number": "", "revision": "", "scale": "", "material": "", "total_sheets": 0},
            "overall_status": "APPROVED/PENDING/REJECTED",
            "counts": {"total_parts": 0, "unique_materials": 0},
            "checklist": [],
            "critical_issues": []
        }"""
        
        prompt = f"""Analyze this drawing/BOM text and extract all information:
        
        {ocr_text}
        
        Extract:
        1. All BOM items with part numbers, names, quantities, materials
        2. Any errors or validation issues
        3. Drawing information
        4. Overall status
        5. Critical issues if any"""
        
        result = await self.generate(prompt, system_prompt)
        
        if not result.get("success"):
            return result
        
        try:
            text = result.get("text", "")
            
            try:
                start = text.find('{')
                end = text.rfind('}') + 1
                if start >= 0 and end > start:
                    json_str = text[start:end]
                    parsed = json.loads(json_str)
                    return {
                        "success": True,
                        "data": parsed,
                        "raw": text
                    }
            except json.JSONDecodeError:
                pass
            
            return {
                "success": True,
                "data": {"raw_text": text},
                "raw": text
            }
            
        except Exception as e:
            return {
                "success": False,
                "message": f"Parse error: {str(e)}"
            }


local_ai_service = LocalAIService()