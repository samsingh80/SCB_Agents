#!/bin/bash

# Deployment Script for v1.0.121
# CRITICAL FIX: Implemented keep-alive polling to prevent 504 Gateway Timeout during consent workflow
# Polls database every 2s with heartbeat events every 10s to maintain stream connection

echo "=========================================="
echo "Deploying EarningsAI Platform v1.0.121"
echo "CRITICAL FIX: Keep-Alive Consent Polling"
echo "=========================================="

# Check if logged in to Cloud Foundry
echo "Checking Cloud Foundry login status..."
cf target
if [ $? -ne 0 ]; then
    echo "Error: Not logged in to Cloud Foundry. Please run 'cf login' first."
    exit 1
fi

echo ""
echo "Current target:"
cf target

echo ""
echo "WARNING: This deployment includes critical changes to prevent 504 Gateway Timeout"
echo "Key Changes in v1.0.121:"
echo "  - Keep-alive polling: Polls database every 2 seconds"
echo "  - Heartbeat events: Emits progress every 10 seconds to prevent CF Router timeout"
echo "  - Stream stays open during consent wait (up to 5 minutes)"
echo "  - Fixes consent submission hang after user types choice"
echo ""

read -p "Continue with deployment? (yes/no): " confirm
if [ "$confirm" != "yes" ]; then
    echo "Deployment cancelled."
    exit 0
fi

# Build the MTA archive
echo ""
echo "Step 1: Building MTA archive..."
mbt build
if [ $? -ne 0 ]; then
    echo "Error: MTA build failed"
    exit 1
fi

# Deploy the MTA archive
echo ""
echo "Step 2: Deploying to Cloud Foundry..."
cf deploy mta_archives/earningsai-platform_1.0.121.mtar
if [ $? -ne 0 ]; then
    echo "Error: Deployment failed"
    exit 1
fi

echo ""
echo "=========================================="
echo "Deployment completed successfully!"
echo "=========================================="
echo ""
echo "Version: 1.0.121"
echo "Deployed at: $(date)"
echo ""
echo "CRITICAL CHANGES:"
echo "  ✓ Keep-alive polling implemented in api_proxy.py"
echo "  ✓ Database polling every 2 seconds for consent status"
echo "  ✓ Heartbeat events every 10 seconds to prevent timeout"
echo "  ✓ Stream remains open during consent wait (max 5 minutes)"
echo "  ✓ Fixed consent submission hang issue"
echo ""
echo "TESTING INSTRUCTIONS:"
echo "  1. Upload a copyright-protected document"
echo "  2. Select 'Permanent Storage' when prompted"
echo "  3. Type '3' to choose 'Use Local AI' option"
echo "  4. Verify: Stream should stay open with periodic '⏳ Still waiting...' messages"
echo "  5. Verify: After typing '3', processing should continue immediately"
echo "  6. Verify: No '504 Gateway Timeout' errors"
echo ""
echo "MONITORING:"
echo "  - Check backend logs: cf logs earningsai-backend --recent"
echo "  - Monitor consent polling: Look for 'Polling for consent' messages"
echo "  - Watch for heartbeat events in stream"
echo ""
echo "=========================================="
