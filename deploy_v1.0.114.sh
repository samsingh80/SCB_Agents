#!/bin/bash

# Deployment Script for v1.0.114
# Stream timeout fix: Create stream with 600s timeout from start

echo "=========================================="
echo "EarningsAI Platform Deployment v1.0.114"
echo "Stream timeout fix (v1.0.113 didn't work)"
echo "=========================================="

# Check if logged in to Cloud Foundry
if ! cf target &> /dev/null; then
    echo "❌ Not logged in to Cloud Foundry. Please login first:"
    echo "   cf login -a https://api.cf.us10-001.hana.ondemand.com"
    exit 1
fi

echo ""
echo "Current target:"
cf target

echo ""
echo "📋 Changes in this deployment:"
echo "1. ✅ REAL FIX: Stream created with timeout=600 from start (not 60s + extend)"
echo "2. ✅ Removed extend_timeout() call (no longer needed)"
echo "3. ✅ Improved error handling in consent_manager"
echo "4. ⚠️  DB Permission Error (258) still causes 52s delay (workflow still works)"
echo ""
echo "💡 Why v1.0.113 didn't work:"
echo "   - Generator captures start_time when first called"
echo "   - extend_timeout() called too late (after generator started)"
echo "   - Generator still used original 60s timeout"
echo ""
echo "💡 v1.0.114 fix:"
echo "   - Pass timeout=600 when creating stream"
echo "   - Generator starts with correct 600s timeout from beginning"
echo ""

read -p "Continue with deployment? (y/n) " -n 1 -r
echo
if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    echo "Deployment cancelled."
    exit 1
fi

echo ""
echo "🏗️  Building MTA archive..."
mbt build

if [ $? -ne 0 ]; then
    echo "❌ Build failed!"
    exit 1
fi

echo ""
echo "📦 Deploying to Cloud Foundry..."
cf deploy mta_archives/earningsai-platform_1.0.114.mtar

if [ $? -ne 0 ]; then
    echo "❌ Deployment failed!"
    exit 1
fi

echo ""
echo "✅ Deployment completed successfully!"
echo ""
echo "🔍 Critical verification in logs:"
echo "1. Should see: 'Created progress stream: ... (timeout: 600s)'"
echo "2. Should NOT see: 'Extended timeout for stream'"
echo "3. Should NOT see: 'Stream ... timeout after 60s'"
echo ""
echo "⚠️  Known Issue - DB Permission Error:"
echo "   - Consent response still takes 52s due to (258, insufficient privilege)"
echo "   - Workflow WILL complete successfully (polling detects consent)"
echo "   - User sees 'Processing...' for 52s before confirmation"
echo "   - To fix: Grant UPDATE permission on USER_CONSENTS table"
echo ""
echo "📊 Monitor logs:"
echo "   cf logs earningsai-backend --recent"
echo ""
