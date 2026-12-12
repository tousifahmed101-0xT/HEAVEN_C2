"""
HAVEN ULTIMATE — Profiles Configuration
"""

import os
import json
from typing import Dict, List, Optional, Any

CONFIG_PATH = os.path.dirname(os.path.abspath(__file__))


def list_profiles() -> List[str]:
    """List all available profile names"""
    profiles = []
    for f in os.listdir(CONFIG_PATH):
        if f.endswith(".profile"):
            profiles.append(f[:-8])  # Remove .profile extension
    return sorted(profiles)


def get_profile_path(name: str) -> str:
    """Get the file path for a profile"""
    return os.path.join(CONFIG_PATH, f"{name}.profile")


def profile_exists(name: str) -> bool:
    """Check if a profile exists"""
    return os.path.exists(get_profile_path(name))


def load_profile(name: str) -> str:
    """Load profile content"""
    path = get_profile_path(name)
    if os.path.exists(path):
        with open(path, 'r') as f:
            return f.read()
    return None


def save_profile(name: str, content: str) -> bool:
    """Save profile content"""
    try:
        path = get_profile_path(name)
        with open(path, 'w') as f:
            f.write(content)
        return True
    except Exception:
        return False


def delete_profile(name: str) -> bool:
    """Delete a profile"""
    try:
        path = get_profile_path(name)
        if os.path.exists(path):
            os.remove(path)
            return True
        return False
    except Exception:
        return False


def get_default_profile_name() -> str:
    """Get the default profile name"""
    return "default"


def get_profile_names_with_default() -> List[str]:
    """Get all profile names with default first"""
    profiles = list_profiles()
    if "default" in profiles:
        profiles.remove("default")
        return ["default"] + profiles
    return profiles


def validate_profile(content: str) -> List[str]:
    """Validate a profile and return errors"""
    errors = []
    lines = content.split('\n')
    
    for i, line in enumerate(lines, 1):
        line = line.strip()
        if not line or line.startswith('#'):
            continue
        
        # Check for unclosed quotes
        if line.count('"') % 2 != 0:
            errors.append(f"Line {i}: Unclosed quote")
        
        # Check for missing semicolon
        if line.endswith(';') or line.endswith('{') or line.endswith('}') or line.endswith('"'):
            pass
        elif line.startswith('set') or line.startswith('header'):
            errors.append(f"Line {i}: Missing semicolon")
        
        # Check for invalid directives
        valid_directives = ['set', 'http-get', 'http-post', 'metadata', 'dns', 'tcp', 'smb', 'header', 'parameter', 'end']
        parts = line.split()
        if parts and parts[0] not in valid_directives and not parts[0].endswith('{') and not parts[0].endswith('}'):
            errors.append(f"Line {i}: Unknown directive '{parts[0]}'")
    
    return errors
