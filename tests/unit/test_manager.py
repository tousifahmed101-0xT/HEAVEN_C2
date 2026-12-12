#!/usr/bin/env python3
"""
Unit Tests — Manager
Tests for ImplantManager, PivotManager, and other managers
"""

import unittest
import os
import sys
import time
import tempfile
from unittest.mock import MagicMock, patch

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from core.server import Database, ImplantManager, PivotManager, TaskPriority


class TestImplantManager(unittest.TestCase):
    """Test ImplantManager operations"""
    
    def setUp(self):
        """Set up test environment"""
        self.db_path = tempfile.mktemp(suffix=".db")
        self.db = Database(self.db_path)
        
        # Patch the global db in manager
        self.manager = ImplantManager()
        self.manager._cache = {}
        self.manager._cache_time = {}
        
        self.test_implant_id = f"test_{int(time.time())}"
        self.test_data = {
            "id": self.test_implant_id,
            "hostname": "test_host",
            "username": "test_user",
            "ip": "192.168.1.100",
            "os": "windows",
            "arch": "x64",
            "pid": 1234,
            "ppid": 5678,
            "version": "3.0",
            "group": "test_group",
            "note": "Test note"
        }
    
    def tearDown(self):
        """Clean up"""
        if os.path.exists(self.db_path):
            os.unlink(self.db_path)
    
    # ─── Registration Tests ────────────────────────────────────
    
    def test_register_new_implant(self):
        """Test registering a new implant"""
        result = self.manager.register(self.test_data)
        self.assertEqual(result, self.test_implant_id)
        
        # Verify in database
        implant = self.manager.get(self.test_implant_id)
        self.assertIsNotNone(implant)
        self.assertEqual(implant["hostname"], "test_host")
        self.assertEqual(implant["username"], "test_user")
        self.assertEqual(implant["ip"], "192.168.1.100")
    
    def test_register_existing_implant(self):
        """Test registering an existing implant (update)"""
        # Register first time
        self.manager.register(self.test_data)
        
        # Update data
        updated_data = self.test_data.copy()
        updated_data["hostname"] = "updated_host"
        updated_data["username"] = "updated_user"
        
        result = self.manager.register(updated_data)
        self.assertEqual(result, self.test_implant_id)
        
        # Verify update
        implant = self.manager.get(self.test_implant_id)
        self.assertEqual(implant["hostname"], "updated_host")
        self.assertEqual(implant["username"], "updated_user")
    
    def test_register_invalid_id(self):
        """Test registering with invalid ID"""
        data = self.test_data.copy()
        data["id"] = None
        
        result = self.manager.register(data)
        self.assertIsNone(result)
    
    # ─── Get Tests ─────────────────────────────────────────────
    
    def test_get_implant(self):
        """Test getting an implant"""
        self.manager.register(self.test_data)
        
        implant = self.manager.get(self.test_implant_id)
        self.assertIsNotNone(implant)
        self.assertEqual(implant["id"], self.test_implant_id)
    
    def test_get_nonexistent_implant(self):
        """Test getting a nonexistent implant"""
        implant = self.manager.get("nonexistent_id")
        self.assertIsNone(implant)
    
    def test_get_caching(self):
        """Test get caching"""
        self.manager.register(self.test_data)
        
        # First get populates cache
        implant1 = self.manager.get(self.test_implant_id)
        
        # Update data directly in database (bypass cache)
        self.db.execute(
            "UPDATE implants SET hostname=? WHERE id=?",
            ("cached_test", self.test_implant_id)
        )
        
        # Second get should return cached value
        implant2 = self.manager.get(self.test_implant_id)
        self.assertEqual(implant1["hostname"], implant2["hostname"])
        
        # Wait for cache to expire (set TTL to 0 for test)
        self.manager._cache_ttl = 0
        implant3 = self.manager.get(self.test_implant_id)
        self.assertEqual(implant3["hostname"], "cached_test")
    
    # ─── List Tests ────────────────────────────────────────────
    
    def test_list_implants(self):
        """Test listing implants"""
        # Register multiple implants
        for i in range(3):
            data = self.test_data.copy()
            data["id"] = f"test_{i}_{int(time.time())}"
            data["hostname"] = f"host_{i}"
            self.manager.register(data)
        
        implants = self.manager.list()
        self.assertGreaterEqual(len(implants), 3)
    
    def test_list_by_status(self):
        """Test listing implants by status"""
        # Register active implant
        self.manager.register(self.test_data)
        
        # Register killed implant
        killed_data = self.test_data.copy()
        killed_data["id"] = f"killed_{int(time.time())}"
        self.manager.register(killed_data)
        self.manager.kill(killed_data["id"])
        
        active = self.manager.list(status="active")
        killed = self.manager.list(status="killed")
        
        self.assertGreaterEqual(len(active), 1)
        self.assertGreaterEqual(len(killed), 1)
    
    # ─── Update Tests ───────────────────────────────────────────
    
    def test_update_last_seen(self):
        """Test updating last seen"""
        self.manager.register(self.test_data)
        
        old_last_seen = self.manager.get(self.test_implant_id)["last_seen"]
        time.sleep(0.1)
        self.manager.update_last_seen(self.test_implant_id)
        new_last_seen = self.manager.get(self.test_implant_id)["last_seen"]
        
        self.assertGreater(new_last_seen, old_last_seen)
    
    def test_set_sleep(self):
        """Test setting sleep interval"""
        self.manager.register(self.test_data)
        self.manager.set_sleep(self.test_implant_id, 120)
        
        implant = self.manager.get(self.test_implant_id)
        self.assertEqual(implant["sleep"], 120)
    
    def test_set_jitter(self):
        """Test setting jitter"""
        self.manager.register(self.test_data)
        self.manager.set_jitter(self.test_implant_id, 50)
        
        implant = self.manager.get(self.test_implant_id)
        self.assertEqual(implant["jitter"], 50)
    
    def test_set_group(self):
        """Test setting group"""
        self.manager.register(self.test_data)
        self.manager.set_group(self.test_implant_id, "production")
        
        implant = self.manager.get(self.test_implant_id)
        self.assertEqual(implant["group"], "production")
    
    def test_kill(self):
        """Test killing an implant"""
        self.manager.register(self.test_data)
        self.manager.kill(self.test_implant_id)
        
        implant = self.manager.get(self.test_implant_id)
        self.assertEqual(implant["status"], "killed")
    
    # ─── Task Tests ─────────────────────────────────────────────
    
    def test_add_task(self):
        """Test adding a task"""
        self.manager.register(self.test_data)
        
        task_id = self.manager.add_task(self.test_implant_id, "whoami")
        self.assertIsNotNone(task_id)
        
        # Verify in database
        result = self.db.query("SELECT command, status FROM tasks WHERE id=?", (task_id,))
        self.assertEqual(result[0][0], "whoami")
        self.assertEqual(result[0][1], "pending")
    
    def test_add_task_to_nonexistent(self):
        """Test adding a task to nonexistent implant"""
        task_id = self.manager.add_task("nonexistent", "whoami")
        self.assertIsNone(task_id)
    
    def test_get_pending_tasks(self):
        """Test getting pending tasks"""
        self.manager.register(self.test_data)
        
        # Add multiple tasks with different priorities
        task1 = self.manager.add_task(self.test_implant_id, "low", priority=TaskPriority.LOW)
        task2 = self.manager.add_task(self.test_implant_id, "high", priority=TaskPriority.HIGH)
        task3 = self.manager.add_task(self.test_implant_id, "normal", priority=TaskPriority.NORMAL)
        
        pending = self.manager.get_pending_tasks(self.test_implant_id)
        
        # Should be sorted by priority (HIGH first)
        self.assertEqual(len(pending), 3)
        self.assertEqual(pending[0]["command"], "high")
        self.assertEqual(pending[1]["command"], "normal")
        self.assertEqual(pending[2]["command"], "low")
    
    def test_complete_task(self):
        """Test completing a task"""
        self.manager.register(self.test_data)
        task_id = self.manager.add_task(self.test_implant_id, "whoami")
        
        self.manager.complete_task(task_id, "test_result")
        
        result = self.db.query("SELECT status, result FROM tasks WHERE id=?", (task_id,))
        self.assertEqual(result[0][0], "completed")
        self.assertEqual(result[0][1], "test_result")
    
    def test_complete_task_with_error(self):
        """Test completing a task with error"""
        self.manager.register(self.test_data)
        task_id = self.manager.add_task(self.test_implant_id, "whoami")
        
        self.manager.complete_task(task_id, "", "Error message")
        
        result = self.db.query("SELECT status, error FROM tasks WHERE id=?", (task_id,))
        self.assertEqual(result[0][0], "failed")
        self.assertEqual(result[0][1], "Error message")
    
    def test_cancel_task(self):
        """Test cancelling a task"""
        self.manager.register(self.test_data)
        task_id = self.manager.add_task(self.test_implant_id, "whoami")
        
        self.manager.cancel_task(task_id)
        
        result = self.db.query("SELECT status FROM tasks WHERE id=?", (task_id,))
        self.assertEqual(result[0][0], "cancelled")
    
    def test_get_tasks(self):
        """Test getting task history"""
        self.manager.register(self.test_data)
        
        for i in range(5):
            task_id = self.manager.add_task(self.test_implant_id, f"cmd_{i}")
            self.manager.complete_task(task_id, f"result_{i}")
        
        tasks = self.manager.get_tasks(self.test_implant_id, 3)
        self.assertEqual(len(tasks), 3)
        self.assertEqual(tasks[0]["command"], "cmd_4")  # Most recent first
    
    # ─── Event Tests ────────────────────────────────────────────
    
    def test_event_hooks(self):
        """Test event hooks"""
        events = []
        
        def hook(event, *args, **kwargs):
            events.append(event)
        
        self.manager.register_event_hook(hook)
        self.manager.register(self.test_data)
        
        self.assertIn("implant_registered", events)
    
    # ─── Credential Tests ──────────────────────────────────────
    
    def test_add_credential(self):
        """Test adding a credential"""
        self.manager.register(self.test_data)
        self.manager.add_credential(
            self.test_implant_id,
            "admin",
            "password123",
            "domain.local",
            "hash123",
            "mimikatz"
        )
        
        creds = self.manager.get_credentials(self.test_implant_id)
        self.assertEqual(len(creds), 1)
        self.assertEqual(creds[0]["username"], "admin")
        self.assertEqual(creds[0]["password"], "password123")
    
    def test_get_credentials_all(self):
        """Test getting all credentials"""
        self.manager.register(self.test_data)
        
        for i in range(3):
            self.manager.add_credential(
                self.test_implant_id,
                f"user_{i}",
                f"pass_{i}",
                "domain.local",
                f"hash_{i}",
                "mimikatz"
            )
        
        creds = self.manager.get_credentials()
        self.assertGreaterEqual(len(creds), 3)
    
    # ─── Log Tests ──────────────────────────────────────────────
    
    def test_log(self):
        """Test logging"""
        self.manager.log("INFO", "test", "Test log message")
        
        logs = self.manager.get_logs()
        self.assertGreaterEqual(len(logs), 1)
        self.assertEqual(logs[0]["level"], "INFO")
        self.assertEqual(logs[0]["source"], "test")


class TestPivotManager(unittest.TestCase):
    """Test PivotManager operations"""
    
    def setUp(self):
        """Set up test environment"""
        self.db_path = tempfile.mktemp(suffix=".db")
        self.db = Database(self.db_path)
        self.manager = PivotManager()
        self.test_implant_id = f"test_{int(time.time())}"
    
    def tearDown(self):
        """Clean up"""
        if os.path.exists(self.db_path):
            os.unlink(self.db_path)
    
    def test_create_socks(self):
        """Test creating SOCKS proxy"""
        result = self.manager.create_socks(self.test_implant_id, 1080)
        self.assertTrue(result)
        
        pivots = self.manager.list_pivots()
        self.assertGreaterEqual(len(pivots), 1)
        self.assertEqual(pivots[0]["type"], "socks")
        self.assertEqual(pivots[0]["local_port"], 1080)
    
    def test_create_portfwd(self):
        """Test creating port forward"""
        result = self.manager.create_portfwd(self.test_implant_id, 8080, "10.0.0.2", 80)
        self.assertTrue(result)
        
        pivots = self.manager.list_pivots()
        self.assertGreaterEqual(len(pivots), 1)
        self.assertEqual(pivots[0]["type"], "portfwd")
        self.assertEqual(pivots[0]["local_port"], 8080)
        self.assertEqual(pivots[0]["remote_host"], "10.0.0.2")
        self.assertEqual(pivots[0]["remote_port"], 80)
    
    def test_create_reverse(self):
        """Test creating reverse pivot"""
        result = self.manager.create_reverse_pivot(self.test_implant_id, "10.0.0.3", 4444)
        self.assertTrue(result)
        
        pivots = self.manager.list_pivots()
        self.assertGreaterEqual(len(pivots), 1)
        self.assertEqual(pivots[0]["type"], "reverse")
        self.assertEqual(pivots[0]["remote_host"], "10.0.0.3")
        self.assertEqual(pivots[0]["remote_port"], 4444)
    
    def test_list_pivots(self):
        """Test listing pivots"""
        self.manager.create_socks(self.test_implant_id, 1080)
        self.manager.create_portfwd(self.test_implant_id, 8080, "10.0.0.2", 80)
        
        all_pivots = self.manager.list_pivots()
        implant_pivots = self.manager.list_pivots(self.test_implant_id)
        
        self.assertEqual(len(all_pivots), len(implant_pivots))
        self.assertEqual(len(implant_pivots), 2)
    
    def test_stop_pivot(self):
        """Test stopping a pivot"""
        self.manager.create_socks(self.test_implant_id, 1080)
        
        pivots = self.manager.list_pivots()
        pivot_id = pivots[0]["id"]
        
        self.manager.stop_pivot(pivot_id)
        
        pivots = self.manager.list_pivots()
        self.assertEqual(pivots[0]["status"], "stopped")


if __name__ == "__main__":
    unittest.main()
