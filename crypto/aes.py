"""
AES Engine — AES-256-CBC encryption/decryption
"""

import os
import base64
import hashlib
from typing import Optional, Tuple, Union
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.backends import default_backend
from cryptography.hazmat.primitives import padding

import sys
import os as _os
sys.path.append(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))

from core.server import crypto as core_crypto


class AESEngine:
    """
    AES-256-CBC encryption engine
    
    Methods:
    - Encrypt with AES-256-CBC
    - Decrypt with AES-256-CBC
    - Generate random key/IV
    - Key derivation from password
    - File encryption/decryption
    """
    
    def __init__(self, key: Optional[bytes] = None, iv: Optional[bytes] = None):
        self.key = key or os.urandom(32)
        self.iv = iv or os.urandom(16)
        self.backend = default_backend()
    
    @classmethod
    def from_password(cls, password: str, salt: Optional[bytes] = None) -> "AESEngine":
        """
        Create AES engine from password using PBKDF2
        
        Args:
            password: Password string
            salt: Salt (random if not provided)
            
        Returns:
            AESEngine instance
        """
        salt = salt or os.urandom(16)
        key = hashlib.pbkdf2_hmac('sha256', password.encode(), salt, 100000, 32)
        return cls(key=key, iv=salt[:16])
    
    def encrypt(self, data: Union[bytes, str]) -> bytes:
        """
        Encrypt data with AES-256-CBC
        
        Args:
            data: Data to encrypt
            
        Returns:
            Encrypted data (IV + ciphertext)
        """
        if isinstance(data, str):
            data = data.encode()
        
        # Pad data
        padder = padding.PKCS7(128).padder()
        padded_data = padder.update(data) + padder.finalize()
        
        # Encrypt
        cipher = Cipher(algorithms.AES(self.key), modes.CBC(self.iv), backend=self.backend)
        encryptor = cipher.encryptor()
        ciphertext = encryptor.update(padded_data) + encryptor.finalize()
        
        # Return IV + ciphertext
        return self.iv + ciphertext
    
    def decrypt(self, data: bytes) -> bytes:
        """
        Decrypt data with AES-256-CBC
        
        Args:
            data: Encrypted data (IV + ciphertext)
            
        Returns:
            Decrypted data
        """
        if len(data) < 16:
            raise ValueError("Data too short")
        
        iv = data[:16]
        ciphertext = data[16:]
        
        cipher = Cipher(algorithms.AES(self.key), modes.CBC(iv), backend=self.backend)
        decryptor = cipher.decryptor()
        padded_data = decryptor.update(ciphertext) + decryptor.finalize()
        
        # Unpad
        unpadder = padding.PKCS7(128).unpadder()
        return unpadder.update(padded_data) + unpadder.finalize()
    
    def encrypt_file(self, input_path: str, output_path: Optional[str] = None) -> str:
        """
        Encrypt a file
        
        Args:
            input_path: Input file path
            output_path: Output file path (optional)
            
        Returns:
            Output file path
        """
        if output_path is None:
            output_path = input_path + '.enc'
        
        with open(input_path, 'rb') as f:
            data = f.read()
        
        encrypted = self.encrypt(data)
        
        with open(output_path, 'wb') as f:
            f.write(encrypted)
        
        return output_path
    
    def decrypt_file(self, input_path: str, output_path: Optional[str] = None) -> str:
        """
        Decrypt a file
        
        Args:
            input_path: Input file path
            output_path: Output file path (optional)
            
        Returns:
            Output file path
        """
        if output_path is None:
            output_path = input_path.replace('.enc', '')
        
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
        """Generate a random AES-256 key"""
        return os.urandom(32)
    
    @staticmethod
    def generate_iv() -> bytes:
        """Generate a random AES IV"""
        return os.urandom(16)


# ─── Wrapper for core crypto ──────────────────────────────────

def encrypt_aes(data: bytes) -> bytes:
    """Wrapper for core crypto AES encryption"""
    return core_crypto.encrypt_aes(data)


def decrypt_aes(data: bytes) -> bytes:
    """Wrapper for core crypto AES decryption"""
    return core_crypto.decrypt_aes(data)
