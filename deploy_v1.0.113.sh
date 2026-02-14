#!/bin/bash

# Deployment Script for v1.0.113
# Critical fix: Extend timeout BEFORE GateKeeper validation for consent workflow

echo "=========================================="
echo "EarningsAI Platform Deployment v1.0.113"
echo "Critical fix: Extend timeout BEFORE GateKeeper validation"
echo "=========================================="

# Check if logged in to Cloud Foundry
if ! cf target &> /dev/null; then
    echo "❌ Not logged in to Cloud Foundry. Please login first:"
    echo "   cf login -a https://api.cf.us10-001.hana.ondemand.com"
    exit 1
fi

echo ""
echo "Current target:"
cf target

echo ""
echo "📋 Changes in this deployment:"
echo "1. ✅ Fixed: extend_timeout() now called BEFORE validate_document()"
echo "2. ✅ Removed duplicate consent handling code (lines 152-191)"
echo "3. ✅ Stream timeout extended to 600s before GateKeeper interactive consent"
echo "4. ⚠️  Known Issue: Database permission error (258) - needs investigation"
echo ""

read -p "Continue with deployment? (y/n) " -n 1 -r
echo
if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    echo "Deployment cancelled."
    exit 1
fi

echo ""
echo "🏗️  Building MTA archive..."
mbt build

if [ $? -ne 0 ]; then
    echo "❌ Build failed!"
    exit 1
fi

echo ""
echo "📦 Deploying to Cloud Foundry..."
cf deploy mta_archives/earningsai-platform_1.0.113.mtar

if [ $? -ne 0 ]; then
    echo "❌ Deployment failed!"
    exit 1
fi

echo ""
echo "✅ Deployment completed successfully!"
echo ""
echo "🔍 Next steps:"
echo "1. Test consent workflow with copyrighted document"
echo "2. Verify extend_timeout() is called before GateKeeper validation"
echo "3. Monitor for database permission error (258)"
echo "4. Check consent response endpoint timing"
echo ""
echo "📊 Monitor logs:"
echo "   cf logs earningsai-backend --recent"
echo ""
