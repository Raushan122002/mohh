import os
import json
import logging
from typing import Optional
from app.core.config import settings

logger = logging.getLogger(__name__)

CLAUDE_API_URL = "https://api.anthropic.com/v1/messages"

DRAWING_ANALYSIS_PROMPT = """You are a technical drawing reviewer for Mohh, a furniture manufacturer. Review this production drawing and output a structured QC report.

━━━ HOW TO READ THE DRAWING ━━━
The PDF is a multi-sheet CAD export. Each sheet typically contains:
- Plan, Front Elevation, Side Elevation, and Isometric views
- A section or detail view (labelled A-A, B-B, C, D-D etc.)
- A LEGEND / Parts List table (top right)
- A CMF variants table (bottom, above title block)
- A title block (bottom: Product Name, Code, Date, Scale, Drawing By, Sheet No, Rev)

Read every sheet. Extract all text. Rasterise key sheets for visual inspection.

━━━ CHECK 1 — TITLE BLOCK COMPLETENESS ━━━
Verify these fields are filled on the cover sheet:
- Product Name | Product Code | Date | Scale | Drawing By | Sheet No | QTY | REV
- "Checked by" and "Supervisor" fields — note if blank (warning, not critical)
- "General Notes" field — flag if blank or contains only "---"

━━━ CHECK 2 — SHEET COUNT CONSISTENCY ━━━
Count total PDF pages. Check the Sheet No field (e.g. "1-7" means 7 sheets total).
Flag if total pages ≠ declared sheet count.
List all sheet titles found.

━━━ CHECK 3 — PARTS LIST COMPLETENESS ━━━
Extract the full parts list from the legend. For every item verify:
- Item number present
- Part number present (format: XX-##)
- Description present and legible
- No obvious spelling errors

Flag any row with a missing field.
Flag any item in the parts list NOT called out with a leader line on any view.
Also flag any item number called out on a view that does NOT appear in the parts list.

━━━ CHECK 4 — CMF SPECIFICATION ━━━
Read the CMF variants table (bottom of each sheet). Check:
- Wood: is an option selected/ticked?
- Fabric: is an option selected/ticked?
- Powder Coat: is a code specified?
- Duco Paint: is a code specified, or is "N/A" noted?
- Laminates: is an option specified?
- Edge Banding: is an option specified, or is "N/A" noted?

CRITICAL if any finish category is blank with no selection or N/A.

━━━ CHECK 5 — DIMENSIONS ━━━
On the cover sheet front elevation and plan, verify these are dimensioned:
- Overall Width, Depth, Height
- For beds: base frame dimensions, headboard height
- For cabinets: internal clearance, door gaps
- For tables: top thickness, leg spans

Flag any missing dimensions.

━━━ CHECK 6 — SECTION VIEW COVERAGE ━━━
Identify all section views (A-A, B-B, C, D-D, Detail 1, Detail 2, etc.)
Verify the cut marker is visible on the plan view.
Verify each section has a corresponding view.

━━━ CHECK 7 — JOINERY DETAILS ━━━
Check for joinery details at:
- Frame corners (mortise & tenon, dowels, bolts,Confirming plates)
- Joints between different materials (wood-to-metal, wood-to-ply)
- Hardware mounting points

CRITICAL: If key structural joints are missing detail views, flag as CRITICAL.

━━━ CHECK 8 — HARDWARE CALLOUTS ━━━
For each hardware item in the parts list:
- Verify it's called out on at least one view with a leader line
- Verify position is dimensioned or fixed
- Note any hardware without installation detail

━━━ CHECK 9 — SPELLING / NOTATION ━━━
Scan all text for spelling errors in:
- View labels (FRONT, SIDE, PLAN - not "FORNT", "SIDE", "PLN")
- Part descriptions
- Material names

━━━ CHECK 10 — SCALE CONSISTENCY ━━━
Verify the scale stated in the title block matches the scale shown in each view.
Flag any inconsistencies.

━━━ CHECK 11 — RENDER / VISUAL ━━━
Check if a render or visual image is present on the cover sheet.
Verify it matches the geometry shown in plan/elevation views.

━━━ CHECK 12 — GENERAL NOTES ━━━
Check the General Notes field in the title block.
Verify production notes, tolerance standards, or finish standards are documented.
Flag if blank or contains only "---".

━━━ CHECK 13 — REVISION HISTORY ━━━
Verify the REV field is filled and consistent across all sheets.
Check if revision changes are properly tracked.

━━━ CHECK 14 — REPEAT PARTS QTY ━━━
For repeat parts (identical components used multiple times):
- Verify the QTY column in the parts list is filled
- Verify quantity matches actual usage in drawing views

━━━ OUTPUT FORMAT ━━━
Return a valid JSON with this structure:

{
  "drawing_info": {
    "product": "Product name from title block",
    "product_code": "Product code from title block",
    "drawing_file": "Filename",
    "review_date": "Current date (Month Year)"
  },
  "overall_status": "PASS|CONDITIONAL PASS|FAIL",
  "status_message": "Brief summary explaining overall status",
  "counts": {
    "critical": number,
    "warnings": number,
    "passed": number
  },
  "checklist": [
    {
      "category": "1. Title Block",
      "status": "PASS|WARNING|CRITICAL",
      "findings": "Summary of what you found",
      "action": "Action required (or 'No action required')"
    }
    // ... continue for all 10+ check categories
  ],
  "critical_issues": [
    {
      "id": "C1",
      "issue": "Short issue title",
      "sheets": "Sheet numbers or 'All sheets'",
      "detail": "Detailed explanation",
      "required_action": "What must be done before release"
    }
    // Only include if status is not PASS
  ],
  "bom": [
    // Only include if overall_status is PASS (no critical issues)
    {
      "item": 1,
      "part_number": "XX-01",
      "description": "Part description",
      "material": "Material",
      "qty": number
    }
  ]
}

For checklist categories use these exact names:
1. Title Block, 2. Sheet Completeness, 3. Parts List, 4. CMF Specification, 5. Dimensions — Cover Sheet, 
6. Dimensions — Section Views, 7. Section View Coverage, 8. Joinery — Base Frame, 9. Joinery — Headboard to Frame, 
10. Joinery — Foam/Fabric Layup, 11. Hardware Callouts, 12. BOM Alignment, 13. Spelling / Notation, 
14. Scale Consistency, 15. Render / Visual, 16. General Notes, 17. Revision History, 18. Repeat Parts Qty

Status rules:
- PASS: No issues found
- WARNING: Minor issues orMissing info that doesn't block production
- CRITICAL: Issues that block production (missing selected CMF, missing structural details, etc.)

IMPORTANT: Always return valid JSON. Do not add explanations or text outside the JSON."""


class ClaudeAIService:
    def __init__(self):
        self.api_key = settings.ANTHROPIC_API_KEY
        self.model = settings.ANTHROPIC_MODEL or "claude-3-sonnet-20240229"
        self.enabled = bool(self.api_key)
        
        if self.enabled:
            print(f"Claude AI service initialized with model: {self.model}")
        else:
            print("Claude AI service disabled - no API key configured")
    
    def _build_headers(self) -> dict:
        return {
            "x-api-key": self.api_key,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json"
        }
    
    def _build_payload(self, ocr_text: str) -> dict:
        return {
            "model": self.model,
            "max_tokens": 4000,
            "messages": [
                {
                    "role": "user",
                    "content": f"{DRAWING_ANALYSIS_PROMPT}\n\nOCR Text from drawing:\n{ocr_text}"
                }
            ]
        }
    
    async def analyze_drawing(self, ocr_text: str) -> dict:
        if not self.enabled:
            return {
                "status": "error",
                "success": False,
                "errors": [{"type": "Configuration", "description": "Claude AI not configured - API key required", "severity": "High", "suggestion": "Add your Anthropic API key to the .env file"}],
                "bom": [],
                "message": "Claude AI not configured - API key required"
            }
        
        if not ocr_text or len(ocr_text.strip()) < 10:
            return {
                "status": "error",
                "success": False,
                "errors": [{"type": "Missing Info", "description": "Insufficient text extracted from drawing for analysis", "severity": "High", "suggestion": "Ensure the drawing contains clear text and labels"}],
                "bom": [],
                "message": "Insufficient text for analysis"
            }
        
        try:
            import requests
            
            headers = self._build_headers()
            payload = self._build_payload(ocr_text)
            
            response = requests.post(
                CLAUDE_API_URL,
                headers=headers,
                json=payload,
                timeout=60
            )
            
            if response.status_code != 200:
                logger.error(f"Claude API error: {response.status_code} - {response.text}")
                error_detail = "API error"
                try:
                    error_json = response.json()
                    error_detail = error_json.get("error", {}).get("message", str(response.status_code))
                except:
                    pass
                return {
                    "status": "error",
                    "success": False,
                    "errors": [{"type": "API Error", "description": error_detail, "severity": "High", "suggestion": "Add credits to your Anthropic account"}],
                    "bom": [],
                    "message": f"API error: {error_detail}"
                }
            
            result = response.json()
            
            content = result.get("content", [])
            if content and len(content) > 0:
                response_text = content[0].get("text", "")
            else:
                return {
                    "status": "error",
                    "success": False,
                    "errors": [{"type": "API Error", "description": "Empty response from Claude API", "severity": "High", "suggestion": "Try again with a clearer image"}],
                    "bom": [],
                    "message": "Empty response from Claude"
                }
            
            json_start = response_text.find('{')
            json_end = response_text.rfind('}') + 1
            
            if json_start == -1 or json_end == 0:
                return {
                    "status": "error",
                    "success": False,
                    "errors": [{"type": "Parsing Error", "description": "Could not parse AI response", "severity": "High", "suggestion": "Try again with a clearer drawing"}],
                    "bom": [],
                    "message": "Could not parse JSON from response"
                }
            
            json_str = response_text[json_start:json_end]
            parsed_result = json.loads(json_str)
            
            status = parsed_result.get("status", "error")
            errors = parsed_result.get("errors", [])
            bom = parsed_result.get("bom", []) if status == "success" else []
            message = parsed_result.get("message", "")
            
            return {
                "status": status,
                "success": status == "success",
                "errors": errors,
                "bom": bom,
                "raw_response": response_text,
                "message": message if message else ("Drawing validated successfully" if status == "success" else "Issues found in drawing")
            }
            
        except json.JSONDecodeError as e:
            logger.error(f"JSON parse error: {e}")
            return {
                "status": "error",
                "success": False,
                "errors": [{"type": "Parsing Error", "description": f"Failed to parse AI response: {str(e)}", "severity": "High", "suggestion": "Try again with a clearer drawing"}],
                "bom": [],
                "message": f"Failed to parse response: {str(e)}"
            }
        except Exception as e:
            logger.error(f"Claude API error: {e}")
            return {
                "status": "error",
                "success": False,
                "errors": [{"type": "System Error", "description": f"Analysis failed: {str(e)}", "severity": "High", "suggestion": "Check system configuration and try again"}],
                "bom": [],
                "message": f"Analysis failed: {str(e)}"
            }


claude_ai_service = ClaudeAIService()