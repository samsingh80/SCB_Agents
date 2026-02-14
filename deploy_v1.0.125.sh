#!/bin/bash

echo "🚀 Deploying v1.0.125 - Network Queueing Fix"
echo "=============================================="
echo ""
echo "📋 Changes in this version:"
echo "  ✅ Added separate /consent/* route in xs-app.json"
echo "  ✅ Updated UI to use /consent/respond endpoint"
echo "  ✅ Bypasses HTTP/2 connection pool conflicts"
echo ""
echo "🎯 Expected Result:"
echo "  - Consent requests complete in 1-2 seconds"
echo "  - No more 10-minute delays"
echo "  - USER_CHOICE correctly saved to database"
echo ""

# Build MTA
echo "📦 Building MTA archive..."
mbt build -t ./ 2>&1 | tee build.log

if [ $? -ne 0 ]; then
    echo "❌ Build failed! Check build.log for details"
    exit 1
fi

echo ""
echo "✅ Build successful!"
echo ""

# Deploy
echo "🚀 Deploying to Cloud Foundry..."
cf deploy earningsai-platform_1.0.125.mtar 2>&1 | tee deploy.log

if [ $? -ne 0 ]; then
    echo "❌ Deployment failed! Check deploy.log for details"
    exit 1
fi

echo ""
echo "✅ Deployment successful!"
echo ""
echo "🔍 Next Steps:"
echo "  1. Clear browser cache (Cmd+Shift+R / Ctrl+Shift+R)"
echo "  2. Upload copyright document"
echo "  3. Type '3' for Local AI consent"
echo "  4. Verify response saved within 1-2 seconds"
echo ""
echo "📊 Check database:"
echo "  SELECT * FROM EARNINGSAI_ECOSYSTEM.USER_CONSENTS ORDER BY CREATED_AT DESC LIMIT 5;"
echo ""
echo "Expected: USER_CHOICE = 'local_ai', CONSENT_STATUS = 'responded'"
echo ""
