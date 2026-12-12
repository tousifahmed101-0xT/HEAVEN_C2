"""
PDF Exporter — Export reports to PDF format
"""

import os
import json
import base64
import tempfile
from typing import Dict, List, Optional, Any

import sys
import os as _os
sys.path.append(_os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))

from reports.generator import ReportGenerator, ReportData


class PDFExporter:
    """
    Export reports to PDF format
    
    Methods:
    - Export to PDF
    - Use reportlab or weasyprint
    - Custom styling
    """
    
    def __init__(self):
        self._has_reportlab = False
        self._has_weasyprint = False
        
        try:
            import reportlab
            self._has_reportlab = True
        except ImportError:
            pass
        
        try:
            import weasyprint
            self._has_weasyprint = True
        except ImportError:
            pass
    
    def export(self, report: Optional[ReportData] = None,
               output_path: Optional[str] = None,
               method: str = "html") -> str:
        """
        Export report to PDF
        
        Args:
            report: Report data (uses generator if not provided)
            output_path: Output file path
            method: Export method (html, reportlab)
            
        Returns:
            Output file path
        """
        if not report:
            generator = ReportGenerator()
            report = generator.generate_summary()
        
        if not output_path:
            import time
            timestamp = time.strftime("%Y%m%d_%H%M%S")
            output_path = f"reports/report_{timestamp}.pdf"
        
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        
        if method == "reportlab" and self._has_reportlab:
            return self._export_reportlab(report, output_path)
        elif method == "weasyprint" and self._has_weasyprint:
            return self._export_weasyprint(report, output_path)
        else:
            return self._export_html(report, output_path)
    
    def _export_html(self, report: ReportData, output_path: str) -> str:
        """Export using HTML to PDF via external tool"""
        generator = ReportGenerator()
        generator._data = report
        html = generator.to_html()
        
        # Try to use weasyprint or wkhtmltopdf
        if self._has_weasyprint:
            return self._export_weasyprint(report, output_path)
        
        # Fallback: save HTML and try wkhtmltopdf
        try:
            import subprocess
            temp_html = tempfile.NamedTemporaryFile(suffix='.html', delete=False)
            temp_html.write(html.encode())
            temp_html.close()
            
            subprocess.run([
                'wkhtmltopdf',
                temp_html.name,
                output_path
            ], capture_output=True, check=False)
            
            os.unlink(temp_html.name)
            
            if os.path.exists(output_path):
                return output_path
        except:
            pass
        
        # Final fallback: save HTML
        html_path = output_path.replace('.pdf', '.html')
        with open(html_path, 'w') as f:
            f.write(html)
        
        return html_path
    
    def _export_weasyprint(self, report: ReportData, output_path: str) -> str:
        """Export using weasyprint"""
        try:
            from weasyprint import HTML
            
            generator = ReportGenerator()
            generator._data = report
            html = generator.to_html()
            
            HTML(string=html).write_pdf(output_path)
            return output_path
        except Exception as e:
            print(f"WeasyPrint error: {e}")
            return self._export_html(report, output_path)
    
    def _export_reportlab(self, report: ReportData, output_path: str) -> str:
        """Export using reportlab"""
        try:
            from reportlab.lib.pagesizes import letter
            from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak
            from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
            from reportlab.lib.enums import TA_LEFT, TA_CENTER
            from reportlab.lib import colors
            
            doc = SimpleDocTemplate(output_path, pagesize=letter)
            styles = getSampleStyleSheet()
            
            # Custom styles
            title_style = ParagraphStyle(
                'CustomTitle',
                parent=styles['Heading1'],
                fontSize=24,
                textColor=colors.HexColor('#1a1a2e'),
                alignment=TA_CENTER,
                spaceAfter=30
            )
            
            heading_style = ParagraphStyle(
                'CustomHeading',
                parent=styles['Heading2'],
                fontSize=18,
                textColor=colors.HexColor('#1a1a2e'),
                spaceAfter=12
            )
            
            body_style = ParagraphStyle(
                'CustomBody',
                parent=styles['Normal'],
                fontSize=11,
                leading=14,
                textColor=colors.HexColor('#333333')
            )
            
            story = []
            
            # Title
            story.append(Paragraph(report.title, title_style))
            story.append(Spacer(1, 12))
            story.append(Paragraph(f"Generated: {report.generated}", body_style))
            story.append(Paragraph(f"Author: {report.author}", body_style))
            story.append(Paragraph(f"Version: {report.version}", body_style))
            story.append(Spacer(1, 20))
            
            # Sections
            for section in report.sections:
                story.append(Paragraph(section.title, heading_style))
                story.append(Spacer(1, 6))
                
                # Convert content with line breaks
                for line in section.content.split('\n'):
                    if line.strip():
                        story.append(Paragraph(line, body_style))
                    else:
                        story.append(Spacer(1, 4))
                
                story.append(Spacer(1, 12))
                
                for subsection in section.subsections:
                    story.append(Paragraph(f"<b>{subsection.title}</b>", body_style))
                    for line in subsection.content.split('\n'):
                        if line.strip():
                            story.append(Paragraph(line, body_style))
                    story.append(Spacer(1, 8))
            
            doc.build(story)
            return output_path
        except Exception as e:
            print(f"ReportLab error: {e}")
            return self._export_html(report, output_path)
