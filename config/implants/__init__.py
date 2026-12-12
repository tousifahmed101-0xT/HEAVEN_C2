"""
HAVEN ULTIMATE — Implants Configuration
"""

import os
import json
from typing import Dict, List, Optional, Any

CONFIG_PATH = os.path.dirname(os.path.abspath(__file__))


def load_implant_config() -> Dict[str, Any]:
    """Load implant configuration from JSON"""
    config_file = os.path.join(CONFIG_PATH, "implant_config.json")
    if os.path.exists(config_file):
        with open(config_file, 'r') as f:
            return json.load(f)
    return {
        "default_settings": {},
        "build_options": {},
        "persistence": {},
        "evasion": {},
        "post_exploitation": {}
    }


def save_implant_config(config: Dict[str, Any]) -> bool:
    """Save implant configuration to JSON"""
    try:
        config_file = os.path.join(CONFIG_PATH, "implant_config.json")
        with open(config_file, 'w') as f:
            json.dump(config, f, indent=4)
        return True
    except Exception:
        return False


def get_implant_defaults() -> Dict[str, Any]:
    """Get default implant settings"""
    config = load_implant_config()
    return config.get("default_settings", {})


def get_build_options(platform: str) -> Dict[str, Any]:
    """Get build options for a specific platform"""
    config = load_implant_config()
    return config.get("build_options", {}).get(platform, {})


def get_persistence_options() -> Dict[str, Any]:
    """Get persistence options"""
    config = load_implant_config()
    return config.get("persistence", {})


def get_evasion_options() -> Dict[str, Any]:
    """Get evasion options"""
    config = load_implant_config()
    return config.get("evasion", {})


def get_post_exploitation_options() -> Dict[str, Any]:
    """Get post-exploitation options"""
    config = load_implant_config()
    return config.get("post_exploitation", {})


def update_implant_setting(key: str, value: Any) -> bool:
    """Update a specific implant setting"""
    config = load_implant_config()
    config["default_settings"][key] = value
    return save_implant_config(config)


def update_build_options(platform: str, options: Dict[str, Any]) -> bool:
    """Update build options for a platform"""
    config = load_implant_config()
    config.setdefault("build_options", {})[platform] = options
    return save_implant_config(config)
