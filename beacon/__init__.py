"""
HAVEN ULTIMATE — Beacon Package
Implant lifecycle, task queuing, and sleep control
"""

from .manager import BeaconManager
from .task_queue import TaskQueue
from .sleep_control import SleepController

__all__ = [
    "BeaconManager",
    "TaskQueue",
    "SleepController"
]
