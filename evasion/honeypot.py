"""
Honeypot Detection — Detect honeypot environments
"""

import os
import socket
import platform
import dns.resolver
from typing import Dict, List, Optional, Any

import sys
import os as _os
sys.path.append(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))


class HoneypotDetection:
    """
    Honeypot detection techniques
    
    Methods:
    - DNS detection
    - Network detection
    - Service detection
    - File detection
    - Time detection
    """
    
    @staticmethod
    def detect_honeypot() -> Dict[str, bool]:
        """
        Run all honeypot detection checks
        
        Returns:
            Dictionary of detection results
        """
        results = {}
        results["dns"] = HoneypotDetection.detect_dns()
        results["network"] = HoneypotDetection.detect_network()
        results["services"] = HoneypotDetection.detect_services()
        results["files"] = HoneypotDetection.detect_files()
        results["time"] = HoneypotDetection.detect_time()
        return results
    
    @staticmethod
    def detect_dns() -> bool:
        """
        Detect honeypot via DNS
        
        Returns:
            True if honeypot DNS detected
        """
        try:
            # Check if DNS resolves known domains
            test_domains = [
                "google.com",
                "microsoft.com",
                "apple.com",
                "amazon.com",
            ]
            
            for domain in test_domains:
                try:
                    dns.resolver.resolve(domain, 'A')
                except:
                    return True
            return False
        except:
            return False
    
    @staticmethod
    def detect_network() -> bool:
        """
        Detect honeypot via network characteristics
        
        Returns:
            True if honeypot network detected
        """
        try:
            # Check for common honeypot IP ranges
            honeypot_ranges = [
                "10.0.0.0/8",
                "172.16.0.0/12",
                "192.168.0.0/16",
                "127.0.0.0/8",
            ]
            
            # Get local IPs
            hostname = socket.gethostname()
            local_ips = socket.gethostbyname_ex(hostname)[2]
            
            import ipaddress
            for local_ip in local_ips:
                ip_obj = ipaddress.ip_address(local_ip)
                for h_range in honeypot_ranges:
                    if ip_obj in ipaddress.ip_network(h_range):
                        return True
        except:
            pass
        
        return False
    
    @staticmethod
    def detect_services() -> bool:
        """
        Detect honeypot via running services
        
        Returns:
            True if honeypot services detected
        """
        honeypot_services = [
            "honeyd", "pot", "cowrie", "dionaea", "glastopf",
            "kippo", "kfsensor", "honeytrap", "honeypot"
        ]
        
        try:
            import psutil
            for proc in psutil.process_iter(['name', 'cmdline']):
                try:
                    name = proc.info['name'].lower()
                    cmdline = ' '.join(proc.info['cmdline'] or []).lower()
                    for hservice in honeypot_services:
                        if hservice in name or hservice in cmdline:
                            return True
                except:
                    continue
        except:
            pass
        
        return False
    
    @staticmethod
    def detect_files() -> bool:
        """
        Detect honeypot via files
        
        Returns:
            True if honeypot files detected
        """
        honeypot_files = [
            "/etc/honeypot",
            "/var/log/honeypot",
            "/usr/share/honeypot",
            "/opt/honeypot",
            "C:\\honeypot",
            "C:\\Program Files\\Honeypot",
            "C:\\Program Files (x86)\\Honeypot",
        ]
        
        for file_path in honeypot_files:
            if os.path.exists(file_path):
                return True
        return False
    
    @staticmethod
    def detect_time() -> bool:
        """
        Detect honeypot via time anomalies
        
        Returns:
            True if time anomaly detected
        """
        try:
            import time
            import requests
            
            # Get current time from NTP or web
            try:
                response = requests.get("http://worldtimeapi.org/api/timezone/Etc/UTC", timeout=5)
                if response.status_code == 200:
                    data = response.json()
                    server_time = data.get("unixtime", 0)
                    local_time = int(time.time())
                    
                    # Check if time difference is large
                    if abs(server_time - local_time) > 3600:
                        return True
            except:
                pass
        except:
            pass
        
        return False
    
    @staticmethod
    def detect_interactive() -> bool:
        """
        Detect if the environment is interactive (honeypots often are not)
        
        Returns:
            True if interactive environment detected
        """
        try:
            import sys
            # Check if stdin is interactive
            if sys.stdin.isatty():
                return True
        except:
            pass
        
        return False
    
    @staticmethod
    def get_honeypot_score() -> int:
        """
        Get a weighted honeypot detection score
        
        Returns:
            Score (0-100, higher = more likely honeypot)
        """
        checks = [
            ("dns", HoneypotDetection.detect_dns(), 25),
            ("network", HoneypotDetection.detect_network(), 20),
            ("services", HoneypotDetection.detect_services(), 20),
            ("files", HoneypotDetection.detect_files(), 15),
            ("time", HoneypotDetection.detect_time(), 10),
            ("interactive", HoneypotDetection.detect_interactive(), 10),
        ]
        
        score = sum(weight for _, detected, weight in checks if detected)
        return min(100, score)
