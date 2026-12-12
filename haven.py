#!/usr/bin/env python3
"""
HAVEN ULTIMATE — Main Entry Point
Launches the HAVEN C2 Framework server
"""

import sys
import os

# Add current directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# ─── Check Python Version ──────────────────────────────────────

if sys.version_info < (3, 10):
    print("❌ HAVEN requires Python 3.10 or higher")
    print(f"   Current version: {sys.version}")
    sys.exit(1)

# ─── Check Dependencies ────────────────────────────────────────

try:
    import aiohttp
except ImportError:
    print("❌ Missing dependencies. Please run:")
    print("   pip3 install -r requirements.txt")
    sys.exit(1)

# ─── Import and Run ────────────────────────────────────────────

if __name__ == "__main__":
    try:
        from core.server import main
        main()
    except KeyboardInterrupt:
        print("\n\n[!] Shutting down HAVEN...")
        sys.exit(0)
    except ImportError as e:
        print(f"❌ Import error: {e}")
        print("   Make sure you're in the correct directory")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Error: {e}")
        sys.exit(1)
