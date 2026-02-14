#!/bin/bash

echo "========================================="
echo "Deploying v1.0.119 - Non-Blocking Consent"
echo "========================================="
echo ""
echo "CRITICAL FIX: Prevents 504 Gateway Timeout"
echo "- GateKeeper skips blocking wait_for_consent()"
echo "- Consent handled via event stream"
echo "- Upload stream stays alive"
echo ""

# Build MTA
echo "Building MTA archive..."
mbt build

# Deploy
echo "Deploying to Cloud Foundry..."
cf deploy mta_archives/earningsai-platform_1.0.119.mtar

echo ""
echo "========================================="
echo "Deployment Complete - v1.0.119"
echo "========================================="
echo ""
echo "Testing Instructions:"
echo "1. Upload a copyright-protected document"
echo "2. Select 'Permanent Storage' option"
echo "3. Wait for copyright consent prompt"
echo "4. Type '3' to select Local AI"
echo "5. Verify NO 504 timeout error"
echo "6. Check backend logs for non-blocking flow"
echo ""
echo "Expected behavior:"
echo "- Upload completes immediately with consent prompt"
echo "- No 5-minute blocking wait"
echo "- Stream stays open"
echo "- Consent response updates database"
echo ""
