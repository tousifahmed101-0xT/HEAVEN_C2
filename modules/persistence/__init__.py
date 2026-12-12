"""
HAVEN ULTIMATE — Persistence Modules Package
Registry, Scheduled Tasks, Services, WMI, Startup, Boot, GPO, SSP, DLL Hijacking, AppCert, Office, Rootkit
"""

from .registry import RegistryPersistence
from .schtasks import ScheduledTaskPersistence
from .services import ServicePersistence
from .wmi import WMIPersistence
from .startup import StartupPersistence
from .boot import BootPersistence
from .gpo import GPOPersistence
from .ssp import SSPPersistence
from .dll import DLLHijacking
from .appcert import AppCertPersistence
from .office import OfficePersistence
from .rootkit import RootkitPersistence

__all__ = [
    "RegistryPersistence",
    "ScheduledTaskPersistence",
    "ServicePersistence",
    "WMIPersistence",
    "StartupPersistence",
    "BootPersistence",
    "GPOPersistence",
    "SSPPersistence",
    "DLLHijacking",
    "AppCertPersistence",
    "OfficePersistence",
    "RootkitPersistence"
]
