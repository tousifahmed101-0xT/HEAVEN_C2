#!/usr/bin/env python3
"""
HAVEN ULTIMATE — Setup Script
Package installation and configuration
"""

import os
import sys
import subprocess
from setuptools import setup, find_packages

# ─── Read Requirements ──────────────────────────────────────────

def read_requirements():
    """Read requirements from requirements.txt"""
    req_file = os.path.join(os.path.dirname(__file__), "requirements.txt")
    if os.path.exists(req_file):
        with open(req_file, 'r') as f:
            return [line.strip() for line in f if line.strip() and not line.startswith('#')]
    return []

# ─── Read README ───────────────────────────────────────────────

def read_readme():
    """Read README.md content"""
    readme_file = os.path.join(os.path.dirname(__file__), "README.md")
    if os.path.exists(readme_file):
        with open(readme_file, 'r') as f:
            return f.read()
    return "HAVEN ULTIMATE — Complete C2 Framework"

# ─── Setup ──────────────────────────────────────────────────────

setup(
    name="haven-c2",
    version="3.0.0",
    author="HAVEN C2 Framework",
    author_email="contact@haven-c2.framework",
    description="Complete C2 Framework — All Features Unlocked",
    long_description=read_readme(),
    long_description_content_type="text/markdown",
    url="https://github.com/haven-c2/haven-ultimate",
    
    packages=find_packages(),
    install_requires=read_requirements(),
    
    python_requires=">=3.10",
    
    entry_points={
        "console_scripts": [
            "haven=core.server:main",
        ],
    },
    
    include_package_data=True,
    zip_safe=False,
    
    classifiers=[
        "Development Status :: 5 - Production/Stable",
        "Intended Audience :: Security Professionals",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Topic :: Security",
        "Topic :: Security :: Penetration Testing",
    ],
    
    keywords="c2 framework cobalt-strike alternative red-team penetration-testing",
    
    project_urls={
        "Documentation": "https://github.com/haven-c2/haven-ultimate/wiki",
        "Source": "https://github.com/haven-c2/haven-ultimate",
        "Issues": "https://github.com/haven-c2/haven-ultimate/issues",
    },
)

# ─── Post-installation ─────────────────────────────────────────

if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("  HAVEN ULTIMATE — Installation Complete")
    print("=" * 60)
    print("\n  To start HAVEN:")
    print("    haven")
    print("    python3 -m core.server")
    print("\n  To deploy:")
    print("    ./deploy.sh")
    print("")
