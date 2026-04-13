import re
import logging
from typing import Dict, List, Optional, Any

logger = logging.getLogger(__name__)


class TextProcessor:
    
    @staticmethod
    def clean_ocr_text(text: str) -> str:
        """Clean and structure OCR text"""
        
        lines = text.split('\n')
        cleaned_lines = []
        seen_lines = set()
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            line_lower = line.lower()
            if line_lower in seen_lines:
                continue
            
            seen_lines.add(line_lower)
            
            line = re.sub(r'[^\x20-\x7E]', '', line)
            line = re.sub(r'\s+', ' ', line)
            line = line.strip()
            
            if len(line) > 1:
                cleaned_lines.append(line)
        
        return '\n'.join(cleaned_lines)
    
    @staticmethod
    def extract_sections(text: str) -> Dict[str, str]:
        """Identify and extract sections from OCR text"""
        
        section_patterns = {
            'LEGEND': [
                r'(?:legend|material\s*code|code\s*legend|symbol)',
                r'md[-]?\d+|pl[-]?\d+|vn[-]?\d+|wd[-]?\d+|fr[-]?\d+'
            ],
            'MATERIAL_LIST': [
                r'(?:material\s*list|materials|bill\s*of\s*material)',
                r'mdf|plywood|veneer|wood|fabric|metal|particle'
            ],
            'HARDWARE': [
                r'(?:hardware|hinge|bolt|screw|handle|buffer|connector)',
                r'hinge|bolt|screw|handle|buffer|connector|rail'
            ],
            'DIMENSIONS': [
                r'(?:dimension|size|measurement)',
                r'\d+\s*x\s*\d+|\d+\s*mm|\d+\s*cm|\d+\s*inch'
            ],
            'COMPONENTS': [
                r'(?:panel|shelf|door|drawer|leg|frame|back|top|bottom|side)',
                r'panel|shelf|door|drawer|leg|frame|back|top|bottom|side'
            ]
        }
        
        sections = {
            'legend': '',
            'materials': '',
            'hardware': '',
            'dimensions': '',
            'components': '',
            'unstructured': ''
        }
        
        lines = text.split('\n')
        current_section = 'unstructured'
        
        section_keywords = {
            'legend': ['legend', 'symbol', 'code', 'key'],
            'material': ['material', 'bill', 'bom', 'list'],
            'hardware': ['hardware', 'hinge', 'bolt', 'screw', 'handle'],
            'dimension': ['dimension', 'size', 'measurement'],
            'component': ['panel', 'shelf', 'door', 'drawer', 'leg', 'frame']
        }
        
        for line in lines:
            line_lower = line.lower()
            
            detected_section = None
            for section, keywords in section_keywords.items():
                if any(kw in line_lower for kw in keywords):
                    detected_section = section
                    break
            
            if detected_section:
                current_section = detected_section
                sections[current_section] += line + '\n'
            else:
                if current_section == 'unstructured':
                    sections['unstructured'] += line + '\n'
                else:
                    sections[current_section] += line + '\n'
        
        for key in sections:
            sections[key] = sections[key].strip()
        
        return sections
    
    @staticmethod
    def extract_material_codes(text: str) -> Dict[str, str]:
        """Extract material codes and their full names"""
        
        code_mapping = {
            'md': 'MDF',
            'pl': 'Plywood',
            'vn': 'Veneer',
            'wd': 'Wood',
            'fr': 'Fabric',
            'mt': 'Metal',
            'pt': 'Particle Board',
            'gl': 'Glass',
            'hw': 'Hardware'
        }
        
        pattern = r'([A-Za-z]{2})[-_]?(\d{2,3})'
        matches = re.findall(pattern, text)
        
        codes = {}
        for prefix, number in matches:
            prefix_lower = prefix.lower()
            if prefix_lower in code_mapping:
                code = f"{prefix.upper()}-{number}"
                material_name = code_mapping[prefix_lower]
                codes[code] = material_name
        
        pattern2 = r'(MDF|MELAMINE|PLYWOOD|VENEER|WOOD|FABRIC|METAL|HARDWARE)\s*[-:]?\s*([A-Z]{2}[-\s]?\d+)'
        matches2 = re.findall(pattern2, text, re.IGNORECASE)
        
        for material, code in matches2:
            if code not in codes:
                codes[code.upper().replace(' ', '-')] = material.upper()
        
        return codes
    
    @staticmethod
    def extract_dimensions(text: str) -> Dict[str, Any]:
        """Extract dimensions from text"""
        
        dimensions = {
            'length': None,
            'width': None,
            'height': None,
            'thickness': None,
            'all_found': []
        }
        
        patterns = [
            r'(\d+(?:\.\d+)?)\s*(?:mm|cm|m)\s*[xX×]\s*(\d+(?:\.\d+)?)\s*(?:mm|cm|m)\s*[xX×]\s*(\d+(?:\.\d+)?)\s*(?:mm|cm|m)',
            r'L\s*[:=]?\s*(\d+(?:\.\d+)?)\s*(?:mm|cm|m)?\s*[,\s]?\s*W\s*[:=]?\s*(\d+(?:\.\d+)?)\s*(?:mm|cm|m)?\s*[,\s]?\s*H\s*[:=]?\s*(\d+(?:\.\d+)?)\s*(?:mm|cm|m)?',
            r'(\d+(?:\.\d+)?)\s*(?:x|X|×)\s*(\d+(?:\.\d+)?)\s*(?:x|X|×)\s*(\d+(?:\.\d+)?)'
        ]
        
        for pattern in patterns:
            matches = re.findall(pattern, text)
            if matches:
                for match in matches:
                    dim_str = ' x '.join(match)
                    dimensions['all_found'].append(dim_str)
                    
                    if not dimensions['length']:
                        dimensions['length'] = float(match[0])
                        dimensions['width'] = float(match[1])
                        dimensions['height'] = float(match[2])
                break
        
        thickness_pattern = r'thickness\s*=?\s*(\d+(?:\.\d+)?)\s*(?:mm|cm|m)'
        thickness_matches = re.findall(thickness_pattern, text, re.IGNORECASE)
        if thickness_matches:
            dimensions['thickness'] = float(thickness_matches[0])
        
        return dimensions
    
    @staticmethod
    def extract_components(text: str) -> List[str]:
        """Extract component names from text"""
        
        component_keywords = [
            'side panel', 'back panel', 'top panel', 'bottom panel', 'front panel',
            'left panel', 'right panel', 'door', 'drawer', 'shelf', 'divider',
            'leg', 'frame', 'rail', 'support', 'bracket', 'back', 'base',
            'countertop', 'worktop', 'panel', 'partition', 'cover', 'handle'
        ]
        
        components = []
        text_lower = text.lower()
        
        for comp in component_keywords:
            if comp in text_lower:
                components.append(comp.title())
        
        pattern = r'([A-Z][a-z]+\s*(?:panel|door|shelf|drawer|leg|frame))'
        matches = re.findall(pattern, text)
        for match in matches:
            if match not in components:
                components.append(match)
        
        return list(set(components))
    
    @staticmethod
    def extract_hardware(text: str) -> List[Dict[str, str]]:
        """Extract hardware items"""
        
        hardware_keywords = [
            'hinge', 'bolt', 'screw', 'handle', 'knob', 'buffer', 'stopper',
            'connector', 'rail', 'bracket', 'angle', ' caster', 'wheel',
            'magnet', 'latch', 'lock', 'catch', 'holder', 'support'
        ]
        
        hardware = []
        text_lower = text.lower()
        
        for kw in hardware_keywords:
            if kw in text_lower:
                hw_type = kw.title()
                if not any(h['type'] == hw_type for h in hardware):
                    hardware.append({'type': hw_type, 'quantity': 1})
        
        qty_pattern = r'(hinge|bolt|screw|handle|buffer|connector)\s*[:\s]*(\d+)'
        qty_matches = re.findall(qty_pattern, text_lower)
        for hw_type, qty in qty_matches:
            for h in hardware:
                if h['type'].lower() == hw_type:
                    h['quantity'] = int(qty)
                    break
        
        return hardware
    
    @staticmethod
    def structure_text(text: str) -> Dict[str, Any]:
        """Main method - structure OCR text into organized format"""
        
        cleaned = TextProcessor.clean_ocr_text(text)
        
        sections = TextProcessor.extract_sections(cleaned)
        
        material_codes = TextProcessor.extract_material_codes(cleaned)
        
        dimensions = TextProcessor.extract_dimensions(cleaned)
        
        components = TextProcessor.extract_components(cleaned)
        
        hardware = TextProcessor.extract_hardware(cleaned)
        
        return {
            'raw_text': cleaned,
            'sections': sections,
            'material_codes': material_codes,
            'dimensions': dimensions,
            'components': components,
            'hardware': hardware,
            'is_valid': bool(material_codes or components)
        }


text_processor = TextProcessor()