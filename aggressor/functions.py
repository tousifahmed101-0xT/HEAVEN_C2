"""
Built-in Functions — Complete set of built-in functions for Aggressor scripts
Includes console, beacon control, task management, and utility functions
"""

import time
import os
import subprocess
import json
import logging
import threading
from typing import Dict, List, Any, Optional, Callable

import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.server import manager, db, pivot_manager, CONFIG


class BuiltinFunctions:
    """
    Complete set of built-in functions for Aggressor scripts
    
    Categories:
    - Console: console, input, print, log
    - Beacon: beacon, beacon_task, beacon_join, beacon_kill
    - Task: task, tasks, jobs, cancel
    - Pivot: socks, portfwd, pivot
    - Utility: sleep, exec, eval, include
    - Info: info, implant, listeners
    """
    
    def __init__(self, engine):
        self.engine = engine
        self._current_implant: Optional[str] = None
    
    def get_functions(self) -> Dict[str, Callable]:
        """Get all built-in functions"""
        return {
            # Console
            "console": self.console,
            "input": self.input_func,
            "print": self.print_func,
            "log": self.log_func,
            "alert": self.alert_func,
            
            # Beacon
            "beacon": self.beacon,
            "beacon_task": self.beacon_task,
            "beacon_join": self.beacon_join,
            "beacon_kill": self.beacon_kill,
            "beacon_sleep": self.beacon_sleep,
            "beacon_jitter": self.beacon_jitter,
            "beacon_info": self.beacon_info,
            
            # Task
            "task": self.task,
            "tasks": self.tasks,
            "jobs": self.jobs,
            "cancel": self.cancel,
            "wait": self.wait,
            
            # Pivot
            "socks": self.socks,
            "portfwd": self.portfwd,
            "pivot": self.pivot,
            "pivots": self.pivots,
            
            # Utility
            "sleep": self.sleep_func,
            "exec": self.exec_func,
            "eval": self.eval_func,
            "include": self.include,
            "load": self.load,
            "timer": self.timer,
            "random": self.random,
            
            # Info
            "info": self.info,
            "implants": self.implants,
            "listeners": self.listeners,
            
            # Variables
            "set": self.set_var,
            "get": self.get_var,
            "unset": self.unset_var,
            "vars": self.vars_list,
        }
    
    # ─── Console Functions ───
    
    def console(self, message: str):
        """Print to console"""
        print(f"[*] {message}")
    
    def input_func(self, prompt: str = "") -> str:
        """Get user input"""
        return input(prompt)
    
    def print_func(self, *args):
        """Print to console (alias for console)"""
        print(" ".join(str(a) for a in args))
    
    def log_func(self, level: str, message: str):
        """Log to system log"""
        logging.log(getattr(logging, level.upper(), logging.INFO), message)
    
    def alert_func(self, message: str):
        """Send an alert (console + log)"""
        self.console(f"[ALERT] {message}")
        self.log_func("WARNING", f"[ALERT] {message}")
    
    # ─── Beacon Functions ───
    
    def beacon(self, implant_id: str, command: str) -> Optional[int]:
        """
        Execute a command on a beacon
        
        Args:
            implant_id: Beacon ID
            command: Command to execute
            
        Returns:
            Task ID or None
        """
        return manager.add_task(implant_id, command)
    
    def beacon_task(self, implant_id: str, command: str) -> Optional[int]:
        """Alias for beacon"""
        return self.beacon(implant_id, command)
    
    def beacon_join(self, task_id: int, timeout: int = 30) -> Optional[Dict]:
        """
        Wait for a task to complete
        
        Args:
            task_id: Task ID
            timeout: Max wait time in seconds
            
        Returns:
            Task result dictionary or None
        """
        start = time.time()
        while time.time() - start < timeout:
            result = db.query("SELECT status, result, error FROM tasks WHERE id=?", (task_id,))
            if result:
                status, result_text, error = result[0]
                if status in ("completed", "failed", "cancelled"):
                    return {
                        "task_id": task_id,
                        "status": status,
                        "result": result_text,
                        "error": error
                    }
            time.sleep(1)
        return None
    
    def beacon_kill(self, implant_id: str) -> bool:
        """Kill a beacon"""
        return manager.kill(implant_id) is not None
    
    def beacon_sleep(self, implant_id: str, seconds: int) -> bool:
        """Set beacon sleep interval"""
        try:
            manager.set_sleep(implant_id, seconds)
            return True
        except:
            return False
    
    def beacon_jitter(self, implant_id: str, percent: int) -> bool:
        """Set beacon jitter"""
        try:
            manager.set_jitter(implant_id, percent)
            return True
        except:
            return False
    
    def beacon_info(self, implant_id: str) -> Optional[Dict]:
        """Get beacon information"""
        return manager.get(implant_id)
    
    # ─── Task Functions ───
    
    def task(self, implant_id: str, command: str) -> Optional[int]:
        """Execute a task on a beacon"""
        return manager.add_task(implant_id, command)
    
    def tasks(self, implant_id: str) -> List[Dict]:
        """Get pending tasks for a beacon"""
        return manager.get_pending_tasks(implant_id)
    
    def jobs(self, implant_id: str, limit: int = 20) -> List[Dict]:
        """Get completed tasks for a beacon"""
        return manager.get_tasks(implant_id, limit)
    
    def cancel(self, task_id: int) -> bool:
        """Cancel a task"""
        try:
            manager.cancel_task(task_id)
            return True
        except:
            return False
    
    def wait(self, task_id: int, timeout: int = 30) -> Optional[Dict]:
        """Wait for a task to complete"""
        return self.beacon_join(task_id, timeout)
    
    # ─── Pivot Functions ───
    
    def socks(self, implant_id: str, port: int) -> bool:
        """Start a SOCKS proxy through a beacon"""
        return pivot_manager.create_socks(implant_id, port)
    
    def portfwd(self, implant_id: str, local_port: int, remote_host: str, remote_port: int) -> bool:
        """Create a port forward through a beacon"""
        return pivot_manager.create_portfwd(implant_id, local_port, remote_host, remote_port)
    
    def pivot(self, implant_id: str, pivot_type: str, target: str, port: int) -> bool:
        """Create a pivot through a beacon"""
        if pivot_type == "reverse":
            return pivot_manager.create_reverse_pivot(implant_id, target, port)
        return False
    
    def pivots(self, implant_id: Optional[str] = None) -> List[Dict]:
        """List pivots"""
        return pivot_manager.list_pivots(implant_id)
    
    # ─── Utility Functions ───
    
    def sleep_func(self, seconds: float):
        """Sleep for the specified duration"""
        time.sleep(seconds)
    
    def exec_func(self, command: str) -> str:
        """
        Execute a system command and return output
        
        Args:
            command: System command to execute
            
        Returns:
            Command output
        """
        try:
            result = subprocess.check_output(command, shell=True, stderr=subprocess.STDOUT, timeout=30)
            return result.decode()
        except subprocess.TimeoutExpired:
            return "Command timed out"
        except Exception as e:
            return f"Error: {e}"
    
    def eval_func(self, expression: str) -> Any:
        """
        Evaluate a Python expression
        
        Args:
            expression: Python expression to evaluate
            
        Returns:
            Evaluation result
        """
        try:
            return eval(expression, {"__builtins__": __builtins__})
        except Exception as e:
            return f"Error: {e}"
    
    def include(self, script_path: str) -> bool:
        """Include/load another script"""
        return self.engine.load_script(script_path)
    
    def load(self, script_path: str) -> bool:
        """Alias for include"""
        return self.include(script_path)
    
    def timer(self, callback: str, interval: int, repeat: bool = True):
        """
        Create a timer that calls a function at intervals
        
        Args:
            callback: Function name to call
            interval: Interval in seconds
            repeat: Whether to repeat
        """
        # This requires finding the current context
        # Implementation in engine
        pass
    
    def random(self, min_val: int = 0, max_val: int = 100) -> int:
        """Generate a random number"""
        import random
        return random.randint(min_val, max_val)
    
    # ─── Info Functions ───
    
    def info(self, target: str) -> Optional[Dict]:
        """Get information about a target"""
        # Check if target is an implant
        implant = manager.get(target)
        if implant:
            return implant
        
        # Check if target is a listener
        result = db.query("SELECT * FROM listeners WHERE name=?", (target,))
        if result:
            r = result[0]
            return {
                "name": r[0],
                "protocol": r[1],
                "host": r[2],
                "port": r[3],
                "active": bool(r[6])
            }
        
        return None
    
    def implants(self) -> List[Dict]:
        """List all implants"""
        return manager.list()
    
    def listeners(self) -> List[Dict]:
        """List all listeners"""
        result = db.query("SELECT name, protocol, host, port, active FROM listeners")
        return [{
            "name": r[0],
            "protocol": r[1],
            "host": r[2],
            "port": r[3],
            "active": bool(r[4])
        } for r in result]
    
    # ─── Variable Functions ───
    
    def set_var(self, name: str, value: Any):
        """Set a variable in the current context"""
        # This would need access to current context
        # Implementation via engine
        pass
    
    def get_var(self, name: str, default: Any = None) -> Any:
        """Get a variable from the current context"""
        # Implementation via engine
        return default
    
    def unset_var(self, name: str):
        """Unset a variable in the current context"""
        # Implementation via engine
        pass
    
    def vars_list(self) -> Dict[str, Any]:
        """List all variables in the current context"""
        # Implementation via engine
        return {}
