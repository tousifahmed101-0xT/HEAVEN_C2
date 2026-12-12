"""
CSV Exporter — Export reports to CSV format
"""

import os
import csv
import json
from typing import Dict, List, Optional, Any
from datetime import datetime

import sys
import os as _os
sys.path.append(_os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))

from core.server import manager, db
from reports.generator import ReportGenerator


class CSVExporter:
    """
    Export data to CSV format
    
    Methods:
    - Export implants to CSV
    - Export tasks to CSV
    - Export credentials to CSV
    - Export pivots to CSV
    - Export custom data to CSV
    """
    
    def export_implants(self, output_path: Optional[str] = None) -> str:
        """
        Export implants to CSV
        
        Args:
            output_path: Output file path
            
        Returns:
            Output file path
        """
        if not output_path:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_path = f"reports/implants_{timestamp}.csv"
        
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        
        implants = manager.list()
        fieldnames = ['id', 'hostname', 'username', 'ip', 'platform', 'arch', 'pid', 'first_seen', 'last_seen', 'sleep', 'status']
        
        with open(output_path, 'w', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            
            for implant in implants:
                row = {
                    'id': implant.get('id', ''),
                    'hostname': implant.get('hostname', ''),
                    'username': implant.get('username', ''),
                    'ip': implant.get('ip', ''),
                    'platform': implant.get('platform', ''),
                    'arch': implant.get('arch', ''),
                    'pid': implant.get('pid', ''),
                    'first_seen': datetime.fromtimestamp(implant.get('first_seen', 0)).strftime('%Y-%m-%d %H:%M:%S'),
                    'last_seen': datetime.fromtimestamp(implant.get('last_seen', 0)).strftime('%Y-%m-%d %H:%M:%S'),
                    'sleep': implant.get('sleep', ''),
                    'status': implant.get('status', '')
                }
                writer.writerow(row)
        
        return output_path
    
    def export_tasks(self, output_path: Optional[str] = None) -> str:
        """
        Export tasks to CSV
        
        Args:
            output_path: Output file path
            
        Returns:
            Output file path
        """
        if not output_path:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_path = f"reports/tasks_{timestamp}.csv"
        
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        
        tasks = db.query("SELECT id, implant_id, command, status, issued, completed FROM tasks ORDER BY issued DESC LIMIT 1000")
        fieldnames = ['id', 'implant_id', 'command', 'status', 'issued', 'completed']
        
        with open(output_path, 'w', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            
            for task in tasks:
                row = {
                    'id': task[0],
                    'implant_id': task[1],
                    'command': task[2],
                    'status': task[3],
                    'issued': datetime.fromtimestamp(task[5]).strftime('%Y-%m-%d %H:%M:%S') if task[5] else '',
                    'completed': datetime.fromtimestamp(task[6]).strftime('%Y-%m-%d %H:%M:%S') if task[6] else ''
                }
                writer.writerow(row)
        
        return output_path
    
    def export_credentials(self, output_path: Optional[str] = None) -> str:
        """
        Export credentials to CSV
        
        Args:
            output_path: Output file path
            
        Returns:
            Output file path
        """
        if not output_path:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_path = f"reports/credentials_{timestamp}.csv"
        
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        
        credentials = db.query("SELECT id, implant_id, username, password, domain, hash, source FROM credentials ORDER BY timestamp DESC")
        fieldnames = ['id', 'implant_id', 'username', 'password', 'domain', 'hash', 'source']
        
        with open(output_path, 'w', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            
            for cred in credentials:
                row = {
                    'id': cred[0],
                    'implant_id': cred[1],
                    'username': cred[2],
                    'password': cred[3],
                    'domain': cred[4],
                    'hash': cred[5],
                    'source': cred[6]
                }
                writer.writerow(row)
        
        return output_path
    
    def export_pivots(self, output_path: Optional[str] = None) -> str:
        """
        Export pivots to CSV
        
        Args:
            output_path: Output file path
            
        Returns:
            Output file path
        """
        if not output_path:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_path = f"reports/pivots_{timestamp}.csv"
        
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        
        pivots = db.query("SELECT id, implant_id, type, local_port, remote_host, remote_port, status FROM pivots")
        fieldnames = ['id', 'implant_id', 'type', 'local_port', 'remote_host', 'remote_port', 'status']
        
        with open(output_path, 'w', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            
            for pivot in pivots:
                row = {
                    'id': pivot[0],
                    'implant_id': pivot[1],
                    'type': pivot[2],
                    'local_port': pivot[3] or '',
                    'remote_host': pivot[4] or '',
                    'remote_port': pivot[5] or '',
                    'status': pivot[6]
                }
                writer.writerow(row)
        
        return output_path
    
    def export_all(self, output_dir: str = "reports") -> Dict[str, str]:
        """
        Export all data to CSV files
        
        Args:
            output_dir: Output directory
            
        Returns:
            Dictionary of file paths
        """
        os.makedirs(output_dir, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        results = {}
        results["implants"] = self.export_implants(f"{output_dir}/implants_{timestamp}.csv")
        results["tasks"] = self.export_tasks(f"{output_dir}/tasks_{timestamp}.csv")
        results["credentials"] = self.export_credentials(f"{output_dir}/credentials_{timestamp}.csv")
        results["pivots"] = self.export_pivots(f"{output_dir}/pivots_{timestamp}.csv")
        
        return results
