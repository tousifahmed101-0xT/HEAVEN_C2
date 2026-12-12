"""
REST API — Complete REST API for HAVEN C2
"""

import json
import time
import logging
from typing import Dict, List, Optional, Any
from aiohttp import web
import aiohttp_jinja2

import sys
import os as _os
sys.path.append(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))

from core.server import manager, db, pivot_manager, CONFIG


class RESTAPI:
    """
    Complete REST API for HAVEN C2
    
    Endpoints:
    - GET /api/implants - List all implants
    - POST /api/implants - Register implant
    - GET /api/implants/{id} - Get implant details
    - POST /api/implants/{id}/task - Execute task
    - GET /api/tasks - List tasks
    - GET /api/stats - Get statistics
    - GET /api/credentials - List credentials
    - GET /api/pivots - List pivots
    - GET /api/logs - List logs
    - GET /api/listeners - List listeners
    - GET /api/config - Get config
    - POST /api/config - Update config
    """
    
    def __init__(self):
        self._app = web.Application()
        self._setup_routes()
    
    def _setup_routes(self):
        """Setup API routes"""
        self._app.router.add_get("/api/implants", self.get_implants)
        self._app.router.add_post("/api/implants", self.create_implant)
        self._app.router.add_get("/api/implants/{id}", self.get_implant)
        self._app.router.add_post("/api/implants/{id}/task", self.execute_task)
        self._app.router.add_post("/api/implants/{id}/kill", self.kill_implant)
        self._app.router.add_get("/api/tasks", self.get_tasks)
        self._app.router.add_get("/api/stats", self.get_stats)
        self._app.router.add_get("/api/credentials", self.get_credentials)
        self._app.router.add_get("/api/pivots", self.get_pivots)
        self._app.router.add_get("/api/logs", self.get_logs)
        self._app.router.add_get("/api/listeners", self.get_listeners)
        self._app.router.add_get("/api/config", self.get_config)
        self._app.router.add_post("/api/config", self.update_config)
        self._app.router.add_get("/api/version", self.get_version)
    
    async def get_implants(self, request: web.Request) -> web.Response:
        """GET /api/implants - List all implants"""
        implants = manager.list()
        return web.json_response(implants)
    
    async def create_implant(self, request: web.Request) -> web.Response:
        """POST /api/implants - Register implant"""
        try:
            data = await request.json()
            implant_id = manager.register(data)
            if implant_id:
                return web.json_response({"status": "ok", "id": implant_id})
            return web.json_response({"status": "error", "message": "Failed to register"}, status=400)
        except Exception as e:
            return web.json_response({"status": "error", "message": str(e)}, status=400)
    
    async def get_implant(self, request: web.Request) -> web.Response:
        """GET /api/implants/{id} - Get implant details"""
        implant_id = request.match_info.get("id")
        if not implant_id:
            return web.json_response({"status": "error", "message": "Missing ID"}, status=400)
        
        implant = manager.get(implant_id)
        if implant:
            return web.json_response(implant)
        return web.json_response({"status": "error", "message": "Not found"}, status=404)
    
    async def execute_task(self, request: web.Request) -> web.Response:
        """POST /api/implants/{id}/task - Execute task"""
        implant_id = request.match_info.get("id")
        if not implant_id:
            return web.json_response({"status": "error", "message": "Missing ID"}, status=400)
        
        try:
            data = await request.json()
            command = data.get("command")
            if not command:
                return web.json_response({"status": "error", "message": "Missing command"}, status=400)
            
            task_id = manager.add_task(implant_id, command)
            if task_id:
                return web.json_response({"status": "ok", "task_id": task_id})
            return web.json_response({"status": "error", "message": "Implant not found"}, status=404)
        except Exception as e:
            return web.json_response({"status": "error", "message": str(e)}, status=400)
    
    async def kill_implant(self, request: web.Request) -> web.Response:
        """POST /api/implants/{id}/kill - Kill implant"""
        implant_id = request.match_info.get("id")
        if not implant_id:
            return web.json_response({"status": "error", "message": "Missing ID"}, status=400)
        
        if manager.kill(implant_id):
            return web.json_response({"status": "ok"})
        return web.json_response({"status": "error", "message": "Implant not found"}, status=404)
    
    async def get_tasks(self, request: web.Request) -> web.Response:
        """GET /api/tasks - List tasks"""
        limit = request.query.get("limit", 100)
        try:
            limit = int(limit)
        except ValueError:
            limit = 100
        
        tasks = manager.get_all_tasks(limit)
        return web.json_response(tasks)
    
    async def get_stats(self, request: web.Request) -> web.Response:
        """GET /api/stats - Get statistics"""
        implants = manager.list()
        tasks = manager.get_all_tasks(1000)
        credentials = manager.get_credentials()
        pivots = pivot_manager.list_pivots()
        
        stats = {
            "total_implants": len(implants),
            "active_implants": len([i for i in implants if i.get("status") == "active"]),
            "killed_implants": len([i for i in implants if i.get("status") == "killed"]),
            "lost_implants": len([i for i in implants if i.get("status") == "lost"]),
            "total_tasks": len(tasks),
            "completed_tasks": len([t for t in tasks if t.get("status") == "completed"]),
            "pending_tasks": len([t for t in tasks if t.get("status") == "pending"]),
            "failed_tasks": len([t for t in tasks if t.get("status") == "failed"]),
            "total_credentials": len(credentials),
            "active_pivots": len([p for p in pivots if p.get("status") == "active"]),
            "timestamp": int(time.time())
        }
        return web.json_response(stats)
    
    async def get_credentials(self, request: web.Request) -> web.Response:
        """GET /api/credentials - List credentials"""
        credentials = manager.get_credentials()
        return web.json_response(credentials)
    
    async def get_pivots(self, request: web.Request) -> web.Response:
        """GET /api/pivots - List pivots"""
        pivots = pivot_manager.list_pivots()
        return web.json_response(pivots)
    
    async def get_logs(self, request: web.Request) -> web.Response:
        """GET /api/logs - List logs"""
        limit = request.query.get("limit", 100)
        try:
            limit = int(limit)
        except ValueError:
            limit = 100
        
        logs = manager.get_logs(limit)
        return web.json_response(logs)
    
    async def get_listeners(self, request: web.Request) -> web.Response:
        """GET /api/listeners - List listeners"""
        result = db.query("SELECT name, protocol, host, port, active, profile FROM listeners")
        listeners = [{
            "name": r[0],
            "protocol": r[1],
            "host": r[2],
            "port": r[3],
            "active": bool(r[4]),
            "profile": r[5] if len(r) > 5 else "default"
        } for r in result]
        return web.json_response(listeners)
    
    async def get_config(self, request: web.Request) -> web.Response:
        """GET /api/config - Get config"""
        return web.json_response(CONFIG)
    
    async def update_config(self, request: web.Request) -> web.Response:
        """POST /api/config - Update config"""
        try:
            data = await request.json()
            for key, value in data.items():
                if key in CONFIG:
                    CONFIG[key] = value
            return web.json_response({"status": "ok"})
        except Exception as e:
            return web.json_response({"status": "error", "message": str(e)}, status=400)
    
    async def get_version(self, request: web.Request) -> web.Response:
        """GET /api/version - Get version"""
        return web.json_response({
            "version": "3.0",
            "name": "HAVEN ULTIMATE",
            "build": "2024"
        })
    
    def get_app(self) -> web.Application:
        """Get the aiohttp application"""
        return self._app
