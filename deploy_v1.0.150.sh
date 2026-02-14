#!/bin/bash

# Deployment Script for v1.0.150
# CRITICAL FIX: Database connection leak in upload thread causing worker blocking

echo "=========================================="
echo "Deploying v1.0.150 - CONNECTION LEAK FIX"
echo "=========================================="
echo ""
echo "Fix: Database connection leak in api_proxy.py upload thread"
echo "Impact: Fixes worker blocking after first upload"
echo ""

# Build MTA
echo "Building MTA..."
mbt build

# Deploy
echo "Deploying to BTP..."
cf deploy mta_archives/earningsai-platform_1.0.150.mtar

echo ""
echo "Deployment complete!"
echo ""
echo "CRITICAL CHANGES:"
echo "- Added finally block in api_proxy.py process_file() function"
echo "- Guarantees database connection release even on errors"
echo "- Fixes thread cleanup to prevent worker blocking"
echo ""
echo "TESTING REQUIRED:"
echo "1. Upload first document (should complete)"
echo "2. Verify logs show: '✓ Database connection released in upload finally block'"
echo "3. Upload second document immediately (should NOT hang)"
echo "4. Run query on documents (should NOT hang)"
echo ""
echo "Expected Behavior:"
echo "- First upload: Completes with connection release log"
echo "- Second upload: Reaches backend and processes normally"
echo "- Queries: Work immediately after uploads"
echo ""