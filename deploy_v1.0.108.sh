#!/bin/bash

# ================================================================
# DEPLOYMENT SCRIPT - v1.0.108
# Critical Bug Fixes: Copyright Detection + Local AI Routing
# ================================================================

set -e  # Exit on error

echo "================================================================"
echo "DEPLOYING VERSION 1.0.108 - CRITICAL BUG FIXES"
echo "================================================================"
echo ""
echo "Changes in this version:"
echo "  ✅ Bug Fix #1: Copyright detection false positives (decision_engine.py)"
echo "  ✅ Bug Fix #2: Local AI routing hang (api_proxy.py)"
echo ""
echo "================================================================"
echo ""

# Clean previous builds
echo "🧹 Cleaning previous builds..."
rm -f earningsai-platform_*.mtar
rm -rf .earningsai-platform_mta_build_tmp/
echo "✅ Cleanup complete"
echo ""

# Build MTA package
echo "🔨 Building MTA package..."
mbt build
echo "✅ Build complete"
echo ""

# Find the generated MTAR file
MTAR_FILE=$(ls -t earningsai-platform_*.mtar 2>/dev/null | head -n1)

if [ -z "$MTAR_FILE" ]; then
    echo "❌ ERROR: MTAR file not found!"
    exit 1
fi

echo "📦 Found MTAR: $MTAR_FILE"
echo ""

# Deploy to Cloud Foundry
echo "🚀 Deploying to Cloud Foundry..."
cf deploy "$MTAR_FILE" -f
echo ""

echo "================================================================"
echo "✅ DEPLOYMENT COMPLETE - v1.0.108"
echo "================================================================"
echo ""
echo "Testing checklist:"
echo "  1. Upload a personal document (no copyright) - should NOT show consent"
echo "  2. Upload a copyrighted document - should show consent dialog"
echo "  3. Select 'Use Local AI' (Option 3) - should route to Local AI Agent"
echo "  4. Verify document processing completes successfully"
echo ""
echo "For detailed testing scenarios, see: LOCAL_AI_CRITICAL_BUGS_FIXED.md"
echo "================================================================"
