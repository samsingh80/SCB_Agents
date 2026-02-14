#!/bin/bash

# ============================================
# Deployment Script for v1.0.116
# Consent Stream Connection Fix
# ============================================

echo "🚀 Starting deployment of v1.0.116..."
echo ""
echo "📋 Changes in this version:"
echo "   - FIX: UI now sends stream_id with consent response"
echo "   - FIX: Backend queues event to notify waiting upload stream"
echo "   - FIX: Eliminates 5-minute timeout on consent workflows"
echo "   - TARGET: < 1 second from user typing '3' to processing continues"
echo ""

# Backup current version
echo "📦 Backing up Makefile..."
if [ -f "Makefile" ]; then
    cp Makefile "Makefile_$(date +%Y%m%d%H%M%S).mta"
fi

# Build MTA
echo "🔨 Building MTA archive..."
mbt build -t ./ 2>&1 | tee build.log

if [ $? -ne 0 ]; then
    echo "❌ Build failed! Check build.log for details."
    exit 1
fi

# Check if MTAR exists
MTAR_FILE="earningsai-platform_1.0.116.mtar"
if [ ! -f "$MTAR_FILE" ]; then
    echo "❌ MTAR file not found: $MTAR_FILE"
    exit 1
fi

echo "✅ Build successful: $MTAR_FILE"
echo ""

# Deploy
echo "🚢 Deploying to Cloud Foundry..."
echo "   Target: development-40qq74qu space"
echo ""

cf deploy "$MTAR_FILE" -f

if [ $? -ne 0 ]; then
    echo "❌ Deployment failed!"
    exit 1
fi

echo ""
echo "✅ Deployment completed successfully!"
echo ""
echo "📊 Post-Deployment Checklist:"
echo "   1. Wait 30 seconds for app to fully start"
echo "   2. Clear browser cache (Ctrl+Shift+Del)"
echo "   3. Test with copyright-protected PDF:"
echo "      a. Upload PDF with copyright"
echo "      b. Type '3' when consent prompt appears"
echo "      c. Verify processing continues within 1 second"
echo "   4. Check logs: cf logs earningsai-backend --recent | grep consent"
echo ""
echo "Expected log entries:"
echo "   - '📝 Consent response received: ... stream=stream-...' (immediate)"
echo "   - '✓ Consent event queued for stream: stream-...' (immediate)"
echo ""
echo "🎯 Success Criteria:"
echo "   - Consent response time: < 1 second (vs 5 minutes previously)"
echo "   - No 'No stream_id provided' warnings in logs"
echo "   - Document processing continues immediately after typing '3'"
echo ""
