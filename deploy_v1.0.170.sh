#!/bin/bash

###############################################################################
# Deployment Script for EarningsAI Platform v1.0.170
# JOULE SIMPLIFIED: Removed custom container, using DEFAULT expander
###############################################################################

set -e  # Exit on any error

# Color output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Logging functions
log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Configuration
VERSION="1.0.170"
DEPLOYMENT_NAME="earningsai-platform-v${VERSION}"
START_TIME=$(date +%s)

log_info "=========================================="
log_info "EarningsAI Platform Deployment v${VERSION}"
log_info "JOULE SIMPLIFIED"
log_info "=========================================="
log_info "Change: Removed custom container, using DEFAULT expander as floating widget"
log_info ""

# Step 1: Verify CF CLI
log_info "Step 1/8: Verifying Cloud Foundry CLI..."
if ! command -v cf &> /dev/null; then
    log_error "Cloud Foundry CLI not found. Please install it first."
    exit 1
fi
log_success "CF CLI verified"

# Step 2: Verify MBT
log_info "Step 2/8: Verifying Cloud MTA Build Tool..."
if ! command -v mbt &> /dev/null; then
    log_error "MBT (Cloud MTA Build Tool) not found. Please install it first."
    exit 1
fi
log_success "MBT verified"

# Step 3: Check CF login
log_info "Step 3/8: Checking Cloud Foundry login status..."
if ! cf target &> /dev/null; then
    log_error "Not logged into Cloud Foundry. Please run 'cf login' first."
    exit 1
fi

cf target
log_success "CF target confirmed"

# Step 4: Verify version consistency
log_info "Step 4/8: Verifying version consistency..."
BACKEND_VERSION=$(cat earningsai-backend/version.txt | tr -d '[:space:]')
MTA_VERSION=$(grep "^version:" mta.yaml | awk '{print $2}' | tr -d '[:space:]')

if [ "$BACKEND_VERSION" != "$VERSION" ]; then
    log_error "Backend version mismatch: $BACKEND_VERSION != $VERSION"
    exit 1
fi

if [ "$MTA_VERSION" != "$VERSION" ]; then
    log_error "MTA version mismatch: $MTA_VERSION != $VERSION"
    exit 1
fi

log_success "Version consistency verified: $VERSION"

# Step 5: Clean previous build artifacts
log_info "Step 5/8: Cleaning previous build artifacts..."
rm -rf mta_archives/
rm -f *.mtar
log_success "Build artifacts cleaned"

# Step 6: Build MTA archive
log_info "Step 6/8: Building MTA archive..."
log_info "This may take several minutes..."

if ! mbt build -t mta_archives/ 2>&1 | tee build.log; then
    log_error "MTA build failed. Check build.log for details."
    exit 1
fi

MTAR_FILE=$(find mta_archives -name "*.mtar" | head -n 1)

if [ -z "$MTAR_FILE" ]; then
    log_error "MTAR file not found after build"
    exit 1
fi

log_success "MTA archive built: $MTAR_FILE"

# Step 7: Deploy to Cloud Foundry
log_info "Step 7/8: Deploying to Cloud Foundry..."
log_info "This will take several minutes. Please wait..."

if ! cf deploy "$MTAR_FILE" -f 2>&1 | tee deploy.log; then
    log_error "Deployment failed. Check deploy.log for details."
    exit 1
fi

log_success "Deployment completed successfully"

# Step 8: Verify deployment
log_info "Step 8/8: Verifying deployment..."

# Check approuter
APPROUTER_STATUS=$(cf app earningsai-approuter 2>/dev/null | grep "^#0" | awk '{print $2}' || echo "unknown")
if [ "$APPROUTER_STATUS" == "running" ]; then
    log_success "Approuter is running"
else
    log_warning "Approuter status: $APPROUTER_STATUS"
fi

# Check backend
BACKEND_STATUS=$(cf app earningsai-backend 2>/dev/null | grep "^#0" | awk '{print $2}' || echo "unknown")
if [ "$BACKEND_STATUS" == "running" ]; then
    log_success "Backend is running"
else
    log_warning "Backend status: $BACKEND_STATUS"
fi

# Get URLs
log_info ""
log_info "=========================================="
log_info "Deployment Summary"
log_info "=========================================="

APPROUTER_URL=$(cf app earningsai-approuter 2>/dev/null | grep "routes:" | awk '{print $2}' || echo "Not found")
BACKEND_URL=$(cf app earningsai-backend 2>/dev/null | grep "routes:" | awk '{print $2}' || echo "Not found")

log_info "Version: $VERSION"
log_info "Approuter URL: https://$APPROUTER_URL"
log_info "Backend URL: https://$BACKEND_URL"

# Calculate deployment time
END_TIME=$(date +%s)
DURATION=$((END_TIME - START_TIME))
MINUTES=$((DURATION / 60))
SECONDS=$((DURATION % 60))

log_info "Deployment time: ${MINUTES}m ${SECONDS}s"
log_info ""
log_success "✅ Deployment v${VERSION} completed successfully!"
log_info ""
log_info "🔍 Key Changes in v${VERSION}:"
log_info "  • Removed custom container and wrapper divs"
log_info "  • Removed Web Client Bridge configuration"
log_info "  • Changed to DEFAULT expander type"
log_info "  • Joule will load as floating widget (bottom-right corner)"
log_info "  • Clean, simple integration"
log_info ""
log_info "✨ What to Test:"
log_info "  1. Open the application URL"
log_info "  2. Verify tiles display normally"
log_info "  3. Look for Joule floating widget in bottom-right corner"
log_info "  4. Click to expand Joule chat interface"
log_info "  5. Test Joule functionality"
log_info ""
log_info "Application URL: https://$APPROUTER_URL"
log_info "=========================================="