#!/bin/bash

# Deployment Script for v1.0.172
# Fix: Flask async function compatibility issue

echo "========================================"
echo "Deployment v1.0.172"
echo "Fix: Flask async function compatibility"
echo "========================================"

# Check if logged in to CF
echo "Checking Cloud Foundry login status..."
cf target
if [ $? -ne 0 ]; then
    echo "ERROR: Not logged in to Cloud Foundry"
    echo "Please run: cf login"
    exit 1
fi

# Build MTA
echo ""
echo "Building MTA archive..."
mbt build
if [ $? -ne 0 ]; then
    echo "ERROR: MTA build failed"
    exit 1
fi

# Deploy
echo ""
echo "Deploying to Cloud Foundry..."
cf deploy mta_archives/earningsai-platform_1.0.172.mtar
if [ $? -ne 0 ]; then
    echo "ERROR: Deployment failed"
    exit 1
fi

echo ""
echo "========================================"
echo "Deployment completed successfully!"
echo "Version: 1.0.172"
echo "========================================"
echo ""
echo "Changes in this version:"
echo "- Fixed Flask async function compatibility"
echo "- Changed async def to regular def with asyncio.run()"
echo "- /joule/message/send endpoint now works correctly"
echo ""
echo "Next steps:"
echo "1. Test endpoint: POST /joule/message/send"
echo "2. Verify JSON-RPC 2.0 protocol works"
echo "3. Confirm no more 500 errors"