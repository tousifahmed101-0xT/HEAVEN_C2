"""
HAVEN ULTIMATE — Certificates Configuration
"""

import os
from typing import Optional, Tuple

CONFIG_PATH = os.path.dirname(os.path.abspath(__file__))


def get_certificate_paths(name: str = "server") -> Tuple[Optional[str], Optional[str]]:
    """Get certificate and key file paths"""
    cert_file = os.path.join(CONFIG_PATH, f"{name}.crt")
    key_file = os.path.join(CONFIG_PATH, f"{name}.key")
    
    if os.path.exists(cert_file) and os.path.exists(key_file):
        return cert_file, key_file
    return None, None


def get_certificate_path(name: str = "server") -> Optional[str]:
    """Get certificate file path"""
    cert_file = os.path.join(CONFIG_PATH, f"{name}.crt")
    if os.path.exists(cert_file):
        return cert_file
    return None


def get_key_path(name: str = "server") -> Optional[str]:
    """Get private key file path"""
    key_file = os.path.join(CONFIG_PATH, f"{name}.key")
    if os.path.exists(key_file):
        return key_file
    return None


def certificate_exists(name: str = "server") -> bool:
    """Check if certificate exists"""
    cert_file = os.path.join(CONFIG_PATH, f"{name}.crt")
    key_file = os.path.join(CONFIG_PATH, f"{name}.key")
    return os.path.exists(cert_file) and os.path.exists(key_file)


def get_ca_certificate_path() -> Optional[str]:
    """Get CA certificate path"""
    return get_certificate_path("ca")


def get_ca_key_path() -> Optional[str]:
    """Get CA private key path"""
    return get_key_path("ca")
