#!/bin/bash

# v1.0.143 Deployment Script
# Fix: 504 Gateway Timeout - Reduced LLM max_tokens from 200000 to 32768

echo "========================================"
echo "Deploying v1.0.143: LLM Timeout Fix"
echo "========================================"
echo ""
echo "Changes:"
echo "- Reduced MODEL_CONFIG max_tokens from 200000 to 32768"
echo "- Prevents memory exhaustion (OOM/SIGKILL)"
echo "- Ensures LLM calls complete within 180s approuter timeout"
echo "- Fixes 504 Gateway Timeout errors"
echo ""

# Build MTA
echo "Building MTA archive..."
mbt build -t ./ 2>&1 | tee build_v1.0.143.log

if [ $? -ne 0 ]; then
    echo "❌ Build failed! Check build_v1.0.143.log for details"
    exit 1
fi

echo "✅ Build successful"
echo ""

# Deploy
echo "Deploying to Cloud Foundry..."
cf deploy earningsai-platform_1.0.143.mtar 2>&1 | tee deploy_v1.0.143.log

if [ $? -ne 0 ]; then
    echo "❌ Deployment failed! Check deploy_v1.0.143.log for details"
    exit 1
fi

echo ""
echo "========================================"
echo "✅ v1.0.143 Deployed Successfully"
echo "========================================"
echo ""
echo "CRITICAL: Test immediately with query that caused 504:"
echo '  "do you have tax information"'
echo ""
echo "Expected behavior:"
echo "  - Vector search completes in <5s"
echo "  - LLM generation completes in <150s"
echo "  - Total response time <180s (no 504)"
echo "  - No worker OOM/SIGKILL errors"
echo ""
echo "Monitor with:"
echo "  cf logs earningsai-backend --recent | grep -E '(timeout|504|SIGKILL|LLM|orchestration)'"
echo ""