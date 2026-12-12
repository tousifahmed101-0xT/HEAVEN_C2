"""
ChaCha20 Engine — ChaCha20 stream cipher encryption/decryption
"""

import os
import base64
import hashlib
from typing import Optional, Union
from cryptography.hazmat.primitives.ciphers.aead import ChaCha20

import sys
import os as _os
sys.path.append(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))

from core.server import crypto as core_crypto


class ChaCha20Engine:
    """
    ChaCha20 stream cipher engine
    
    Methods:
    - Encrypt with ChaCha20
    - Decrypt with ChaCha20
    - Key and nonce generation
    - Associated data (AD) support
    """
    
    def __init__(self, key: Optional[bytes] = None, nonce: Optional[bytes] = None):
        self.key = key or os.urandom(32)
        self.nonce = nonce or os.urandom(12)
    
    @classmethod
    def from_password(cls, password: str, salt: Optional[bytes] = None) -> "ChaCha20Engine":
        """Create ChaCha20 engine from password"""
        salt = salt or os.urandom(16)
        key = hashlib.pbkdf2_hmac('sha256', password.encode(), salt, 100000, 32)
        nonce = salt[:12]
        return cls(key=key, nonce=nonce)
    
    def encrypt(self, data: Union[bytes, str], associated_data: Optional[bytes] = None) -> bytes:
        """
        Encrypt data with ChaCha20
        
        Args:
            data: Data to encrypt
            associated_data: Additional authenticated data
            
        Returns:
            Encrypted data (nonce + ciphertext)
        """
        if isinstance(data, str):
            data = data.encode()
        
        cipher = ChaCha20(self.key, self.nonce)
        ciphertext = cipher.encrypt(self.nonce, data, associated_data or b"")
        
        return self.nonce + ciphertext
    
    def decrypt(self, data: bytes, associated_data: Optional[bytes] = None) -> bytes:
        """
        Decrypt data with ChaCha20
        
        Args:
            data: Encrypted data (nonce + ciphertext)
            associated_data: Additional authenticated data
            
        Returns:
            Decrypted data
        """
        if len(data) < 12:
            raise ValueError("Data too short")
        
        nonce = data[:12]
        ciphertext = data[12:]
        
        cipher = ChaCha20(self.key, nonce)
        return cipher.decrypt(nonce, ciphertext, associated_data or b"")
    
    def encrypt_file(self, input_path: str, output_path: Optional[str] = None) -> str:
        """Encrypt a file with ChaCha20"""
        if output_path is None:
            output_path = input_path + '.chacha'
        
        with open(input_path, 'rb') as f:
            data = f.read()
        
        encrypted = self.encrypt(data)
        
        with open(output_path, 'wb') as f:
            f.write(encrypted)
        
        return output_path
    
    def decrypt_file(self, input_path: str, output_path: Optional[str] = None) -> str:
        """Decrypt a file with ChaCha20"""
        if output_path is None:
            output_path = input_path.replace('.chacha', '')
        
        with open(input_path, 'rb') as f:
            data = f.read()
        
        decrypted = self.decrypt(data)
        
        with open(output_path, 'wb') as f:
            f.write(decrypted)
        
        return output_path
    
    def to_base64(self, data: bytes) -> str:
        """Convert encrypted data to base64"""
        return base64.b64encode(data).decode()
    
    def from_base64(self, data: str) -> bytes:
        """Convert base64 to encrypted data"""
        return base64.b64decode(data)
    
    @staticmethod
    def generate_key() -> bytes:
        """Generate a random ChaCha20 key"""
        return os.urandom(32)
    
    @staticmethod
    def generate_nonce() -> bytes:
        """Generate a random ChaCha20 nonce"""
        return os.urandom(12)


# ─── Wrapper for core crypto ──────────────────────────────────

def encrypt_chacha(data: bytes, key: Optional[bytes] = None) -> bytes:
    """Wrapper for core crypto ChaCha20 encryption"""
    return core_crypto.encrypt_chacha(data, key)
