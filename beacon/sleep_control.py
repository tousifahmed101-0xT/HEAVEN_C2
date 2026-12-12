"""
Sleep Control — Dynamic sleep and jitter management for beacons
Handles timing calculations, jitter, and sleep pattern generation
"""

import time
import random
import math
import logging
from typing import Dict, Optional, Tuple
from dataclasses import dataclass
from enum import Enum

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class SleepMode(Enum):
    """Sleep behavior modes"""
    NORMAL = "normal"           # Standard sleep with jitter
    URGENT = "urgent"           # Reduced sleep for urgent tasks
    STEALTH = "stealth"         # Extended sleep for stealth
    RANDOM = "random"           # Completely random intervals
    SCHEDULED = "scheduled"     # Fixed schedule (like cron)


@dataclass
class SleepConfig:
    """Sleep configuration for a beacon"""
    base_sleep: int = 60              # Base sleep in seconds
    jitter: int = 30                  # Jitter percentage (0-100)
    mode: SleepMode = SleepMode.NORMAL
    min_sleep: int = 1                # Minimum sleep in seconds
    max_sleep: int = 86400            # Maximum sleep in seconds
    schedule: Dict[str, int] = None   # Scheduled sleep times
    
    def __post_init__(self):
        if self.schedule is None:
            self.schedule = {}
    
    def to_dict(self) -> Dict:
        """Convert to dictionary"""
        return {
            "base_sleep": self.base_sleep,
            "jitter": self.jitter,
            "mode": self.mode.value,
            "min_sleep": self.min_sleep,
            "max_sleep": self.max_sleep
        }


class SleepController:
    """
    Dynamic sleep and jitter controller for beacons
    """
    
    def __init__(self):
        self._configs: Dict[str, SleepConfig] = {}
        self._lock = threading.RLock()
    
    def set_config(
        self,
        beacon_id: str,
        base_sleep: int = 60,
        jitter: int = 30,
        mode: SleepMode = SleepMode.NORMAL,
        min_sleep: int = 1,
        max_sleep: int = 86400
    ) -> bool:
        """
        Set sleep configuration for a beacon
        
        Args:
            beacon_id: Beacon ID
            base_sleep: Base sleep in seconds
            jitter: Jitter percentage (0-100)
            mode: Sleep mode
            min_sleep: Minimum sleep in seconds
            max_sleep: Maximum sleep in seconds
            
        Returns:
            True if successful, False otherwise
        """
        with self._lock:
            self._configs[beacon_id] = SleepConfig(
                base_sleep=base_sleep,
                jitter=jitter,
                mode=mode,
                min_sleep=min_sleep,
                max_sleep=max_sleep
            )
            return True
    
    def get_config(self, beacon_id: str) -> Optional[SleepConfig]:
        """Get sleep configuration for a beacon"""
        with self._lock:
            return self._configs.get(beacon_id)
    
    def get_sleep_ms(self, beacon_id: str, base_sleep: Optional[int] = None) -> int:
        """
        Calculate the actual sleep time in milliseconds
        
        Args:
            beacon_id: Beacon ID
            base_sleep: Override base sleep (optional)
            
        Returns:
            Sleep time in milliseconds
        """
        config = self.get_config(beacon_id)
        
        if config is None:
            # Default configuration
            base = base_sleep or 60
            jitter_percent = 30
            mode = SleepMode.NORMAL
        else:
            base = base_sleep or config.base_sleep
            jitter_percent = config.jitter
            mode = config.mode
            
            # Apply mode-specific adjustments
            if mode == SleepMode.URGENT:
                base = max(1, base // 4)
            elif mode == SleepMode.STEALTH:
                base = min(86400, base * 4)
            elif mode == SleepMode.SCHEDULED and config.schedule:
                # Check schedule
                current_hour = time.localtime().tm_hour
                for hour, sleep_val in config.schedule.items():
                    if int(hour) == current_hour:
                        base = sleep_val
                        break
        
        # Apply jitter
        if jitter_percent > 0:
            jitter_range = (jitter_percent * base) // 100
            # Use seeded random for consistency
            seed = int(time.time() * 1000) // (base * 1000)
            random.seed(seed)
            jitter_ms = random.randint(-jitter_range, jitter_range)
            sleep_ms = (base * 1000) + jitter_ms
        else:
            sleep_ms = base * 1000
        
        # Apply limits
        if config:
            min_ms = config.min_sleep * 1000
            max_ms = config.max_sleep * 1000
            sleep_ms = max(min_ms, min(max_ms, sleep_ms))
        
        # Random mode: completely random
        if config and config.mode == SleepMode.RANDOM:
            sleep_ms = random.randint(
                max(1000, config.min_sleep * 1000),
                min(86400000, config.max_sleep * 1000)
            )
        
        return max(1000, sleep_ms)
    
    def get_sleep_seconds(self, beacon_id: str, base_sleep: Optional[int] = None) -> int:
        """Get actual sleep time in seconds"""
        return self.get_sleep_ms(beacon_id, base_sleep) // 1000
    
    def get_next_heartbeat(self, beacon_id: str, base_sleep: Optional[int] = None) -> int:
        """
        Calculate the next heartbeat timestamp
        
        Args:
            beacon_id: Beacon ID
            base_sleep: Override base sleep
            
        Returns:
            Unix timestamp of next heartbeat
        """
        sleep_ms = self.get_sleep_ms(beacon_id, base_sleep)
        return int((time.time() * 1000) + sleep_ms) // 1000
    
    def should_heartbeat(self, beacon_id: str, last_heartbeat: int, base_sleep: Optional[int] = None) -> bool:
        """
        Check if a beacon should send a heartbeat
        
        Args:
            beacon_id: Beacon ID
            last_heartbeat: Last heartbeat timestamp
            base_sleep: Override base sleep
            
        Returns:
            True if heartbeat should be sent
        """
        next_time = self.get_next_heartbeat(beacon_id, base_sleep)
        return int(time.time()) >= next_time
    
    def get_jitter_percent(self, beacon_id: str) -> int:
        """Get jitter percentage for a beacon"""
        config = self.get_config(beacon_id)
        return config.jitter if config else 30
    
    def set_schedule(self, beacon_id: str, schedule: Dict[str, int]) -> bool:
        """
        Set a schedule for sleep times
        
        Args:
            beacon_id: Beacon ID
            schedule: Dict of hour -> sleep seconds
            
        Returns:
            True if successful
        """
        with self._lock:
            config = self.get_config(beacon_id)
            if config is None:
                config = SleepConfig()
                self._configs[beacon_id] = config
            
            # Validate schedule
            for hour, sleep_val in schedule.items():
                try:
                    hour_int = int(hour)
                    if hour_int < 0 or hour_int > 23:
                        raise ValueError(f"Invalid hour: {hour_int}")
                    if sleep_val < 1:
                        raise ValueError(f"Invalid sleep value: {sleep_val}")
                except ValueError as e:
                    logging.error(f"Schedule validation error: {e}")
                    return False
            
            config.schedule = schedule
            config.mode = SleepMode.SCHEDULED
            return True
    
    def get_schedule(self, beacon_id: str) -> Optional[Dict[str, int]]:
        """Get schedule for a beacon"""
        config = self.get_config(beacon_id)
        return config.schedule if config else None
    
    def clear_config(self, beacon_id: str) -> bool:
        """Clear sleep configuration for a beacon"""
        with self._lock:
            if beacon_id in self._configs:
                del self._configs[beacon_id]
                return True
            return False
    
    def get_stats(self) -> Dict:
        """Get sleep controller statistics"""
        with self._lock:
            return {
                "total_configs": len(self._configs),
                "modes": {
                    mode.value: len([c for c in self._configs.values() if c.mode == mode])
                    for mode in SleepMode
                }
            }


# ─── Helper Functions ───

def calculate_jitter(base: int, percent: int, min_val: int = 1, max_val: int = 86400) -> int:
    """
    Calculate jittered value
    
    Args:
        base: Base value in seconds
        percent: Jitter percentage
        min_val: Minimum value
        max_val: Maximum value
        
    Returns:
        Jittered value in seconds
    """
    if percent <= 0:
        return max(min_val, min(max_val, base))
    
    jitter_range = (percent * base) // 100
    # Use current time for seed
    seed = int(time.time() * 1000) // (base * 1000 + 1)
    random.seed(seed)
    jitter = random.randint(-jitter_range, jitter_range)
    result = base + jitter
    
    return max(min_val, min(max_val, result))


def exponential_backoff(attempt: int, base_delay: int = 60, max_delay: int = 3600) -> int:
    """
    Calculate exponential backoff delay
    
    Args:
        attempt: Current attempt number (0-indexed)
        base_delay: Base delay in seconds
        max_delay: Maximum delay in seconds
        
    Returns:
        Delay in seconds
    """
    delay = base_delay * (2 ** attempt)
    return min(max_delay, delay)


def calculate_heartbeat_drift() -> int:
    """
    Calculate system clock drift for heartbeat timing
    Returns drift in milliseconds
    """
    # Simulate slight system clock drift
    return random.randint(-50, 50)
