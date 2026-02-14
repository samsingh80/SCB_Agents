#!/bin/bash

# ==============================================================================
# DEPLOYMENT SCRIPT FOR v1.0.129
# ==============================================================================
# AUTO-ROUTING TO LOCAL AI: Eliminated consent polling - Copyright-protected 
# documents now automatically route to Local AI without user interaction
#
# CHANGES:
# 1. decision_engine.py: Changed copyright detection to return APPROVED with 
#    auto_routed flag and processing_method='local_ai'
# 2. api_proxy.py: Removed entire NEEDS_REVIEW branch (300+ lines of consent 
#    polling logic) - only APPROVED and REJECTED paths remain
# 3. mta.yaml: Updated description to reflect auto-routing approach
#
# IMPACT:
# - No more consent workflow hanging issues
# - Copyright-protected documents automatically use Local AI
# - Simplified architecture (no polling, no timeouts, no database sync issues)
# - Still privacy-compliant (Local Ollama protects copyrighted content)
# ==============================================================================

set -e  # Exit on error

echo "=========================================="
echo "DEPLOYING v1.0.129 - AUTO-ROUTING TO LOCAL AI"
echo "=========================================="
echo ""

# Check if logged in to CF
if ! cf target > /dev/null 2>&1; then
    echo "❌ ERROR: Not logged in to Cloud Foundry"
    echo "Please run: cf login"
    exit 1
fi

echo "✓ Cloud Foundry target verified"
echo ""

# Show current target
echo "Current CF Target:"
cf target
echo ""

# Confirm deployment
read -p "⚠️  Deploy v1.0.129 (AUTO-ROUTING TO LOCAL AI)? This eliminates consent polling. (y/n) " -n 1 -r
echo ""
if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    echo "Deployment cancelled."
    exit 0
fi

echo ""
echo "=========================================="
echo "STEP 1: Building MTA Archive"
echo "=========================================="
mbt build -t ./

if [ $? -ne 0 ]; then
    echo "❌ ERROR: MTA build failed"
    exit 1
fi

echo "✓ MTA build successful"
echo ""

echo "=========================================="
echo "STEP 2: Deploying to Cloud Foundry"
echo "=========================================="
cf deploy mta_archives/earningsai-platform_1.0.129.mtar

if [ $? -ne 0 ]; then
    echo "❌ ERROR: Deployment failed"
    exit 1
fi

echo ""
echo "=========================================="
echo "✓ DEPLOYMENT SUCCESSFUL - v1.0.129"
echo "=========================================="
echo ""
echo "CHANGES DEPLOYED:"
echo "  • Copyright detection now auto-approves with Local AI routing"
echo "  • Removed 300+ lines of consent polling logic from api_proxy.py"
echo "  • Eliminated NEEDS_REVIEW workflow branch"
echo "  • No more user consent required for copyright-protected documents"
echo ""
echo "TESTING:"
echo "  1. Upload a document with third-party copyright"
echo "  2. Verify it processes automatically (no consent prompt)"
echo "  3. Verify it uses Local AI (check progress messages)"
echo "  4. Confirm no hanging or waiting issues"
echo ""
echo "Expected Behavior:"
echo "  - GateKeeper detects copyright → Auto-approves with local_ai flag"
echo "  - Document routes directly to Local AI Agent"
echo "  - Processing completes without user interaction"
echo ""
echo "=========================================="
