#!/bin/bash

# ============================================================================
# Deployment Script for v1.0.157
# JOULE AI INTEGRATION
# ============================================================================

set -e  # Exit on any error

echo "=========================================="
echo "Starting Deployment v1.0.157"
echo "JOULE AI INTEGRATION"
echo "=========================================="

# Version information
VERSION="1.0.157"
DESCRIPTION="Added Joule AI Assistant button in header"

echo ""
echo "Changes in this deployment:"
echo "- Added Joule AI Assistant button in header bar"
echo "- Icon: sap-icon://BusinessSuiteInAppSymbols/icon-ai"
echo "- Opens Joule in new window on click"
echo "- Added onJoulePress handler to Home controller"
echo ""

# Build MTA archive
echo "Step 1: Building MTA archive..."
mbt build

# Deploy to Cloud Foundry
echo ""
echo "Step 2: Deploying to Cloud Foundry..."
cf deploy mta_archives/earningsai-platform_1.0.157.mtar

echo ""
echo "=========================================="
echo "Deployment Complete!"
echo "Version: $VERSION"
echo "=========================================="
echo ""
echo "Please verify:"
echo "1. Joule AI button appears in header (left of notifications bell)"
echo "2. Button shows AI icon (robot/brain symbol)"
echo "3. Tooltip says 'Ask Joule AI Assistant'"
echo "4. Clicking button opens Joule documentation"
echo "5. Toast message appears: 'Opening Joule AI Assistant...'"
echo ""
echo "Note: Replace Joule URL with actual SAP BTP Joule endpoint when available"
echo ""
