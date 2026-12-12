"""
RC4 Engine — RC4 stream cipher encryption/decryption
"""

import os
import base64
import hashlib
from typing import Optional, Union

import sys
import os as _os
sys.path.append(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))

from core.server import crypto as core_crypto


class RC4Engine:
    """
    RC4 stream cipher engine
    
    Methods:
    - Encrypt with RC4
    - Decrypt with RC4
    - Key scheduling
    - PRGA
    """
    
    def __init__(self, key: Optional[Union[bytes, str]] = None):
        self.key = self._prepare_key(key)
        self._s_box = None
    
    def _prepare_key(self, key: Optional[Union[bytes, str]]) -> bytes:
        """Prepare key as bytes"""
        if key is None:
            return os.urandom(16)
        if isinstance(key, str):
            return key.encode()
        return key
    
    def _ksa(self) -> List[int]:
        """Key Scheduling Algorithm"""
        key_len = len(self.key)
        S = list(range(256))
        j = 0
        for i in range(256):
            j = (j + S[i] + self.key[i % key_len]) % 256
            S[i], S[j] = S[j], S[i]
        return S
    
    def _prga(self, data: bytes) -> bytes:
        """Pseudo-Random Generation Algorithm"""
        S = self._ksa()
        i = 0
        j = 0
        result = bytearray(len(data))
        
        for idx, byte in enumerate(data):
            i = (i + 1) % 256
            j = (j + S[i]) % 256
            S[i], S[j] = S[j], S[i]
            K = S[(S[i] + S[j]) % 256]
            result[idx] = byte ^ K
        
        return bytes(result)
    
    def encrypt(self, data: Union[bytes, str]) -> bytes:
        """
        Encrypt data with RC4
        
        Args:
            data: Data to encrypt
            
        Returns:
            Encrypted data
        """
        if isinstance(data, str):
            data = data.encode()
        return self._prga(data)
    
    def decrypt(self, data: bytes) -> bytes:
        """Decrypt data (RC4 is symmetric)"""
        return self._prga(data)
    
    def encrypt_file(self, input_path: str, output_path: Optional[str] = None) -> str:
        """Encrypt a file with RC4"""
        if output_path is None:
            output_path = input_path + '.rc4'
        
        with open(input_path, 'rb') as f:
            data = f.read()
        
        encrypted = self.encrypt(data)
        
        with open(output_path, 'wb') as f:
            f.write(encrypted)
        
        return output_path
    
    def decrypt_file(self, input_path: str, output_path: Optional[str] = None) -> str:
        """Decrypt a file with RC4"""
        if output_path is None:
            output_path = input_path.replace('.rc4', '')
        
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
    def derive_key(password: str, salt: Optional[bytes] = None) -> bytes:
        """Derive RC4 key from password"""
        salt = salt or os.urandom(16)
        return hashlib.pbkdf2_hmac('sha256', password.encode(), salt, 10000, 16)


# ─── Wrapper for core crypto ──────────────────────────────────

def encrypt_rc4(data: bytes, key: Optional[bytes] = None) -> bytes:
    """Wrapper for core crypto RC4 encryption"""
    return core_crypto.encrypt_rc4(data, key)
