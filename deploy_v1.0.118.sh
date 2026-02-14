#!/bin/bash

# Deployment Script for v1.0.118
# CRITICAL FIX: Removed duplicate /api/consent/respond endpoint

echo "=========================================="
echo "Deploying v1.0.118 - Duplicate Endpoint Fix"
echo "=========================================="
echo ""
echo "Changes in this version:"
echo "  - REMOVED duplicate /api/consent/respond endpoint from server.py"
echo "  - Endpoint was shadowing api_proxy.py Blueprint implementation"
echo "  - api_proxy.py has correct ProgressStreamer logic for consent workflow"
echo "  - Fixes 55+ second consent workflow hang"
echo ""

# Confirm deployment
read -p "Deploy to Cloud Foundry? (y/n): " confirm
if [ "$confirm" != "y" ]; then
    echo "Deployment cancelled"
    exit 0
fi

# Build and deploy
echo ""
echo "Building MTA archive..."
mbt build

if [ $? -ne 0 ]; then
    echo "❌ Build failed!"
    exit 1
fi

echo ""
echo "Deploying to Cloud Foundry..."
cf deploy mta_archives/earningsai-platform_1.0.118.mtar

if [ $? -ne 0 ]; then
    echo "❌ Deployment failed!"
    exit 1
fi

echo ""
echo "=========================================="
echo "✅ Deployment v1.0.118 Complete!"
echo "=========================================="
echo ""
echo "IMPORTANT: Test consent workflow immediately:"
echo "  1. Upload a copyright-protected document"
echo "  2. When consent request appears, type '3' for Local AI"
echo "  3. Verify response is received within 2-3 seconds (not 55+)"
echo "  4. Check backend logs for: '✓ Consent event queued for stream'"
echo ""
echo "Expected fix: UI POST /api/consent/respond now reaches"
echo "              api_proxy.py which queues event to stream"
echo ""
