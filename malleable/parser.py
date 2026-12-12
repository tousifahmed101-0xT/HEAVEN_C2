"""
Malleable C2 Parser — Parse and validate Malleable C2 profiles
Supports full Malleable C2 syntax with validation and error reporting
"""

import re
import os
import json
import logging
from typing import Dict, List, Any, Optional, Tuple, Union
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path

import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class DirectiveType(Enum):
    """Malleable C2 directive types"""
    SET = "set"
    HTTP_GET = "http-get"
    HTTP_POST = "http-post"
    HTTPS = "https"
    DNS = "dns"
    TCP = "tcp"
    SMB = "smb"
    METADATA = "metadata"
    HEADER = "header"
    PARAMETER = "parameter"
    URI = "uri"
    USER_AGENT = "user_agent"
    SLEEP = "sleep"
    JITTER = "jitter"
    ENCRYPTION = "encryption"
    ENCRYPTION_KEY = "encryption_key"
    BASE64 = "base64"
    XOR = "xor"
    PREPEND = "prepend"
    APPEND = "append"
    CUSTOM = "custom"
    BLOCK = "block"
    END = "end"


@dataclass
class Profile:
    """Complete Malleable C2 profile"""
    name: str = "default"
    version: str = "3.0"
    
    # HTTP settings
    http_get_uri: str = "/beacon/"
    http_post_uri: str = "/beacon/"
    http_methods: List[str] = field(default_factory=lambda: ["GET", "POST"])
    
    # Headers
    headers: Dict[str, str] = field(default_factory=lambda: {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.5",
        "Accept-Encoding": "gzip, deflate, br",
        "Connection": "keep-alive"
    })
    
    # Parameters
    parameters: Dict[str, str] = field(default_factory=dict)
    
    # Sleep settings
    sleep: int = 60
    jitter: int = 30
    
    # Encryption
    encryption: str = "aes"
    encryption_key: Optional[str] = None
    xor_key: int = 0xAA
    base64_url_safe: bool = False
    
    # Metadata transformations
    prepend: str = ""
    append: str = ""
    mask: int = 0
    
    # DNS settings
    dns_domain: str = "haven.local"
    dns_subdomain: str = "c2"
    dns_record_types: List[str] = field(default_factory=lambda: ["TXT", "A", "AAAA"])
    
    # TCP settings
    tcp_port: int = 4444
    
    # SMB settings
    smb_pipe: str = "haven"
    
    # Custom settings
    custom: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "name": self.name,
            "version": self.version,
            "http_get_uri": self.http_get_uri,
            "http_post_uri": self.http_post_uri,
            "http_methods": self.http_methods,
            "headers": self.headers,
            "parameters": self.parameters,
            "sleep": self.sleep,
            "jitter": self.jitter,
            "encryption": self.encryption,
            "encryption_key": self.encryption_key,
            "xor_key": self.xor_key,
            "base64_url_safe": self.base64_url_safe,
            "prepend": self.prepend,
            "append": self.append,
            "mask": self.mask,
            "dns_domain": self.dns_domain,
            "dns_subdomain": self.dns_subdomain,
            "dns_record_types": self.dns_record_types,
            "tcp_port": self.tcp_port,
            "smb_pipe": self.smb_pipe,
            "custom": self.custom
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Profile":
        """Create from dictionary"""
        return cls(
            name=data.get("name", "default"),
            version=data.get("version", "3.0"),
            http_get_uri=data.get("http_get_uri", "/beacon/"),
            http_post_uri=data.get("http_post_uri", "/beacon/"),
            http_methods=data.get("http_methods", ["GET", "POST"]),
            headers=data.get("headers", {}),
            parameters=data.get("parameters", {}),
            sleep=data.get("sleep", 60),
            jitter=data.get("jitter", 30),
            encryption=data.get("encryption", "aes"),
            encryption_key=data.get("encryption_key"),
            xor_key=data.get("xor_key", 0xAA),
            base64_url_safe=data.get("base64_url_safe", False),
            prepend=data.get("prepend", ""),
            append=data.get("append", ""),
            mask=data.get("mask", 0),
            dns_domain=data.get("dns_domain", "haven.local"),
            dns_subdomain=data.get("dns_subdomain", "c2"),
            dns_record_types=data.get("dns_record_types", ["TXT", "A", "AAAA"]),
            tcp_port=data.get("tcp_port", 4444),
            smb_pipe=data.get("smb_pipe", "haven"),
            custom=data.get("custom", {})
        )


class MalleableParser:
    """
    Parse Malleable C2 profiles with full syntax support
    
    Supports:
    - `set` directives
    - `http-get` and `http-post` blocks
    - `header` and `parameter` definitions
    - `metadata` transformations
    - Nested blocks
    - Comments and multi-line
    """
    
    def __init__(self):
        self._tokens: List[str] = []
        self._pos: int = 0
        self._current_line: int = 1
        self._errors: List[str] = []
        self._warnings: List[str] = []
    
    def parse(self, content: str) -> Profile:
        """
        Parse Malleable C2 profile content
        
        Args:
            content: Profile content string
            
        Returns:
            Profile object
            
        Raises:
            ValueError: On parse errors
        """
        self._tokens = self._tokenize(content)
        self._pos = 0
        self._errors = []
        self._warnings = []
        
        profile = Profile()
        
        while self._pos < len(self._tokens):
            token = self._peek()
            
            if token == "set":
                self._parse_set(profile)
            elif token == "http-get":
                self._parse_http_block(profile, "get")
            elif token == "http-post":
                self._parse_http_block(profile, "post")
            elif token == "metadata":
                self._parse_metadata(profile)
            elif token == "dns":
                self._parse_dns(profile)
            elif token == "tcp":
                self._parse_tcp(profile)
            elif token == "smb":
                self._parse_smb(profile)
            elif token == "block":
                self._parse_block(profile)
            elif token == "end":
                self._advance()
            elif token.startswith("#"):
                self._advance()
            else:
                self._error(f"Unexpected token: {token}")
                self._advance()
        
        return profile
    
    def parse_file(self, path: str) -> Profile:
        """Parse a Malleable C2 profile file"""
        if not os.path.exists(path):
            raise FileNotFoundError(f"Profile not found: {path}")
        
        with open(path, 'r') as f:
            content = f.read()
        
        return self.parse(content)
    
    def _tokenize(self, content: str) -> List[str]:
        """Tokenize profile content"""
        # Remove comments
        content = re.sub(r'#.*$', '', content, flags=re.MULTILINE)
        
        # Split into tokens
        tokens = []
        current = ""
        in_string = False
        escape = False
        
        for char in content:
            if escape:
                current += char
                escape = False
                continue
            
            if char == '\\':
                escape = True
                continue
            
            if char == '"':
                in_string = not in_string
                current += char
                continue
            
            if in_string:
                current += char
                continue
            
            if char in ';{}()[]':
                if current.strip():
                    tokens.append(current.strip())
                tokens.append(char)
                current = ""
                continue
            
            if char.isspace():
                if current.strip():
                    tokens.append(current.strip())
                current = ""
                continue
            
            current += char
        
        if current.strip():
            tokens.append(current.strip())
        
        return tokens
    
    def _peek(self, offset: int = 0) -> str:
        """Peek at next token"""
        idx = self._pos + offset
        if idx < len(self._tokens):
            return self._tokens[idx]
        return ""
    
    def _advance(self) -> str:
        """Advance to next token"""
        if self._pos < len(self._tokens):
            token = self._tokens[self._pos]
            self._pos += 1
            return token
        return ""
    
    def _expect(self, expected: str) -> bool:
        """Expect a specific token"""
        if self._peek() == expected:
            self._advance()
            return True
        return False
    
    def _expect_any(self, *expected: str) -> Optional[str]:
        """Expect any of the given tokens"""
        for exp in expected:
            if self._peek() == exp:
                self._advance()
                return exp
        return None
    
    def _parse_set(self, profile: Profile):
        """Parse a set directive"""
        self._advance()  # consume 'set'
        
        key = self._advance()
        if not key:
            self._error("Expected key after 'set'")
            return
        
        # Skip '=' if present
        if self._peek() == '=':
            self._advance()
        
        # Parse value (could be quoted string or bare value)
        value = self._parse_value()
        
        # Special handling for certain keys
        self._apply_set(profile, key, value)
    
    def _parse_value(self) -> Any:
        """Parse a value (string, number, boolean, list)"""
        token = self._peek()
        
        if token is None:
            return None
        
        # String with quotes
        if token.startswith('"') and token.endswith('"'):
            self._advance()
            return token[1:-1]
        
        # Number
        if token.isdigit():
            self._advance()
            return int(token)
        
        # Boolean
        if token.lower() in ("true", "false"):
            self._advance()
            return token.lower() == "true"
        
        # List (JSON-like)
        if token == '[':
            return self._parse_list()
        
        # Object (JSON-like)
        if token == '{':
            return self._parse_object()
        
        # Bare string
        self._advance()
        return token
    
    def _parse_list(self) -> List[Any]:
        """Parse a list value"""
        self._advance()  # consume '['
        items = []
        
        while self._peek() != ']':
            value = self._parse_value()
            if value is not None:
                items.append(value)
            
            # Skip commas
            if self._peek() == ',':
                self._advance()
        
        self._advance()  # consume ']'
        return items
    
    def _parse_object(self) -> Dict[str, Any]:
        """Parse an object value"""
        self._advance()  # consume '{'
        obj = {}
        
        while self._peek() != '}':
            key = self._parse_value()
            if key is None:
                break
            
            # Skip colon
            if self._peek() == ':':
                self._advance()
            
            value = self._parse_value()
            obj[str(key)] = value
            
            # Skip commas
            if self._peek() == ',':
                self._advance()
        
        self._advance()  # consume '}'
        return obj
    
    def _apply_set(self, profile: Profile, key: str, value: Any):
        """Apply a set directive to the profile"""
        key = key.lower()
        
        # Simple keys
        if key == "sleep":
            profile.sleep = int(value)
        elif key == "jitter":
            profile.jitter = int(value)
        elif key == "encryption":
            profile.encryption = str(value).lower()
        elif key == "encryption_key":
            profile.encryption_key = str(value)
        elif key == "xor_key":
            profile.xor_key = int(value, 16) if isinstance(value, str) and value.startswith("0x") else int(value)
        elif key == "base64_url_safe":
            profile.base64_url_safe = bool(value)
        elif key == "http_get_uri":
            profile.http_get_uri = str(value)
        elif key == "http_post_uri":
            profile.http_post_uri = str(value)
        elif key == "prepend":
            profile.prepend = str(value)
        elif key == "append":
            profile.append = str(value)
        elif key == "mask":
            profile.mask = int(value)
        elif key == "dns_domain":
            profile.dns_domain = str(value)
        elif key == "dns_subdomain":
            profile.dns_subdomain = str(value)
        elif key == "tcp_port":
            profile.tcp_port = int(value)
        elif key == "smb_pipe":
            profile.smb_pipe = str(value)
        elif key == "user_agent":
            profile.headers["User-Agent"] = str(value)
        elif key.startswith("header_"):
            header_name = key[7:]
            profile.headers[header_name] = str(value)
        elif key.startswith("param_"):
            param_name = key[6:]
            profile.parameters[param_name] = str(value)
        else:
            # Custom key
            profile.custom[key] = value
            self._warn(f"Unknown key '{key}', stored in custom")
    
    def _parse_http_block(self, profile: Profile, block_type: str):
        """Parse an HTTP block (http-get or http-post)"""
        self._advance()  # consume 'http-get' or 'http-post'
        
        # Expect opening brace or semicolon
        if self._expect(';'):
            return
        
        if not self._expect('{'):
            self._error("Expected '{' after http block")
            return
        
        while not self._expect('}') and self._pos < len(self._tokens):
            token = self._peek()
            
            if token == "uri":
                self._advance()
                uri = self._parse_value()
                if block_type == "get":
                    profile.http_get_uri = str(uri)
                else:
                    profile.http_post_uri = str(uri)
            
            elif token == "header":
                self._advance()
                name = self._parse_value()
                value = self._parse_value()
                if name and value:
                    profile.headers[str(name)] = str(value)
            
            elif token == "parameter":
                self._advance()
                name = self._parse_value()
                value = self._parse_value()
                if name and value:
                    profile.parameters[str(name)] = str(value)
            
            elif token == "method":
                self._advance()
                methods = self._parse_value()
                if isinstance(methods, list):
                    profile.http_methods = [str(m).upper() for m in methods]
                else:
                    profile.http_methods = [str(methods).upper()]
            
            elif token == "end":
                self._advance()
                break
            
            else:
                self._warn(f"Unknown token in HTTP block: {token}")
                self._advance()
    
    def _parse_metadata(self, profile: Profile):
        """Parse metadata transformation block"""
        self._advance()  # consume 'metadata'
        
        if self._expect(';'):
            return
        
        if not self._expect('{'):
            self._error("Expected '{' after metadata")
            return
        
        while not self._expect('}') and self._pos < len(self._tokens):
            token = self._peek()
            
            if token == "prepend":
                self._advance()
                profile.prepend = str(self._parse_value())
            elif token == "append":
                self._advance()
                profile.append = str(self._parse_value())
            elif token == "mask":
                self._advance()
                profile.mask = int(self._parse_value())
            elif token == "xor":
                self._advance()
                profile.xor_key = int(self._parse_value(), 16) if isinstance(self._peek(), str) and self._peek().startswith("0x") else int(self._parse_value())
            elif token == "base64":
                self._advance()
                profile.base64_url_safe = bool(self._parse_value())
            elif token == "custom":
                self._advance()
                name = self._parse_value()
                value = self._parse_value()
                if name:
                    profile.custom[f"metadata_{name}"] = value
            else:
                self._warn(f"Unknown token in metadata: {token}")
                self._advance()
    
    def _parse_dns(self, profile: Profile):
        """Parse DNS configuration block"""
        self._advance()  # consume 'dns'
        
        if self._expect(';'):
            return
        
        if not self._expect('{'):
            self._error("Expected '{' after dns")
            return
        
        while not self._expect('}') and self._pos < len(self._tokens):
            token = self._peek()
            
            if token == "domain":
                self._advance()
                profile.dns_domain = str(self._parse_value())
            elif token == "subdomain":
                self._advance()
                profile.dns_subdomain = str(self._parse_value())
            elif token == "record_types":
                self._advance()
                types = self._parse_value()
                if isinstance(types, list):
                    profile.dns_record_types = [str(t).upper() for t in types]
                else:
                    profile.dns_record_types = [str(types).upper()]
            else:
                self._warn(f"Unknown token in DNS: {token}")
                self._advance()
    
    def _parse_tcp(self, profile: Profile):
        """Parse TCP configuration block"""
        self._advance()  # consume 'tcp'
        
        if self._expect(';'):
            return
        
        if not self._expect('{'):
            self._error("Expected '{' after tcp")
            return
        
        while not self._expect('}') and self._pos < len(self._tokens):
            token = self._peek()
            
            if token == "port":
                self._advance()
                profile.tcp_port = int(self._parse_value())
            else:
                self._warn(f"Unknown token in TCP: {token}")
                self._advance()
    
    def _parse_smb(self, profile: Profile):
        """Parse SMB configuration block"""
        self._advance()  # consume 'smb'
        
        if self._expect(';'):
            return
        
        if not self._expect('{'):
            self._error("Expected '{' after smb")
            return
        
        while not self._expect('}') and self._pos < len(self._tokens):
            token = self._peek()
            
            if token == "pipe":
                self._advance()
                profile.smb_pipe = str(self._parse_value())
            else:
                self._warn(f"Unknown token in SMB: {token}")
                self._advance()
    
    def _parse_block(self, profile: Profile):
        """Parse a generic block"""
        self._advance()  # consume 'block'
        name = self._parse_value()
        
        if not self._expect('{'):
            self._error(f"Expected '{{' after block {name}")
            return
        
        # Parse block content
        block_data = {}
        while not self._expect('}') and self._pos < len(self._tokens):
            key = self._advance()
            if key:
                value = self._parse_value()
                block_data[key] = value
        
        # Store in custom
        if name:
            profile.custom[f"block_{name}"] = block_data
    
    def _error(self, message: str):
        """Add an error message"""
        self._errors.append(f"Line {self._current_line}: {message}")
    
    def _warn(self, message: str):
        """Add a warning message"""
        self._warnings.append(f"Line {self._current_line}: {message}")
    
    def get_errors(self) -> List[str]:
        """Get all parse errors"""
        return self._errors
    
    def get_warnings(self) -> List[str]:
        """Get all parse warnings"""
        return self._warnings
    
    def validate(self, profile: Profile) -> bool:
        """Validate a profile after parsing"""
        errors = []
        
        # Check required fields
        if profile.sleep < 1:
            errors.append("sleep must be at least 1 second")
        if profile.sleep > 86400:
            errors.append("sleep cannot exceed 86400 seconds (24 hours)")
        
        if profile.jitter < 0 or profile.jitter > 100:
            errors.append("jitter must be between 0 and 100")
        
        if profile.encryption not in ["aes", "xor", "rc4", "chacha", "none"]:
            errors.append(f"unsupported encryption: {profile.encryption}")
        
        if profile.xor_key < 0 or profile.xor_key > 255:
            errors.append("xor_key must be between 0 and 255")
        
        return len(errors) == 0


# ─── Helper Functions ───

def load_profile(path: str) -> Optional[Profile]:
    """Load a Malleable C2 profile from file"""
    try:
        parser = MalleableParser()
        profile = parser.parse_file(path)
        
        if parser.get_errors():
            for err in parser.get_errors():
                logging.error(f"Profile error: {err}")
            return None
        
        return profile
    except Exception as e:
        logging.error(f"Failed to load profile: {e}")
        return None


def list_profiles(directory: str = "config/profiles") -> List[str]:
    """List available Malleable C2 profiles"""
    profiles = []
    if os.path.exists(directory):
        for f in os.listdir(directory):
            if f.endswith((".profile", ".c2")):
                profiles.append(f[:-8])
    return profiles


def create_default_profile(path: str = "config/profiles/default.profile") -> bool:
    """Create a default Malleable C2 profile"""
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        content = """# HAVEN C2 — Default Profile
set user_agent "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36";
set sleep 60;
set jitter 30;
set encryption "aes";
set xor_key 0xAA;
set base64_url_safe false;
set http_get_uri "/beacon/";
set http_post_uri "/beacon/";

http-get {
    header "Host" "localhost";
    header "Accept" "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8";
    header "Accept-Language" "en-US,en;q=0.5";
    header "Accept-Encoding" "gzip, deflate, br";
    header "Connection" "keep-alive";
    parameter "id" "beacon";
}

http-post {
    header "Host" "localhost";
    header "Content-Type" "application/octet-stream";
    header "Accept" "*/*";
}

metadata {
    prepend "H";
    append "E";
    xor 0xAA;
    base64 false;
}

dns {
    domain "haven.local";
    subdomain "c2";
    record_types ["TXT", "A"];
}

tcp {
    port 4444;
}

smb {
    pipe "haven";
}
"""
        with open(path, 'w') as f:
            f.write(content)
        return True
    except Exception as e:
        logging.error(f"Failed to create default profile: {e}")
        return False
