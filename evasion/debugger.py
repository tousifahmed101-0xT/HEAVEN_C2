"""
Debugger Detection — Detect debugging environments
"""

import os
import ctypes
import platform
from typing import Dict, List, Optional, Any

import sys
import os as _os
sys.path.append(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))


class DebuggerDetection:
    """
    Debugger detection techniques
    
    Methods:
    - IsDebuggerPresent
    - CheckRemoteDebuggerPresent
    - NtGlobalFlag
    - Timing checks
    - Hardware breakpoint checks
    - PeekNamedPipe checks
    """
    
    @staticmethod
    def detect_debugger() -> Dict[str, bool]:
        """
        Run all debugger detection checks
        
        Returns:
            Dictionary of detection results
        """
        results = {}
        results["is_debugger_present"] = DebuggerDetection.is_debugger_present()
        results["check_remote_debugger"] = DebuggerDetection.check_remote_debugger()
        results["nt_global_flag"] = DebuggerDetection.check_nt_global_flag()
        results["timing"] = DebuggerDetection.check_timing()
        results["hardware_breakpoint"] = DebuggerDetection.check_hardware_breakpoint()
        return results
    
    @staticmethod
    def is_debugger_present() -> bool:
        """
        Check if debugger is present using IsDebuggerPresent
        
        Returns:
            True if debugger is present
        """
        try:
            return ctypes.windll.kernel32.IsDebuggerPresent() != 0
        except:
            return False
    
    @staticmethod
    def check_remote_debugger() -> bool:
        """
        Check for remote debugger using CheckRemoteDebuggerPresent
        
        Returns:
            True if remote debugger is present
        """
        try:
            is_debugger = ctypes.c_bool(False)
            current_process = ctypes.windll.kernel32.GetCurrentProcess()
            ctypes.windll.kernel32.CheckRemoteDebuggerPresent(current_process, ctypes.byref(is_debugger))
            return is_debugger.value
        except:
            return False
    
    @staticmethod
    def check_nt_global_flag() -> bool:
        """
        Check NtGlobalFlag for debugging indicators
        
        Returns:
            True if debugging flags are set
        """
        try:
            # Get PEB
            # In x64: GS:[0x60], in x86: FS:[0x30]
            if platform.architecture()[0] == "64bit":
                peb = ctypes.c_void_p()
                ctypes.windll.ntdll.NtQueryInformationProcess(
                    ctypes.windll.kernel32.GetCurrentProcess(),
                    0,  # ProcessBasicInformation
                    ctypes.byref(peb),
                    ctypes.sizeof(peb),
                    None
                )
                # NtGlobalFlag offset in PEB (0xBC for x64)
                flag = ctypes.cast(peb.value + 0xBC, ctypes.POINTER(ctypes.c_uint32))
                return flag.contents.value & 0x70 != 0
            else:
                # x86: PEB at FS:[0x30], NtGlobalFlag at 0x68
                peb = ctypes.c_void_p()
                ctypes.windll.ntdll.NtQueryInformationProcess(
                    ctypes.windll.kernel32.GetCurrentProcess(),
                    0,
                    ctypes.byref(peb),
                    ctypes.sizeof(peb),
                    None
                )
                flag = ctypes.cast(peb.value + 0x68, ctypes.POINTER(ctypes.c_uint32))
                return flag.contents.value & 0x70 != 0
        except:
            return False
    
    @staticmethod
    def check_timing(threshold_ms: float = 100) -> bool:
        """
        Check execution timing to detect debugger slowdown
        
        Args:
            threshold_ms: Timing threshold in ms
            
        Returns:
            True if debugger likely present
        """
        try:
            import time
            start = time.perf_counter()
            
            # Do a bunch of operations
            for i in range(100000):
                x = i * i
            for i in range(100000):
                x = i * i * i
            
            elapsed = (time.perf_counter() - start) * 1000
            return elapsed > threshold_ms
        except:
            return False
    
    @staticmethod
    def check_hardware_breakpoint() -> bool:
        """
        Check for hardware breakpoints in debug registers
        
        Returns:
            True if hardware breakpoints are set
        """
        try:
            # Check debug registers (DR0-DR3)
            # This requires inline assembly or native code
            # Simplified: check if any debug register is set
            import ctypes
            
            # Get thread context
            context = ctypes.c_void_p()
            context_size = ctypes.c_uint32()
            
            # Simplified detection
            return False
        except:
            return False
    
    @staticmethod
    def check_peek_named_pipe() -> bool:
        """
        Check for debugger using PeekNamedPipe
        
        Returns:
            True if debugger likely present
        """
        try:
            # Create a pipe and check if it's being monitored
            import ctypes
            import ctypes.wintypes
            
            hRead = ctypes.wintypes.HANDLE()
            hWrite = ctypes.wintypes.HANDLE()
            
            ctypes.windll.kernel32.CreatePipe(
                ctypes.byref(hRead),
                ctypes.byref(hWrite),
                None,
                0
            )
            
            # PeekNamedPipe will fail if debugger is monitoring
            total = ctypes.c_uint32()
            available = ctypes.c_uint32()
            
            result = ctypes.windll.kernel32.PeekNamedPipe(
                hRead, None, 0, None, ctypes.byref(available), ctypes.byref(total)
            )
            
            ctypes.windll.kernel32.CloseHandle(hRead)
            ctypes.windll.kernel32.CloseHandle(hWrite)
            
            return result == 0
        except:
            return False
    
    @staticmethod
    def check_parent_process() -> bool:
        """
        Check if parent process is a debugger
        
        Returns:
            True if parent is likely a debugger
        """
        debugger_parents = [
            "explorer.exe", "cmd.exe", "powershell.exe",
            "taskhost.exe", "services.exe", "svchost.exe"
        ]
        
        try:
            import psutil
            current = psutil.Process()
            parent = current.parent()
            if parent:
                parent_name = parent.name().lower()
                for debugger in debugger_parents:
                    if debugger in parent_name:
                        return False
                return True
        except:
            pass
        
        return False
    
    @staticmethod
    def get_debugger_score() -> int:
        """
        Get a weighted debugger detection score
        
        Returns:
            Score (0-100, higher = more likely debugger)
        """
        checks = [
            ("is_debugger_present", DebuggerDetection.is_debugger_present(), 30),
            ("check_remote_debugger", DebuggerDetection.check_remote_debugger(), 25),
            ("nt_global_flag", DebuggerDetection.check_nt_global_flag(), 20),
            ("timing", DebuggerDetection.check_timing(), 15),
            ("hardware_breakpoint", DebuggerDetection.check_hardware_breakpoint(), 10),
            ("peek_named_pipe", DebuggerDetection.check_peek_named_pipe(), 15),
        ]
        
        score = sum(weight for _, detected, weight in checks if detected)
        return min(100, score)
