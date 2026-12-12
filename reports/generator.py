"""
Report Generator — Generate comprehensive assessment reports
"""

import os
import json
import time
import base64
import logging
from datetime import datetime
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field

import sys
import os as _os
sys.path.append(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))

from core.server import manager, db, CONFIG


@dataclass
class ReportSection:
    """Report section data"""
    title: str
    content: str
    level: int = 1
    subsections: List['ReportSection'] = field(default_factory=list)


@dataclass
class ReportData:
    """Complete report data"""
    title: str = "HAVEN Security Assessment Report"
    generated: str = field(default_factory=lambda: datetime.now().isoformat())
    author: str = "HAVEN C2 Framework"
    version: str = "3.0"
    sections: List[ReportSection] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)


class ReportGenerator:
    """
    Complete report generation system
    
    Methods:
    - Generate executive summary
    - Generate technical report
    - Generate summary
    - Generate custom report
    - Export to multiple formats
    """
    
    def __init__(self):
        self._data: Optional[ReportData] = None
    
    def generate_executive(self) -> ReportData:
        """
        Generate executive summary report
        
        Returns:
            ReportData object
        """
        implants = manager.list()
        tasks = db.query("SELECT * FROM tasks LIMIT 100")
        credentials = db.query("SELECT * FROM credentials LIMIT 100")
        pivots = db.query("SELECT * FROM pivots WHERE status='active'")
        
        # Statistics
        active_implants = [i for i in implants if i.get('status') == 'active']
        killed_implants = [i for i in implants if i.get('status') == 'killed']
        lost_implants = [i for i in implants if i.get('status') == 'lost']
        
        completed_tasks = [t for t in tasks if t[3] == 'completed']
        pending_tasks = [t for t in tasks if t[3] == 'pending']
        failed_tasks = [t for t in tasks if t[3] == 'failed']
        
        # Build report
        report = ReportData(
            title="HAVEN Executive Assessment Report",
            metadata={
                "total_implants": len(implants),
                "active_implants": len(active_implants),
                "killed_implants": len(killed_implants),
                "lost_implants": len(lost_implants),
                "total_tasks": len(tasks),
                "completed_tasks": len(completed_tasks),
                "pending_tasks": len(pending_tasks),
                "failed_tasks": len(failed_tasks),
                "total_credentials": len(credentials),
                "active_pivots": len(pivots)
            }
        )
        
        # Executive Summary
        exec_summary = f"""
The HAVEN security assessment was conducted to evaluate the security posture
of the target environment. The assessment identified {len(implants)} compromised
systems with {len(active_implants)} active beacons.

Key Findings:
- Active beacons: {len(active_implants)}
- Killed beacons: {len(killed_implants)}
- Lost beacons: {len(lost_implants)}
- Tasks executed: {len(completed_tasks)}
- Credentials harvested: {len(credentials)}
- Active pivots: {len(pivots)}
"""

        report.sections.append(ReportSection(
            title="Executive Summary",
            content=exec_summary,
            level=1
        ))
        
        # Compromised Systems
        if implants:
            rows = "\n".join([
                f"  - {i.get('hostname', 'unknown')} ({i.get('ip', 'N/A')}) - {i.get('platform', 'unknown')} - {i.get('status', 'unknown')}"
                for i in implants[:20]
            ])
            if len(implants) > 20:
                rows += f"\n  - ... and {len(implants) - 20} more"
            
            report.sections.append(ReportSection(
                title="Compromised Systems",
                content=rows,
                level=1
            ))
        
        # Credentials
        if credentials:
            cred_rows = "\n".join([
                f"  - {r[2]}:{r[3] if r[3] else '[HASH]'} ({r[4]}) - Source: {r[7]}"
                for r in credentials[:10]
            ])
            if len(credentials) > 10:
                cred_rows += f"\n  - ... and {len(credentials) - 10} more"
            
            report.sections.append(ReportSection(
                title="Harvested Credentials",
                content=cred_rows,
                level=1
            ))
        
        # Recommendations
        recommendations = """
1. Immediately rotate all compromised credentials
2. Review and restrict outbound network traffic
3. Implement endpoint detection and response (EDR) solutions
4. Conduct regular security awareness training
5. Implement least privilege access controls
6. Monitor for unusual process execution patterns
7. Review and harden all exposed services
8. Implement multi-factor authentication
"""
        report.sections.append(ReportSection(
            title="Recommendations",
            content=recommendations,
            level=1
        ))
        
        self._data = report
        return report
    
    def generate_technical(self) -> ReportData:
        """
        Generate technical report with detailed findings
        
        Returns:
            ReportData object
        """
        report = self.generate_executive()
        report.title = "HAVEN Technical Assessment Report"
        
        # Add technical details
        implants = manager.list()
        
        for implant in implants[:50]:
            section = ReportSection(
                title=f"Implant: {implant.get('hostname', 'unknown')}",
                content=f"""
- ID: {implant.get('id', 'N/A')}
- Hostname: {implant.get('hostname', 'N/A')}
- Username: {implant.get('username', 'N/A')}
- IP Address: {implant.get('ip', 'N/A')}
- Platform: {implant.get('platform', 'N/A')}
- Architecture: {implant.get('arch', 'N/A')}
- PID: {implant.get('pid', 'N/A')}
- First Seen: {datetime.fromtimestamp(implant.get('first_seen', 0)).strftime('%Y-%m-%d %H:%M:%S')}
- Last Seen: {datetime.fromtimestamp(implant.get('last_seen', 0)).strftime('%Y-%m-%d %H:%M:%S')}
- Sleep: {implant.get('sleep', 60)}s
- Status: {implant.get('status', 'unknown')}
""",
                level=2
            )
            
            # Add tasks for this implant
            tasks = manager.get_tasks(implant.get('id'), 10)
            if tasks:
                task_content = "Tasks:\n" + "\n".join([
                    f"  - [{t.get('id')}] {t.get('command')} -> {t.get('status')}"
                    for t in tasks
                ])
                section.subsections.append(ReportSection(
                    title="Tasks",
                    content=task_content,
                    level=3
                ))
            
            report.sections.append(section)
        
        self._data = report
        return report
    
    def generate_summary(self) -> ReportData:
        """
        Generate summary report
        
        Returns:
            ReportData object
        """
        report = self.generate_executive()
        report.title = "HAVEN Assessment Summary"
        
        # Summary statistics
        implants = manager.list()
        tasks = db.query("SELECT * FROM tasks LIMIT 100")
        credentials = db.query("SELECT * FROM credentials LIMIT 100")
        
        summary_content = f"""
═══════════════════════════════════════════════════════════════
  HAVEN Assessment Summary
═══════════════════════════════════════════════════════════════
  Date: {datetime.now().strftime('%Y-%m-%d %H:%M')}
  Duration: {int(time.time() - (implants[0].get('first_seen', time.time()) if implants else time.time()))} seconds
  
  IMPLANTS:
    Total:  {len(implants)}
    Active: {len([i for i in implants if i.get('status') == 'active'])}
    Killed: {len([i for i in implants if i.get('status') == 'killed'])}
    Lost:   {len([i for i in implants if i.get('status') == 'lost'])}
  
  TASKS:
    Total:     {len(tasks)}
    Completed: {len([t for t in tasks if t[3] == 'completed'])}
    Pending:   {len([t for t in tasks if t[3] == 'pending'])}
    Failed:    {len([t for t in tasks if t[3] == 'failed'])}
  
  CREDENTIALS:
    Total:    {len(credentials)}
    Passwords: {len([c for c in credentials if c[3]])}
    Hashes:   {len([c for c in credentials if c[5]])}
  
  PIVOTS:
    Active: {len(db.query('SELECT * FROM pivots WHERE status="active"'))}
═══════════════════════════════════════════════════════════════
"""
        
        report.sections = [ReportSection(
            title="Summary",
            content=summary_content,
            level=1
        )]
        
        self._data = report
        return report
    
    def generate_custom(self, include_sections: List[str] = None) -> ReportData:
        """
        Generate a custom report
        
        Args:
            include_sections: List of sections to include
            
        Returns:
            ReportData object
        """
        report = ReportData(title="HAVEN Custom Assessment Report")
        
        if not include_sections:
            include_sections = ['executive', 'implants', 'tasks', 'credentials', 'pivots', 'recommendations']
        
        if 'executive' in include_sections:
            exec_report = self.generate_executive()
            for section in exec_report.sections:
                if section.title == "Executive Summary":
                    report.sections.append(section)
        
        if 'implants' in include_sections:
            implants = manager.list()
            if implants:
                content = "\n".join([
                    f"  {i.get('hostname', 'unknown')} ({i.get('ip', 'N/A')}) - {i.get('platform', 'unknown')} - {i.get('status', 'unknown')} - Last: {datetime.fromtimestamp(i.get('last_seen', 0)).strftime('%H:%M:%S')}"
                    for i in implants
                ])
                report.sections.append(ReportSection(
                    title="Implant Details",
                    content=content,
                    level=1
                ))
        
        if 'tasks' in include_sections:
            tasks = db.query("SELECT id, implant_id, command, status, completed FROM tasks ORDER BY completed DESC LIMIT 50")
            if tasks:
                content = "\n".join([
                    f"  [{t[0]}] {t[1][:8]}: {t[2][:50]} -> {t[3]}"
                    for t in tasks
                ])
                report.sections.append(ReportSection(
                    title="Recent Tasks",
                    content=content,
                    level=1
                ))
        
        if 'credentials' in include_sections:
            credentials = db.query("SELECT username, password, domain, source FROM credentials")
            if credentials:
                content = "\n".join([
                    f"  {c[0]}:{c[1] if c[1] else '[HASH]'} ({c[2]}) - {c[3]}"
                    for c in credentials[:20]
                ])
                report.sections.append(ReportSection(
                    title="Credentials",
                    content=content,
                    level=1
                ))
        
        if 'pivots' in include_sections:
            pivots = db.query("SELECT type, local_port, remote_host, remote_port FROM pivots WHERE status='active'")
            if pivots:
                content = "\n".join([
                    f"  {p[0]} - {p[1]} -> {p[2]}:{p[3]}"
                    for p in pivots
                ])
                report.sections.append(ReportSection(
                    title="Active Pivots",
                    content=content,
                    level=1
                ))
        
        if 'recommendations' in include_sections:
            report.sections.append(ReportSection(
                title="Recommendations",
                content="""
1. Implement network segmentation to limit lateral movement
2. Deploy endpoint protection with real-time monitoring
3. Enforce strong password policies and MFA
4. Conduct regular security assessments
5. Monitor for suspicious process creation and network connections
6. Implement application whitelisting
""",
                level=1
            ))
        
        self._data = report
        return report
    
    def to_json(self) -> str:
        """Convert report to JSON"""
        if not self._data:
            self.generate_summary()
        
        return json.dumps({
            "title": self._data.title,
            "generated": self._data.generated,
            "author": self._data.author,
            "version": self._data.version,
            "metadata": self._data.metadata,
            "sections": [
                {
                    "title": s.title,
                    "content": s.content,
                    "level": s.level,
                    "subsections": [
                        {
                            "title": ss.title,
                            "content": ss.content,
                            "level": ss.level
                        } for ss in s.subsections
                    ]
                } for s in self._data.sections
            ]
        }, indent=2)
    
    def to_html(self) -> str:
        """Convert report to HTML"""
        if not self._data:
            self.generate_summary()
        
        sections_html = ""
        for section in self._data.sections:
            sections_html += self._section_to_html(section)
        
        return f"""
<!DOCTYPE html>
<html>
<head>
    <title>{self._data.title}</title>
    <style>
        body {{ font-family: 'Segoe UI', Arial, sans-serif; margin: 40px; background: #f8f9fa; color: #333; }}
        h1 {{ color: #1a1a2e; border-bottom: 3px solid #00ff88; padding-bottom: 10px; }}
        h2 {{ color: #1a1a2e; margin-top: 30px; }}
        h3 {{ color: #333; margin-top: 20px; }}
        .header {{ background: #1a1a2e; color: white; padding: 20px; border-radius: 8px; margin-bottom: 30px; }}
        .header h1 {{ color: #00ff88; border: none; }}
        .metadata {{ background: white; padding: 15px; border-radius: 8px; margin-bottom: 20px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }}
        .section {{ background: white; padding: 20px; border-radius: 8px; margin-bottom: 20px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }}
        .section h2 {{ margin-top: 0; }}
        .subsection {{ margin-left: 20px; padding-left: 20px; border-left: 3px solid #00ff88; }}
        pre {{ background: #f1f3f5; padding: 15px; border-radius: 5px; overflow-x: auto; font-size: 13px; }}
        .status-active {{ color: #00cc88; }}
        .status-killed {{ color: #ff4444; }}
        .status-lost {{ color: #ffaa00; }}
    </style>
</head>
<body>
    <div class="header">
        <h1>{self._data.title}</h1>
        <p>Generated: {self._data.generated}</p>
        <p>Author: {self._data.author}</p>
    </div>
    
    <div class="metadata">
        <h3>Metadata</h3>
        <pre>{json.dumps(self._data.metadata, indent=2)}</pre>
    </div>
    
    {sections_html}
</body>
</html>
"""
    
    def _section_to_html(self, section: ReportSection) -> str:
        """Convert a section to HTML"""
        level = section.level
        tag = f"h{min(level + 1, 6)}"
        
        html = f"""
<div class="section">
    <{tag}>{section.title}</{tag}>
    <pre>{section.content}</pre>
"""
        
        for subsection in section.subsections:
            html += self._section_to_html(subsection)
        
        html += "</div>"
        return html
    
    def to_markdown(self) -> str:
        """Convert report to Markdown"""
        if not self._data:
            self.generate_summary()
        
        md = f"# {self._data.title}\n\n"
        md += f"**Generated:** {self._data.generated}\n\n"
        md += f"**Author:** {self._data.author}\n\n"
        md += f"**Version:** {self._data.version}\n\n"
        
        if self._data.metadata:
            md += "## Metadata\n\n```json\n"
            md += json.dumps(self._data.metadata, indent=2)
            md += "\n```\n\n"
        
        for section in self._data.sections:
            md += self._section_to_markdown(section)
        
        return md
    
    def _section_to_markdown(self, section: ReportSection) -> str:
        """Convert a section to Markdown"""
        md = f"{'#' * min(section.level + 1, 6)} {section.title}\n\n"
        md += f"{section.content}\n\n"
        
        for subsection in section.subsections:
            md += self._section_to_markdown(subsection)
        
        return md
    
    def export(self, format: str = "html", output_path: Optional[str] = None) -> str:
        """
        Export report to a file
        
        Args:
            format: Output format (html, json, markdown)
            output_path: Output file path
            
        Returns:
            Output file path
        """
        formats = {
            "html": self.to_html,
            "json": self.to_json,
            "md": self.to_markdown,
            "markdown": self.to_markdown,
        }
        
        if format not in formats:
            raise ValueError(f"Unsupported format: {format}")
        
        content = formats[format]()
        
        if not output_path:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_path = f"reports/report_{timestamp}.{format}"
        
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        
        with open(output_path, 'w') as f:
            f.write(content)
        
        logging.info(f"Report exported to: {output_path}")
        return output_path
