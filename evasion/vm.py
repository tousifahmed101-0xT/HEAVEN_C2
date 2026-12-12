"""
VM Detection — Virtual Machine detection techniques
"""

import os
import platform
import subprocess
import ctypes
from typing import Dict, List, Optional, Any

import sys
import os as _os
sys.path.append(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))


class VMDetection:
    """
    Virtual Machine detection techniques
    
    Methods:
    - VMware detection
    - VirtualBox detection
    - Hyper-V detection
    - QEMU detection
    - Xen detection
    - Hardware detection
    """
    
    @staticmethod
    def detect_vm() -> Dict[str, bool]:
        """
        Run all VM detection checks
        
        Returns:
            Dictionary of detection results
        """
        results = {}
        results["vmware"] = VMDetection.detect_vmware()
        results["virtualbox"] = VMDetection.detect_virtualbox()
        results["hyperv"] = VMDetection.detect_hyperv()
        results["qemu"] = VMDetection.detect_qemu()
        results["xen"] = VMDetection.detect_xen()
        results["hardware"] = VMDetection.detect_hardware()
        results["mac"] = VMDetection.detect_mac()
        return results
    
    @staticmethod
    def detect_vmware() -> bool:
        """
        Detect VMware
        
        Returns:
            True if VMware detected
        """
        try:
            # Check processes
            import psutil
            vmware_processes = ["vmwaretray.exe", "vmtoolsd.exe", "vmwareuser.exe"]
            for proc in psutil.process_iter(['name']):
                try:
                    name = proc.info['name'].lower()
                    for vp in vmware_processes:
                        if vp in name:
                            return True
                except:
                    continue
        except:
            pass
        
        # Check registry
        try:
            import winreg
            keys = [
                r"SOFTWARE\VMware",
                r"SOFTWARE\VMware, Inc.",
                r"SYSTEM\CurrentControlSet\Services\VMware"
            ]
            for key_path in keys:
                try:
                    key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key_path)
                    winreg.CloseKey(key)
                    return True
                except:
                    pass
        except:
            pass
        
        # Check hardware
        try:
            if platform.system() == "Windows":
                import wmi
                c = wmi.WMI()
                for item in c.Win32_ComputerSystem():
                    if item.Model and "VMware" in item.Model:
                        return True
                    if item.Manufacturer and "VMware" in item.Manufacturer:
                        return True
        except:
            pass
        
        return False
    
    @staticmethod
    def detect_virtualbox() -> bool:
        """
        Detect VirtualBox
        
        Returns:
            True if VirtualBox detected
        """
        try:
            # Check processes
            import psutil
            vbox_processes = ["vboxservice.exe", "vboxtray.exe", "vbox.exe"]
            for proc in psutil.process_iter(['name']):
                try:
                    name = proc.info['name'].lower()
                    for vp in vbox_processes:
                        if vp in name:
                            return True
                except:
                    continue
        except:
            pass
        
        # Check registry
        try:
            import winreg
            keys = [
                r"SOFTWARE\Oracle\VirtualBox",
                r"SOFTWARE\VirtualBox",
                r"SYSTEM\CurrentControlSet\Services\VBox"
            ]
            for key_path in keys:
                try:
                    key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key_path)
                    winreg.CloseKey(key)
                    return True
                except:
                    pass
        except:
            pass
        
        # Check hardware
        try:
            if platform.system() == "Windows":
                import wmi
                c = wmi.WMI()
                for item in c.Win32_ComputerSystem():
                    if item.Model and "VirtualBox" in item.Model:
                        return True
                    if item.Manufacturer and "VirtualBox" in item.Manufacturer:
                        return True
        except:
            pass
        
        return False
    
    @staticmethod
    def detect_hyperv() -> bool:
        """
        Detect Hyper-V
        
        Returns:
            True if Hyper-V detected
        """
        try:
            # Check registry
            import winreg
            try:
                key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                                    r"SYSTEM\CurrentControlSet\Control\Hypervisor")
                winreg.CloseKey(key)
                return True
            except:
                pass
        except:
            pass
        
        try:
            # Check CPU features
            import cpuinfo
            info = cpuinfo.get_cpu_info()
            if "hypervisor" in info.get("flags", []):
                return True
        except:
            pass
        
        return False
    
    @staticmethod
    def detect_qemu() -> bool:
        """
        Detect QEMU
        
        Returns:
            True if QEMU detected
        """
        try:
            # Check registry
            import winreg
            try:
                key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                                    r"SYSTEM\CurrentControlSet\Control\SystemInformation")
                manufacturer = winreg.QueryValueEx(key, "SystemManufacturer")[0]
                winreg.CloseKey(key)
                if "QEMU" in manufacturer:
                    return True
            except:
                pass
        except:
            pass
        
        try:
            # Check processes
            import psutil
            qemu_processes = ["qemu.exe", "qemu-system.exe"]
            for proc in psutil.process_iter(['name']):
                try:
                    name = proc.info['name'].lower()
                    for qp in qemu_processes:
                        if qp in name:
                            return True
                except:
                    continue
        except:
            pass
        
        return False
    
    @staticmethod
    def detect_xen() -> bool:
        """
        Detect Xen
        
        Returns:
            True if Xen detected
        """
        try:
            # Check registry
            import winreg
            try:
                key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                                    r"SYSTEM\CurrentControlSet\Control\SystemInformation")
                manufacturer = winreg.QueryValueEx(key, "SystemManufacturer")[0]
                winreg.CloseKey(key)
                if "Xen" in manufacturer:
                    return True
            except:
                pass
        except:
            pass
        
        return False
    
    @staticmethod
    def detect_hardware() -> bool:
        """
        Detect VM via hardware characteristics
        
        Returns:
            True if VM hardware detected
        """
        try:
            if platform.system() == "Windows":
                import wmi
                c = wmi.WMI()
                for item in c.Win32_ComputerSystem():
                    if item.Model and any(vm in item.Model for vm in ["Virtual", "VirtualBox", "VMware", "QEMU"]):
                        return True
                    if item.Manufacturer and any(vm in item.Manufacturer for vm in ["Virtual", "VirtualBox", "VMware", "QEMU"]):
                        return True
        except:
            pass
        
        return False
    
    @staticmethod
    def detect_mac() -> bool:
        """
        Detect VM via MAC address
        
        Returns:
            True if VM MAC detected
        """
        try:
            import psutil
            import netifaces
            
            # Common VM MAC prefixes
            vm_mac_prefixes = [
                "00:0C:29",  # VMware
                "00:1C:42",  # Parallels
                "00:50:56",  # VMware
                "08:00:27",  # VirtualBox
                "00:05:69",  # VMware
                "00:0F:4B",  # VirtualIron
                "00:1D:09",  # VMware
                "00:50:00",  # VMware
                "52:54:00",  # QEMU
            ]
            
            for interface in netifaces.interfaces():
                try:
                    mac = netifaces.ifaddresses(interface)[netifaces.AF_LINK][0]['addr']
                    for prefix in vm_mac_prefixes:
                        if mac.startswith(prefix):
                            return True
                except:
                    continue
        except:
            pass
        
        return False
    
    @staticmethod
    def detect_smbios() -> bool:
        """
        Detect VM via SMBIOS/DMI information
        
        Returns:
            True if VM SMBIOS detected
        """
        try:
            if platform.system() == "Windows":
                import wmi
                c = wmi.WMI()
                for item in c.Win32_BIOS():
                    if item.SerialNumber and any(vm in item.SerialNumber for vm in ["VMware", "VirtualBox"]):
                        return True
                for item in c.Win32_BaseBoard():
                    if item.Model and any(vm in item.Model for vm in ["VMware", "VirtualBox"]):
                        return True
        except:
            pass
        
        return False
    
    @staticmethod
    def get_vm_score() -> int:
        """
        Get a weighted VM detection score
        
        Returns:
            Score (0-100, higher = more likely VM)
        """
        checks = [
            ("vmware", VMDetection.detect_vmware(), 20),
            ("virtualbox", VMDetection.detect_virtualbox(), 20),
            ("hyperv", VMDetection.detect_hyperv(), 15),
            ("qemu", VMDetection.detect_qemu(), 15),
            ("xen", VMDetection.detect_xen(), 10),
            ("hardware", VMDetection.detect_hardware(), 15),
            ("mac", VMDetection.detect_mac(), 10),
            ("smbios", VMDetection.detect_smbios(), 15),
        ]
        
        score = sum(weight for _, detected, weight in checks if detected)
        return min(100, score)
