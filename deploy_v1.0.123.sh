#!/bin/bash

# Deployment Script for v1.0.123 - CORS Preflight Fix for Consent Endpoint
# Fix: Added OPTIONS method handler to /api/consent/respond endpoint

echo "=========================================="
echo "Deploying v1.0.123 - CORS Preflight Fix"
echo "=========================================="

# Build MTA archive
echo "Building MTA archive..."
mbt build

# Check if build succeeded
if [ $? -ne 0 ]; then
    echo "❌ Build failed!"
    exit 1
fi

echo "✅ Build successful"

# Deploy to Cloud Foundry
echo "Deploying to Cloud Foundry..."
cf deploy mta_archives/earningsai-platform_1.0.123.mtar

# Check if deployment succeeded
if [ $? -ne 0 ]; then
    echo "❌ Deployment failed!"
    exit 1
fi

echo "✅ Deployment successful"

# Restart backend service to ensure fresh start
echo "Restarting backend service..."
cf restart earningsai-backend

echo "=========================================="
echo "✅ v1.0.123 Deployment Complete!"
echo "=========================================="
echo ""
echo "Changes deployed:"
echo "- Added OPTIONS method handler to /api/consent/respond"
echo "- Added CORS headers for preflight requests"
echo "- Request should now complete immediately with 202 status"
echo ""
echo "Test Steps:"
echo "1. Upload copyright-protected document"
echo "2. Type '3' when prompted for consent"
echo "3. Verify POST /api/consent/respond completes (not pending)"
echo "4. Verify backend polling loop detects consent"
echo "5. Verify document processing continues with Local AI"
echo ""
