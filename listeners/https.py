"""
HTTPS Listener — Encrypted C2 with SSL/TLS
"""

import os
import ssl
import logging
from typing import Optional

from .http import HTTPListener
from core.server import C2Profile


class HTTPSListener(HTTPListener):
    """HTTPS listener with SSL/TLS encryption"""
    
    def __init__(
        self,
        name: str,
        host: str = "0.0.0.0",
        port: int = 443,
        profile: Optional[C2Profile] = None,
        uri: str = "/beacon/",
        cert_file: Optional[str] = None,
        key_file: Optional[str] = None,
        cert_rotation: bool = False
    ):
        super().__init__(name, host, port, profile, uri)
        self.cert_file = cert_file or "config/certificates/server.crt"
        self.key_file = key_file or "config/certificates/server.key"
        self.cert_rotation = cert_rotation
        self._cert_expiry = None
    
    async def start(self):
        """Start HTTPS listener with SSL"""
        self.running = True
        
        # Ensure certificate exists
        self._ensure_certificate()
        
        # Build app
        app = web.Application()
        app.router.add_route("*", f"{self.uri}{{tail:.*}}", self._handle_request)
        app.router.add_get(f"{self.uri}stager", self._handle_stager)
        
        self._runner = web.AppRunner(app)
        await self._runner.setup()
        
        # SSL context
        ssl_context = ssl.create_default_context(ssl.Purpose.CLIENT_AUTH)
        if os.path.exists(self.cert_file) and os.path.exists(self.key_file):
            ssl_context.load_cert_chain(self.cert_file, self.key_file)
        else:
            self._generate_self_signed()
            ssl_context.load_cert_chain(self.cert_file, self.key_file)
        
        # SSL options for compatibility
        ssl_context.options |= ssl.OP_NO_SSLv2
        ssl_context.options |= ssl.OP_NO_SSLv3
        ssl_context.options |= ssl.OP_NO_TLSv1
        ssl_context.options |= ssl.OP_NO_TLSv1_1
        
        self._site = web.TCPSite(
            self._runner,
            self.host,
            self.port,
            ssl_context=ssl_context
        )
        await self._site.start()
        
        logging.info(f"[+] HTTPS listener '{self.name}' on {self.host}:{self.port}")
    
    def _ensure_certificate(self):
        """Ensure certificate exists"""
        os.makedirs(os.path.dirname(self.cert_file), exist_ok=True)
        
        if not os.path.exists(self.cert_file) or not os.path.exists(self.key_file):
            self._generate_self_signed()
    
    def _generate_self_signed(self):
        """Generate self-signed certificate"""
        try:
            import subprocess
            logging.info("[*] Generating self-signed certificate...")
            
            subprocess.run([
                "openssl", "req", "-x509", "-newkey", "rsa:2048",
                "-keyout", self.key_file,
                "-out", self.cert_file,
                "-days", "365", "-nodes",
                "-subj", "/C=US/ST=CA/L=SF/O=HAVEN/CN=haven.local"
            ], capture_output=True, check=False)
            
            logging.info("[+] Self-signed certificate generated")
        except Exception as e:
            logging.warning(f"Could not generate certificate: {e}")
            # Create empty files as fallback
            open(self.cert_file, 'w').close()
            open(self.key_file, 'w').close()
    
    def get_info(self) -> dict:
        """Get listener information"""
        info = super().get_info()
        info["protocol"] = "https"
        info["cert_file"] = self.cert_file
        info["cert_rotation"] = self.cert_rotation
        return info
