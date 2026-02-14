#!/bin/bash

# Deployment Script for v1.0.164
# HTML Stripping Fix for Joule LLM Compatibility
# Date: 2026-02-08

set -e  # Exit on any error

echo "======================================"
echo "Deploying v1.0.164"
echo "HTML STRIPPING FIX"
echo "======================================"

# Verify version
VERSION=$(cat earningsai-backend/version.txt | tr -d '\n')
echo "Version: $VERSION"

if [ "$VERSION" != "1.0.164" ]; then
    echo "ERROR: Version mismatch! Expected 1.0.164, got $VERSION"
    exit 1
fi

# Build MTA archive
echo ""
echo "Step 1: Building MTA archive..."
mbt build

# Check if build succeeded
if [ ! -f "mta_archives/earningsai-platform_1.0.164.mtar" ]; then
    echo "ERROR: MTA build failed - .mtar file not found"
    exit 1
fi

echo "✓ Build successful: earningsai-platform_1.0.164.mtar"

# Deploy to Cloud Foundry
echo ""
echo "Step 2: Deploying to Cloud Foundry..."
cf deploy mta_archives/earningsai-platform_1.0.164.mtar

# Check deployment status
echo ""
echo "Step 3: Checking deployment status..."
cf apps | grep earningsai-backend

echo ""
echo "======================================"
echo "✅ Deployment Complete: v1.0.164"
echo "======================================"
echo ""
echo "Changes in this version:"
echo "  - Strip HTML tags from /api/chat response"
echo "  - Replace HTML entities (&nbsp;, &lt;, &gt;, &amp;)"
echo "  - Remove empty lines from output"
echo "  - Return clean plain text for Joule's LLM"
echo ""
echo "Root Cause Fixed:"
echo "  Joule's LLM post-processing was stripping HTML,"
echo "  leaving empty data: {} in final response"
echo ""
echo "Testing Instructions:"
echo "  1. Open Joule"
echo "  2. Ask a simple question"
echo "  3. Wait 15-20 seconds"
echo "  4. Verify clean plain text appears in chat"
echo ""
echo "Comparison: v1.0.163 (sync with HTML response)"
echo "          → v1.0.164 (sync with plain text response)"
echo ""
echo "See JOULE_HTML_STRIPPING_FIX_v1.0.164.md for details"
echo "======================================"