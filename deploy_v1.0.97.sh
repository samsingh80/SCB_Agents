#!/bin/bash

# Deploy v1.0.97 - Upload 404 Syntax Error Fix
# This deployment fixes the nested f-string syntax error in api_proxy.py line 138
# that was preventing the api_proxy blueprint from loading, causing 404 errors

set -e

echo "=========================================="
echo "Deployment Script v1.0.97"
echo "Upload 404 Syntax Error Fix"
echo "=========================================="
echo ""

# Use the existing 1.0.95 archive (contains the 1.0.97 fixes)
MTAR_FILE="mta_archives/earningsai-platform_1.0.95.mtar"

if [ ! -f "$MTAR_FILE" ]; then
    echo "❌ Error: MTAR file not found: $MTAR_FILE"
    exit 1
fi

echo "📦 Using MTA archive: $MTAR_FILE"
echo ""

# Deploy
echo "🚀 Deploying to Cloud Foundry..."
cf deploy "$MTAR_FILE" -f

echo ""
echo "✅ Deployment initiated successfully!"
echo ""
echo "📋 Next steps:"
echo "1. Monitor deployment with: cf app earningsai-backend"
echo "2. Check logs with: cf logs earningsai-backend --recent"
echo "3. Verify upload endpoint at: https://[app-url]/api/upload"
echo ""
