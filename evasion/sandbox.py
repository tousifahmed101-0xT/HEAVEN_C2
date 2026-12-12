"""
Sandbox Detection — Detect sandbox environments
"""

import os
import platform
import subprocess
import ctypes
from typing import Dict, List, Optional, Any

import sys
import os as _os
sys.path.append(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))


class SandboxDetection:
    """
    Sandbox detection techniques
    
    Methods:
    - Disk size detection
    - CPU core detection
    - RAM detection
    - Uptime detection
    - Process detection
    - File detection
    - Registry detection
    """
    
    @staticmethod
    def detect_sandbox() -> Dict[str, bool]:
        """
        Run all sandbox detection checks
        
        Returns:
            Dictionary of detection results
        """
        results = {}
        results["disk_size"] = SandboxDetection.check_disk_size()
        results["cpu_cores"] = SandboxDetection.check_cpu_cores()
        results["ram"] = SandboxDetection.check_ram()
        results["uptime"] = SandboxDetection.check_uptime()
        results["processes"] = SandboxDetection.check_processes()
        results["files"] = SandboxDetection.check_files()
        results["registry"] = SandboxDetection.check_registry()
        return results
    
    @staticmethod
    def check_disk_size(threshold_gb: int = 60) -> bool:
        """
        Check if disk size is below threshold (typical sandbox)
        
        Args:
            threshold_gb: Size threshold in GB
            
        Returns:
            True if disk is small (likely sandbox)
        """
        try:
            if platform.system() == "Windows":
                import ctypes
                free_bytes = ctypes.c_ulonglong(0)
                total_bytes = ctypes.c_ulonglong(0)
                total_free = ctypes.c_ulonglong(0)
                ctypes.windll.kernel32.GetDiskFreeSpaceExW(
                    ctypes.c_wchar_p("C:\\"),
                    ctypes.byref(free_bytes),
                    ctypes.byref(total_bytes),
                    ctypes.byref(total_free)
                )
                total_gb = total_bytes.value / (1024 ** 3)
                return total_gb < threshold_gb
            else:
                import shutil
                total, used, free = shutil.disk_usage("/")
                total_gb = total / (1024 ** 3)
                return total_gb < threshold_gb
        except:
            return False
    
    @staticmethod
    def check_cpu_cores(threshold: int = 2) -> bool:
        """
        Check if CPU cores are below threshold
        
        Args:
            threshold: Core threshold
            
        Returns:
            True if cores <= threshold
        """
        try:
            import multiprocessing
            cores = multiprocessing.cpu_count()
            return cores <= threshold
        except:
            return False
    
    @staticmethod
    def check_ram(threshold_gb: float = 2.0) -> bool:
        """
        Check if RAM is below threshold
        
        Args:
            threshold_gb: RAM threshold in GB
            
        Returns:
            True if RAM is small
        """
        try:
            if platform.system() == "Windows":
                import ctypes
                from ctypes import wintypes
                
                class MEMORYSTATUSEX(ctypes.Structure):
                    _fields_ = [
                        ("dwLength", wintypes.DWORD),
                        ("dwMemoryLoad", wintypes.DWORD),
                        ("ullTotalPhys", ctypes.c_ulonglong),
                        ("ullAvailPhys", ctypes.c_ulonglong),
                        ("ullTotalPageFile", ctypes.c_ulonglong),
                        ("ullAvailPageFile", ctypes.c_ulonglong),
                        ("ullTotalVirtual", ctypes.c_ulonglong),
                        ("ullAvailVirtual", ctypes.c_ulonglong),
                        ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
                    ]
                
                ms = MEMORYSTATUSEX()
                ms.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
                ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(ms))
                total_gb = ms.ullTotalPhys / (1024 ** 3)
                return total_gb < threshold_gb
            else:
                import psutil
                total_gb = psutil.virtual_memory().total / (1024 ** 3)
                return total_gb < threshold_gb
        except:
            return False
    
    @staticmethod
    def check_uptime(threshold_minutes: int = 10) -> bool:
        """
        Check if uptime is below threshold (sandbox often fresh)
        
        Args:
            threshold_minutes: Uptime threshold in minutes
            
        Returns:
            True if uptime is short
        """
        try:
            if platform.system() == "Windows":
                uptime_ms = ctypes.windll.kernel32.GetTickCount()
                uptime_min = uptime_ms / (60 * 1000)
                return uptime_min < threshold_minutes
            else:
                import psutil
                uptime_sec = time.time() - psutil.boot_time()
                uptime_min = uptime_sec / 60
                return uptime_min < threshold_minutes
        except:
            return False
    
    @staticmethod
    def check_processes() -> bool:
        """
        Check for known sandbox processes
        
        Returns:
            True if sandbox processes found
        """
        sandbox_processes = [
            "vmtoolsd.exe", "vboxservice.exe", "vboxtray.exe",
            "sandboxie.exe", "sandboxiedcomlaunch.exe",
            "cuckoo.exe", "cuckoo_service.exe",
            "procmon.exe", "processhacker.exe",
            "wireshark.exe", "fiddler.exe", "burpsuite.exe",
            "ollydbg.exe", "x64dbg.exe", "x32dbg.exe",
            "idag.exe", "ida64.exe", "windbg.exe",
            "dnspy.exe", "de4dot.exe", "peid.exe",
            "sysinternals.exe", "autoruns.exe", "processexplorer.exe"
        ]
        
        try:
            import psutil
            for proc in psutil.process_iter(['name']):
                try:
                    name = proc.info['name'].lower()
                    for sandbox_proc in sandbox_processes:
                        if sandbox_proc in name:
                            return True
                except:
                    continue
        except:
            pass
        
        return False
    
    @staticmethod
    def check_files() -> bool:
        """
        Check for known sandbox files
        
        Returns:
            True if sandbox files found
        """
        sandbox_files = [
            "C:\\Program Files\\Sandboxie",
            "C:\\Program Files (x86)\\Sandboxie",
            "C:\\Windows\\Temp\\cuckoo",
            "C:\\Windows\\Temp\\sandbox",
            "C:\\cuckoo",
            "C:\\sandbox"
        ]
        
        for file_path in sandbox_files:
            if os.path.exists(file_path):
                return True
        return False
    
    @staticmethod
    def check_registry() -> bool:
        """
        Check for known sandbox registry keys
        
        Returns:
            True if sandbox registry keys found
        """
        sandbox_keys = [
            r"SYSTEM\CurrentControlSet\Control\DeviceGuard",
            r"SOFTWARE\VMware",
            r"SOFTWARE\Oracle\VirtualBox",
            r"SOFTWARE\Sandboxie",
            r"SOFTWARE\Cuckoo",
        ]
        
        try:
            import winreg
            for key_path in sandbox_keys:
                try:
                    key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key_path)
                    winreg.CloseKey(key)
                    return True
                except:
                    pass
        except:
            pass
        
        return False
    
    @staticmethod
    def check_username() -> bool:
        """
        Check for known sandbox usernames
        
        Returns:
            True if sandbox username found
        """
        sandbox_users = [
            "sandbox", "cuckoo", "admin", "test", "user",
            "malware", "analyzer", "sample", "virus"
        ]
        
        try:
            username = os.getenv("USERNAME") or os.getenv("USER")
            if username:
                username_lower = username.lower()
                for sandbox_user in sandbox_users:
                    if sandbox_user in username_lower:
                        return True
        except:
            pass
        
        return False
    
    @staticmethod
    def check_computer_name() -> bool:
        """
        Check for known sandbox computer names
        
        Returns:
            True if sandbox computer name found
        """
        sandbox_names = [
            "sandbox", "cuckoo", "malware", "analysis",
            "desktop-", "win-", "server-", "pc-"
        ]
        
        try:
            import socket
            hostname = socket.gethostname().lower()
            for sandbox_name in sandbox_names:
                if sandbox_name in hostname:
                    return True
        except:
            pass
        
        return False
    
    @staticmethod
    def check_hardware() -> bool:
        """
        Check for sandbox hardware characteristics
        
        Returns:
            True if sandbox hardware detected
        """
        try:
            if platform.system() == "Windows":
                # Check for VMWare/VirtualBox hardware
                import wmi
                c = wmi.WMI()
                for item in c.Win32_ComputerSystem():
                    model = item.Model.lower() if item.Model else ""
                    manufacturer = item.Manufacturer.lower() if item.Manufacturer else ""
                    if "vmware" in model or "virtualbox" in model or "vbox" in manufacturer:
                        return True
        except:
            pass
        
        return False
    
    @staticmethod
    def get_sandbox_score() -> int:
        """
        Get a weighted sandbox detection score
        
        Returns:
            Score (0-100, higher = more likely sandbox)
        """
        checks = [
            ("disk_size", SandboxDetection.check_disk_size(), 10),
            ("cpu_cores", SandboxDetection.check_cpu_cores(), 10),
            ("ram", SandboxDetection.check_ram(), 15),
            ("uptime", SandboxDetection.check_uptime(), 10),
            ("processes", SandboxDetection.check_processes(), 20),
            ("files", SandboxDetection.check_files(), 15),
            ("registry", SandboxDetection.check_registry(), 10),
            ("username", SandboxDetection.check_username(), 5),
            ("computer_name", SandboxDetection.check_computer_name(), 5),
            ("hardware", SandboxDetection.check_hardware(), 20),
        ]
        
        score = sum(weight for _, detected, weight in checks if detected)
        return min(100, score)
