"""
SMB Listener — Named pipe C2 communication
"""

import asyncio
import logging
import time
import json
import os
from typing import Optional, Dict, Any

from core.server import manager, crypto, C2Profile


class SMBListener:
    """SMB listener using named pipes"""
    
    def __init__(
        self,
        name: str,
        host: str = "0.0.0.0",
        port: int = 445,
        pipe_name: str = "haven",
        profile: Optional[C2Profile] = None
    ):
        self.name = name
        self.host = host
        self.port = port
        self.pipe_name = pipe_name
        self.profile = profile or C2Profile()
        self.running = False
        self._task: Optional[asyncio.Task] = None
        
        # Try to load impacket for SMB
        self._impacket_available = False
        try:
            import impacket
            self._impacket_available = True
        except ImportError:
            logging.warning("impacket not installed, SMB listener limited")
    
    async def start(self):
        """Start SMB listener"""
        self.running = True
        
        if not self._impacket_available:
            logging.warning("SMB listener requires impacket: pip install impacket")
            logging.info("[+] SMB listener running in limited mode (requires impacket)")
            # Simulate running
            while self.running:
                await asyncio.sleep(1)
            return
        
        logging.info(f"[+] SMB listener '{self.name}' on {self.host}:{self.port} (pipe: {self.pipe_name})")
        
        # Start SMB server
        self._task = asyncio.create_task(self._smb_server())
    
    async def _smb_server(self):
        """SMB server loop using impacket"""
        try:
            # We'll use a simple TCP server as fallback
            # Full SMB implementation would use impacket's SMB server
            server = await asyncio.start_server(
                self._handle_connection,
                self.host,
                self.port
            )
            
            async with server:
                await server.serve_forever()
                
        except Exception as e:
            logging.error(f"SMB server error: {e}")
    
    async def _handle_connection(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter):
        """Handle SMB connection"""
        try:
            # Read initial data
            data = await reader.read(1024)
            if not data:
                writer.close()
                await writer.wait_closed()
                return
            
            # Parse SMB header (simplified)
            # In production, use impacket to parse SMB properly
            
            # For now, just echo
            writer.write(data)
            await writer.drain()
            
        except Exception as e:
            logging.error(f"SMB connection error: {e}")
        finally:
            writer.close()
            await writer.wait_closed()
    
    async def stop(self):
        """Stop SMB listener"""
        self.running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        logging.info(f"[-] SMB listener '{self.name}' stopped")
    
    def is_running(self) -> bool:
        return self.running
    
    def get_info(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "protocol": "smb",
            "host": self.host,
            "port": self.port,
            "pipe_name": self.pipe_name,
            "running": self.running
        }
