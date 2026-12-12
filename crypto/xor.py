"""
XOR Engine — XOR encryption with single and multi-byte keys
"""

import os
import base64
import random
from typing import Optional, Union, List

import sys
import os as _os
sys.path.append(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))

from core.server import crypto as core_crypto


class XOREngine:
    """
    XOR encryption engine
    
    Methods:
    - Single-byte XOR
    - Multi-byte XOR
    - Variable key XOR
    - Key generation
    """
    
    def __init__(self, key: Optional[Union[int, bytes]] = None):
        self.key = key or 0xAA
        self._multi_key = None
        
        if isinstance(key, bytes):
            self._multi_key = key
            self.key = key[0] if key else 0xAA
    
    def encrypt(self, data: Union[bytes, str]) -> bytes:
        """
        Encrypt data with XOR
        
        Args:
            data: Data to encrypt
            
        Returns:
            Encrypted data
        """
        if isinstance(data, str):
            data = data.encode()
        
        if self._multi_key and len(self._multi_key) > 1:
            return self._xor_multi(data, self._multi_key)
        else:
            key = self.key if isinstance(self.key, int) else 0xAA
            return self._xor_single(data, key)
    
    def decrypt(self, data: bytes) -> bytes:
        """Decrypt data (XOR is symmetric)"""
        return self.encrypt(data)
    
    @staticmethod
    def _xor_single(data: bytes, key: int) -> bytes:
        """Single-byte XOR"""
        return bytes([b ^ key for b in data])
    
    @staticmethod
    def _xor_multi(data: bytes, key: bytes) -> bytes:
        """Multi-byte XOR"""
        result = bytearray(len(data))
        for i, b in enumerate(data):
            result[i] = b ^ key[i % len(key)]
        return bytes(result)
    
    @staticmethod
    def generate_key(length: int = 1) -> bytes:
        """Generate a random XOR key"""
        if length == 1:
            return bytes([random.randint(1, 255)])
        return os.urandom(length)
    
    @staticmethod
    def generate_key_variable() -> Tuple[bytes, int]:
        """
        Generate a variable-length XOR key
        
        Returns:
            (key, key_length) tuple
        """
        length = random.randint(1, 32)
        key = os.urandom(length)
        return key, length
    
    def encrypt_file(self, input_path: str, output_path: Optional[str] = None) -> str:
        """Encrypt a file with XOR"""
        if output_path is None:
            output_path = input_path + '.xor'
        
        with open(input_path, 'rb') as f:
            data = f.read()
        
        encrypted = self.encrypt(data)
        
        with open(output_path, 'wb') as f:
            f.write(encrypted)
        
        return output_path
    
    def decrypt_file(self, input_path: str, output_path: Optional[str] = None) -> str:
        """Decrypt a file with XOR"""
        if output_path is None:
            output_path = input_path.replace('.xor', '')
        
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
    def brute_force_single(ciphertext: bytes, known_plaintext: bytes = b"\x00") -> List[int]:
        """
        Brute force single-byte XOR key
        
        Args:
            ciphertext: Encrypted data
            known_plaintext: Known plaintext to identify key
            
        Returns:
            List of possible keys
        """
        possible_keys = []
        for key in range(256):
            plaintext = bytes([b ^ key for b in ciphertext])
            if plaintext.startswith(known_plaintext):
                possible_keys.append(key)
        return possible_keys


# ─── Wrapper for core crypto ──────────────────────────────────

def encrypt_xor(data: bytes, key: int = 0xAA) -> bytes:
    """Wrapper for core crypto XOR encryption"""
    return core_crypto.encrypt_xor(data, key)


def decrypt_xor(data: bytes, key: int = 0xAA) -> bytes:
    """Wrapper for core crypto XOR decryption"""
    return core_crypto.decrypt_xor(data, key)
