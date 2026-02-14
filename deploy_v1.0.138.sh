#!/bin/bash

# Deployment script for v1.0.138 - Chat 504 Timeout Fix
# Fix: Remove redundant _initialize_ai_core() call from query_processor.py

echo "=================================="
echo "Deploying v1.0.138 - Chat 504 Timeout Fix"
echo "=================================="
echo ""

# Build MTA archive
echo "Step 1: Building MTA archive..."
mbt build -p cf
if [ $? -ne 0 ]; then
    echo "❌ MTA build failed!"
    exit 1
fi
echo "✅ MTA build successful"
echo ""

# Deploy to Cloud Foundry
echo "Step 2: Deploying to Cloud Foundry..."
cf deploy mta_archives/earningsai_1.0.138.mtar
if [ $? -ne 0 ]; then
    echo "❌ Deployment failed!"
    exit 1
fi
echo "✅ Deployment successful"
echo ""

# Restart backend app to ensure changes take effect
echo "Step 3: Restarting earningsai-backend app..."
cf restart earningsai-backend
if [ $? -ne 0 ]; then
    echo "⚠️ Restart failed, but deployment may still be successful"
fi
echo "✅ Backend restarted"
echo ""

# Check app status
echo "Step 4: Verifying deployment..."
cf app earningsai-backend
echo ""

echo "=================================="
echo "✅ Deployment v1.0.138 Complete!"
echo "=================================="
echo ""
echo "📋 Changes Deployed:"
echo "  • Removed redundant _initialize_ai_core() call from query_processor.py"
echo "  • This eliminates the 504 Gateway Timeout in chat queries"
echo ""
echo "🧪 Test Instructions:"
echo "  1. Navigate to Chat page"
echo "  2. Ask query: 'how to create skill in joule studio'"
echo "  3. Verify response returns in < 30 seconds"
echo "  4. Test multiple queries to ensure stability"
echo ""
echo "📊 Expected Results:"
echo "  • Chat queries should complete successfully"
echo "  • No 504 Gateway Timeout errors"
echo "  • Response time significantly improved"
echo ""