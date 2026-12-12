"""
HAVEN ULTIMATE — Post-Exploitation Modules Package
Credential harvesting, persistence, lateral movement, and pivoting
"""

from .credential import CredentialHarvester, Credential
from .lsass import LSASSDumper
from .sam import SAMDumper
from .kerberos import KerberosHandler
from .token import TokenManager
from .process import ProcessManager
from .service import ServiceManager
from .registry import RegistryManager
from .file import FileManager
from .screenshot import ScreenshotCapture
from .keylog import Keylogger
from .webcam import WebcamCapture
from .microphone import MicrophoneCapture
from .clipboard import ClipboardMonitor
from .browser import BrowserExtractor

__all__ = [
    "CredentialHarvester",
    "Credential",
    "LSASSDumper",
    "SAMDumper",
    "KerberosHandler",
    "TokenManager",
    "ProcessManager",
    "ServiceManager",
    "RegistryManager",
    "FileManager",
    "ScreenshotCapture",
    "Keylogger",
    "WebcamCapture",
    "MicrophoneCapture",
    "ClipboardMonitor",
    "BrowserExtractor"
]
