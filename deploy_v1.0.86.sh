#!/bin/bash

# Deployment script for v1.0.86 hotfix
# Critical: Fixes agent loading issue

echo "============================================"
echo "Deploying v1.0.86 - Import Error Hotfix"
echo "============================================"
echo ""

# Check if logged in
echo "Checking CF login status..."
cf target > /dev/null 2>&1
if [ $? -ne 0 ]; then
    echo "❌ Not logged in to Cloud Foundry"
    echo ""
    echo "Please log in first:"
    echo "  cf login --sso"
    echo ""
    echo "Then run this script again:"
    echo "  bash deploy_v1.0.86.sh"
    exit 1
fi

echo "✅ Logged in to Cloud Foundry"
echo ""

# Deploy
echo "Deploying MTA archive..."
echo "Archive: mta_archives/earningsai-platform_1.0.86.mtar"
echo ""

cd /Users/i550094/agents/scb_pa_final/SCB_Agents
cf deploy mta_archives/earningsai-platform_1.0.86.mtar

if [ $? -eq 0 ]; then
    echo ""
    echo "============================================"
    echo "✅ Deployment Successful!"
    echo "============================================"
    echo ""
    echo "Next steps:"
    echo "1. Clear browser cache (Cmd+Shift+R)"
    echo "2. Navigate to Home screen - verify agent tiles appear"
    echo "3. Navigate to Agent Directory - verify agents listed"
    echo "4. Test consent flow with SAP document"
    echo ""
else
    echo ""
    echo "============================================"
    echo "❌ Deployment Failed"
    echo "============================================"
    echo ""
    echo "Check the error messages above"
    echo ""
fi
