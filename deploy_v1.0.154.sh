#!/bin/bash

# Deployment script for v1.0.154 - Critical upload hang bug fix
# Fix: Added terminal events to close upload streams after embedding creation

echo "======================================"
echo "Deploying v1.0.154 - Upload Hang Fix"
echo "======================================"
echo ""
echo "Changes in this version:"
echo "- CRITICAL FIX: Added terminal event with stage='final' after embedding creation"
echo "- Fixed upload workflow hanging after first document with embeddings"
echo "- Fixed subsequent uploads not working even after logout/login"
echo "- All upload paths now properly emit terminal events to close streams"
echo ""
echo "Root Cause: Missing terminal event after embedding success in api_proxy.py"
echo "Impact: System completely unusable for multi-document upload"
echo ""

# Check if MTAR exists
MTAR_FILE="mta_archives/earningsai-platform_1.0.154.mtar"

if [ ! -f "$MTAR_FILE" ]; then
    echo "❌ ERROR: MTAR file not found at $MTAR_FILE"
    echo "Please run 'mbt build' first"
    exit 1
fi

echo "✓ MTAR file found: $MTAR_FILE"
echo ""

# Check CF login
echo "Checking Cloud Foundry login status..."
cf target > /dev/null 2>&1

if [ $? -ne 0 ]; then
    echo "❌ ERROR: Not logged into Cloud Foundry"
    echo ""
    echo "Please login first:"
    echo "  cf login -a https://api.cf.us10-001.hana.ondemand.com"
    echo ""
    exit 1
fi

echo "✓ Cloud Foundry login verified"
echo ""

# Show current target
echo "Current CF target:"
cf target
echo ""

# Confirm deployment
read -p "Deploy v1.0.154 to the above space? (yes/no): " confirm

if [ "$confirm" != "yes" ]; then
    echo "Deployment cancelled"
    exit 0
fi

echo ""
echo "Starting deployment..."
echo ""

# Deploy with cf deploy
cf deploy "$MTAR_FILE" -f

DEPLOY_EXIT_CODE=$?

echo ""
if [ $DEPLOY_EXIT_CODE -eq 0 ]; then
    echo "======================================"
    echo "✅ DEPLOYMENT SUCCESSFUL - v1.0.154"
    echo "======================================"
    echo ""
    echo "Critical Bug Fix Deployed:"
    echo "- Upload streams now properly close after embedding creation"
    echo "- Multi-document upload workflow restored"
    echo "- System fully operational for document processing"
    echo ""
    echo "Next Steps:"
    echo "1. Test first document upload with embeddings - should complete"
    echo "2. Test second document upload - should work without hang"
    echo "3. Test logout/login scenario - should work normally"
    echo "4. Monitor backend logs for proper stream lifecycle"
    echo ""
    echo "Backend logs:"
    echo "  cf logs earningsai-backend --recent"
    echo ""
else
    echo "======================================"
    echo "❌ DEPLOYMENT FAILED - v1.0.154"
    echo "======================================"
    echo ""
    echo "Exit code: $DEPLOY_EXIT_CODE"
    echo ""
    echo "Troubleshooting:"
    echo "1. Check error messages above"
    echo "2. Verify CF login: cf target"
    echo "3. Check MTAR file: ls -lh $MTAR_FILE"
    echo "4. Review logs: cf logs earningsai-backend --recent"
    echo ""
    exit $DEPLOY_EXIT_CODE
fi