"""
Process Manager — Process listing, killing, and management
"""

import time
from typing import Dict, List, Optional, Any

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from core.server import manager, db


class ProcessManager:
    """
    Process management module
    
    Methods:
    - List processes
    - Kill processes
    - Suspend processes
    - Resume processes
    - Start processes
    - Get process details
    """
    
    @staticmethod
    def list_processes(implant_id: str) -> Optional[int]:
        """
        List all running processes
        
        Args:
            implant_id: Beacon ID
            
        Returns:
            Task ID or None
        """
        return manager.add_task(implant_id, "tasklist")
    
    @staticmethod
    def list_processes_verbose(implant_id: str) -> Optional[int]:
        """
        List processes with details
        
        Args:
            implant_id: Beacon ID
            
        Returns:
            Task ID or None
        """
        return manager.add_task(implant_id, "tasklist /v")
    
    @staticmethod
    def list_processes_remote(implant_id: str, target: str) -> Optional[int]:
        """
        List processes on a remote system
        
        Args:
            implant_id: Beacon ID
            target: Target system
            
        Returns:
            Task ID or None
        """
        return manager.add_task(implant_id, f"tasklist /s {target}")
    
    @staticmethod
    def kill_process(implant_id: str, pid: int, force: bool = False) -> Optional[int]:
        """
        Kill a process
        
        Args:
            implant_id: Beacon ID
            pid: Process ID
            force: Force kill
            
        Returns:
            Task ID or None
        """
        if force:
            return manager.add_task(implant_id, f"taskkill /PID {pid} /F")
        else:
            return manager.add_task(implant_id, f"taskkill /PID {pid}")
    
    @staticmethod
    def kill_process_by_name(implant_id: str, name: str, force: bool = False) -> Optional[int]:
        """
        Kill a process by name
        
        Args:
            implant_id: Beacon ID
            name: Process name (without .exe)
            force: Force kill
            
        Returns:
            Task ID or None
        """
        if force:
            return manager.add_task(implant_id, f"taskkill /IM {name}.exe /F")
        else:
            return manager.add_task(implant_id, f"taskkill /IM {name}.exe")
    
    @staticmethod
    def suspend_process(implant_id: str, pid: int) -> Optional[int]:
        """
        Suspend a process
        
        Args:
            implant_id: Beacon ID
            pid: Process ID
            
        Returns:
            Task ID or None
        """
        return manager.add_task(implant_id, f'powershell -command "$p = Get-Process -Id {pid}; $p.Suspend()"')
    
    @staticmethod
    def resume_process(implant_id: str, pid: int) -> Optional[int]:
        """
        Resume a process
        
        Args:
            implant_id: Beacon ID
            pid: Process ID
            
        Returns:
            Task ID or None
        """
        return manager.add_task(implant_id, f'powershell -command "$p = Get-Process -Id {pid}; $p.Resume()"')
    
    @staticmethod
    def start_process(implant_id: str, command: str, hidden: bool = True) -> Optional[int]:
        """
        Start a process
        
        Args:
            implant_id: Beacon ID
            command: Command to execute
            hidden: Run hidden
            
        Returns:
            Task ID or None
        """
        if hidden:
            return manager.add_task(implant_id, f"start /B {command}")
        else:
            return manager.add_task(implant_id, f"start {command}")
    
    @staticmethod
    def get_process_details(implant_id: str, pid: int) -> Optional[int]:
        """
        Get detailed information about a process
        
        Args:
            implant_id: Beacon ID
            pid: Process ID
            
        Returns:
            Task ID or None
        """
        return manager.add_task(implant_id, f"wmic process where processid={pid} get /format:list")
    
    @staticmethod
    def parse_process_list(output: str) -> List[Dict[str, Any]]:
        """
        Parse tasklist output into structured data
        
        Args:
            output: tasklist command output
            
        Returns:
            List of process dictionaries
        """
        processes = []
        lines = output.split('\n')
        
        # Skip header
        found_header = False
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            if "Image Name" in line and "PID" in line:
                found_header = True
                continue
            
            if not found_header:
                continue
            
            # Parse process line
            parts = line.split()
            if len(parts) >= 2:
                try:
                    # Find PID
                    pid = None
                    for part in parts:
                        if part.isdigit():
                            pid = int(part)
                            break
                    
                    if pid:
                        processes.append({
                            "name": parts[0],
                            "pid": pid,
                            "details": " ".join(parts[1:])
                        })
                except:
                    continue
        
        return processes
