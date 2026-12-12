"""
Key Derivation — Secure key derivation and management
"""

import os
import base64
import hashlib
import hmac
import secrets
import json
from typing import Optional, Tuple, Dict, Any
from dataclasses import dataclass, field
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.backends import default_backend

import sys
import os as _os
sys.path.append(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))

from core.server import CONFIG


@dataclass
class KeyInfo:
    """Key information storage"""
    id: str = field(default_factory=lambda: secrets.token_hex(16))
    type: str = "aes"  # aes, rc4, chacha, xor
    key: bytes = b""
    salt: bytes = b""
    created: int = field(default_factory=lambda: int(time.time()))
    expires: Optional[int] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


class KeyDerivation:
    """
    Secure key derivation and management
    
    Methods:
    - PBKDF2 key derivation
    - HKDF key derivation
    - Key generation
    - Key storage
    - Key rotation
    """
    
    def __init__(self, master_secret: Optional[bytes] = None):
        self.master_secret = master_secret or os.urandom(32)
        self.backend = default_backend()
    
    @staticmethod
    def pbkdf2(password: str, salt: Optional[bytes] = None,
               length: int = 32, iterations: int = 100000) -> Tuple[bytes, bytes]:
        """
        Derive key using PBKDF2-HMAC-SHA256
        
        Args:
            password: Password string
            salt: Salt (random if not provided)
            length: Key length in bytes
            iterations: Iteration count
            
        Returns:
            (key, salt) tuple
        """
        salt = salt or os.urandom(16)
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=length,
            salt=salt,
            iterations=iterations,
            backend=default_backend()
        )
        key = kdf.derive(password.encode())
        return key, salt
    
    @staticmethod
    def hkdf(ikm: bytes, salt: Optional[bytes] = None,
             info: Optional[bytes] = None, length: int = 32) -> bytes:
        """
        Derive key using HKDF
        
        Args:
            ikm: Input keying material
            salt: Salt (optional)
            info: Context info (optional)
            length: Key length in bytes
            
        Returns:
            Derived key
        """
        salt = salt or b""
        info = info or b""
        
        # Extract
        if salt:
            prk = hmac.new(salt, ikm, hashlib.sha256).digest()
        else:
            prk = hmac.new(b"", ikm, hashlib.sha256).digest()
        
        # Expand
        output = []
        counter = 1
        while len(b''.join(output)) < length:
            if counter == 1:
                T = hmac.new(prk, info + bytes([counter]), hashlib.sha256).digest()
            else:
                T = hmac.new(prk, output[-1] + info + bytes([counter]), hashlib.sha256).digest()
            output.append(T)
            counter += 1
        
        return b''.join(output)[:length]
    
    @staticmethod
    def derive_aes_key(password: str, salt: Optional[bytes] = None) -> Tuple[bytes, bytes]:
        """Derive AES-256 key from password"""
        return KeyDerivation.pbkdf2(password, salt, 32)
    
    @staticmethod
    def derive_chacha_key(password: str, salt: Optional[bytes] = None) -> Tuple[bytes, bytes]:
        """Derive ChaCha20 key from password"""
        return KeyDerivation.pbkdf2(password, salt, 32)
    
    @staticmethod
    def derive_rc4_key(password: str, salt: Optional[bytes] = None) -> Tuple[bytes, bytes]:
        """Derive RC4 key from password"""
        return KeyDerivation.pbkdf2(password, salt, 16)
    
    @staticmethod
    def generate_symmetric_key(algorithm: str = "aes") -> bytes:
        """
        Generate a random symmetric key
        
        Args:
            algorithm: Algorithm name (aes, rc4, chacha)
            
        Returns:
            Random key
        """
        lengths = {
            "aes": 32,
            "rc4": 16,
            "chacha": 32,
            "xor": 16
        }
        length = lengths.get(algorithm, 32)
        return os.urandom(length)
    
    @staticmethod
    def generate_rsa_keypair(key_size: int = 2048) -> Tuple[bytes, bytes]:
        """
        Generate RSA key pair
        
        Args:
            key_size: Key size in bits
            
        Returns:
            (private_key, public_key) tuple
        """
        from cryptography.hazmat.primitives.asymmetric import rsa
        from cryptography.hazmat.primitives import serialization
        
        private_key = rsa.generate_private_key(
            public_exponent=65537,
            key_size=key_size,
            backend=default_backend()
        )
        
        private_bytes = private_key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.NoEncryption()
        )
        
        public_key = private_key.public_key()
        public_bytes = public_key.public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo
        )
        
        return private_bytes, public_bytes
    
    @staticmethod
    def store_key(key_info: KeyInfo, path: str) -> str:
        """
        Store key information to file
        
        Args:
            key_info: Key information
            path: Output file path
            
        Returns:
            File path
        """
        data = {
            "id": key_info.id,
            "type": key_info.type,
            "key": base64.b64encode(key_info.key).decode(),
            "salt": base64.b64encode(key_info.salt).decode(),
            "created": key_info.created,
            "expires": key_info.expires,
            "metadata": key_info.metadata
        }
        
        with open(path, 'w') as f:
            json.dump(data, f, indent=2)
        
        return path
    
    @staticmethod
    def load_key(path: str) -> KeyInfo:
        """
        Load key information from file
        
        Args:
            path: File path
            
        Returns:
            KeyInfo object
        """
        with open(path, 'r') as f:
            data = json.load(f)
        
        return KeyInfo(
            id=data["id"],
            type=data["type"],
            key=base64.b64decode(data["key"]),
            salt=base64.b64decode(data["salt"]),
            created=data["created"],
            expires=data.get("expires"),
            metadata=data.get("metadata", {})
        )
    
    @staticmethod
    def rotate_key(key_info: KeyInfo) -> KeyInfo:
        """
        Rotate a key (generate new one)
        
        Args:
            key_info: Existing key info
            
        Returns:
            New key info
        """
        new_key_info = KeyInfo(
            type=key_info.type,
            key=KeyDerivation.generate_symmetric_key(key_info.type),
            metadata=key_info.metadata.copy()
        )
        new_key_info.metadata["rotated_from"] = key_info.id
        return new_key_info
    
    @staticmethod
    def derive_from_master(master_key: bytes, context: str, length: int = 32) -> bytes:
        """
        Derive a key from a master key using HKDF
        
        Args:
            master_key: Master key
            context: Context string
            length: Key length
            
        Returns:
            Derived key
        """
        return KeyDerivation.hkdf(master_key, info=context.encode(), length=length)
    
    @staticmethod
    def check_strength(key: bytes) -> Dict[str, Any]:
        """
        Check key strength
        
        Args:
            key: Key to check
            
        Returns:
            Strength information
        """
        entropy = len(key) * 8
        strength = "strong"
        if entropy < 128:
            strength = "weak"
        elif entropy < 256:
            strength = "medium"
        
        return {
            "length": len(key),
            "entropy_bits": entropy,
            "strength": strength
        }
