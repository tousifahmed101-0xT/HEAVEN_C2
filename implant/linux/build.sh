#!/bin/bash
# build.sh — Linux Implant Builder

set -e

echo "╔═══════════════════════════════════════════════════════════════╗"
echo "║   HAVEN ULTIMATE — Linux Implant Builder                      ║"
echo "╚═══════════════════════════════════════════════════════════════╝"

# Check dependencies
echo "[*] Checking dependencies..."

if ! command -v gcc &> /dev/null; then
    echo "[-] gcc not found. Install: apt-get install gcc"
    exit 1
fi

if ! command -v curl-config &> /dev/null; then
    echo "[-] libcurl not found. Install: apt-get install libcurl4-openssl-dev"
    exit 1
fi

if ! command -v openssl &> /dev/null; then
    echo "[-] openssl not found. Install: apt-get install libssl-dev"
    exit 1
fi

if ! command -v pkg-config &> /dev/null; then
    echo "[-] pkg-config not found. Install: apt-get install pkg-config"
    exit 1
fi

# Get compiler flags
CFLAGS=$(pkg-config --cflags libcurl openssl)
LDFLAGS=$(pkg-config --libs libcurl openssl)
LDFLAGS="$LDFLAGS -lm -lpthread -ldl"

# Build variants
build_variant() {
    local name=$1
    local flags=$2
    local output=$3
    
    echo "[*] Building $name..."
    
    gcc -O2 -s $CFLAGS $flags \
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
build_variant "Debug" "-g -D DEBUG_MODE" "beacon_debug"

echo ""
echo "╔═══════════════════════════════════════════════════════════════╗"
echo "║  Build complete!                                             ║"
echo "║  Output: implant/linux/dist/                                 ║"
echo "╚═══════════════════════════════════════════════════════════════╝"
ls -la dist/
