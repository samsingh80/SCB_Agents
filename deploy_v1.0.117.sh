#!/bin/bash

echo "======================================"
echo "Deploying EarningsAI v1.0.117"
echo "Consent Debug: Comprehensive logging"
echo "======================================"

# Build MTA
echo ""
echo "📦 Building MTA archive..."
mbt build -t ./ 2>&1 | tee build.log

if [ $? -ne 0 ]; then
    echo "❌ Build failed! Check build.log for details."
    exit 1
fi

# Find the MTAR file
MTAR_FILE=$(ls -t *.mtar 2>/dev/null | head -1)

if [ -z "$MTAR_FILE" ]; then
    echo "❌ No MTAR file found!"
    exit 1
fi

echo "✅ Build successful: $MTAR_FILE"

# Deploy
echo ""
echo "🚀 Deploying to Cloud Foundry..."
cf deploy "$MTAR_FILE" -f 2>&1 | tee deploy.log

if [ $? -ne 0 ]; then
    echo "❌ Deployment failed! Check deploy.log for details."
    exit 1
fi

echo ""
echo "✅ Deployment successful!"
echo ""
echo "📋 Deployment Summary:"
echo "  Version: 1.0.117"
echo "  Changes: Added comprehensive debug logging to Chat controller"
echo "  Purpose: Trace why fetch() to /api/consent/respond never reaches backend"
echo ""
echo "🔍 Next Steps:"
echo "  1. Clear browser cache (Cmd+Shift+R / Ctrl+Shift+F5)"
echo "  2. Upload copyright-protected document"
echo "  3. Type '3' when prompted for consent"
echo "  4. Open browser console (F12) and capture ALL logs"
echo "  5. Check for:"
echo "     - '🔵 onSendMessage called'"
echo "     - '🟢 CONSENT PATH: Pending consent detected!'"
echo "     - '🔵 _submitConsentResponse CALLED!'"
echo "     - '📤 About to call fetch /api/consent/respond...'"
echo "     - '✅ Fetch response received' OR '🔴 Fetch CATCH block'"
echo ""
echo "======================================"
