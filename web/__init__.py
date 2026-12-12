"""
HAVEN ULTIMATE — Web Package
Web dashboard, REST API, static files, and templates
"""

from .dashboard import WebDashboard
from .api import RESTAPI

__all__ = [
    "WebDashboard",
    "RESTAPI"
]
