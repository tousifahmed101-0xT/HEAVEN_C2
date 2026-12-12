#!/usr/bin/env python3
"""
Integration Tests — Listeners
Tests for HTTP, HTTPS, DNS, SMB, TCP, and UDP listeners
"""

import unittest
import os
import sys
import time
import json
import socket
import threading
import tempfile
import asyncio
from unittest.mock import MagicMock, patch

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from core.server import Database, ImplantManager, CryptoEngine, C2Profile
from listeners.http import HTTPListener
from listeners.https import HTTPSListener
from listeners.tcp import TCPListener


class TestHTTPListener(unittest.TestCase):
    """Test HTTP listener"""
    
    def setUp(self):
        """Set up test environment"""
        self.db_path = tempfile.mktemp(suffix=".db")
        self.db = Database(self.db_path)
        self.manager = ImplantManager()
        self.crypto = CryptoEngine()
        self.profile = C2Profile()
        self.listener = HTTPListener("test_http", "127.0.0.1", 0)  # Port 0 = random
        
        self.test_implant_id = f"test_{int(time.time())}"
        self.test_data = {
            "id": self.test_implant_id,
            "hostname": "test_host",
            "username": "test_user",
            "ip": "127.0.0.1",
            "platform": "windows",
            "arch": "x64"
        }
        
        # Register implant
        self.manager.register(self.test_data)
        self.loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self.loop)
    
    def tearDown(self):
        """Clean up"""
        self.loop.close()
        if os.path.exists(self.db_path):
            os.unlink(self.db_path)
    
    def test_listener_start_stop(self):
        """Test starting and stopping listener"""
        try:
            # Start listener
            self.loop.run_until_complete(self.listener.start())
            self.assertTrue(self.listener.running)
            
            # Get port
            port = self.listener._site._port if self.listener._site else 0
            self.assertGreater(port, 0)
            
            # Stop listener
            self.loop.run_until_complete(self.listener.stop())
            self.assertFalse(self.listener.running)
        except Exception as e:
            self.fail(f"Listener start/stop failed: {e}")
    
    def test_listener_info(self):
        """Test getting listener info"""
        info = self.listener.get_info()
        self.assertEqual(info["name"], "test_http")
        self.assertEqual(info["protocol"], "http")
        self.assertEqual(info["host"], "127.0.0.1")
        self.assertFalse(info["running"])
    
    def test_handle_get_request(self):
        """Test handling GET request"""
        # Start listener
        self.loop.run_until_complete(self.listener.start())
        
        # Create a mock request
        mock_request = MagicMock()
        mock_request.path = f"/beacon/{self.test_implant_id}"
        mock_request.method = "GET"
        
        # Handle request
        response = self.loop.run_until_complete(
            self.listener._handle_request(mock_request)
        )
        
        self.assertEqual(response.status, 200)
        self.assertIsNotNone(response.body)
        
        # Stop listener
        self.loop.run_until_complete(self.listener.stop())
    
    def test_handle_post_request(self):
        """Test handling POST request"""
        # Start listener
        self.loop.run_until_complete(self.listener.start())
        
        # Create POST data
        post_data = json.dumps({
            "task_id": 12345,
            "result": "test_result"
        }).encode()
        
        # Create a mock request
        mock_request = MagicMock()
        mock_request.path = f"/beacon/{self.test_implant_id}"
        mock_request.method = "POST"
        
        # Mock read method
        async def mock_read():
            return post_data
        mock_request.read = mock_read
        
        # Handle request
        response = self.loop.run_until_complete(
            self.listener._handle_request(mock_request)
        )
        
        self.assertEqual(response.status, 200)
        
        # Stop listener
        self.loop.run_until_complete(self.listener.stop())
    
    def test_handle_registration(self):
        """Test handling registration request"""
        # Start listener
        self.loop.run_until_complete(self.listener.start())
        
        # Create registration data
        reg_data = json.dumps({
            "register": {
                "id": f"new_{int(time.time())}",
                "hostname": "new_host",
                "username": "new_user",
                "ip": "10.0.0.1",
                "platform": "linux"
            }
        }).encode()
        
        # Create a mock request
        mock_request = MagicMock()
        mock_request.path = f"/beacon/new_{int(time.time())}"
        mock_request.method = "POST"
        
        async def mock_read():
            return reg_data
        mock_request.read = mock_read
        
        # Handle request
        response = self.loop.run_until_complete(
            self.listener._handle_request(mock_request)
        )
        
        self.assertEqual(response.status, 200)
        
        # Stop listener
        self.loop.run_until_complete(self.listener.stop())
    
    def test_handle_invalid_request(self):
        """Test handling invalid request"""
        # Start listener
        self.loop.run_until_complete(self.listener.start())
        
        # Create a mock request without implant ID
        mock_request = MagicMock()
        mock_request.path = "/invalid"
        mock_request.method = "GET"
        
        # Handle request
        response = self.loop.run_until_complete(
            self.listener._handle_request(mock_request)
        )
        
        self.assertEqual(response.status, 404)
        
        # Stop listener
        self.loop.run_until_complete(self.listener.stop())


class TestHTTPSListener(unittest.TestCase):
    """Test HTTPS listener"""
    
    def setUp(self):
        """Set up test environment"""
        self.db_path = tempfile.mktemp(suffix=".db")
        self.db = Database(self.db_path)
        self.manager = ImplantManager()
        self.crypto = CryptoEngine()
        self.profile = C2Profile()
        
        # Use a test certificate
        self.cert_dir = tempfile.mkdtemp()
        self.cert_file = os.path.join(self.cert_dir, "server.crt")
        self.key_file = os.path.join(self.cert_dir, "server.key")
        
        # Generate self-signed cert
        import subprocess
        try:
            subprocess.run([
                "openssl", "req", "-x509", "-newkey", "rsa:2048",
                "-keyout", self.key_file,
                "-out", self.cert_file,
                "-days", "365", "-nodes",
                "-subj", "/C=US/CN=localhost"
            ], capture_output=True, check=False)
        except:
            # If openssl not available, create empty files
            open(self.cert_file, 'w').close()
            open(self.key_file, 'w').close()
        
        self.listener = HTTPSListener(
            "test_https", "127.0.0.1", 0,
            cert_file=self.cert_file,
            key_file=self.key_file
        )
        
        self.test_implant_id = f"test_{int(time.time())}"
        self.test_data = {
            "id": self.test_implant_id,
            "hostname": "test_host",
            "username": "test_user",
            "ip": "127.0.0.1",
            "platform": "windows",
            "arch": "x64"
        }
        
        self.manager.register(self.test_data)
        self.loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self.loop)
    
    def tearDown(self):
        """Clean up"""
        self.loop.close()
        if os.path.exists(self.db_path):
            os.unlink(self.db_path)
        if os.path.exists(self.cert_dir):
            import shutil
            shutil.rmtree(self.cert_dir)
    
    def test_listener_start_stop(self):
        """Test starting and stopping HTTPS listener"""
        try:
            # Start listener
            self.loop.run_until_complete(self.listener.start())
            self.assertTrue(self.listener.running)
            
            # Stop listener
            self.loop.run_until_complete(self.listener.stop())
            self.assertFalse(self.listener.running)
        except Exception as e:
            self.fail(f"HTTPS listener start/stop failed: {e}")
    
    def test_listener_info(self):
        """Test getting HTTPS listener info"""
        info = self.listener.get_info()
        self.assertEqual(info["name"], "test_https")
        self.assertEqual(info["protocol"], "https")
        self.assertEqual(info["host"], "127.0.0.1")
        self.assertEqual(info["cert_file"], self.cert_file)
        self.assertFalse(info["running"])


class TestTCPListener(unittest.TestCase):
    """Test TCP listener"""
    
    def setUp(self):
        """Set up test environment"""
        self.db_path = tempfile.mktemp(suffix=".db")
        self.db = Database(self.db_path)
        self.manager = ImplantManager()
        self.listener = TCPListener("test_tcp", "127.0.0.1", 0)
        
        self.loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self.loop)
    
    def tearDown(self):
        """Clean up"""
        self.loop.close()
        if os.path.exists(self.db_path):
            os.unlink(self.db_path)
    
    def test_listener_start_stop(self):
        """Test starting and stopping TCP listener"""
        try:
            # Start listener
            self.loop.run_until_complete(self.listener.start())
            self.assertTrue(self.listener.running)
            
            # Stop listener
            self.loop.run_until_complete(self.listener.stop())
            self.assertFalse(self.listener.running)
        except Exception as e:
            self.fail(f"TCP listener start/stop failed: {e}")
    
    def test_tcp_connection(self):
        """Test TCP connection"""
        # Start listener
        self.loop.run_until_complete(self.listener.start())
        
        # Get port
        port = self.listener._server._sockets[0].getsockname()[1]
        
        # Connect to listener
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.connect(("127.0.0.1", port))
            
            # Send data
            sock.send(b"test\r\n")
            
            # Receive response (should contain banner)
            response = sock.recv(1024)
            self.assertIsNotNone(response)
            
            sock.close()
        except Exception as e:
            self.fail(f"TCP connection failed: {e}")
        
        # Stop listener
        self.loop.run_until_complete(self.listener.stop())
    
    def test_listener_info(self):
        """Test getting TCP listener info"""
        info = self.listener.get_info()
        self.assertEqual(info["name"], "test_tcp")
        self.assertEqual(info["protocol"], "tcp")
        self.assertEqual(info["host"], "127.0.0.1")
        self.assertFalse(info["running"])


class TestProfileIntegration(unittest.TestCase):
    """Test C2 profile integration with listeners"""
    
    def setUp(self):
        """Set up test environment"""
        self.db_path = tempfile.mktemp(suffix=".db")
        self.db = Database(self.db_path)
        self.manager = ImplantManager()
        self.crypto = CryptoEngine()
        
        # Create a test profile
        self.profile_content = """
set user_agent "TestAgent/1.0";
set sleep 30;
set jitter 10;
set encryption "xor";
set xor_key 0x55;
set base64_url_safe true;
set http_get_uri "/test/";
set http_post_uri "/test/";
set metadata_prepend "T";
set metadata_append "E";
"""
        
        self.profile_dir = tempfile.mkdtemp()
        self.profile_path = os.path.join(self.profile_dir, "test.profile")
        with open(self.profile_path, 'w') as f:
            f.write(self.profile_content)
        
        self.profile = C2Profile(self.profile_path)
        self.listener = HTTPListener("test_profile", "127.0.0.1", 0, self.profile)
        
        self.test_implant_id = f"test_{int(time.time())}"
        self.test_data = {
            "id": self.test_implant_id,
            "hostname": "test_host",
            "username": "test_user",
            "ip": "127.0.0.1",
            "platform": "windows",
            "arch": "x64"
        }
        
        self.manager.register(self.test_data)
        self.loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self.loop)
    
    def tearDown(self):
        """Clean up"""
        self.loop.close()
        if os.path.exists(self.db_path):
            os.unlink(self.db_path)
        if os.path.exists(self.profile_dir):
            import shutil
            shutil.rmtree(self.profile_dir)
    
    def test_profile_loaded(self):
        """Test profile is loaded correctly"""
        profile = self.listener.profile
        
        self.assertEqual(profile.profile.get("user_agent"), "TestAgent/1.0")
        self.assertEqual(profile.profile.get("sleep"), 30)
        self.assertEqual(profile.profile.get("jitter"), 10)
        self.assertEqual(profile.profile.get("encryption"), "xor")
        self.assertEqual(profile.profile.get("xor_key"), 0x55)
        self.assertTrue(profile.profile.get("base64_url_safe"))
        self.assertEqual(profile.profile.get("http_get_uri"), "/test/")
        self.assertEqual(profile.profile.get("http_post_uri"), "/test/")
        self.assertEqual(profile.profile.get("metadata_prepend"), "T")
        self.assertEqual(profile.profile.get("metadata_append"), "E")
    
    def test_profile_transformation(self):
        """Test profile transformations"""
        test_data = b"test_data"
        
        # Transform outbound
        transformed = self.profile.transform(test_data, "outbound")
        self.assertIsNotNone(transformed)
        self.assertNotEqual(transformed, test_data)
        
        # Untransform
        untransformed = self.profile.untransform(transformed)
        self.assertEqual(untransformed, test_data)
    
    def test_profile_headers(self):
        """Test profile headers"""
        headers = self.profile.get_headers()
        self.assertEqual(headers.get("User-Agent"), "TestAgent/1.0")


if __name__ == "__main__":
    unittest.main()
