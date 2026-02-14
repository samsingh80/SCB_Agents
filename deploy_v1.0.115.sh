#!/bin/bash

# Deployment Script for v1.0.115
# Gateway Timeout Fix: Non-blocking consent endpoint
# Date: 2026-01-17

set -e

VERSION="1.0.115"
DEPLOYMENT_NAME="Gateway Timeout Fix - Non-blocking Consent Endpoint"

echo "=========================================="
echo "EarningsAI Platform Deployment - v${VERSION}"
echo "$DEPLOYMENT_NAME"
echo "=========================================="
echo ""

# Color codes for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

# Check if logged into CF
print_status "Checking Cloud Foundry login status..."
if ! cf target > /dev/null 2>&1; then
    print_error "Not logged into Cloud Foundry. Please run 'cf login' first."
    exit 1
fi

print_status "Current target:"
cf target

echo ""
read -p "Continue with deployment to this space? (y/n) " -n 1 -r
echo ""
if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    print_warning "Deployment cancelled by user."
    exit 0
fi

# Backup current deployment
print_status "Creating backup timestamp..."
BACKUP_TIMESTAMP=$(date +%Y%m%d_%H%M%S)
echo "Backup timestamp: $BACKUP_TIMESTAMP"

# Clean previous build artifacts
print_status "Cleaning previous build artifacts..."
rm -rf mta_archives/*.mtar
rm -rf .mta_* 2>/dev/null || true

# Build MTA
print_status "Building MTA archive for v${VERSION}..."
if ! mbt build -p cf; then
    print_error "MTA build failed!"
    exit 1
fi

# Find the generated MTAR file
MTAR_FILE=$(ls -t mta_archives/*.mtar | head -1)
if [ -z "$MTAR_FILE" ]; then
    print_error "MTAR file not found in mta_archives/"
    exit 1
fi

print_status "Generated MTAR: $MTAR_FILE"

# Deploy
print_status "Deploying to Cloud Foundry..."
echo ""
print_warning "This deployment includes:"
print_warning "  - Non-blocking consent endpoint (returns 202 immediately)"
print_warning "  - Removes database UPDATE call that was timing out"
print_warning "  - Relies on polling mechanism to detect consent choices"
print_warning "  - Fixes Gateway Timeout (504) errors during consent workflow"
echo ""

if ! cf deploy "$MTAR_FILE" -f; then
    print_error "Deployment failed!"
    exit 1
fi

# Verify deployment
print_status "Verifying deployment..."
sleep 5

# Check backend status
print_status "Checking backend application status..."
BACKEND_STATUS=$(cf app earningsai-backend | grep "requested state" || echo "unknown")
echo "$BACKEND_STATUS"

# Check approuter status
print_status "Checking approuter application status..."
APPROUTER_STATUS=$(cf app earningsai-approuter | grep "requested state" || echo "unknown")
echo "$APPROUTER_STATUS"

# Get application URL
APP_URL=$(cf app earningsai-approuter | grep "routes:" | awk '{print $2}')

echo ""
echo "=========================================="
echo -e "${GREEN}Deployment Summary - v${VERSION}${NC}"
echo "=========================================="
echo "Version: $VERSION"
echo "Deployment: $DEPLOYMENT_NAME"
echo "Timestamp: $(date)"
echo "Application URL: https://$APP_URL"
echo ""
echo "Key Changes:"
echo "  ✓ Non-blocking consent endpoint (immediate 202 response)"
echo "  ✓ Removed database UPDATE call causing 52s timeout"
echo "  ✓ Polling mechanism detects user consent choice"
echo "  ✓ Fixes Gateway Timeout (504) errors"
echo ""
echo "Testing Instructions:"
echo "  1. Upload copyright-protected document"
echo "  2. Select 'Local AI' when prompted for consent"
echo "  3. Verify consent recorded quickly (no 55s delay)"
echo "  4. Verify no Gateway Timeout errors"
echo "  5. Check document processing completes successfully"
echo ""
echo "Known Behavior:"
echo "  • Consent endpoint returns 202 immediately"
echo "  • wait_for_consent() polls database every 0.5s"
echo "  • Database UPDATE error still logged but doesn't block workflow"
echo "  • Database permission fix required from DBA (permanent solution)"
echo ""
echo "Next Steps:"
echo "  1. Test consent workflow with copyright document"
echo "  2. Monitor logs for any issues"
echo "  3. Schedule database permission fix with DBA team"
echo "=========================================="
