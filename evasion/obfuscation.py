"""
Code Obfuscator — Obfuscate code for evasion
"""

import base64
import zlib
import random
import string
import hashlib
import re
from typing import Dict, List, Optional, Any, Tuple

import sys
import os as _os
sys.path.append(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))


class CodeObfuscator:
    """
    Code obfuscation techniques
    
    Methods:
    - String obfuscation
    - Control flow obfuscation
    - Dead code insertion
    - Variable renaming
    - Junk code insertion
    - PowerShell obfuscation
    - VBA obfuscation
    - C obfuscation
    """
    
    @staticmethod
    def obfuscate_string(text: str, method: str = "xor") -> str:
        """
        Obfuscate a string
        
        Args:
            text: Text to obfuscate
            method: Obfuscation method
            
        Returns:
            Obfuscated string
        """
        if method == "xor":
            key = random.randint(1, 255)
            obfuscated = base64.b64encode(bytes([ord(c) ^ key for c in text])).decode()
            return f"''.join(chr(ord(c) ^ {key}) for c in base64.b64decode('{obfuscated}').decode())"
        elif method == "reverse":
            return f"'{text[::-1]}'[::-1]"
        elif method == "split":
            parts = [text[i:i+2] for i in range(0, len(text), 2)]
            return " + ".join([f"'{p}'" for p in parts])
        elif method == "rot13":
            import codecs
            return f"codecs.decode('{codecs.encode(text, 'rot13')}', 'rot13')"
        else:
            return f"'{text}'"
    
    @staticmethod
    def obfuscate_ps1(script: str, level: int = 3) -> str:
        """
        Obfuscate PowerShell script
        
        Args:
            script: PowerShell script
            level: Obfuscation level (1-5)
            
        Returns:
            Obfuscated script
        """
        # Variable renaming
        var_map = {}
        var_names = [''.join(random.choices(string.ascii_lowercase, k=3)) for _ in range(50)]
        
        def replace_var(match):
            name = match.group(1)
            if name not in var_map:
                var_map[name] = var_names[len(var_map) % len(var_names)]
            return f"${var_map[name]}"
        
        # Find variables
        script = re.sub(r'\$([a-zA-Z_][a-zA-Z0-9_]*)', replace_var, script)
        
        if level >= 2:
            # String splitting
            def split_string(match):
                s = match.group(0)
                if len(s) > 10:
                    parts = [s[i:i+3] for i in range(0, len(s), 3)]
                    return '("' + '"+ "' + '+"'.join(parts) + '")'
                return s
            
            script = re.sub(r'"[^"]*"', split_string, script)
        
        if level >= 3:
            # Add junk code
            junk = """
            $junk%s = @(%s)
            $junk%s = $junk%s | Where-Object { $_ -ne $null }
            """
            for i in range(random.randint(1, 5)):
                junk_code = junk % (
                    random.randint(1000, 9999),
                    ','.join([str(random.randint(1, 1000)) for _ in range(5)]),
                    random.randint(1000, 9999),
                    random.randint(1000, 9999)
                )
                script += "\n" + junk_code
        
        if level >= 4:
            # Base64 encode parts
            import base64
            # Not fully implemented to avoid breaking code
            
        if level >= 5:
            # Compression
            compressed = zlib.compress(script.encode())
            script = f"$([System.Text.Encoding]::UTF8.GetString([System.IO.Compression.DeflateStream]::new([System.IO.MemoryStream]::new([Convert]::FromBase64String('{base64.b64encode(compressed).decode()}')), [System.IO.Compression.CompressionMode]::Decompress)))"
        
        return script
    
    @staticmethod
    def obfuscate_vba(code: str, level: int = 2) -> str:
        """
        Obfuscate VBA code
        
        Args:
            code: VBA code
            level: Obfuscation level
            
        Returns:
            Obfuscated code
        """
        lines = code.split('\n')
        obfuscated = []
        
        for line in lines:
            if line.strip() and not line.strip().startswith("'") and "Sub" not in line and "Function" not in line:
                # Add random comments
                if level >= 2:
                    comment = "' " + ''.join(random.choices(string.ascii_letters + string.digits, k=random.randint(10, 30)))
                    obfuscated.append(line + " " + comment)
                else:
                    obfuscated.append(line)
            else:
                obfuscated.append(line)
        
        # Split strings
        if level >= 2:
            import re
            def split_string(match):
                s = match.group(0)
                if len(s) > 10:
                    parts = [s[i:i+3] for i in range(0, len(s), 3)]
                    return '"' + '" & "'.join(parts) + '"'
                return s
            obfuscated = [re.sub(r'"[^"]*"', split_string, line) for line in obfuscated]
        
        return '\n'.join(obfuscated)
    
    @staticmethod
    def obfuscate_c(code: str, level: int = 3) -> str:
        """
        Obfuscate C code
        
        Args:
            code: C code
            level: Obfuscation level
            
        Returns:
            Obfuscated code
        """
        # Variable renaming
        var_names = [''.join(random.choices(string.ascii_lowercase, k=2)) for _ in range(50)]
        var_map = {}
        
        # Find variable declarations
        def replace_name(match):
            name = match.group(1)
            if name not in var_map and name not in ['int', 'char', 'void', 'return', 'if', 'else', 'while', 'for']:
                var_map[name] = var_names[len(var_map) % len(var_names)]
            return var_map.get(name, name)
        
        # Simple replacement
        for old, new in var_map.items():
            code = code.replace(old, new)
        
        if level >= 2:
            # Add junk code
            junk = """
            void junk_%d() {
                volatile int a = %d;
                volatile int b = %d;
                volatile int c = a ^ b;
                c = c * %d;
                c = c >> %d;
                c = c | %d;
            }
            """
            lines = code.split('\n')
            for i in range(random.randint(2, 5)):
                junk_code = junk % (
                    random.randint(1000, 9999),
                    random.randint(1, 1000),
                    random.randint(1, 1000),
                    random.randint(1, 100),
                    random.randint(1, 8),
                    random.randint(1, 255)
                )
                lines.insert(random.randint(1, len(lines)), junk_code)
            code = '\n'.join(lines)
        
        if level >= 3:
            # String obfuscation
            import re
            def obfuscate_string(match):
                s = match.group(1)
                if len(s) > 10:
                    parts = [f"0x{ord(c):02x}" for c in s]
                    return f"((char[]){{{', '.join(parts)}, 0}})"
                return f'"{s}"'
            
            code = re.sub(r'"([^"]*)"', obfuscate_string, code)
        
        return code
    
    @staticmethod
    def obfuscate_python(code: str, level: int = 3) -> str:
        """
        Obfuscate Python code
        
        Args:
            code: Python code
            level: Obfuscation level
            
        Returns:
            Obfuscated code
        """
        # Variable renaming
        var_names = [''.join(random.choices(string.ascii_lowercase, k=2)) for _ in range(50)]
        var_map = {}
        
        # Find variables
        import re
        def replace_var(match):
            name = match.group(1)
            if name not in var_map and name not in ['def', 'class', 'import', 'from', 'return', 'if', 'else', 'while', 'for', 'try', 'except']:
                var_map[name] = var_names[len(var_map) % len(var_names)]
            return var_map.get(name, name)
        
        code = re.sub(r'\b([a-zA-Z_][a-zA-Z0-9_]*)\b', replace_var, code)
        
        if level >= 2:
            # Remove comments and docstrings
            lines = code.split('\n')
            lines = [line for line in lines if not line.strip().startswith('#')]
            code = '\n'.join(lines)
        
        if level >= 3:
            # Base64 encode strings
            def obfuscate_string(match):
                s = match.group(1)
                if len(s) > 10:
                    return f"__import__('base64').b64decode('{base64.b64encode(s.encode()).decode()}').decode()"
                return f'"{s}"'
            code = re.sub(r'"([^"]*)"', obfuscate_string, code)
        
        return code
    
    @staticmethod
    def generate_random_identifier(length: int = 8) -> str:
        """Generate a random identifier"""
        return ''.join(random.choices(string.ascii_letters, k=length))
    
    @staticmethod
    def create_polymorphic_code(code: str) -> str:
        """
        Create polymorphic code by generating multiple variants
        
        Args:
            code: Original code
            
        Returns:
            Polymorphic code template
        """
        # Create multiple variants of the same code
        variants = []
        for i in range(3):
            variant = CodeObfuscator.obfuscate_c(code, level=random.randint(1, 5))
            variants.append(variant)
        
        # Return a random variant
        return random.choice(variants)
