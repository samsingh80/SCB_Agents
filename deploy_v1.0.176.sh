#!/bin/bash

echo "=========================================="
echo "Deployment Script for v1.0.176"
echo "Fix: format_success_response signature"
echo "=========================================="

# Build the MTA archive
echo ""
echo "Step 1: Building MTA archive..."
mbt build

# Check if build was successful
if [ $? -ne 0 ]; then
    echo "❌ Build failed. Please check the errors above."
    exit 1
fi

echo "✅ Build successful"

# Deploy the MTA archive
echo ""
echo "Step 2: Deploying to Cloud Foundry..."
cf deploy mta_archives/earningsai-platform_1.0.176.mtar

# Check if deployment was successful
if [ $? -ne 0 ]; then
    echo "❌ Deployment failed. Please check the errors above."
    exit 1
fi

echo ""
echo "=========================================="
echo "✅ Deployment Complete - v1.0.176"
echo "=========================================="
echo ""
echo "Changes in this version:"
echo "  - Fixed format_success_response() signature mismatch"
echo "  - Changed parameters to (content_items, context_data, request_id)"
echo "  - Updated joule_gateway.py to create ContextData object directly"
echo "  - Added missing imports (List, Union, ContextData)"
echo ""
echo "Next Steps:"
echo "  1. Test with Bruno using both string and integer IDs"
echo "  2. Verify 200 OK responses with no errors"
echo "  3. Confirm proper JSON-RPC 2.0 response format"
echo ""