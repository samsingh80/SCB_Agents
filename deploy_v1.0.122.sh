#!/bin/bash

# Deploy v1.0.122 - CRITICAL FIX: Fixed consent_id extraction bug
# GateKeeper now includes consent_id in response dict so api_proxy can properly track and poll for user consent responses

echo "=========================================="
echo "Deploying v1.0.122 - Consent ID Extraction Fix"
echo "=========================================="
echo ""
echo "CHANGES IN THIS VERSION:"
echo "  - Fixed GateKeeper to include 'consent_id' in response dict (line 302)"
echo "  - api_proxy can now extract consent_id from validation_result"
echo "  - Fixes 'consent_id: None' bug that prevented polling from working"
echo ""
echo "ROOT CAUSE:"
echo "  GateKeeper was setting decision['consent_id'] but returning"
echo "  a different 'response' dict that didn't include consent_id"
echo ""

# Build the MTA archive
echo "Building MTA archive..."
mbt build -t ./ 2>&1 | tee build_v1.0.122.log

if [ ${PIPESTATUS[0]} -ne 0 ]; then
    echo ""
    echo "❌ Build failed! Check build_v1.0.122.log for details"
    exit 1
fi

echo ""
echo "Build successful!"
echo ""

# Deploy to Cloud Foundry
echo "Deploying to Cloud Foundry..."
cf deploy earningsai-platform_1.0.122.mtar 2>&1 | tee deploy_v1.0.122.log

if [ ${PIPESTATUS[0]} -ne 0 ]; then
    echo ""
    echo "❌ Deployment failed! Check deploy_v1.0.122.log for details"
    exit 1
fi

echo ""
echo "=========================================="
echo "✅ Deployment v1.0.122 completed successfully!"
echo "=========================================="
echo ""
echo "TESTING INSTRUCTIONS:"
echo "  1. Upload a copyright-protected document (e.g., copyrighted PDF)"
echo "  2. Backend logs should show:"
echo "     - 'Consent request created: <UUID>'"
echo "     - '🔍 Extracted consent_id: <UUID>' (NOT None!)"
echo "     - 'Polling for consent response...'"
echo "  3. Type '3' in chat to use Local AI"
echo "  4. Verify workflow completes successfully"
echo ""
echo "EXPECTED FIX:"
echo "  - consent_id should be extracted correctly (not None)"
echo "  - Polling should work and wait for user response"
echo "  - User can type '1', '2', or '3' and processing continues"
echo ""
