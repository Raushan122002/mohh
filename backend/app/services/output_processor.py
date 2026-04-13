import logging
from typing import List, Dict, Any, Optional

logger = logging.getLogger(__name__)

VALID_ERROR_TYPES = ["Missing Dimension", "Inconsistent", "Material Issue", "Label Mismatch", "Structural Issue", "Missing Info", "Configuration", "API Error", "Parsing Error", "System Error"]
VALID_SEVERITIES = ["High", "Medium", "Low"]
VALID_UNITS = ["pcs", "pieces", "kg", "m", "set", "box", "lot", "each", "g", "lb", "ft", "in", "mm", "cm", "liter", "gal"]


class DataValidationService:
    
    @staticmethod
    def validate_bom_item(item: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        try:
            validated = {
                "part_number": str(item.get("part_number", "")).strip() or "N/A",
                "part_name": str(item.get("part_name", "")).strip() or "Unknown Part",
                "quantity": DataValidationService._validate_quantity(item.get("quantity")),
                "material": str(item.get("material", "")).strip() or "Not specified",
                "unit": DataValidationService._validate_unit(item.get("unit")),
                "notes": str(item.get("notes", "")).strip() or ""
            }
            return validated
        except Exception as e:
            logger.warning(f"BOM validation error: {e}")
            return None
    
    @staticmethod
    def _validate_quantity(value: Any) -> float:
        try:
            qty = float(value)
            return max(0.001, qty) if qty > 0 else 1.0
        except (TypeError, ValueError):
            return 1.0
    
    @staticmethod
    def _validate_unit(value: Any) -> str:
        unit = str(value).lower().strip() if value else "pcs"
        return unit if unit in VALID_UNITS else "pcs"
    
    @staticmethod
    def validate_bom(bom: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        validated_items = []
        for item in bom:
            validated = DataValidationService.validate_bom_item(item)
            if validated:
                validated_items.append(validated)
        return validated_items
    
    @staticmethod
    def validate_error(error: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        try:
            error_type = str(error.get("type", "")).lower().strip()
            severity = str(error.get("severity", "")).lower().strip()
            
            validated = {
                "type": error_type,
                "severity": severity,
                "description": str(error.get("description", "")).strip() or "No description provided",
                "location": str(error.get("location", "")).strip() if error.get("location") else "",
                "suggestion": str(error.get("suggestion", "")).strip() or ""
            }
            return validated
        except Exception as e:
            logger.warning(f"Error validation error: {e}")
            return None
    
    @staticmethod
    def validate_errors(errors: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        validated_errors = []
        for error in errors:
            validated = DataValidationService.validate_error(error)
            if validated:
                validated_errors.append(validated)
        return validated_errors


class OutputFormatter:
    
    @staticmethod
    def format_bom_response(bom: List[Dict[str, Any]]) -> Dict[str, Any]:
        if not bom:
            return {
                "items": [],
                "total_items": 0,
                "summary": "No BOM items found"
            }
        
        total_quantity = sum(item.get("quantity", 1) for item in bom)
        materials = list(set(item.get("material", "Unknown") for item in bom if item.get("material")))
        
        return {
            "items": bom,
            "total_items": len(bom),
            "total_quantity": total_quantity,
            "materials": materials,
            "summary": f"Found {len(bom)} items with {total_quantity} total quantity"
        }
    
    @staticmethod
    def format_error_response(errors: List[Dict[str, Any]]) -> Dict[str, Any]:
        if not errors:
            return {
                "errors": [],
                "total_errors": 0,
                "summary": "No errors detected"
            }
        
        high = [e for e in errors if e.get("severity") == "High"]
        medium = [e for e in errors if e.get("severity") == "Medium"]
        low = [e for e in errors if e.get("severity") == "Low"]
        
        return {
            "errors": errors,
            "total_errors": len(errors),
            "by_severity": {
                "high": len(high),
                "medium": len(medium),
                "low": len(low)
            },
            "by_type": OutputFormatter._count_by_type(errors),
            "summary": f"Found {len(high)} high, {len(medium)} medium, {len(low)} low severity issues"
        }
    
    @staticmethod
    def _count_by_type(errors: List[Dict[str, Any]]) -> Dict[str, int]:
        counts = {}
        for error in errors:
            error_type = error.get("type", "unknown")
            counts[error_type] = counts.get(error_type, 0) + 1
        return counts
    
    @staticmethod
    def format_full_response(analysis_result: dict) -> dict:
        new_format = analysis_result.get("drawing_info") is not None
        
        if new_format:
            return OutputFormatter._format_new_review_response(analysis_result)
        
        status = analysis_result.get("status", "error")
        validated_bom = DataValidationService.validate_bom(analysis_result.get("bom", []))
        validated_errors = DataValidationService.validate_errors(analysis_result.get("errors", []))
        
        return {
            "status": status,
            "message": analysis_result.get("message", ""),
            "bom": OutputFormatter.format_bom_response(validated_bom),
            "errors": OutputFormatter.format_error_response(validated_errors),
            "metadata": {
                "raw_response_length": len(analysis_result.get("raw_response", ""))
            }
        }
    
    @staticmethod
    def _format_new_review_response(analysis_result: dict) -> dict:
        drawing_info = analysis_result.get("drawing_info", {})
        checklist = analysis_result.get("checklist", [])
        critical_issues = analysis_result.get("critical_issues", [])
        
        bom = analysis_result.get("bom", [])
        if isinstance(bom, dict):
            bom = bom.get("items", [])
        elif not isinstance(bom, list):
            bom = []
        
        counts = analysis_result.get("counts", {})
        overall_status = analysis_result.get("overall_status", "UNKNOWN")
        status_message = analysis_result.get("status_message", "")
        
        validated_bom = []
        for item in bom:
            if not isinstance(item, dict):
                continue
            validated_bom.append({
                "item": item.get("item", ""),
                "part_number": item.get("part_number", ""),
                "description": item.get("description", ""),
                "material": item.get("material", ""),
                "qty": item.get("qty", "")
            })
        
        return {
            "status": "success" if overall_status == "PASS" else "error",
            "message": status_message,
            "drawing_info": drawing_info,
            "overall_status": overall_status,
            "status_message": status_message,
            "counts": counts,
            "checklist": checklist,
            "critical_issues": critical_issues,
            "bom": {
                "items": validated_bom,
                "total_items": len(validated_bom),
                "total_quantity": sum(int(item.get("qty", 0)) for item in validated_bom if item.get("qty", "").isdigit())
            },
            "errors": {
                "errors": [],
                "total_errors": len(critical_issues),
                "by_severity": {
                    "critical": counts.get("critical", 0),
                    "warning": counts.get("warnings", 0),
                    "info": counts.get("passed", 0)
                }
            },
            "metadata": {
                "raw_response_length": len(analysis_result.get("raw_response", ""))
            }
        }


data_validation_service = DataValidationService()
output_formatter = OutputFormatter()