#!/bin/bash

# Deployment script for v1.0.120
# BUGFIX: Fixed key name mismatch in api_proxy.py - checks requires_user_prompt instead of requires_user_consent

echo "=========================================="
echo "Deploying EarningsAI Platform v1.0.120"
echo "=========================================="
echo ""
echo "Fix: Key name mismatch in NEEDS_REVIEW handling"
echo "- Changed validation_result.get('requires_user_consent') to requires_user_prompt"
echo "- This fixes v1.0.119 bug where consent workflow completed without waiting"
echo ""

# Build MTA
echo "Building MTA archive..."
mbt build

if [ $? -ne 0 ]; then
    echo "❌ Build failed!"
    exit 1
fi

# Deploy
echo ""
echo "Deploying to Cloud Foundry..."
cf deploy mta_archives/earningsai-platform_1.0.120.mtar

if [ $? -ne 0 ]; then
    echo "❌ Deployment failed!"
    exit 1
fi

echo ""
echo "=========================================="
echo "✅ Deployment completed successfully!"
echo "=========================================="
echo ""
echo "Version: 1.0.120"
echo "Changes:"
echo "  - Fixed key name: requires_user_consent → requires_user_prompt"
echo "  - NEEDS_REVIEW branch now properly detects consent requirement"
echo "  - Stream will wait with 'waiting' status instead of completing"
echo ""
echo "Next steps:"
echo "1. Test with copyright-protected document"
echo "2. Verify consent prompt appears and waits for user input"
echo "3. Type '3' to select Local AI option"
echo "4. Confirm processing continues with Local AI after consent"
echo ""
