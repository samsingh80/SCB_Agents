#!/bin/bash

# Deployment Script for v1.0.163-test
# Async Callback Removal Test Version
# Date: 2026-02-08

set -e  # Exit on any error

echo "======================================"
echo "Deploying v1.0.163-test"
echo "ASYNC CALLBACK REMOVAL TEST"
echo "======================================"

# Verify version
VERSION=$(cat earningsai-backend/version.txt | tr -d '\n')
echo "Version: $VERSION"

if [ "$VERSION" != "1.0.163-test" ]; then
    echo "ERROR: Version mismatch! Expected 1.0.163-test, got $VERSION"
    exit 1
fi

# Build MTA archive
echo ""
echo "Step 1: Building MTA archive..."
mbt build

# Check if build succeeded
if [ ! -f "mta_archives/SCB_Agents_1.0.163-test.mtar" ]; then
    echo "ERROR: MTA build failed - .mtar file not found"
    exit 1
fi

echo "✓ Build successful: SCB_Agents_1.0.163-test.mtar"

# Deploy to Cloud Foundry
echo ""
echo "Step 2: Deploying to Cloud Foundry..."
cf deploy mta_archives/SCB_Agents_1.0.163-test.mtar

# Check deployment status
echo ""
echo "Step 3: Checking deployment status..."
cf apps | grep earningsai-backend

echo ""
echo "======================================"
echo "✅ Deployment Complete: v1.0.163-test"
echo "======================================"
echo ""
echo "Changes in this version:"
echo "  - Removed async callback implementation"
echo "  - Reverted to synchronous query processing"
echo "  - No more 202 ACCEPTED responses"
echo "  - Returns HTTP 200 OK with result"
echo ""
echo "Testing Instructions:"
echo "  1. Open Joule"
echo "  2. Ask a simple question"
echo "  3. Wait 15-20 seconds"
echo "  4. Verify result appears in chat"
echo ""
echo "Comparison: v1.0.162 (async callback with 401)"
echo "          → v1.0.163-test (sync with direct response)"
echo ""
echo "See ASYNC_CALLBACK_REMOVED_v1.0.163.md for details"
echo "======================================"