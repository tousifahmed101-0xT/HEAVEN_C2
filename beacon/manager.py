"""
Beacon Manager — Complete implant lifecycle management
Handles registration, heartbeat, task distribution, and state tracking
"""

import time
import threading
import logging
from typing import Dict, List, Optional, Any, Callable
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime, timedelta

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.server import db, CONFIG


class BeaconStatus(Enum):
    """Beacon connection status"""
    ACTIVE = "active"
    SLEEPING = "sleeping"
    KILLED = "killed"
    LOST = "lost"
    UPDATING = "updating"
    PENDING = "pending"


class BeaconPlatform(Enum):
    """Supported platforms"""
    WINDOWS = "windows"
    LINUX = "linux"
    MACOS = "macos"
    ANDROID = "android"
    IOS = "ios"
    UNKNOWN = "unknown"


@dataclass
class Beacon:
    """Beacon implant data structure"""
    id: str
    hostname: str = ""
    username: str = ""
    ip: str = ""
    external_ip: str = ""
    platform: BeaconPlatform = BeaconPlatform.UNKNOWN
    architecture: str = "x64"
    os_version: str = ""
    pid: int = 0
    ppid: int = 0
    version: str = "3.0"
    first_seen: int = field(default_factory=lambda: int(time.time()))
    last_seen: int = field(default_factory=lambda: int(time.time()))
    sleep: int = 60
    jitter: int = 30
    status: BeaconStatus = BeaconStatus.PENDING
    group: str = ""
    note: str = ""
    tags: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "id": self.id,
            "hostname": self.hostname,
            "username": self.username,
            "ip": self.ip,
            "external_ip": self.external_ip,
            "platform": self.platform.value,
            "architecture": self.architecture,
            "os_version": self.os_version,
            "pid": self.pid,
            "ppid": self.ppid,
            "version": self.version,
            "first_seen": self.first_seen,
            "last_seen": self.last_seen,
            "sleep": self.sleep,
            "jitter": self.jitter,
            "status": self.status.value,
            "group": self.group,
            "note": self.note,
            "tags": self.tags,
            "metadata": self.metadata
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Beacon":
        """Create from dictionary"""
        return cls(
            id=data.get("id", ""),
            hostname=data.get("hostname", ""),
            username=data.get("username", ""),
            ip=data.get("ip", ""),
            external_ip=data.get("external_ip", ""),
            platform=BeaconPlatform(data.get("platform", "unknown")),
            architecture=data.get("architecture", "x64"),
            os_version=data.get("os_version", ""),
            pid=data.get("pid", 0),
            ppid=data.get("ppid", 0),
            version=data.get("version", "3.0"),
            first_seen=data.get("first_seen", int(time.time())),
            last_seen=data.get("last_seen", int(time.time())),
            sleep=data.get("sleep", 60),
            jitter=data.get("jitter", 30),
            status=BeaconStatus(data.get("status", "pending")),
            group=data.get("group", ""),
            note=data.get("note", ""),
            tags=data.get("tags", []),
            metadata=data.get("metadata", {})
        )
    
    def is_active(self) -> bool:
        """Check if beacon is active"""
        return self.status == BeaconStatus.ACTIVE
    
    def is_alive(self, timeout: int = 300) -> bool:
        """Check if beacon is still alive (within timeout)"""
        return (int(time.time()) - self.last_seen) < timeout
    
    def calculate_sleep_ms(self) -> int:
        """Calculate actual sleep time with jitter"""
        base = self.sleep * 1000
        jitter_range = (self.jitter * base) // 100
        jitter_ms = int(time.time() * 1000) % (jitter_range * 2) - jitter_range
        sleep_ms = base + jitter_ms
        return max(1000, sleep_ms)


class BeaconManager:
    """
    Complete beacon lifecycle manager
    Handles registration, heartbeat, state tracking, and statistics
    """
    
    def __init__(self):
        self._beacons: Dict[str, Beacon] = {}
        self._lock = threading.RLock()
        self._event_hooks: List[Callable] = []
        self._stats = {
            "total_registered": 0,
            "active_count": 0,
            "killed_count": 0,
            "lost_count": 0,
            "total_heartbeats": 0
        }
        self._heartbeat_threshold = CONFIG.get("heartbeat_timeout", 300)
        
        # Start cleanup thread
        self._cleanup_thread = threading.Thread(target=self._cleanup_loop, daemon=True)
        self._cleanup_thread.start()
    
    def register(self, data: Dict[str, Any]) -> Optional[str]:
        """
        Register a new beacon or update existing
        
        Args:
            data: Beacon registration data
            
        Returns:
            Beacon ID if successful, None otherwise
        """
        beacon_id = data.get("id")
        if not beacon_id:
            return None
        
        with self._lock:
            # Check if beacon exists
            existing = self._beacons.get(beacon_id)
            
            if existing:
                # Update existing
                existing.hostname = data.get("hostname", existing.hostname)
                existing.username = data.get("username", existing.username)
                existing.ip = data.get("ip", existing.ip)
                existing.external_ip = data.get("external_ip", existing.external_ip)
                existing.platform = BeaconPlatform(data.get("platform", existing.platform.value))
                existing.architecture = data.get("architecture", existing.architecture)
                existing.os_version = data.get("os_version", existing.os_version)
                existing.pid = data.get("pid", existing.pid)
                existing.ppid = data.get("ppid", existing.ppid)
                existing.version = data.get("version", existing.version)
                existing.last_seen = int(time.time())
                existing.status = BeaconStatus.ACTIVE
                
                # Update metadata
                if data.get("metadata"):
                    existing.metadata.update(data["metadata"])
                if data.get("tags"):
                    existing.tags.extend(data["tags"])
                    existing.tags = list(set(existing.tags))
                
                logging.debug(f"Updated beacon: {beacon_id}")
                
            else:
                # Create new beacon
                beacon = Beacon(
                    id=beacon_id,
                    hostname=data.get("hostname", ""),
                    username=data.get("username", ""),
                    ip=data.get("ip", ""),
                    external_ip=data.get("external_ip", ""),
                    platform=BeaconPlatform(data.get("platform", "unknown")),
                    architecture=data.get("architecture", "x64"),
                    os_version=data.get("os_version", ""),
                    pid=data.get("pid", 0),
                    ppid=data.get("ppid", 0),
                    version=data.get("version", "3.0"),
                    status=BeaconStatus.ACTIVE,
                    group=data.get("group", ""),
                    note=data.get("note", ""),
                    tags=data.get("tags", []),
                    metadata=data.get("metadata", {})
                )
                self._beacons[beacon_id] = beacon
                self._stats["total_registered"] += 1
                logging.info(f"New beacon registered: {beacon_id} ({beacon.hostname})")
            
            # Update database
            self._sync_to_db(beacon_id)
            
            # Trigger events
            if existing:
                self._trigger_event("beacon_updated", beacon_id)
            else:
                self._trigger_event("beacon_registered", beacon_id)
            
            # Update stats
            self._update_stats()
            
            return beacon_id
    
    def heartbeat(self, beacon_id: str) -> bool:
        """
        Update beacon heartbeat (last seen)
        
        Args:
            beacon_id: Beacon ID
            
        Returns:
            True if successful, False otherwise
        """
        with self._lock:
            beacon = self._beacons.get(beacon_id)
            if not beacon:
                return False
            
            beacon.last_seen = int(time.time())
            if beacon.status == BeaconStatus.PENDING:
                beacon.status = BeaconStatus.ACTIVE
            
            self._stats["total_heartbeats"] += 1
            self._sync_to_db(beacon_id)
            self._trigger_event("beacon_heartbeat", beacon_id)
            
            return True
    
    def get(self, beacon_id: str) -> Optional[Beacon]:
        """Get beacon by ID"""
        with self._lock:
            return self._beacons.get(beacon_id)
    
    def get_dict(self, beacon_id: str) -> Optional[Dict[str, Any]]:
        """Get beacon as dictionary"""
        beacon = self.get(beacon_id)
        return beacon.to_dict() if beacon else None
    
    def list(self, status: Optional[str] = None, group: Optional[str] = None) -> List[Beacon]:
        """
        List beacons with optional filters
        
        Args:
            status: Filter by status
            group: Filter by group
            
        Returns:
            List of beacons
        """
        with self._lock:
            beacons = list(self._beacons.values())
            
            if status:
                beacons = [b for b in beacons if b.status.value == status]
            if group:
                beacons = [b for b in beacons if b.group == group]
            
            return sorted(beacons, key=lambda b: b.last_seen, reverse=True)
    
    def list_dict(self, status: Optional[str] = None, group: Optional[str] = None) -> List[Dict[str, Any]]:
        """List beacons as dictionaries"""
        return [b.to_dict() for b in self.list(status, group)]
    
    def update_status(self, beacon_id: str, status: BeaconStatus) -> bool:
        """
        Update beacon status
        
        Args:
            beacon_id: Beacon ID
            status: New status
            
        Returns:
            True if successful, False otherwise
        """
        with self._lock:
            beacon = self._beacons.get(beacon_id)
            if not beacon:
                return False
            
            beacon.status = status
            self._sync_to_db(beacon_id)
            self._trigger_event("beacon_status_changed", beacon_id, status)
            self._update_stats()
            
            return True
    
    def kill(self, beacon_id: str) -> bool:
        """Kill a beacon"""
        return self.update_status(beacon_id, BeaconStatus.KILLED)
    
    def set_sleep(self, beacon_id: str, seconds: int) -> bool:
        """
        Set beacon sleep interval
        
        Args:
            beacon_id: Beacon ID
            seconds: Sleep in seconds
            
        Returns:
            True if successful, False otherwise
        """
        with self._lock:
            beacon = self._beacons.get(beacon_id)
            if not beacon:
                return False
            
            if seconds < 1:
                seconds = 1
            if seconds > 86400:
                seconds = 86400
            
            beacon.sleep = seconds
            self._sync_to_db(beacon_id)
            self._trigger_event("beacon_sleep_changed", beacon_id, seconds)
            
            return True
    
    def set_jitter(self, beacon_id: str, percent: int) -> bool:
        """
        Set beacon jitter percentage
        
        Args:
            beacon_id: Beacon ID
            percent: Jitter percentage (0-100)
            
        Returns:
            True if successful, False otherwise
        """
        with self._lock:
            beacon = self._beacons.get(beacon_id)
            if not beacon:
                return False
            
            if percent < 0:
                percent = 0
            if percent > 100:
                percent = 100
            
            beacon.jitter = percent
            self._sync_to_db(beacon_id)
            self._trigger_event("beacon_jitter_changed", beacon_id, percent)
            
            return True
    
    def set_group(self, beacon_id: str, group: str) -> bool:
        """Set beacon group"""
        with self._lock:
            beacon = self._beacons.get(beacon_id)
            if not beacon:
                return False
            
            beacon.group = group
            self._sync_to_db(beacon_id)
            return True
    
    def add_tag(self, beacon_id: str, tag: str) -> bool:
        """Add a tag to beacon"""
        with self._lock:
            beacon = self._beacons.get(beacon_id)
            if not beacon:
                return False
            
            if tag not in beacon.tags:
                beacon.tags.append(tag)
                self._sync_to_db(beacon_id)
            return True
    
    def remove_tag(self, beacon_id: str, tag: str) -> bool:
        """Remove a tag from beacon"""
        with self._lock:
            beacon = self._beacons.get(beacon_id)
            if not beacon:
                return False
            
            if tag in beacon.tags:
                beacon.tags.remove(tag)
                self._sync_to_db(beacon_id)
            return True
    
    def set_note(self, beacon_id: str, note: str) -> bool:
        """Set note on beacon"""
        with self._lock:
            beacon = self._beacons.get(beacon_id)
            if not beacon:
                return False
            
            beacon.note = note
            self._sync_to_db(beacon_id)
            return True
    
    def get_stats(self) -> Dict[str, int]:
        """Get beacon statistics"""
        with self._lock:
            return {
                "total": len(self._beacons),
                "active": len([b for b in self._beacons.values() if b.status == BeaconStatus.ACTIVE]),
                "sleeping": len([b for b in self._beacons.values() if b.status == BeaconStatus.SLEEPING]),
                "killed": len([b for b in self._beacons.values() if b.status == BeaconStatus.KILLED]),
                "lost": len([b for b in self._beacons.values() if b.status == BeaconStatus.LOST]),
                "pending": len([b for b in self._beacons.values() if b.status == BeaconStatus.PENDING]),
                "total_registered": self._stats["total_registered"],
                "total_heartbeats": self._stats["total_heartbeats"]
            }
    
    def _sync_to_db(self, beacon_id: str):
        """Sync beacon to database"""
        beacon = self._beacons.get(beacon_id)
        if not beacon:
            return
        
        try:
            # Check if exists
            exists = db.query("SELECT id FROM implants WHERE id=?", (beacon_id,))
            
            if exists:
                db.execute("""UPDATE implants SET
                    hostname=?, username=?, ip=?, os=?, arch=?, pid=?, ppid=?,
                    last_seen=?, sleep=?, jitter=?, external_ip=?, status=?, version=?, group_name=?, note=?
                    WHERE id=?""",
                    (beacon.hostname,
                     beacon.username,
                     beacon.ip,
                     beacon.platform.value,
                     beacon.architecture,
                     beacon.pid,
                     beacon.ppid,
                     beacon.last_seen,
                     beacon.sleep,
                     beacon.jitter,
                     beacon.external_ip,
                     beacon.status.value,
                     beacon.version,
                     beacon.group,
                     beacon.note,
                     beacon_id))
            else:
                db.execute("""INSERT INTO implants (
                    id, hostname, username, ip, os, arch, pid, ppid,
                    first_seen, last_seen, sleep, jitter, external_ip,
                    status, version, group_name, note
                ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                    (beacon_id,
                     beacon.hostname,
                     beacon.username,
                     beacon.ip,
                     beacon.platform.value,
                     beacon.architecture,
                     beacon.pid,
                     beacon.ppid,
                     beacon.first_seen,
                     beacon.last_seen,
                     beacon.sleep,
                     beacon.jitter,
                     beacon.external_ip,
                     beacon.status.value,
                     beacon.version,
                     beacon.group,
                     beacon.note))
        except Exception as e:
            logging.error(f"Database sync error: {e}")
    
    def _update_stats(self):
        """Update statistics"""
        with self._lock:
            self._stats["active_count"] = len([b for b in self._beacons.values() if b.status == BeaconStatus.ACTIVE])
            self._stats["killed_count"] = len([b for b in self._beacons.values() if b.status == BeaconStatus.KILLED])
            self._stats["lost_count"] = len([b for b in self._beacons.values() if b.status == BeaconStatus.LOST])
    
    def _cleanup_loop(self):
        """Background cleanup thread"""
        while True:
            try:
                time.sleep(60)
                with self._lock:
                    now = int(time.time())
                    for beacon_id, beacon in list(self._beacons.items()):
                        if beacon.status in (BeaconStatus.KILLED, BeaconStatus.LOST):
                            continue
                        
                        # Check if beacon is lost
                        if (now - beacon.last_seen) > self._heartbeat_threshold * 2:
                            logging.warning(f"Beacon {beacon_id} marked as lost (last seen: {beacon.last_seen})")
                            beacon.status = BeaconStatus.LOST
                            self._sync_to_db(beacon_id)
                            self._trigger_event("beacon_lost", beacon_id)
                            
                        # Check if beacon is sleeping
                        elif (now - beacon.last_seen) > self._heartbeat_threshold * 0.75:
                            if beacon.status == BeaconStatus.ACTIVE:
                                beacon.status = BeaconStatus.SLEEPING
                                self._sync_to_db(beacon_id)
                    
                    self._update_stats()
                    
            except Exception as e:
                logging.error(f"Cleanup error: {e}")
    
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
    
    def load_from_db(self):
        """Load all beacons from database"""
        try:
            result = db.query("SELECT * FROM implants")
            for r in result:
                beacon = Beacon(
                    id=r[0],
                    hostname=r[1],
                    username=r[2],
                    ip=r[3],
                    platform=BeaconPlatform(r[4] if r[4] in ["windows", "linux", "macos", "android", "ios"] else "unknown"),
                    architecture=r[5],
                    pid=r[6],
                    ppid=r[7],
                    first_seen=r[8],
                    last_seen=r[9],
                    sleep=r[10],
                    jitter=r[11],
                    external_ip=r[12],
                    status=BeaconStatus(r[13] if r[13] in ["active", "sleeping", "killed", "lost", "updating", "pending"] else "pending"),
                    version=r[14],
                    group=r[15],
                    note=r[16]
                )
                self._beacons[beacon.id] = beacon
                
            self._update_stats()
            logging.info(f"Loaded {len(self._beacons)} beacons from database")
            
        except Exception as e:
            logging.error(f"Database load error: {e}")
