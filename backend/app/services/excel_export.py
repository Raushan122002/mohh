import io
import logging
from typing import List, Dict, Any
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from openpyxl.utils import get_column_letter
from datetime import datetime

logger = logging.getLogger(__name__)


class ExcelExportService:
    
    @staticmethod
    def create_drawing_review_report(
        product_name: str = "",
        product_code: str = "",
        drawing_file: str = "",
        review_date: str = "",
        overall_status: str = "UNKNOWN",
        status_message: str = "",
        checklist: List[Dict] = None,
        critical_issues: List[Dict] = None,
        bom_items: List[Dict] = None,
        prompt: str = ""
    ) -> bytes:
        """Create a comprehensive Drawing Review Report matching the sample format"""
        wb = Workbook()
        
        # ========== SHEET 1: Review Summary ==========
        ws_summary = wb.active
        ws_summary.title = "Review Summary"
        
        header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
        header_font = Font(bold=True, color="FFFFFF", size=11)
        thin_border = Border(
            left=Side(style='thin'),
            right=Side(style='thin'),
            top=Side(style='thin'),
            bottom=Side(style='thin')
        )
        
        # Title
        ws_summary.cell(row=1, column=2, value="DRAWING REVIEW REPORT")
        ws_summary.cell(row=1, column=2).font = Font(bold=True, size=14)
        ws_summary.merge_cells('B1:E1')
        
        # Product Info
        ws_summary.cell(row=2, column=2, value="Product")
        ws_summary.cell(row=2, column=2).font = Font(bold=True)
        ws_summary.cell(row=2, column=3, value=product_name)
        
        ws_summary.cell(row=3, column=2, value="Product Code")
        ws_summary.cell(row=3, column=2).font = Font(bold=True)
        ws_summary.cell(row=3, column=3, value=product_code)
        
        ws_summary.cell(row=4, column=2, value="Drawing File")
        ws_summary.cell(row=4, column=2).font = Font(bold=True)
        ws_summary.cell(row=4, column=3, value=drawing_file)
        
        ws_summary.cell(row=5, column=2, value="Review Date")
        ws_summary.cell(row=5, column=2).font = Font(bold=True)
        ws_summary.cell(row=5, column=3, value=review_date or datetime.now().strftime("%B %Y"))
        
        # Status Message
        ws_summary.cell(row=7, column=2, value=status_message)
        if "CONDITIONAL" in overall_status.upper() or "FAIL" in overall_status.upper():
            ws_summary.cell(row=7, column=2).font = Font(bold=True, color="FF0000")
        else:
            ws_summary.cell(row=7, column=2).font = Font(bold=True, color="00B050")
        ws_summary.merge_cells('B7:E7')
        
        # Counts
        critical_count = sum(1 for c in (checklist or []) if c.get("status") == "CRITICAL")
        warning_count = sum(1 for c in (checklist or []) if c.get("status") == "WARNING")
        pass_count = sum(1 for c in (checklist or []) if c.get("status") == "PASS")
        
        ws_summary.cell(row=9, column=2, value="CRITICAL").font = Font(bold=True)
        ws_summary.cell(row=9, column=3, value="WARNINGS").font = Font(bold=True)
        ws_summary.cell(row=9, column=4, value="PASSED").font = Font(bold=True)
        
        ws_summary.cell(row=10, column=2, value=critical_count)
        ws_summary.cell(row=10, column=3, value=warning_count)
        ws_summary.cell(row=10, column=4, value=pass_count)
        
        # Checklist Table
        ws_summary.cell(row=12, column=2, value="Check Category").font = header_font
        ws_summary.cell(row=12, column=2).fill = header_fill
        ws_summary.cell(row=12, column=3, value="Status").font = header_font
        ws_summary.cell(row=12, column=3).fill = header_fill
        ws_summary.cell(row=12, column=4, value="Summary of Findings").font = header_font
        ws_summary.cell(row=12, column=4).fill = header_fill
        ws_summary.cell(row=12, column=5, value="Action Required").font = header_font
        ws_summary.cell(row=12, column=5).fill = header_fill
        
        row = 13
        for item in (checklist or []):
            ws_summary.cell(row=row, column=2, value=item.get("category", "")).border = thin_border
            ws_summary.cell(row=row, column=3, value=item.get("status", "")).border = thin_border
            ws_summary.cell(row=row, column=4, value=item.get("findings", "")).border = thin_border
            ws_summary.cell(row=row, column=5, value=item.get("action", "")).border = thin_border
            
            status = item.get("status", "")
            if status == "CRITICAL":
                fill = PatternFill(start_color="FF0000", end_color="FF0000", fill_type="solid")
                font = Font(color="FFFFFF", bold=True)
            elif status == "WARNING":
                fill = PatternFill(start_color="FFC000", end_color="FFC000", fill_type="solid")
                font = Font(bold=True)
            else:
                fill = PatternFill(start_color="00B050", end_color="00B050", fill_type="solid")
                font = Font(color="FFFFFF", bold=True)
            
            ws_summary.cell(row=row, column=3).fill = fill
            ws_summary.cell(row=row, column=3).font = font
            ws_summary.cell(row=row, column=3).alignment = Alignment(horizontal='center', vertical='center')
            
            row += 1
        
        ws_summary.column_dimensions['B'].width = 25
        ws_summary.column_dimensions['C'].width = 12
        ws_summary.column_dimensions['D'].width = 50
        ws_summary.column_dimensions['E'].width = 40
        
        # ========== SHEET 2: Critical Issues ==========
        ws_critical = wb.create_sheet("Critical Issues")
        
        header_fill_red = PatternFill(start_color="C00000", end_color="C00000", fill_type="solid")
        
        ws_critical.cell(row=1, column=2, value="CRITICAL ISSUES — Must resolve before production release")
        ws_critical.cell(row=1, column=2).font = Font(bold=True, size=12)
        ws_critical.merge_cells('B1:F1')
        
        ws_critical.cell(row=3, column=2, value="#").font = header_font
        ws_critical.cell(row=3, column=2).fill = header_fill_red
        ws_critical.cell(row=3, column=3, value="Issue").font = header_font
        ws_critical.cell(row=3, column=3).fill = header_fill_red
        ws_critical.cell(row=3, column=4, value="Sheet(s)").font = header_font
        ws_critical.cell(row=3, column=4).fill = header_fill_red
        ws_critical.cell(row=3, column=5, value="Detail").font = header_font
        ws_critical.cell(row=3, column=5).fill = header_fill_red
        ws_critical.cell(row=3, column=6, value="Required Action").font = header_font
        ws_critical.cell(row=3, column=6).fill = header_fill_red
        
        row = 4
        issue_num = 1
        for issue in (critical_issues or []):
            ws_critical.cell(row=row, column=2, value=f"C{issue_num}").border = thin_border
            ws_critical.cell(row=row, column=3, value=issue.get("issue", issue.get("type", ""))).border = thin_border
            ws_critical.cell(row=row, column=4, value=issue.get("sheets", "All sheets")).border = thin_border
            ws_critical.cell(row=row, column=5, value=issue.get("detail", issue.get("description", ""))).border = thin_border
            ws_critical.cell(row=row, column=6, value=issue.get("required_action", issue.get("suggestion", ""))).border = thin_border
            row += 1
            issue_num += 1
        
        ws_critical.column_dimensions['B'].width = 8
        ws_critical.column_dimensions['C'].width = 25
        ws_critical.column_dimensions['D'].width = 15
        ws_critical.column_dimensions['E'].width = 45
        ws_critical.column_dimensions['F'].width = 45
        
        # ========== SHEET 3: BOM ==========
        ws_bom = wb.create_sheet("BOM")
        
        ws_bom.cell(row=1, column=1, value="BILL OF MATERIALS").font = Font(bold=True, size=14)
        ws_bom.merge_cells('A1:F1')
        
        headers = ["Item", "Material Name", "Code", "Component", "Quantity", "Unit"]
        for col, header in enumerate(headers, 1):
            cell = ws_bom.cell(row=3, column=col, value=header)
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal='center', vertical='center')
            cell.border = thin_border
        
        row = 4
        item_num = 1
        for item in (bom_items or []):
            ws_bom.cell(row=row, column=1, value=item_num).border = thin_border
            ws_bom.cell(row=row, column=2, value=item.get("material", item.get("part_number", "N/A"))).border = thin_border
            ws_bom.cell(row=row, column=3, value=item.get("code", "")).border = thin_border
            ws_bom.cell(row=row, column=4, value=item.get("component", item.get("part_name", ""))).border = thin_border
            ws_bom.cell(row=row, column=5, value=item.get("quantity", 1)).border = thin_border
            ws_bom.cell(row=row, column=6, value=item.get("unit", "pieces")).border = thin_border
            row += 1
            item_num += 1
        
        ws_bom.column_dimensions['A'].width = 8
        ws_bom.column_dimensions['B'].width = 20
        ws_bom.column_dimensions['C'].width = 12
        ws_bom.column_dimensions['D'].width = 25
        ws_bom.column_dimensions['E'].width = 12
        ws_bom.column_dimensions['F'].width = 10
        
        output = io.BytesIO()
        wb.save(output)
        return output.getvalue()
    
    @staticmethod
    def create_review_report(data: Dict[str, Any]) -> bytes:
        """Legacy method - create comprehensive report from analysis result"""
        drawing_info = data.get("drawing_info") or {}
        errors_data = data.get("errors") or {}
        bom_data = data.get("bom") or {}
        
        checklist = []
        critical_issues = []
        
        # Convert errors to checklist format
        errors = errors_data.get("errors", [])
        for err in errors:
            severity = err.get("severity", "Medium")
            status = "CRITICAL" if severity == "High" else "WARNING"
            checklist.append({
                "category": err.get("type", "Error"),
                "status": status,
                "findings": err.get("description", ""),
                "action": err.get("suggestion", "")
            })
            if status == "CRITICAL":
                critical_issues.append({
                    "type": err.get("type", "Error"),
                    "description": err.get("description", ""),
                    "suggestion": err.get("suggestion", "")
                })
        
        status_message = data.get("message", "")
        if "error" in data.get("status", "").lower():
            status_message = f"FAIL — {status_message}"
        elif critical_issues:
            status_message = "CONDITIONAL PASS — Critical issues must be resolved before production release"
        else:
            status_message = "PASS — Drawing approved for production"
        
        return ExcelExportService.create_drawing_review_report(
            product_name=drawing_info.get("product", drawing_info.get("type", "Unknown")),
            product_code=drawing_info.get("product_code", "N/A"),
            drawing_file=drawing_info.get("drawing_file", "Uploaded File"),
            review_date=datetime.now().strftime("%B %Y"),
            overall_status=data.get("status", "UNKNOWN"),
            status_message=status_message,
            checklist=checklist,
            critical_issues=critical_issues,
            bom_items=bom_data.get("items", [])
        )
    
    @staticmethod
    def create_bom_excel(bom_data: Dict[str, Any]) -> bytes:
        """Simple BOM export with Material Name, Code, Component columns"""
        wb = Workbook()
        ws = wb.active
        ws.title = "BOM"
        
        header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
        header_font = Font(bold=True, color="FFFFFF", size=11)
        thin_border = Border(
            left=Side(style='thin'),
            right=Side(style='thin'),
            top=Side(style='thin'),
            bottom=Side(style='thin')
        )
        
        headers = ["Material Name", "Code", "Component", "Quantity", "Unit"]
        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col, value=header)
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal='center', vertical='center')
            cell.border = thin_border
        
        items = bom_data.get("items", [])
        for row_idx, item in enumerate(items, 2):
            ws.cell(row=row_idx, column=1, value=item.get("material", "")).border = thin_border
            ws.cell(row=row_idx, column=2, value=item.get("code", "")).border = thin_border
            ws.cell(row=row_idx, column=3, value=item.get("component", "")).border = thin_border
            ws.cell(row=row_idx, column=4, value=item.get("quantity", 1)).border = thin_border
            ws.cell(row=row_idx, column=5, value=item.get("unit", "pieces")).border = thin_border
        
        ws.column_dimensions['A'].width = 20
        ws.column_dimensions['B'].width = 12
        ws.column_dimensions['C'].width = 25
        ws.column_dimensions['D'].width = 12
        ws.column_dimensions['E'].width = 10
        
        output = io.BytesIO()
        wb.save(output)
        return output.getvalue()
    
    @staticmethod
    def create_errors_excel(errors_data: Dict[str, Any]) -> bytes:
        """Errors export"""
        wb = Workbook()
        ws = wb.active
        ws.title = "Errors"
        
        header_fill = PatternFill(start_color="C00000", end_color="C00000", fill_type="solid")
        header_font = Font(bold=True, color="FFFFFF", size=11)
        thin_border = Border(
            left=Side(style='thin'),
            right=Side(style='thin'),
            top=Side(style='thin'),
            bottom=Side(style='thin')
        )
        
        headers = ["Type", "Severity", "Description", "Suggestion"]
        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col, value=header)
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal='center', vertical='center')
            cell.border = thin_border
        
        errors = errors_data.get("errors", [])
        for row_idx, error in enumerate(errors, 2):
            ws.cell(row=row_idx, column=1, value=error.get("type", "")).border = thin_border
            ws.cell(row=row_idx, column=2, value=error.get("severity", "")).border = thin_border
            ws.cell(row=row_idx, column=3, value=error.get("description", "")).border = thin_border
            ws.cell(row=row_idx, column=4, value=error.get("suggestion", "")).border = thin_border
        
        ws.column_dimensions['A'].width = 25
        ws.column_dimensions['B'].width = 12
        ws.column_dimensions['C'].width = 50
        ws.column_dimensions['D'].width = 40
        
        output = io.BytesIO()
        wb.save(output)
        return output.getvalue()
    
    @staticmethod
    def create_combined_excel(analysis_result: dict) -> bytes:
        return ExcelExportService.create_review_report(analysis_result)


excel_export_service = ExcelExportService()