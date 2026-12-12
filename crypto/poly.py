"""
Polymorphic Engine — Polymorphic encryption with dynamic algorithms
"""

import os
import base64
import random
import hashlib
import json
from typing import Dict, List, Optional, Any, Tuple, Union
from dataclasses import dataclass, field

import sys
import os as _os
sys.path.append(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))

from .aes import AESEngine
from .xor import XOREngine
from .rc4 import RC4Engine
from .chacha import ChaCha20Engine


@dataclass
class PolyConfig:
    """Polymorphic encryption configuration"""
    algorithm: str = "aes"  # aes, xor, rc4, chacha, random
    key_length: int = 32
    iterations: int = 1
    use_compression: bool = True
    use_obfuscation: bool = False


class PolymorphicEngine:
    """
    Polymorphic encryption engine
    
    Methods:
    - Encrypt with random algorithm
    - Multiple encryption layers
    - Dynamic key generation
    - Payload obfuscation
    """
    
    def __init__(self, config: Optional[PolyConfig] = None):
        self.config = config or PolyConfig()
        self._algorithms = ['aes', 'xor', 'rc4', 'chacha']
        self._engines = {
            'aes': AESEngine,
            'xor': XOREngine,
            'rc4': RC4Engine,
            'chacha': ChaCha20Engine
        }
    
    def encrypt(self, data: Union[bytes, str]) -> Tuple[bytes, Dict[str, Any]]:
        """
        Encrypt data with polymorphic encryption
        
        Args:
            data: Data to encrypt
            
        Returns:
            (encrypted_data, metadata) tuple
        """
        if isinstance(data, str):
            data = data.encode()
        
        metadata = {
            "algorithm": self.config.algorithm if self.config.algorithm != "random" else random.choice(self._algorithms),
            "key": None,
            "iterations": self.config.iterations,
            "timestamp": int(time.time())
        }
        
        # Choose algorithm
        if metadata["algorithm"] == "random":
            metadata["algorithm"] = random.choice(self._algorithms)
        
        # Optionally compress
        if self.config.use_compression:
            import zlib
            data = zlib.compress(data)
            metadata["compressed"] = True
        
        # Apply multiple iterations
        encrypted = data
        for i in range(self.config.iterations):
            encrypted, key = self._encrypt_layer(encrypted, metadata["algorithm"])
            if metadata["key"] is None:
                metadata["key"] = key
            else:
                metadata["key"] = self._combine_keys(metadata["key"], key)
        
        # Add metadata
        result = {
            "data": base64.b64encode(encrypted).decode(),
            "metadata": metadata
        }
        
        return json.dumps(result).encode(), metadata
    
    def decrypt(self, data: Union[bytes, str]) -> bytes:
        """
        Decrypt polymorphic data
        
        Args:
            data: Encrypted data (JSON string or bytes)
            
        Returns:
            Decrypted data
        """
        if isinstance(data, bytes):
            data = data.decode()
        
        # Parse JSON
        obj = json.loads(data)
        encrypted = base64.b64decode(obj["data"])
        metadata = obj["metadata"]
        
        # Reverse iterations
        decrypted = encrypted
        for i in range(metadata["iterations"]):
            decrypted = self._decrypt_layer(decrypted, metadata["algorithm"], metadata["key"])
        
        # Decompress if needed
        if metadata.get("compressed"):
            import zlib
            decrypted = zlib.decompress(decrypted)
        
        return decrypted
    
    def _encrypt_layer(self, data: bytes, algorithm: str) -> Tuple[bytes, bytes]:
        """Encrypt a single layer"""
        if algorithm == "aes":
            engine = AESEngine()
            encrypted = engine.encrypt(data)
            return encrypted, engine.key
        elif algorithm == "xor":
            key = XOREngine.generate_key(random.randint(1, 16))
            engine = XOREngine(key)
            encrypted = engine.encrypt(data)
            return encrypted, key
        elif algorithm == "rc4":
            key = os.urandom(16)
            engine = RC4Engine(key)
            encrypted = engine.encrypt(data)
            return encrypted, key
        elif algorithm == "chacha":
            engine = ChaCha20Engine()
            encrypted = engine.encrypt(data)
            return encrypted, engine.key
        else:
            return data, b""
    
    def _decrypt_layer(self, data: bytes, algorithm: str, key: bytes) -> bytes:
        """Decrypt a single layer"""
        if algorithm == "aes":
            engine = AESEngine(key=key)
            return engine.decrypt(data)
        elif algorithm == "xor":
            engine = XOREngine(key)
            return engine.decrypt(data)
        elif algorithm == "rc4":
            engine = RC4Engine(key)
            return engine.decrypt(data)
        elif algorithm == "chacha":
            engine = ChaCha20Engine(key=key)
            return engine.decrypt(data)
        else:
            return data
    
    def _combine_keys(self, key1: bytes, key2: bytes) -> bytes:
        """Combine two keys"""
        combined = hashlib.sha256(key1 + key2).digest()
        return combined
    
    def encrypt_payload(self, payload: bytes) -> str:
        """
        Encrypt a payload with full polymorphic protection
        
        Args:
            payload: Raw payload bytes
            
        Returns:
            Encrypted payload as base64 string
        """
        encrypted, _ = self.encrypt(payload)
        return base64.b64encode(encrypted).decode()
    
    def decrypt_payload(self, encrypted: str) -> bytes:
        """
        Decrypt a polymorphic payload
        
        Args:
            encrypted: Encrypted payload (base64 string)
            
        Returns:
            Decrypted payload
        """
        data = base64.b64decode(encrypted)
        return self.decrypt(data)
    
    @staticmethod
    def generate_random_config() -> PolyConfig:
        """Generate a random polymorphic configuration"""
        return PolyConfig(
            algorithm=random.choice(['aes', 'xor', 'rc4', 'chacha', 'random']),
            key_length=random.choice([16, 24, 32]),
            iterations=random.randint(1, 5),
            use_compression=random.choice([True, False]),
            use_obfuscation=random.choice([True, False])
        )
    
    @staticmethod
    def obfuscate_data(data: bytes) -> bytes:
        """Simple data obfuscation"""
        # This would be more complex in production
        import base64
        import zlib
        # Compress and encode
        compressed = zlib.compress(data)
        encoded = base64.b64encode(compressed)
        # Reverse for obfuscation
        return encoded[::-1]
    
    @staticmethod
    def deobfuscate_data(data: bytes) -> bytes:
        """Deobfuscate data"""
        import base64
        import zlib
        # Reverse obfuscation
        reversed_data = data[::-1]
        decoded = base64.b64decode(reversed_data)
        return zlib.decompress(decoded)
