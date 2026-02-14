#!/bin/bash

set -e

echo "🚀 Starting deployment for v1.0.111 - Module-level imports fix"
echo "================================================"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${GREEN}✓${NC} $1"
}

print_error() {
    echo -e "${RED}✗${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}⚠${NC} $1"
}

# Check if we're in the right directory
if [ ! -f "mta.yaml" ]; then
    print_error "mta.yaml not found! Please run this script from the project root."
    exit 1
fi

# Verify version
VERSION=$(grep "^version:" mta.yaml | awk '{print $2}')
if [ "$VERSION" != "1.0.111" ]; then
    print_error "Version mismatch! Expected 1.0.111, found $VERSION"
    exit 1
fi
print_status "Version confirmed: $VERSION"

# Build the project
print_status "Building MTA project..."
mbt build -p cf

# Check if MTAR was created
MTAR_FILE="mta_archives/earningsai-platform_1.0.111.mtar"
if [ ! -f "$MTAR_FILE" ]; then
    print_error "MTAR file not found at $MTAR_FILE"
    exit 1
fi
print_status "Build complete: $MTAR_FILE"

# Deploy to Cloud Foundry
print_status "Deploying to Cloud Foundry..."
cf deploy "$MTAR_FILE"

print_status "Deployment complete!"
echo ""
echo "================================================"
echo "✅ v1.0.111 deployed successfully!"
echo ""
echo "🔧 Changes in this version:"
echo "  - Moved tempfile, shutil, threading to module-level imports"
echo "  - Fixed variable scoping issue causing 'tempfile referenced before assignment' error"
echo "  - Ensures thread-safe access to these modules"
echo ""
echo "🧪 Testing needed:"
echo "  1. Upload a file"
echo "  2. Select Option 2 (Permanent Storage/Create Embeddings)"
echo "  3. Verify no 'tempfile' error occurs"
echo "  4. Confirm embedding creation succeeds"
