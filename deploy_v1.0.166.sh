#!/bin/bash

# ============================================================================
# Deployment Script for EarningsAI Platform v1.0.166
# ============================================================================
# 
# CRITICAL FIX: Joule UI Integration - Correct Source File
# 
# ROOT CAUSE IDENTIFIED:
# - v1.0.165 modified DESTINATION file: earningsai-approuter/resources/earningsai-ui/index.html
# - MTA build process copies FROM SOURCE: earningsai-ui/webapp/index.html
# - Build process OVERWROTE our changes with original source
# - Result: No Joule sidebar visible in deployed application
#
# SOLUTION IMPLEMENTED:
# - Updated CORRECT SOURCE file: earningsai-ui/webapp/index.html
# - Now build process will copy Joule-integrated index.html
# - This ensures Joule sidebar persists after deployment
#
# Changes in this version:
# - [CRITICAL FIX] Updated earningsai-ui/webapp/index.html with Joule integration
# - [80/20 Layout] CSS flexbox split with responsive breakpoints
# - [SAP Web Client Bridge API] Official DAS integration
# - [Mobile Support] Slide-over panel with toggle button
# - [Theme Matching] sap_horizon theme consistency
#
# ============================================================================

set -e  # Exit on any error

echo "=============================================="
echo "EarningsAI Platform Deployment v1.0.166"
echo "CRITICAL FIX: Joule UI Integration (Correct Source)"
echo "=============================================="
echo ""

# Configuration
VERSION="1.0.166"
APP_NAME="earningsai-platform"
SPACE="dev"
ORG="ba87e743trial"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Verify we're in the correct directory
if [ ! -f "mta.yaml" ]; then
    print_error "mta.yaml not found. Please run this script from the SCB_Agents directory"
    exit 1
fi

print_status "Verifying version update..."
CURRENT_VERSION=$(cat earningsai-backend/version.txt | tr -d '\n\r')
if [ "$CURRENT_VERSION" != "$VERSION" ]; then
    print_error "Version mismatch. Expected $VERSION, found $CURRENT_VERSION"
    exit 1
fi
print_success "Version verified: $VERSION"

# Verify source file was updated
print_status "Verifying Joule integration in SOURCE file..."
if grep -q "JOULE INTEGRATION" earningsai-ui/webapp/index.html; then
    print_success "Joule integration found in SOURCE: earningsai-ui/webapp/index.html"
else
    print_error "Joule integration NOT found in SOURCE file"
    exit 1
fi

if grep -q "joule-chat-sidebar" earningsai-ui/webapp/index.html; then
    print_success "Joule sidebar HTML structure confirmed"
else
    print_error "Joule sidebar structure NOT found"
    exit 1
fi

if grep -q "window.sapdas.webclientBridge" earningsai-ui/webapp/index.html; then
    print_success "SAP Web Client Bridge API confirmed"
else
    print_error "Web Client Bridge API NOT found"
    exit 1
fi

print_success "All Joule integration verifications passed"
echo ""

# Step 1: Clean previous builds
print_status "Step 1: Cleaning previous build artifacts..."
if [ -d "mta_archives" ]; then
    rm -rf mta_archives
    print_success "Removed old mta_archives directory"
fi
if [ -f "earningsai-platform.mtar" ]; then
    rm -f earningsai-platform.mtar
    print_success "Removed old MTAR file"
fi
echo ""

# Step 2: Build UI
print_status "Step 2: Building UI module (this will copy from SOURCE)..."
cd earningsai-ui
print_status "Installing UI dependencies..."
npm install
print_status "Building UI (SOURCE index.html will be copied to destination)..."
npm run build
cd ..
print_success "UI build completed"

# Verify destination file now has Joule integration
print_status "Verifying Joule integration was copied to DESTINATION..."
if grep -q "JOULE INTEGRATION" earningsai-approuter/resources/earningsai-ui/index.html; then
    print_success "Joule integration successfully copied to destination"
else
    print_error "Joule integration NOT in destination - build process failed"
    exit 1
fi
echo ""

# Step 3: Build MTA
print_status "Step 3: Building MTA archive..."
mbt build -t ./
if [ ! -f "earningsai-platform.mtar" ]; then
    print_error "MTAR file not created"
    exit 1
fi
print_success "MTA archive created: earningsai-platform.mtar"
echo ""

# Step 4: Login to Cloud Foundry
print_status "Step 4: Logging into Cloud Foundry..."
cf login -a https://api.cf.us10-001.hana.ondemand.com -u i550094@airbus.com -p Airbus2015 -o $ORG -s $SPACE
print_success "Logged in to Cloud Foundry"
echo ""

# Step 5: Deploy
print_status "Step 5: Deploying to BTP..."
print_warning "This may take several minutes..."
cf deploy earningsai-platform.mtar -f
print_success "Deployment completed"
echo ""

# Step 6: Verify deployment
print_status "Step 6: Verifying deployment..."
echo ""
print_status "Backend status:"
cf app earningsai-backend
echo ""
print_status "Approuter status:"
cf app earningsai-approuter
echo ""

# Get application URL
APP_URL=$(cf app earningsai-approuter | grep "routes:" | awk '{print $2}')
if [ ! -z "$APP_URL" ]; then
    print_success "Application URL: https://$APP_URL"
    echo ""
    print_status "=============================================="
    print_status "DEPLOYMENT VERIFICATION STEPS:"
    print_status "=============================================="
    echo "1. Clear browser cache completely (Ctrl+Shift+Del)"
    echo "2. Open: https://$APP_URL"
    echo "3. Expected: 80/20 split screen layout"
    echo "4. Expected: Joule sidebar on right (20%)"
    echo "5. Expected: Main app on left (80%)"
    echo "6. Check console logs for Joule initialization"
    echo ""
    print_status "Console should show:"
    echo "   ✅ Joule Web Client script loaded successfully"
    echo "   ✅ Joule Web Client API available"
    echo "   ✅ Joule initialized in sidebar container"
    echo ""
    print_warning "If Joule sidebar is NOT visible:"
    echo "   - Check browser console for errors"
    echo "   - Verify network can reach: https://joule-skills-dev.us10.sapdas.cloud.sap"
    echo "   - Check that DAS service is running"
    echo "   - Inspect page HTML for joule-chat-sidebar div"
else
    print_warning "Could not determine application URL"
fi
echo ""

print_success "=============================================="
print_success "Deployment v1.0.166 completed successfully!"
print_success "=============================================="
print_success "Key Fix: SOURCE file (earningsai-ui/webapp/index.html) now has Joule integration"
print_success "Build process correctly copied Joule UI to destination"
print_success "Joule sidebar should now be visible in deployed application"
echo ""