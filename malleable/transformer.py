"""
Data Transformer — Apply Malleable C2 transformations to data
Handles encoding, encryption, and formatting for C2 traffic
"""

import base64
import hashlib
import json
import re
import random
import logging
from typing import Dict, List, Any, Optional, Union, Tuple
from enum import Enum

from .parser import Profile


class TransformDirection(Enum):
    """Direction of data transformation"""
    OUTBOUND = "outbound"      # Server -> Beacon
    INBOUND = "inbound"        # Beacon -> Server


class DataTransformer:
    """
    Apply Malleable C2 transformations to data
    
    Supports:
    - XOR encryption
    - AES encryption
    - Base64 encoding
    - Metadata prepend/append
    - Header injection
    - Parameter injection
    - Custom transformations
    """
    
    def __init__(self, profile: Optional[Profile] = None):
        self.profile = profile
        self._transform_cache: Dict[str, Any] = {}
    
    def set_profile(self, profile: Profile):
        """Set the profile to use for transformations"""
        self.profile = profile
        self._transform_cache.clear()
    
    def transform_outbound(self, data: Union[bytes, str, dict]) -> bytes:
        """
        Transform data for outbound (server to beacon)
        
        Args:
            data: Data to transform
            
        Returns:
            Transformed bytes
        """
        if self.profile is None:
            return data if isinstance(data, bytes) else str(data).encode()
        
        # Convert to bytes if needed
        if isinstance(data, dict):
            data = json.dumps(data).encode()
        elif isinstance(data, str):
            data = data.encode()
        
        result = bytearray(data)
        
        # Apply outbound transformations
        result = self._apply_prepend(result)
        result = self._apply_append(result)
        result = self._apply_encryption(result, direction="outbound")
        result = self._apply_base64(result)
        
        return bytes(result)
    
    def transform_inbound(self, data: bytes) -> Union[bytes, dict, str]:
        """
        Transform inbound data (beacon to server)
        
        Args:
            data: Raw data from beacon
            
        Returns:
            Transformed data (bytes, dict, or string)
        """
        if self.profile is None:
            return data
        
        result = bytearray(data)
        
        # Reverse transformations
        result = self._reverse_base64(result)
        result = self._reverse_encryption(result)
        result = self._reverse_append(result)
        result = self._reverse_prepend(result)
        
        # Try to parse as JSON
        try:
            return json.loads(bytes(result).decode())
        except (json.JSONDecodeError, UnicodeDecodeError):
            try:
                return bytes(result).decode()
            except UnicodeDecodeError:
                return bytes(result)
    
    def _apply_prepend(self, data: bytearray) -> bytearray:
        """Apply metadata prepend"""
        if self.profile and self.profile.prepend:
            return bytearray(self.profile.prepend.encode()) + data
        return data
    
    def _reverse_prepend(self, data: bytearray) -> bytearray:
        """Reverse metadata prepend"""
        if self.profile and self.profile.prepend:
            prepend_bytes = self.profile.prepend.encode()
            if data.startswith(prepend_bytes):
                return data[len(prepend_bytes):]
        return data
    
    def _apply_append(self, data: bytearray) -> bytearray:
        """Apply metadata append"""
        if self.profile and self.profile.append:
            return data + bytearray(self.profile.append.encode())
        return data
    
    def _reverse_append(self, data: bytearray) -> bytearray:
        """Reverse metadata append"""
        if self.profile and self.profile.append:
            append_bytes = self.profile.append.encode()
            if data.endswith(append_bytes):
                return data[:-len(append_bytes)]
        return data
    
    def _apply_encryption(self, data: bytearray, direction: str = "outbound") -> bytearray:
        """Apply encryption"""
        if not self.profile:
            return data
        
        enc = self.profile.encryption.lower()
        
        if enc == "xor":
            key = self.profile.xor_key
            return bytearray([b ^ key for b in data])
        
        elif enc == "aes":
            # AES encryption would be handled by the crypto engine
            # This is a placeholder - actual implementation uses core.server.crypto
            return data
        
        elif enc == "rc4":
            # RC4 encryption placeholder
            return data
        
        elif enc == "chacha":
            # ChaCha20 encryption placeholder
            return data
        
        else:
            return data
    
    def _reverse_encryption(self, data: bytearray) -> bytearray:
        """Reverse encryption"""
        if not self.profile:
            return data
        
        enc = self.profile.encryption.lower()
        
        if enc == "xor":
            key = self.profile.xor_key
            return bytearray([b ^ key for b in data])
        
        elif enc == "aes":
            return data
        
        elif enc == "rc4":
            return data
        
        elif enc == "chacha":
            return data
        
        else:
            return data
    
    def _apply_base64(self, data: bytearray) -> bytearray:
        """Apply Base64 encoding"""
        if self.profile and self.profile.base64_url_safe:
            return bytearray(base64.urlsafe_b64encode(bytes(data)))
        elif self.profile:
            return bytearray(base64.b64encode(bytes(data)))
        return data
    
    def _reverse_base64(self, data: bytearray) -> bytearray:
        """Reverse Base64 encoding"""
        try:
            if self.profile and self.profile.base64_url_safe:
                return bytearray(base64.urlsafe_b64decode(bytes(data)))
            else:
                return bytearray(base64.b64decode(bytes(data)))
        except Exception:
            return data
    
    def inject_headers(self, data: bytes, headers: Dict[str, str]) -> Dict[str, str]:
        """Inject profile headers into headers dict"""
        if self.profile:
            return {**headers, **self.profile.headers}
        return headers
    
    def inject_parameters(self, url: str) -> str:
        """Inject profile parameters into URL"""
        if not self.profile or not self.profile.parameters:
            return url
        
        import urllib.parse
        parsed = urllib.parse.urlparse(url)
        query = dict(urllib.parse.parse_qsl(parsed.query))
        
        # Inject parameters
        query.update(self.profile.parameters)
        
        # Rebuild URL
        new_query = urllib.parse.urlencode(query)
        return urllib.parse.urlunparse((
            parsed.scheme,
            parsed.netloc,
            parsed.path,
            parsed.params,
            new_query,
            parsed.fragment
        ))
    
    def get_uri(self, direction: str = "get") -> str:
        """Get the URI for a direction"""
        if not self.profile:
            return "/beacon/"
        
        if direction.lower() == "get":
            return self.profile.http_get_uri
        else:
            return self.profile.http_post_uri
    
    def get_headers(self) -> Dict[str, str]:
        """Get configured headers"""
        return self.profile.headers if self.profile else {}
    
    def generate_metadata(self, implant_id: str, additional: Optional[dict] = None) -> bytes:
        """
        Generate metadata for beacon check-in
        
        Args:
            implant_id: Beacon ID
            additional: Additional metadata to include
            
        Returns:
            Encoded metadata bytes
        """
        metadata = {
            "id": implant_id,
            "timestamp": int(time.time()),
            "version": self.profile.version if self.profile else "3.0"
        }
        
        if additional:
            metadata.update(additional)
        
        data = json.dumps(metadata).encode()
        return self.transform_outbound(data)
    
    def parse_metadata(self, data: bytes) -> Dict[str, Any]:
        """Parse metadata from beacon"""
        transformed = self.transform_inbound(data)
        if isinstance(transformed, dict):
            return transformed
        try:
            return json.loads(transformed)
        except:
            return {"raw": transformed}
    
    def generate_challenge(self) -> Tuple[bytes, bytes]:
        """
        Generate a challenge-response pair for authentication
        
        Returns:
            (challenge, response) tuple
        """
        # Generate random challenge
        challenge = hashlib.sha256(str(random.random()).encode()).digest()[:16]
        
        # Generate response using profile key
        if self.profile and self.profile.encryption_key:
            response = hashlib.sha256(challenge + self.profile.encryption_key.encode()).digest()
        else:
            response = hashlib.sha256(challenge + b"default_key").digest()
        
        return challenge, response
    
    def verify_challenge(self, challenge: bytes, response: bytes) -> bool:
        """Verify a challenge-response pair"""
        if self.profile and self.profile.encryption_key:
            expected = hashlib.sha256(challenge + self.profile.encryption_key.encode()).digest()
        else:
            expected = hashlib.sha256(challenge + b"default_key").digest()
        return response == expected


# ─── Convenience Functions ───

def apply_transformations(data: bytes, profile: Profile, direction: str = "outbound") -> bytes:
    """Apply Malleable transformations to data"""
    transformer = DataTransformer(profile)
    if direction == "outbound":
        return transformer.transform_outbound(data)
    else:
        return transformer.transform_inbound(data)


def get_profile_headers(profile: Profile) -> Dict[str, str]:
    """Get headers from a profile"""
    return profile.headers if profile else {}


def get_profile_uri(profile: Profile, direction: str = "get") -> str:
    """Get URI from a profile"""
    if direction.lower() == "get":
        return profile.http_get_uri if profile else "/beacon/"
    else:
        return profile.http_post_uri if profile else "/beacon/"
