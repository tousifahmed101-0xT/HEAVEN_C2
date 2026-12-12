"""
DOCX Exporter — Export reports to DOCX format
"""

import os
import json
from typing import Dict, List, Optional, Any
from datetime import datetime

import sys
import os as _os
sys.path.append(_os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))

from reports.generator import ReportGenerator, ReportData


class DOCXExporter:
    """
    Export reports to DOCX format
    
    Methods:
    - Export to DOCX
    - Use python-docx
    - Custom styling
    """
    
    def __init__(self):
        self._has_docx = False
        try:
            import docx
            from docx.shared import Inches, Pt, RGBColor
            self._has_docx = True
        except ImportError:
            pass
    
    def export(self, report: Optional[ReportData] = None,
               output_path: Optional[str] = None) -> str:
        """
        Export report to DOCX
        
        Args:
            report: Report data (uses generator if not provided)
            output_path: Output file path
            
        Returns:
            Output file path
        """
        if not report:
            generator = ReportGenerator()
            report = generator.generate_summary()
        
        if not output_path:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_path = f"reports/report_{timestamp}.docx"
        
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        
        if self._has_docx:
            return self._export_docx(report, output_path)
        else:
            return self._export_fallback(report, output_path)
    
    def _export_docx(self, report: ReportData, output_path: str) -> str:
        """Export using python-docx"""
        try:
            from docx import Document
            from docx.shared import Inches, Pt, RGBColor
            from docx.enum.text import WD_ALIGN_PARAGRAPH
            
            doc = Document()
            
            # Title
            title = doc.add_heading(report.title, 0)
            title.alignment = WD_ALIGN_PARAGRAPH.CENTER
            
            # Metadata
            doc.add_paragraph(f"Generated: {report.generated}")
            doc.add_paragraph(f"Author: {report.author}")
            doc.add_paragraph(f"Version: {report.version}")
            doc.add_paragraph()
            
            # Sections
            for section in report.sections:
                doc.add_heading(section.title, 1)
                
                # Content
                for line in section.content.split('\n'):
                    if line.strip():
                        doc.add_paragraph(line)
                    else:
                        doc.add_paragraph()
                
                # Subsections
                for subsection in section.subsections:
                    doc.add_heading(subsection.title, 2)
                    for line in subsection.content.split('\n'):
                        if line.strip():
                            doc.add_paragraph(line)
            
            doc.save(output_path)
            return output_path
        except Exception as e:
            print(f"DOCX export error: {e}")
            return self._export_fallback(report, output_path)
    
    def _export_fallback(self, report: ReportData, output_path: str) -> str:
        """Fallback: export as text file"""
        txt_path = output_path.replace('.docx', '.txt')
        
        content = f"""
{'='*60}
{report.title}
{'='*60}

Generated: {report.generated}
Author: {report.author}
Version: {report.version}

"""
        for section in report.sections:
            content += f"\n{section.title}\n{'='*len(section.title)}\n\n"
            content += section.content + "\n"
            for subsection in section.subsections:
                content += f"\n{subsection.title}\n{'-'*len(subsection.title)}\n\n"
                content += subsection.content + "\n"
        
        with open(txt_path, 'w') as f:
            f.write(content)
        
        return txt_path
