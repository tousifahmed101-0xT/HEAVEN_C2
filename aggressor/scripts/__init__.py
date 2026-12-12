"""
HAVEN ULTIMATE — Aggressor Scripts Package
"""

import os
from typing import List, Dict, Any

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))


def list_scripts() -> List[str]:
    """List all available Aggressor scripts"""
    scripts = []
    for f in os.listdir(SCRIPT_DIR):
        if f.endswith((".aggressor", ".cna", ".cna")):
            scripts.append(f)
    return sorted(scripts)


def load_script(name: str) -> str:
    """Load a script's content"""
    path = os.path.join(SCRIPT_DIR, name)
    if os.path.exists(path):
        with open(path, 'r') as f:
            return f.read()
    return None


def script_exists(name: str) -> bool:
    """Check if a script exists"""
    return os.path.exists(os.path.join(SCRIPT_DIR, name))


def get_script_info(name: str) -> Dict[str, Any]:
    """Get script information from its header"""
    content = load_script(name)
    if not content:
        return {}
    
    info = {"name": name, "description": "", "version": "", "author": ""}
    lines = content.split('\n')
    
    for line in lines[:20]:
        if "Name:" in line and "#" in line:
            info["description"] = line.split("Name:")[1].strip()
        elif "Version:" in line and "#" in line:
            info["version"] = line.split("Version:")[1].strip()
        elif "Author:" in line and "#" in line:
            info["author"] = line.split("Author:")[1].strip()
        elif "Description:" in line and "#" in line:
            info["description"] = line.split("Description:")[1].strip()
    
    return info
