import logging
import json
import re
from typing import Optional, Dict, Any

logger = logging.getLogger(__name__)


class OpenRouterAIService:
    def __init__(self):
        self.base_url = "https://openrouter.ai/api/v1"
        self.model = "openai/gpt-4o-mini"
        self.enabled = False
        self._initialized = False
        self.api_key = None
    
    def _ensure_initialized(self):
        if self._initialized:
            return
        
        try:
            from app.core.config import settings
            self.api_key = settings.OPENROUTER_API_KEY
        except Exception:
            self.api_key = ""
        
        if self.api_key:
            self.enabled = True
            logger.info("OpenRouter API configured")
        else:
            logger.warning("OPENROUTER_API_KEY not set")
        
        self._initialized = True
    
    async def check_connection(self) -> bool:
        self._ensure_initialized()
        return self.enabled
    
    async def generate(self, prompt: str, system_prompt: Optional[str] = None) -> dict:
        self._ensure_initialized()
        
        if not self.enabled:
            return {
                "success": False,
                "message": "OpenRouter not configured"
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
            
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
                "HTTP-Referer": "http://localhost:8000",
                "X-Title": "Drawing Validation System"
            }
            
            response = requests.post(
                f"{self.base_url}/chat/completions",
                json=payload,
                headers=headers,
                timeout=120
            )
            
            if response.status_code != 200:
                logger.error(f"OpenRouter error: {response.status_code} - {response.text}")
                return {
                    "success": False,
                    "message": f"OpenRouter error: {response.status_code}"
                }
            
            result = response.json()
            return {
                "success": True,
                "text": result.get("choices", [{}])[0].get("message", {}).get("content", ""),
                "message": "Generated successfully"
            }
            
        except Exception as e:
            logger.error(f"AI generation error: {e}")
            return {
                "success": False,
                "message": f"AI generation error: {str(e)}"
            }
    
    def _preprocess_text(self, ocr_text: str) -> Dict[str, Any]:
        """Preprocess OCR text and extract structure"""
        try:
            from app.services.text_processor import text_processor
            return text_processor.structure_text(ocr_text)
        except Exception as e:
            logger.warning(f"Text preprocessing failed: {e}")
            return {"raw_text": ocr_text, "is_valid": False}
    
    def _build_enhanced_prompt(self, ocr_text: str, structured: Dict[str, Any]) -> tuple:
        """Build enhanced prompt with structured information"""

        system_prompt = """You are an expert furniture design analyst AI. Your task is to analyze technical furniture drawings and either detect errors OR generate a Bill of Materials (BOM).

IMPORTANT: You must analyze the drawing and determine if there are errors. If errors exist, return error list. If no errors, generate BOM.

Return STRICT JSON format (no markdown, no explanation):
{
  "status": "error" or "success",
  "message": "...",
  "errors": [
    {
      "type": "Missing Dimension" / "Incorrect Material" / "Label Mismatch" / "Structural Inconsistency",
      "description": "...",
      "severity": "High" / "Medium" / "Low",
      "suggestion": "..."
    }
  ],
  "bom": [
    {
      "material": "...",
      "code": "...",
      "component": "...",
      "quantity": 0,
      "unit": "pieces"
    }
  ]
}"""

        prompt = f"""The following text is extracted from a furniture drawing using OCR and may contain errors.

{ocr_text}

Tasks:
1) Identify LEGEND section and map codes (e.g., MD-01 -> MDF, PL-01 -> Plywood, HW-03 -> Hinges)
2) Identify components (panels, shelves, doors, frame)
3) Map materials to components
4) Estimate quantities from repeated references
5) Validate drawing (missing dimensions, inconsistencies)

If issues found: return ONLY errors
If valid: return BOM

Return STRICT JSON:
{{
  "status": "error" | "success",
  "message": "...",
  "errors": [{{"type":"","description":"","severity":"","suggestion":""}}],
  "bom": [{{"material":"","code":"","component":"","quantity":0,"unit":"pieces"}}]
}}

IMPORTANT: Start your response with {{ and end with }}"""

        return prompt, system_prompt
    
    async def generate_bom_from_drawing(self, ocr_text: str) -> dict:
        """Generate BOM from furniture drawing using AI with improved processing"""
        
        logger.info("Starting BOM generation with enhanced processing")
        
        structured = self._preprocess_text(ocr_text)
        logger.info(f"Structured data extracted: material_codes={len(structured.get('material_codes', {}))}, components={len(structured.get('components', []))}")
        
        prompt, system_prompt = self._build_enhanced_prompt(ocr_text, structured)
        
        result = await self.generate(prompt, system_prompt)
        
        if not result.get("success"):
            return result
        
        try:
            text = result.get("text", "")
            
            text = text.strip()
            text = re.sub(r'^```json\s*', '', text, flags=re.MULTILINE)
            text = re.sub(r'^```\s*', '', text, flags=re.MULTILINE)
            text = text.replace('```', '')
            
            start = text.find('{')
            end = text.rfind('}')
            
            if start >= 0 and end > start:
                json_str = text[start:end+1]
                parsed = json.loads(json_str)
                
                logger.info(f"AI parsed result: status={parsed.get('status')}")
                
                if parsed.get('status') == 'success':
                    bom = parsed.get('bom', [])
                    logger.info(f"BOM generated with {len(bom)} items")
                elif parsed.get('status') == 'error':
                    logger.warning(f"AI returned error: {parsed.get('message')}")
                
                return {
                    "success": True,
                    "data": parsed,
                    "raw": text,
                    "structured": structured
                }
            
            return {
                "success": False,
                "message": "Could not parse AI response as JSON"
            }
            
        except json.JSONDecodeError as e:
            logger.error(f"JSON parse error: {e}")
            return {
                "success": False,
                "message": f"Failed to parse AI response: {str(e)}"
            }
        except Exception as e:
            logger.error(f"Processing error: {e}")
            return {
                "success": False,
                "message": f"Error processing AI response: {str(e)}"
            }

    async def analyze_drawing(self, ocr_text: str) -> dict:
        """Legacy method - now uses generate_bom_from_drawing"""
        return await self.generate_bom_from_drawing(ocr_text)


openrouter_ai_service = OpenRouterAIService()