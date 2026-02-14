#!/bin/bash

# Deployment script for v1.0.161 - Joule Async Callback Support
# Description: Implements dual-mode chat endpoint (async callback for Joule, sync for Postman)

echo "=========================================="
echo "Starting deployment: v1.0.161"
echo "Feature: Joule Async Callback Integration"
echo "=========================================="

# Build MTA archive
echo "Building MTA archive..."
mbt build -t ./ --mtar earningsai-platform-v1.0.161.mtar

if [ $? -ne 0 ]; then
    echo "❌ MTA build failed"
    exit 1
fi

echo "✅ MTA build successful"

# Deploy to Cloud Foundry
echo "Deploying to Cloud Foundry..."
cf deploy earningsai-platform-v1.0.161.mtar

if [ $? -ne 0 ]; then
    echo "❌ Deployment failed"
    exit 1
fi

echo "✅ Deployment successful"

# Restart backend to ensure new code is loaded
echo "Restarting backend application..."
cf restart earningsai-backend

echo "=========================================="
echo "Deployment v1.0.161 completed successfully!"
echo "=========================================="
echo ""
echo "Key Changes:"
echo "  • Dual-mode /api/chat endpoint"
echo "  • Async callback support for Joule (HTTP 202 + callback URL)"
echo "  • Synchronous mode for Postman/Bruno (HTTP 200 + immediate result)"
echo "  • Background thread processing for async requests"
echo "  • OAuth token forwarding to callback URL"
echo ""
echo "Testing:"
echo "  • Test with Joule: Include 'callback_url' in request body"
echo "  • Test with Postman: Omit 'callback_url' for sync response"
echo ""