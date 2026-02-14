#!/bin/bash

# Deployment Script for v1.0.173
# SAP Joule A2A: Fixed parameter naming and validation result handling in gateway

echo "=========================================="
echo "Deploying EarningsAI Platform v1.0.173"
echo "SAP Joule A2A: Gateway bug fixes"
echo "=========================================="

# Set error handling
set -e

# Colors for output
GREEN='\033[0;32m'
RED='\033[0;31m'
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

# Check if logged into Cloud Foundry
print_status "Checking Cloud Foundry login status..."
if ! cf target &> /dev/null; then
    print_error "Not logged into Cloud Foundry. Please login first:"
    echo "cf login -a https://api.cf.us10-001.hana.ondemand.com"
    exit 1
fi

print_status "Current target:"
cf target

# Build MTA archive
print_status "Building MTA archive..."
if ! mbt build; then
    print_error "MTA build failed!"
    exit 1
fi

# Deploy to Cloud Foundry
print_status "Deploying to Cloud Foundry..."
if ! cf deploy mta_archives/earningsai-platform_1.0.173.mtar; then
    print_error "Deployment failed!"
    exit 1
fi

print_status "Deployment completed successfully!"

# Show app status
print_status "Checking application status..."
cf apps | grep earningsai

echo ""
echo "=========================================="
echo "✓ Deployment v1.0.173 completed successfully!"
echo "=========================================="
echo ""
echo "Changes in this version:"
echo "  - Fixed format_error_response parameter names (error_code→code, error_message→message)"
echo "  - Fixed validation result handling (changed from dict access to tuple unpacking)"
echo "  - These fixes address: format_error_response() got an unexpected keyword argument 'error_code'"
echo ""
echo "Testing instructions:"
echo "  1. Test /joule/message/send endpoint with Bruno"
echo "  2. Verify 200 OK response (no 500 errors)"
echo "  3. Check that Joule gateway processes requests correctly"
echo ""