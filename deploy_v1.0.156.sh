#!/bin/bash

# ============================================================================
# Deployment Script for v1.0.156
# HOME PAGE UI SIMPLIFICATION
# ============================================================================

set -e  # Exit on any error

echo "=========================================="
echo "Starting Deployment v1.0.156"
echo "HOME PAGE UI SIMPLIFICATION"
echo "=========================================="

# Version information
VERSION="1.0.156"
DESCRIPTION="Simplified home page header to show only 'Document Analysis Agent' title"

echo ""
echo "Changes in this deployment:"
echo "- Removed welcome header 'Welcome to EarningsAI'"
echo "- Removed subtitle 'What would you like to do today?'"
echo "- Removed system status banner"
echo "- Added single 'Document Analysis Agent' title"
echo ""

# Build MTA archive
echo "Step 1: Building MTA archive..."
mbt build

# Deploy to Cloud Foundry
echo ""
echo "Step 2: Deploying to Cloud Foundry..."
cf deploy mta_archives/earningsai-platform_1.0.156.mtar

echo ""
echo "=========================================="
echo "Deployment Complete!"
echo "Version: $VERSION"
echo "=========================================="
echo ""
echo "Please verify:"
echo "1. Home page displays single 'Document Analysis Agent' title"
echo "2. Welcome message and subtitle are removed"
echo "3. System status banner is removed"
echo "4. Navigation tiles and Quick Stats remain unchanged"
echo ""