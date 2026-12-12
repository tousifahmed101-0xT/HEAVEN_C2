"""
Task Queue — Priority-based task management for beacons
Handles task creation, queuing, prioritization, and completion
"""

import time
import threading
import logging
import json
from typing import Dict, List, Optional, Any, Callable
from dataclasses import dataclass, field
from enum import IntEnum
from datetime import datetime

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.server import db


class TaskPriority(IntEnum):
    """Task priority levels"""
    CRITICAL = 0      # Immediate execution
    HIGH = 1          # High priority
    NORMAL = 2        # Default priority
    LOW = 3           # Low priority
    BACKGROUND = 4    # Background task


class TaskStatus(IntEnum):
    """Task execution status"""
    PENDING = 0       # Waiting for execution
    QUEUED = 1        # Queued for delivery
    DISPATCHED = 2    # Sent to beacon
    RUNNING = 3       # Running on beacon
    COMPLETED = 4     # Completed successfully
    FAILED = 5        # Failed with error
    CANCELLED = 6     # Cancelled by user
    TIMEOUT = 7       # Timed out


@dataclass
class Task:
    """Task data structure"""
    id: int
    implant_id: str
    command: str
    arguments: str = ""
    priority: TaskPriority = TaskPriority.NORMAL
    status: TaskStatus = TaskStatus.PENDING
    result: str = ""
    error: str = ""
    issued: int = field(default_factory=lambda: int(time.time()))
    completed: int = 0
    retries: int = 0
    max_retries: int = 3
    timeout: int = 60
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "id": self.id,
            "implant_id": self.implant_id,
            "command": self.command,
            "arguments": self.arguments,
            "priority": self.priority.value,
            "priority_name": self.priority.name,
            "status": self.status.value,
            "status_name": self.status.name,
            "result": self.result,
            "error": self.error,
            "issued": self.issued,
            "completed": self.completed,
            "retries": self.retries,
            "max_retries": self.max_retries,
            "timeout": self.timeout,
            "metadata": self.metadata
        }
    
    def is_complete(self) -> bool:
        """Check if task is complete"""
        return self.status in (TaskStatus.COMPLETED, TaskStatus.FAILED, TaskStatus.CANCELLED, TaskStatus.TIMEOUT)
    
    def is_pending(self) -> bool:
        """Check if task is pending"""
        return self.status in (TaskStatus.PENDING, TaskStatus.QUEUED)
    
    def can_retry(self) -> bool:
        """Check if task can be retried"""
        return self.retries < self.max_retries and self.status == TaskStatus.FAILED


class TaskQueue:
    """
    Priority-based task queue manager
    Handles task creation, queuing, prioritization, and completion
    """
    
    def __init__(self):
        self._tasks: Dict[int, Task] = {}
        self._pending: Dict[str, List[Task]] = {}
        self._lock = threading.RLock()
        self._event_hooks: List[Callable] = []
        self._task_counter = int(time.time() * 1000)
        
        # Load pending tasks from database on startup
        self._load_from_db()
    
    def create_task(
        self,
        implant_id: str,
        command: str,
        arguments: str = "",
        priority: TaskPriority = TaskPriority.NORMAL,
        timeout: int = 60,
        max_retries: int = 3,
        metadata: Optional[Dict] = None
    ) -> int:
        """
        Create a new task
        
        Args:
            implant_id: Target beacon ID
            command: Command to execute
            arguments: Command arguments
            priority: Task priority
            timeout: Execution timeout in seconds
            max_retries: Maximum retry attempts
            metadata: Additional metadata
            
        Returns:
            Task ID
        """
        with self._lock:
            task_id = self._generate_task_id()
            
            task = Task(
                id=task_id,
                implant_id=implant_id,
                command=command,
                arguments=arguments,
                priority=priority,
                status=TaskStatus.PENDING,
                timeout=timeout,
                max_retries=max_retries,
                metadata=metadata or {}
            )
            
            self._tasks[task_id] = task
            
            # Add to pending queue
            if implant_id not in self._pending:
                self._pending[implant_id] = []
            self._pending[implant_id].append(task)
            
            # Persist to database
            self._sync_to_db(task)
            
            # Trigger event
            self._trigger_event("task_created", task_id)
            
            return task_id
    
    def get_task(self, task_id: int) -> Optional[Task]:
        """Get task by ID"""
        with self._lock:
            return self._tasks.get(task_id)
    
    def get_task_dict(self, task_id: int) -> Optional[Dict[str, Any]]:
        """Get task as dictionary"""
        task = self.get_task(task_id)
        return task.to_dict() if task else None
    
    def get_pending_tasks(self, implant_id: str, limit: int = 10) -> List[Task]:
        """
        Get pending tasks for a beacon
        
        Args:
            implant_id: Beacon ID
            limit: Maximum number of tasks to return
            
        Returns:
            List of pending tasks (sorted by priority)
        """
        with self._lock:
            pending = self._pending.get(implant_id, [])
            # Filter to only pending tasks
            pending = [t for t in pending if t.is_pending()]
            # Sort by priority (lower = higher)
            pending.sort(key=lambda t: t.priority.value)
            return pending[:limit]
    
    def get_pending_task_dicts(self, implant_id: str, limit: int = 10) -> List[Dict[str, Any]]:
        """Get pending tasks as dictionaries"""
        return [t.to_dict() for t in self.get_pending_tasks(implant_id, limit)]
    
    def complete_task(self, task_id: int, result: str = "", error: str = "") -> bool:
        """
        Mark a task as completed
        
        Args:
            task_id: Task ID
            result: Command output
            error: Error message if failed
            
        Returns:
            True if successful, False otherwise
        """
        with self._lock:
            task = self._tasks.get(task_id)
            if not task:
                return False
            
            if error:
                task.status = TaskStatus.FAILED
                task.error = error
            else:
                task.status = TaskStatus.COMPLETED
                task.result = result
            
            task.completed = int(time.time())
            
            # Remove from pending queue
            if task.implant_id in self._pending:
                self._pending[task.implant_id] = [
                    t for t in self._pending[task.implant_id]
                    if t.id != task_id
                ]
            
            # Update database
            self._sync_to_db(task)
            
            # Trigger event
            self._trigger_event("task_completed", task_id)
            
            return True
    
    def fail_task(self, task_id: int, error: str) -> bool:
        """Mark a task as failed"""
        return self.complete_task(task_id, "", error)
    
    def cancel_task(self, task_id: int) -> bool:
        """Cancel a pending task"""
        with self._lock:
            task = self._tasks.get(task_id)
            if not task:
                return False
            
            if not task.is_pending():
                return False
            
            task.status = TaskStatus.CANCELLED
            
            # Remove from pending queue
            if task.implant_id in self._pending:
                self._pending[task.implant_id] = [
                    t for t in self._pending[task.implant_id]
                    if t.id != task_id
                ]
            
            # Update database
            self._sync_to_db(task)
            
            # Trigger event
            self._trigger_event("task_cancelled", task_id)
            
            return True
    
    def retry_task(self, task_id: int) -> bool:
        """Retry a failed task"""
        with self._lock:
            task = self._tasks.get(task_id)
            if not task:
                return False
            
            if not task.can_retry():
                return False
            
            task.retries += 1
            task.status = TaskStatus.PENDING
            task.error = ""
            task.result = ""
            
            # Add back to pending queue
            if task.implant_id not in self._pending:
                self._pending[task.implant_id] = []
            self._pending[task.implant_id].append(task)
            
            # Update database
            self._sync_to_db(task)
            
            # Trigger event
            self._trigger_event("task_retried", task_id)
            
            return True
    
    def get_tasks(self, implant_id: Optional[str] = None, limit: int = 100) -> List[Task]:
        """Get task history"""
        with self._lock:
            tasks = list(self._tasks.values())
            if implant_id:
                tasks = [t for t in tasks if t.implant_id == implant_id]
            tasks.sort(key=lambda t: t.issued, reverse=True)
            return tasks[:limit]
    
    def get_task_dicts(self, implant_id: Optional[str] = None, limit: int = 100) -> List[Dict[str, Any]]:
        """Get task history as dictionaries"""
        return [t.to_dict() for t in self.get_tasks(implant_id, limit)]
    
    def get_stats(self) -> Dict[str, int]:
        """Get task statistics"""
        with self._lock:
            total = len(self._tasks)
            pending = len([t for t in self._tasks.values() if t.is_pending()])
            completed = len([t for t in self._tasks.values() if t.status == TaskStatus.COMPLETED])
            failed = len([t for t in self._tasks.values() if t.status == TaskStatus.FAILED])
            cancelled = len([t for t in self._tasks.values() if t.status == TaskStatus.CANCELLED])
            
            return {
                "total": total,
                "pending": pending,
                "completed": completed,
                "failed": failed,
                "cancelled": cancelled
            }
    
    def _generate_task_id(self) -> int:
        """Generate unique task ID"""
        self._task_counter += 1
        return self._task_counter
    
    def _sync_to_db(self, task: Task):
        """Sync task to database"""
        try:
            exists = db.query("SELECT id FROM tasks WHERE id=?", (task.id,))
            
            if exists:
                db.execute("""UPDATE tasks SET
                    implant_id=?, command=?, arguments=?, status=?, priority=?,
                    result=?, error=?, issued=?, completed=?, retries=?
                    WHERE id=?""",
                    (task.implant_id,
                     task.command,
                     task.arguments,
                     task.status.name.lower(),
                     task.priority.value,
                     task.result,
                     task.error,
                     task.issued,
                     task.completed,
                     task.retries,
                     task.id))
            else:
                db.execute("""INSERT INTO tasks (
                    id, implant_id, command, arguments, status, priority,
                    result, error, issued, completed, retries
                ) VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
                    (task.id,
                     task.implant_id,
                     task.command,
                     task.arguments,
                     task.status.name.lower(),
                     task.priority.value,
                     task.result,
                     task.error,
                     task.issued,
                     task.completed,
                     task.retries))
        except Exception as e:
            logging.error(f"Database sync error: {e}")
    
    def _load_from_db(self):
        """Load tasks from database"""
        try:
            result = db.query("""
                SELECT id, implant_id, command, arguments, status, priority,
                       result, error, issued, completed, retries
                FROM tasks
                WHERE status IN ('pending', 'queued', 'dispatched', 'running')
            """)
            
            for r in result:
                task = Task(
                    id=r[0],
                    implant_id=r[1],
                    command=r[2],
                    arguments=r[3],
                    status=TaskStatus[r[4].upper()] if r[4] else TaskStatus.PENDING,
                    priority=TaskPriority(r[5]) if r[5] is not None else TaskPriority.NORMAL,
                    result=r[6] or "",
                    error=r[7] or "",
                    issued=r[8],
                    completed=r[9],
                    retries=r[10]
                )
                self._tasks[task.id] = task
                
                # Add to pending queue
                if task.is_pending():
                    if task.implant_id not in self._pending:
                        self._pending[task.implant_id] = []
                    self._pending[task.implant_id].append(task)
            
            logging.info(f"Loaded {len(self._tasks)} tasks from database")
            
        except Exception as e:
            logging.error(f"Database load error: {e}")
    
    def register_event_hook(self, hook: Callable):
        """Register an event hook"""
        self._event_hooks.append(hook)
    
    def _trigger_event(self, event: str, *args, **kwargs):
        """Trigger event hooks"""
        for hook in self._event_hooks:
            try:
                hook(event, *args, **kwargs)
            except Exception as e:
                logging.error(f"Event hook error: {e}")
    
    def clear_completed(self, older_than_days: int = 30):
        """Clear completed tasks older than specified days"""
        cutoff = int(time.time()) - (older_than_days * 86400)
        
        with self._lock:
            to_remove = [
                task_id for task_id, task in self._tasks.items()
                if task.is_complete() and task.completed < cutoff
            ]
            
            for task_id in to_remove:
                del self._tasks[task_id]
                db.execute("DELETE FROM tasks WHERE id=? AND status IN ('completed', 'failed', 'cancelled', 'timeout')", (task_id,))
            
            if to_remove:
                logging.info(f"Cleared {len(to_remove)} old tasks")
