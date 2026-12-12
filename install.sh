#!/bin/bash
# ================================================================
# HAVEN ULTIMATE — Complete Dependency Installer
# Installs all requirements one by one with progress tracking
# ================================================================

set -e

# ─── Colors ──────────────────────────────────────────────────────

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
NC='\033[0m'

print_status() { echo -e "${BLUE}[*]${NC} $1"; }
print_success() { echo -e "${GREEN}[+]${NC} $1"; }
print_error() { echo -e "${RED}[-]${NC} $1"; }
print_header() { echo -e "\n${CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"; echo -e "${CYAN}  $1${NC}"; echo -e "${CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"; }

# ─── Check Python ──────────────────────────────────────────────

print_header "Checking Python Version"
python3 --version

# ─── Upgrade PIP ───────────────────────────────────────────────

print_header "Upgrading PIP"
pip3 install --upgrade pip

# ─── Core Framework ────────────────────────────────────────────

print_header "Installing Core Framework"

print_status "Installing aiohttp..."
pip3 install aiohttp==3.9.0

print_status "Installing aiohttp-jinja2..."
pip3 install aiohttp-jinja2==1.5.0

print_status "Installing aiohttp-session..."
pip3 install aiohttp-session==2.12.0

print_status "Installing aiofiles..."
pip3 install aiofiles==23.2.0

print_status "Installing uvloop..."
pip3 install uvloop==0.19.0

print_status "Installing pyyaml..."
pip3 install pyyaml==6.0

# ─── Cryptography ──────────────────────────────────────────────

print_header "Installing Cryptography"

print_status "Installing cryptography..."
pip3 install cryptography==41.0.0

print_status "Installing pycryptodome..."
pip3 install pycryptodome==3.19.0

# ─── Network ───────────────────────────────────────────────────

print_header "Installing Network Libraries"

print_status "Installing dnslib..."
pip3 install dnslib==0.9.24

print_status "Installing impacket..."
pip3 install impacket==0.11.0

print_status "Installing smbclient..."
pip3 install smbclient==0.2.3

print_status "Installing scapy..."
pip3 install scapy==2.5.0

print_status "Installing netifaces..."
pip3 install netifaces==0.11.0

# ─── Parsing & Processing ──────────────────────────────────────

print_header "Installing Parsing Libraries"

print_status "Installing beautifulsoup4..."
pip3 install beautifulsoup4==4.12.0

print_status "Installing lxml..."
pip3 install lxml==4.9.0

print_status "Installing python-magic..."
pip3 install python-magic==0.4.0

# ─── Reporting ─────────────────────────────────────────────────

print_header "Installing Reporting Libraries"

print_status "Installing jinja2..."
pip3 install jinja2==3.1.0

print_status "Installing pdfkit..."
pip3 install pdfkit==1.0.0

print_status "Installing python-docx..."
pip3 install python-docx==1.1.0

print_status "Installing reportlab..."
pip3 install reportlab==4.0.0

print_status "Installing weasyprint..."
pip3 install weasyprint==60.0

print_status "Installing markdown..."
pip3 install markdown==3.5.0

# ─── Dashboard ─────────────────────────────────────────────────

print_header "Installing Dashboard Libraries"

# Already installed: aiohttp-jinja2, aiohttp-session

# ─── System Utilities ──────────────────────────────────────────

print_header "Installing System Utilities"

print_status "Installing psutil..."
pip3 install psutil==5.9.0

print_status "Installing requests..."
pip3 install requests==2.31.0

print_status "Installing tqdm..."
pip3 install tqdm==4.66.0

print_status "Installing colorama..."
pip3 install colorama==0.4.6

print_status "Installing python-dotenv..."
pip3 install python-dotenv==1.0.0

# ─── Testing ───────────────────────────────────────────────────

print_header "Installing Testing Libraries"

print_status "Installing pytest..."
pip3 install pytest==7.4.0

print_status "Installing pytest-asyncio..."
pip3 install pytest-asyncio==0.21.0

print_status "Installing pytest-cov..."
pip3 install pytest-cov==4.1.0

# ─── Optional: Windows-Specific ───────────────────────────────

print_header "Installing Windows-Specific Libraries"

print_status "Installing pywin32..."
pip3 install pywin32==306

print_status "Installing wmi..."
pip3 install wmi==1.5.1

# ─── Optional: Linux-Specific ─────────────────────────────────

print_header "Installing Linux-Specific Libraries"

print_status "Installing cpuinfo..."
pip3 install cpuinfo==0.2.0

print_status "Installing pyinotify..."
pip3 install pyinotify==0.9.6

# ─── Optional: macOS-Specific ─────────────────────────────────

print_header "Installing macOS-Specific Libraries"

print_status "Installing pyobjc-framework-Cocoa..."
pip3 install pyobjc-framework-Cocoa==10.0

print_status "Installing pyobjc-framework-Quartz..."
pip3 install pyobjc-framework-Quartz==10.0

# ─── Development ───────────────────────────────────────────────

print_header "Installing Development Libraries"

print_status "Installing black..."
pip3 install black==23.0.0

print_status "Installing flake8..."
pip3 install flake8==6.0.0

print_status "Installing mypy..."
pip3 install mypy==1.5.0

print_status "Installing isort..."
pip3 install isort==5.12.0

# ─── Summary ───────────────────────────────────────────────────

print_header "Installation Complete!"

echo ""
echo -e "${GREEN}╔═══════════════════════════════════════════════════════════════╗${NC}"
echo -e "${GREEN}║  ✅ All dependencies installed successfully!                  ║${NC}"
echo -e "${GREEN}║                                                               ║${NC}"
echo -e "${GREEN}║  🚀 To start HAVEN:                                          ║${NC}"
echo -e "${GREEN}║     python3 haven.py                                          ║${NC}"
echo -e "${GREEN}║     ./haven.py                                                ║${NC}"
echo -e "${GREEN}║                                                               ║${NC}"
echo -e "${GREEN}║  📦 Installed Packages:                                      ║${NC}"
echo -e "${GREEN}║     $(pip3 list | wc -l) packages installed                  ║${NC}"
echo -e "${GREEN}╚═══════════════════════════════════════════════════════════════╝${NC}"
echo ""
