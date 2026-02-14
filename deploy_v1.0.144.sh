#!/bin/bash

# Deployment Script for v1.0.144 - Worker Concurrency Fix
# This script deploys the critical fix for blocking/freezing requests

echo "=========================================="
echo "Deploying v1.0.144 - Worker Concurrency Fix"
echo "=========================================="
echo ""
echo "Changes in this version:"
echo "  - Procfile: Changed from 1 worker to 2 workers × 4 threads (8 concurrent requests)"
echo "  - mta.yaml: Increased memory from 6G to 12G"
echo "  - Removed redundant command line from mta.yaml"
echo ""
echo "Fix: Long-running requests (file uploads) no longer block other requests"
echo "     (Document Library, Agent Directory, Chat)"
echo ""
echo "=========================================="

# Build MTA
echo "Step 1: Building MTA archive..."
mbt build

if [ $? -ne 0 ]; then
    echo "❌ MTA build failed!"
    exit 1
fi

echo "✅ MTA build successful!"
echo ""

# Deploy
echo "Step 2: Deploying to Cloud Foundry..."
cf deploy mta_archives/earningsai-platform_1.0.144.mtar

if [ $? -ne 0 ]; then
    echo "❌ Deployment failed!"
    exit 1
fi

echo "✅ Deployment successful!"
echo ""
echo "=========================================="
echo "Post-Deployment Steps:"
echo "=========================================="
echo "1. Wait 2-3 minutes for application to fully start"
echo "2. Test concurrent requests:"
echo "   a. Upload a password-protected PDF file"
echo "   b. While upload is processing, click Document Library"
echo "   c. While upload is processing, click Agent Directory"
echo "   d. Verify all 3 requests complete successfully"
echo ""
echo "3. Monitor logs for worker activity:"
echo "   cf logs earningsai-backend --recent"
echo ""
echo "4. Check memory usage:"
echo "   cf app earningsai-backend"
echo "   (Should see ~8-10GB used with 12GB allocated)"
echo ""
echo "=========================================="
echo "Expected Behavior:"
echo "=========================================="
echo "✅ File uploads don't block other requests"
echo "✅ Document Library loads immediately"
echo "✅ Agent Directory loads immediately"
echo "✅ Multiple users can use the app simultaneously"
echo ""
echo "If you see issues:"
echo "- Check logs: cf logs earningsai-backend --recent"
echo "- Restart app: cf restart earningsai-backend"
echo ""
echo "Deployment v1.0.144 complete!"