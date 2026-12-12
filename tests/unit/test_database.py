#!/usr/bin/env python3
"""
Unit Tests — Database
Tests for database operations and queries
"""

import unittest
import os
import sys
import tempfile
import time
import sqlite3

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from core.server import Database, manager


class TestDatabase(unittest.TestCase):
    """Test database operations"""
    
    def setUp(self):
        """Set up test database"""
        self.db_path = tempfile.mktemp(suffix=".db")
        self.db = Database(self.db_path)
        self.test_implant_id = f"test_{int(time.time())}"
        self.test_task_id = None
    
    def tearDown(self):
        """Clean up test database"""
        if os.path.exists(self.db_path):
            os.unlink(self.db_path)
    
    # ─── Table Creation Tests ──────────────────────────────────
    
    def test_tables_created(self):
        """Test all tables are created"""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        tables = c.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
        table_names = [t[0] for t in tables]
        
        expected_tables = [
            'implants', 'tasks', 'listeners', 'credentials',
            'sessions', 'pivots', 'logs', 'files', 'keylogs'
        ]
        
        for table in expected_tables:
            self.assertIn(table, table_names)
        
        conn.close()
    
    def test_indexes_created(self):
        """Test indexes are created"""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        indexes = c.execute("SELECT name FROM sqlite_master WHERE type='index'").fetchall()
        index_names = [i[0] for i in indexes]
        
        expected_indexes = [
            'idx_tasks_implant', 'idx_tasks_status',
            'idx_implants_last', 'idx_credentials_implant'
        ]
        
        for index in expected_indexes:
            self.assertIn(index, index_names)
        
        conn.close()
    
    # ─── Query Tests ────────────────────────────────────────────
    
    def test_query(self):
        """Test database query"""
        # Insert test data
        self.db.execute(
            "INSERT INTO implants (id, hostname, username, ip, status) VALUES (?,?,?,?,?)",
            (self.test_implant_id, "test_host", "test_user", "192.168.1.100", "active")
        )
        
        # Query data
        result = self.db.query("SELECT hostname, username, ip FROM implants WHERE id=?", (self.test_implant_id,))
        
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0][0], "test_host")
        self.assertEqual(result[0][1], "test_user")
        self.assertEqual(result[0][2], "192.168.1.100")
    
    def test_execute(self):
        """Test database execute"""
        # Insert data
        self.db.execute(
            "INSERT INTO implants (id, hostname, status) VALUES (?,?,?)",
            (self.test_implant_id, "test_host", "active")
        )
        
        # Update data
        self.db.execute(
            "UPDATE implants SET status=? WHERE id=?",
            ("killed", self.test_implant_id)
        )
        
        # Verify update
        result = self.db.query("SELECT status FROM implants WHERE id=?", (self.test_implant_id,))
        self.assertEqual(result[0][0], "killed")
    
    def test_execute_many(self):
        """Test bulk insert"""
        data = [
            ("test_1", "host1", "user1", "active"),
            ("test_2", "host2", "user2", "active"),
            ("test_3", "host3", "user3", "active"),
        ]
        
        self.db.execute_many(
            "INSERT INTO implants (id, hostname, username, status) VALUES (?,?,?,?)",
            data
        )
        
        result = self.db.query("SELECT COUNT(*) FROM implants WHERE id LIKE 'test_%'")
        self.assertEqual(result[0][0], 3)
    
    # ─── Implant Table Tests ───────────────────────────────────
    
    def test_implant_crud(self):
        """Test implant CRUD operations"""
        # Create
        self.db.execute(
            """INSERT INTO implants (
                id, hostname, username, ip, os, arch, pid, ppid,
                first_seen, last_seen, sleep, jitter, status, version
            ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (self.test_implant_id, "crud_test", "test_user", "10.0.0.1",
             "windows", "x64", 1234, 5678, int(time.time()), int(time.time()),
             60, 30, "active", "3.0")
        )
        
        # Read
        result = self.db.query("SELECT * FROM implants WHERE id=?", (self.test_implant_id,))
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0][1], "crud_test")
        self.assertEqual(result[0][2], "test_user")
        
        # Update
        self.db.execute(
            "UPDATE implants SET hostname=?, status=? WHERE id=?",
            ("updated_host", "killed", self.test_implant_id)
        )
        
        result = self.db.query("SELECT hostname, status FROM implants WHERE id=?", (self.test_implant_id,))
        self.assertEqual(result[0][0], "updated_host")
        self.assertEqual(result[0][1], "killed")
        
        # Delete
        self.db.execute("DELETE FROM implants WHERE id=?", (self.test_implant_id,))
        result = self.db.query("SELECT * FROM implants WHERE id=?", (self.test_implant_id,))
        self.assertEqual(len(result), 0)
    
    # ─── Task Table Tests ──────────────────────────────────────
    
    def test_task_crud(self):
        """Test task CRUD operations"""
        # Create
        task_id = int(time.time() * 1000)
        self.db.execute(
            "INSERT INTO tasks (id, implant_id, command, status, priority, issued) VALUES (?,?,?,?,?,?)",
            (task_id, self.test_implant_id, "whoami", "pending", 1, int(time.time()))
        )
        self.test_task_id = task_id
        
        # Read
        result = self.db.query("SELECT command, status FROM tasks WHERE id=?", (task_id,))
        self.assertEqual(result[0][0], "whoami")
        self.assertEqual(result[0][1], "pending")
        
        # Update
        self.db.execute(
            "UPDATE tasks SET status=?, result=? WHERE id=?",
            ("completed", "test_user", task_id)
        )
        
        result = self.db.query("SELECT status, result FROM tasks WHERE id=?", (task_id,))
        self.assertEqual(result[0][0], "completed")
        self.assertEqual(result[0][1], "test_user")
        
        # Delete
        self.db.execute("DELETE FROM tasks WHERE id=?", (task_id,))
        result = self.db.query("SELECT * FROM tasks WHERE id=?", (task_id,))
        self.assertEqual(len(result), 0)
    
    def test_task_query_by_implant(self):
        """Test querying tasks by implant"""
        task_ids = []
        for i in range(3):
            task_id = int(time.time() * 1000) + i
            self.db.execute(
                "INSERT INTO tasks (id, implant_id, command, status, priority, issued) VALUES (?,?,?,?,?,?)",
                (task_id, self.test_implant_id, f"cmd_{i}", "pending", i, int(time.time()))
            )
            task_ids.append(task_id)
        
        result = self.db.query(
            "SELECT id, command FROM tasks WHERE implant_id=? ORDER BY priority ASC",
            (self.test_implant_id,)
        )
        
        self.assertEqual(len(result), 3)
        self.assertEqual(result[0][1], "cmd_0")
        self.assertEqual(result[1][1], "cmd_1")
        self.assertEqual(result[2][1], "cmd_2")
        
        # Clean up
        for task_id in task_ids:
            self.db.execute("DELETE FROM tasks WHERE id=?", (task_id,))
    
    # ─── Listener Table Tests ──────────────────────────────────
    
    def test_listener_crud(self):
        """Test listener CRUD operations"""
        # Create
        self.db.execute(
            "INSERT INTO listeners (name, protocol, host, port, active, profile, started) VALUES (?,?,?,?,?,?,?)",
            ("test_listener", "http", "0.0.0.0", 8080, 1, "default", int(time.time()))
        )
        
        # Read
        result = self.db.query("SELECT name, protocol, port, active FROM listeners WHERE name=?", ("test_listener",))
        self.assertEqual(result[0][0], "test_listener")
        self.assertEqual(result[0][1], "http")
        self.assertEqual(result[0][2], 8080)
        self.assertEqual(result[0][3], 1)
        
        # Update
        self.db.execute(
            "UPDATE listeners SET active=0, port=? WHERE name=?",
            (9090, "test_listener")
        )
        
        result = self.db.query("SELECT port, active FROM listeners WHERE name=?", ("test_listener",))
        self.assertEqual(result[0][0], 9090)
        self.assertEqual(result[0][1], 0)
        
        # Delete
        self.db.execute("DELETE FROM listeners WHERE name=?", ("test_listener",))
        result = self.db.query("SELECT * FROM listeners WHERE name=?", ("test_listener",))
        self.assertEqual(len(result), 0)
    
    # ─── Credentials Table Tests ──────────────────────────────
    
    def test_credentials_crud(self):
        """Test credentials CRUD operations"""
        # Create
        self.db.execute(
            """INSERT INTO credentials
               (implant_id, username, password, domain, hash, timestamp, source)
               VALUES (?,?,?,?,?,?,?)""",
            (self.test_implant_id, "admin", "password123", "test.local",
             "a1b2c3d4e5f6", int(time.time()), "mimikatz")
        )
        
        # Read
        result = self.db.query(
            "SELECT username, password, domain, source FROM credentials WHERE implant_id=?",
            (self.test_implant_id,)
        )
        self.assertEqual(result[0][0], "admin")
        self.assertEqual(result[0][1], "password123")
        self.assertEqual(result[0][2], "test.local")
        self.assertEqual(result[0][3], "mimikatz")
        
        # Update
        self.db.execute(
            "UPDATE credentials SET password=? WHERE implant_id=?",
            ("newpassword", self.test_implant_id)
        )
        
        result = self.db.query("SELECT password FROM credentials WHERE implant_id=?", (self.test_implant_id,))
        self.assertEqual(result[0][0], "newpassword")
        
        # Delete
        self.db.execute("DELETE FROM credentials WHERE implant_id=?", (self.test_implant_id,))
        result = self.db.query("SELECT * FROM credentials WHERE implant_id=?", (self.test_implant_id,))
        self.assertEqual(len(result), 0)
    
    # ─── Pivots Table Tests ────────────────────────────────────
    
    def test_pivots_crud(self):
        """Test pivots CRUD operations"""
        # Create
        self.db.execute(
            """INSERT INTO pivots
               (implant_id, type, local_port, remote_host, remote_port, status, created)
               VALUES (?,?,?,?,?,?,?)""",
            (self.test_implant_id, "socks", 1080, "10.0.0.2", 445, "active", int(time.time()))
        )
        
        # Read
        result = self.db.query(
            "SELECT type, local_port, remote_host, remote_port, status FROM pivots WHERE implant_id=?",
            (self.test_implant_id,)
        )
        self.assertEqual(result[0][0], "socks")
        self.assertEqual(result[0][1], 1080)
        self.assertEqual(result[0][2], "10.0.0.2")
        self.assertEqual(result[0][3], 445)
        self.assertEqual(result[0][4], "active")
        
        # Update
        self.db.execute(
            "UPDATE pivots SET status=? WHERE implant_id=?",
            ("stopped", self.test_implant_id)
        )
        
        result = self.db.query("SELECT status FROM pivots WHERE implant_id=?", (self.test_implant_id,))
        self.assertEqual(result[0][0], "stopped")
        
        # Delete
        self.db.execute("DELETE FROM pivots WHERE implant_id=?", (self.test_implant_id,))
        result = self.db.query("SELECT * FROM pivots WHERE implant_id=?", (self.test_implant_id,))
        self.assertEqual(len(result), 0)
    
    # ─── Logs Table Tests ──────────────────────────────────────
    
    def test_logs_crud(self):
        """Test logs CRUD operations"""
        # Create
        self.db.execute(
            "INSERT INTO logs (timestamp, level, source, message) VALUES (?,?,?,?)",
            (int(time.time()), "INFO", "test", "Test log message")
        )
        
        # Read
        result = self.db.query("SELECT level, source, message FROM logs WHERE source=?", ("test",))
        self.assertEqual(result[0][0], "INFO")
        self.assertEqual(result[0][1], "test")
        self.assertEqual(result[0][2], "Test log message")
        
        # Delete
        self.db.execute("DELETE FROM logs WHERE source=?", ("test",))
        result = self.db.query("SELECT * FROM logs WHERE source=?", ("test",))
        self.assertEqual(len(result), 0)
    
    # ─── Keylogs Table Tests ──────────────────────────────────
    
    def test_keylogs_crud(self):
        """Test keylogs CRUD operations"""
        # Create
        self.db.execute(
            "INSERT INTO keylogs (implant_id, window, keystrokes, timestamp) VALUES (?,?,?,?)",
            (self.test_implant_id, "notepad.exe", "Hello World!", int(time.time()))
        )
        
        # Read
        result = self.db.query(
            "SELECT window, keystrokes FROM keylogs WHERE implant_id=?",
            (self.test_implant_id,)
        )
        self.assertEqual(result[0][0], "notepad.exe")
        self.assertEqual(result[0][1], "Hello World!")
        
        # Delete
        self.db.execute("DELETE FROM keylogs WHERE implant_id=?", (self.test_implant_id,))
        result = self.db.query("SELECT * FROM keylogs WHERE implant_id=?", (self.test_implant_id,))
        self.assertEqual(len(result), 0)


if __name__ == "__main__":
    unittest.main()
