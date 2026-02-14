#!/bin/bash

# Deployment Script for v1.0.127 - CONSENT POLLING FIX
# Fix: Database connection isolation issue in polling loop

echo "=========================================="
echo "🚀 Deploying v1.0.127 - CONSENT POLLING FIX"
echo "=========================================="
echo ""
echo "📋 Changes in this version:"
echo "  ✓ Fixed database connection isolation in consent polling loop"
echo "  ✓ Polling now creates fresh DB connection on each iteration"
echo "  ✓ Ensures latest committed consent data is visible"
echo "  ✓ UI will stop waiting within 2-3 seconds after consent submission"
echo ""
echo "🎯 Root Cause Fixed:"
echo "  - Thread A (upload) opened DB connection and started polling"
echo "  - Thread B (consent endpoint) updated consent in separate connection"
echo "  - Thread A's stale connection never saw the committed changes"
echo "  - Solution: Close and reopen DB connection on each poll iteration"
echo ""

# Build MTA archive
echo "📦 Building MTA archive..."
mbt build -p cf

if [ $? -ne 0 ]; then
    echo "❌ Build failed!"
    exit 1
fi

echo "✅ Build successful!"
echo ""

# Deploy to Cloud Foundry
echo "🚀 Deploying to Cloud Foundry..."
cf deploy mta_archives/earningsai-platform_1.0.127.mtar

if [ $? -ne 0 ]; then
    echo "❌ Deployment failed!"
    exit 1
fi

echo ""
echo "=========================================="
echo "✅ Deployment Complete - v1.0.127"
echo "=========================================="
echo ""
echo "🧪 Testing Instructions:"
echo "  1. Upload a document with copyright content"
echo "  2. Verify consent prompt appears in chat"
echo "  3. Type '3' to select Local AI option"
echo "  4. Verify UI stops showing 'Still waiting...' within 2-3 seconds"
echo "  5. Verify document processes with Local AI agent"
echo ""
echo "📊 Monitor logs for:"
echo "  - '✓ Consent received:' message (should appear within 2s)"
echo "  - '📊 Starting consent poll loop' message"
echo "  - Fresh DB connection creation on each poll"
echo ""
echo "🔧 Files Modified:"
echo "  - earningsai-backend/api_proxy.py (polling loop fix)"
echo "  - earningsai-backend/version.txt (1.0.127)"
echo "  - mta.yaml (1.0.127)"
echo ""
