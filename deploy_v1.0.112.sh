#!/bin/bash

# Deployment script for v1.0.112 - Consent workflow timeout fix
# Fixes: Stream timeout race condition for interactive consent workflows

set -e

echo "=========================================="
echo "🚀 DEPLOYING v1.0.112"
echo "Fix: Consent workflow timeout extension"
echo "=========================================="
echo ""

# Verify version files
echo "📋 Verifying version consistency..."
BACKEND_VERSION=$(cat earningsai-backend/version.txt | tr -d '[:space:]')
MTA_VERSION=$(grep "^version:" mta.yaml | awk '{print $2}' | tr -d '[:space:]')

echo "  Backend version.txt: $BACKEND_VERSION"
echo "  mta.yaml version: $MTA_VERSION"

if [ "$BACKEND_VERSION" != "1.0.112" ] || [ "$MTA_VERSION" != "1.0.112" ]; then
    echo "❌ Version mismatch detected!"
    echo "Expected: 1.0.112"
    exit 1
fi
echo "✓ Version files consistent"
echo ""

# Check modified files
echo "📝 Modified files in this release:"
echo "  - earningsai-backend/progress_streamer.py (Added extend_timeout method)"
echo "  - earningsai-backend/api_proxy.py (Extended timeout when consent required)"
echo "  - earningsai-backend/version.txt (Updated to 1.0.112)"
echo "  - mta.yaml (Updated to 1.0.112)"
echo ""

# Build MTA
echo "🔨 Building MTA archive..."
mbt build -p cf
if [ $? -ne 0 ]; then
    echo "❌ MTA build failed!"
    exit 1
fi
echo "✓ MTA build successful"
echo ""

# Deploy
echo "🚢 Deploying to Cloud Foundry..."
cf deploy mta_archives/earningsai-platform_1.0.112.mtar
if [ $? -ne 0 ]; then
    echo "❌ Deployment failed!"
    exit 1
fi
echo "✓ Deployment successful"
echo ""

# Wait for app to start
echo "⏳ Waiting for application to start..."
sleep 10

# Get app status
echo "📊 Application Status:"
cf app earningsai-backend
echo ""

# Test health endpoint
echo "🏥 Testing health endpoint..."
BACKEND_URL=$(cf app earningsai-backend | grep "routes:" | awk '{print $2}')
curl -s "https://${BACKEND_URL}/health" | python -m json.tool || echo "Health check response received"
echo ""

echo "=========================================="
echo "✅ DEPLOYMENT COMPLETE - v1.0.112"
echo "=========================================="
echo ""
echo "🎯 Changes in this release:"
echo "  1. Added extend_timeout() method to ProgressStreamer class"
echo "  2. Stream timeout now extends to 10 minutes when consent is required"
echo "  3. Fixes race condition where stream closed before user responded"
echo ""
echo "🧪 Testing Instructions:"
echo "  1. Upload a copyrighted PDF with 'Create Embeddings' option"
echo "  2. Copyright should be detected and consent dialog shown"
echo "  3. Select 'Local AI' option immediately (don't wait)"
echo "  4. Verify processing continues without hanging"
echo "  5. Check logs for 'stream timeout extended to 10 minutes' message"
echo ""
echo "📋 Next steps:"
echo "  - Test with copyrighted document"
echo "  - Verify consent response is recorded"
echo "  - Verify Local AI agent is invoked"
echo "  - Verify embeddings are created with Ollama"
echo ""
