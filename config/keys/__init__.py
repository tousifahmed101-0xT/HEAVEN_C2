"""
HAVEN ULTIMATE — Keys Configuration
"""

import os
import base64
import secrets
from typing import Optional

CONFIG_PATH = os.path.dirname(os.path.abspath(__file__))


def get_encryption_key() -> Optional[bytes]:
    """Get the master encryption key"""
    key_file = os.path.join(CONFIG_PATH, "encryption.key")
    if os.path.exists(key_file):
        with open(key_file, 'r') as f:
            return base64.b64decode(f.read().strip())
    return None


def generate_encryption_key() -> bytes:
    """Generate a new encryption key"""
    key = secrets.token_bytes(32)
    key_file = os.path.join(CONFIG_PATH, "encryption.key")
    with open(key_file, 'w') as f:
        f.write(base64.b64encode(key).decode())
    return key


def get_or_create_encryption_key() -> bytes:
    """Get existing key or create new one"""
    key = get_encryption_key()
    if key is None:
        key = generate_encryption_key()
    return key


def get_encryption_key_path() -> str:
    """Get the encryption key file path"""
    return os.path.join(CONFIG_PATH, "encryption.key")


def key_exists() -> bool:
    """Check if encryption key exists"""
    return os.path.exists(os.path.join(CONFIG_PATH, "encryption.key"))


def rotate_encryption_key() -> bytes:
    """Rotate the encryption key"""
    # Backup old key
    old_key_file = os.path.join(CONFIG_PATH, "encryption.key.old")
    key_file = os.path.join(CONFIG_PATH, "encryption.key")
    
    if os.path.exists(key_file):
        os.rename(key_file, old_key_file)
    
    # Generate new key
    return generate_encryption_key()
