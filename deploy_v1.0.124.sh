#!/bin/bash

# Deployment Script for v1.0.124 - DEBUG LOGGING: Added comprehensive logging to consent_manager.py
# Purpose: Diagnose why USER_CHOICE remains NULL in database when user responds to consent

set -e

echo "=========================================="
echo "Starting Deployment v1.0.124"
echo "DEBUG LOGGING: Consent Database Update Diagnostics"
echo "=========================================="
echo ""

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Verify version matches
echo "Verifying version files..."
BACKEND_VERSION=$(cat earningsai-backend/version.txt | tr -d '[:space:]')
MTA_VERSION=$(grep "^version:" mta.yaml | awk '{print $2}' | tr -d '[:space:]')

if [ "$BACKEND_VERSION" != "1.0.124" ] || [ "$MTA_VERSION" != "1.0.124" ]; then
    echo -e "${RED}❌ Version mismatch detected!${NC}"
    echo "Backend version: $BACKEND_VERSION"
    echo "MTA version: $MTA_VERSION"
    echo "Expected: 1.0.124"
    exit 1
fi

echo -e "${GREEN}✓ Version verified: 1.0.124${NC}"
echo ""

# Check if logged in to Cloud Foundry
echo "Checking Cloud Foundry login status..."
if ! cf target > /dev/null 2>&1; then
    echo -e "${RED}❌ Not logged in to Cloud Foundry${NC}"
    echo "Please run: cf login"
    exit 1
fi

echo -e "${GREEN}✓ Cloud Foundry login verified${NC}"
cf target
echo ""

# Build MTA archive
echo "=========================================="
echo "Building MTA Archive..."
echo "=========================================="
mbt build
if [ $? -ne 0 ]; then
    echo -e "${RED}❌ MTA build failed${NC}"
    exit 1
fi
echo -e "${GREEN}✓ MTA build successful${NC}"
echo ""

# Deploy to Cloud Foundry
echo "=========================================="
echo "Deploying to Cloud Foundry..."
echo "=========================================="
cf deploy mta_archives/earningsai_1.0.124.mtar
if [ $? -ne 0 ]; then
    echo -e "${RED}❌ Deployment failed${NC}"
    exit 1
fi
echo -e "${GREEN}✓ Deployment successful${NC}"
echo ""

# Wait for app to start
echo "Waiting for application to start..."
sleep 10

# Check application status
echo "=========================================="
echo "Checking Application Status..."
echo "=========================================="
cf apps | grep earningsai
echo ""

# Restart backend to ensure clean state
echo "Restarting earningsai-backend for clean state..."
cf restart earningsai-backend --strategy rolling
echo -e "${GREEN}✓ Backend restarted${NC}"
echo ""

echo "=========================================="
echo "Deployment v1.0.124 Complete!"
echo "=========================================="
echo ""
echo "🔍 NEXT STEPS - DIAGNOSTIC TESTING:"
echo "1. Upload a copyright-protected document"
echo "2. When prompted for consent, type '3' for Local AI"
echo "3. Observe if consent is accepted"
echo "4. Capture backend logs with:"
echo "   ${YELLOW}cf logs earningsai-backend --recent | grep CONSENT_DEBUG${NC}"
echo ""
echo "📋 WHAT THE LOGS WILL SHOW:"
echo "   - Whether record_user_response() is called"
echo "   - What consent_id and user_choice values are received"
echo "   - Whether UPDATE affects 0 rows (consent_id not found)"
echo "   - Any exceptions raised during database update"
echo ""
echo "🎯 EXPECTED OUTCOME:"
echo "   Logs will reveal the exact failure point in the consent workflow"
echo ""
echo "Deployment completed at: $(date)"
