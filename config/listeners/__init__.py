"""
HAVEN ULTIMATE — Listeners Configuration
"""

import os
import json
from typing import Dict, List, Optional, Any

CONFIG_PATH = os.path.dirname(os.path.abspath(__file__))


def load_listener_config() -> Dict[str, Any]:
    """Load listener configuration from JSON"""
    config_file = os.path.join(CONFIG_PATH, "listener_config.json")
    if os.path.exists(config_file):
        with open(config_file, 'r') as f:
            return json.load(f)
    return {"listeners": []}


def save_listener_config(config: Dict[str, Any]) -> bool:
    """Save listener configuration to JSON"""
    try:
        config_file = os.path.join(CONFIG_PATH, "listener_config.json")
        with open(config_file, 'w') as f:
            json.dump(config, f, indent=4)
        return True
    except Exception:
        return False


def get_listener_config(name: str) -> Optional[Dict[str, Any]]:
    """Get configuration for a specific listener"""
    config = load_listener_config()
    for listener in config.get("listeners", []):
        if listener.get("name") == name:
            return listener
    return None


def update_listener_config(name: str, data: Dict[str, Any]) -> bool:
    """Update configuration for a specific listener"""
    config = load_listener_config()
    for i, listener in enumerate(config.get("listeners", [])):
        if listener.get("name") == name:
            config["listeners"][i] = {**listener, **data}
            return save_listener_config(config)
    
    # If not found, add new
    config.setdefault("listeners", []).append({**data, "name": name})
    return save_listener_config(config)


def delete_listener_config(name: str) -> bool:
    """Delete configuration for a specific listener"""
    config = load_listener_config()
    config["listeners"] = [l for l in config.get("listeners", []) if l.get("name") != name]
    return save_listener_config(config)
