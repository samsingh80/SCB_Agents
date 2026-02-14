#!/bin/bash

# Deployment Script for v1.0.168 - Joule Native UI Integration
# Fix: Removed custom sidebar wrapper, let Joule render its native UI

set -e

echo "=========================================="
echo "EarningsAI Platform Deployment v1.0.168"
echo "Fix: Joule Native UI Integration (Simplified)"
echo "=========================================="

# Navigate to project directory
cd "$(dirname "$0")"

# Build UI
echo ""
echo "Step 1: Building UI..."
cd earningsai-ui
npm run build
cd ..

# Build MTA
echo ""
echo "Step 2: Building MTA..."
mbt build -t .

# Deploy
echo ""
echo "Step 3: Deploying to Cloud Foundry..."
cf deploy earningsai-platform_1.0.168.mtar -f

echo ""
echo "=========================================="
echo "✅ Deployment v1.0.168 Complete!"
echo "=========================================="
echo ""
echo "Changes in this version:"
echo "- Removed custom sidebar header/wrapper that was constraining Joule"
echo "- Simplified to single div container for Joule's native UI"
echo "- Let Joule web client render its own interface naturally"
echo "- Kept 80/20 layout split (app 80%, Joule 20%)"
echo "- Used official SAP script tag integration method"
echo "- Cleaner, simpler implementation with fewer DOM elements"
echo ""
echo "Next steps:"
echo "1. Clear browser cache (Ctrl+Shift+Delete)"
echo "2. Open: https://s4hanad-s-development-40qq74qu-dev-earningsai-approuter.cfapps.us10.hana.ondemand.com"
echo "3. Verify Joule displays properly with its native purple UI"
echo "4. Confirm tiles visible on left 80%, Joule on right 20%"
echo ""