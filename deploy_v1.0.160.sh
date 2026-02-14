#!/bin/bash

# Deployment Script for v1.0.160 - Chat Performance Optimization
# Changes:
# - Removed CODA Analysis (4-5s savings)
# - Removed Data Formatting step (4-6s savings)
# - Parallelized vector searches and context fetching
# - Optimized final analysis prompt with HTML formatting
# - Added performance tracking metrics
# Expected: 15-20 second response times (down from 40-50s)

set -e  # Exit on error

echo "======================================"
echo "🚀 Deploying v1.0.160 - Chat Optimization"
echo "======================================"
echo ""

# Version check
EXPECTED_VERSION="1.0.160"
ACTUAL_VERSION=$(cat earningsai-backend/version.txt | tr -d '[:space:]')

if [ "$ACTUAL_VERSION" != "$EXPECTED_VERSION" ]; then
    echo "❌ ERROR: Version mismatch!"
    echo "   Expected: $EXPECTED_VERSION"
    echo "   Found: $ACTUAL_VERSION"
    echo "   Please update earningsai-backend/version.txt"
    exit 1
fi

echo "✅ Version verified: $EXPECTED_VERSION"
echo ""

# Build MTA
echo "📦 Building MTA archive..."
mbt build -t ./ 2>&1 | tee build.log

if [ $? -ne 0 ]; then
    echo "❌ MTA build failed! Check build.log for details."
    exit 1
fi

echo "✅ MTA build completed"
echo ""

# Deploy
MTAR_FILE="earningsai_1.0.160.mtar"

if [ ! -f "$MTAR_FILE" ]; then
    echo "❌ ERROR: $MTAR_FILE not found!"
    exit 1
fi

echo "🚀 Deploying $MTAR_FILE to Cloud Foundry..."
cf deploy $MTAR_FILE 2>&1 | tee deploy.log

if [ $? -ne 0 ]; then
    echo "❌ Deployment failed! Check deploy.log for details."
    exit 1
fi

echo ""
echo "======================================"
echo "✅ Deployment v1.0.160 COMPLETED"
echo "======================================"
echo ""
echo "📊 Changes deployed:"
echo "   • Removed CODA Analysis (4-5s savings)"
echo "   • Removed Data Formatting (4-6s savings)"
echo "   • Parallelized vector searches"
echo "   • Optimized final analysis prompt"
echo "   • Added performance tracking"
echo ""
echo "🎯 Expected Performance:"
echo "   • Target: <25 seconds"
echo "   • Estimated: 15-20 seconds"
echo "   • Improvement: 50-60% reduction"
echo ""
echo "🧪 Testing Recommendations:"
echo "   1. Test simple query: 'What is DBS Bank revenue?'"
echo "   2. Test topic query: 'What topics were discussed?'"
echo "   3. Test quote query: 'What did management say?'"
echo "   4. Test complex query: 'Analyze DBS Bank trends'"
echo "   5. Check backend logs for performance metrics"
echo ""
echo "📊 Monitor performance metrics in logs:"
echo "   cf logs earningsai-backend --recent | grep 'PERFORMANCE METRICS'"
echo ""
echo "⚠️  If issues occur, rollback with:"
echo "   cp earningsai-backend/query_processor.py.backup_v1.0.159 earningsai-backend/query_processor.py"
echo "   echo '1.0.159' > earningsai-backend/version.txt"
echo "   ./deploy_v1.0.159.sh"
echo ""
echo "Deployment timestamp: $(date)"
echo "======================================"