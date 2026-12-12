#!/bin/bash
# build.sh — macOS Implant Builder

set -e

echo "╔═══════════════════════════════════════════════════════════════╗"
echo "║   HAVEN ULTIMATE — macOS Implant Builder                      ║"
echo "╚═══════════════════════════════════════════════════════════════╝"

# Check dependencies
echo "[*] Checking dependencies..."

if ! command -v clang &> /dev/null; then
    echo "[-] clang not found. Install Xcode command line tools."
    exit 1
fi

if ! command -v curl-config &> /dev/null; then
    echo "[-] libcurl not found. Install: brew install curl"
    exit 1
fi

if ! command -v openssl &> /dev/null; then
    echo "[-] openssl not found. Install: brew install openssl"
    exit 1
fi

# Get compiler flags
CFLAGS=$(curl-config --cflags)
LDFLAGS=$(curl-config --libs)
LDFLAGS="$LDFLAGS -framework CoreFoundation -framework ApplicationServices"
LDFLAGS="$LDFLAGS -framework Carbon -framework IOKit"
LDFLAGS="$LDFLAGS -lssl -lcrypto -lm -lpthread -ldl"

# Build variants
build_variant() {
    local name=$1
    local flags=$2
    local output=$3
    
    echo "[*] Building $name..."
    
    clang -O2 -s $CFLAGS $flags \
        -D_GNU_SOURCE \
        -D_DEFAULT_SOURCE \
        beacon.c \
        -o "dist/$output" \
        $LDFLAGS
    
    if [ -f "dist/$output" ]; then
        local size=$(du -h "dist/$output" | cut -f1)
        echo "[+] Built: dist/$output ($size)"
    else
        echo "[-] Failed to build $name"
        return 1
    fi
}

# Create dist directory
mkdir -p dist

# Build variants
build_variant "Standard" "" "beacon"
build_variant "Static" "-static" "beacon_static"
build_variant "Minimal" "-D MINIMAL_MODE -Os" "beacon_minimal"

# Codesign (if available)
if command -v codesign &> /dev/null; then
    echo "[*] Signing binaries..."
    for f in dist/*; do
        if [ -f "$f" ]; then
            codesign -s - "$f" 2>/dev/null || true
            echo "[+] Signed: $f"
        fi
    done
fi

echo ""
echo "╔═══════════════════════════════════════════════════════════════╗"
echo "║  Build complete!                                             ║"
echo "║  Output: implant/macos/dist/                                 ║"
echo "╚═══════════════════════════════════════════════════════════════╝"
ls -la dist/
