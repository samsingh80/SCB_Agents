#!/bin/bash

###############################################################################
# EarningsAI Deployment Script v1.0.165
# Joule UI Integration - 80/20 Split Layout
###############################################################################

set -e  # Exit on any error

VERSION="1.0.165"
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
BACKUP_DIR="backups/${TIMESTAMP}"

echo "=========================================="
echo "🚀 EarningsAI Deployment v${VERSION}"
echo "📱 Joule UI Integration - 80/20 Layout"
echo "⏰ ${TIMESTAMP}"
echo "=========================================="
echo ""

# Color codes for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to print colored messages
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

###############################################################################
# Step 1: Pre-deployment Checks
###############################################################################

print_status "Running pre-deployment checks..."

# Check if we're in the right directory
if [ ! -f "mta.yaml" ]; then
    print_error "mta.yaml not found. Please run this script from the SCB_Agents directory."
    exit 1
fi

# Check if index_with_joule.html exists
if [ ! -f "earningsai-approuter/resources/earningsai-ui/index_with_joule.html" ]; then
    print_error "index_with_joule.html not found. Please ensure the file exists."
    exit 1
fi

# Check if configuration has been updated
if grep -q "<YOUR_DAS_TENANT_URL>" "earningsai-approuter/resources/earningsai-ui/index_with_joule.html"; then
    print_warning "⚠️  DAS tenant URL placeholder detected!"
    print_warning "Please update the configuration in index_with_joule.html before deployment."
    print_warning ""
    print_warning "Required updates:"
    print_warning "  1. Replace <YOUR_DAS_TENANT_URL> with your actual DAS tenant URL"
    print_warning "  2. Replace <YOUR_ASSISTANT_NAME> with your assistant name"
    print_warning ""
    read -p "Have you updated the configuration? (y/N): " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        print_error "Deployment cancelled. Please update configuration first."
        exit 1
    fi
fi

print_success "Pre-deployment checks passed"
echo ""

###############################################################################
# Step 2: Create Backup
###############################################################################

print_status "Creating backup of current deployment..."

mkdir -p "${BACKUP_DIR}"
cp earningsai-approuter/resources/earningsai-ui/index.html "${BACKUP_DIR}/index.html.backup" 2>/dev/null || true
cp earningsai-backend/version.txt "${BACKUP_DIR}/version.txt.backup" 2>/dev/null || true

print_success "Backup created at ${BACKUP_DIR}"
echo ""

###############################################################################
# Step 3: Update Version
###############################################################################

print_status "Updating version to ${VERSION}..."

echo "${VERSION}" > earningsai-backend/version.txt

print_success "Version updated to ${VERSION}"
echo ""

###############################################################################
# Step 4: Replace index.html with Joule-enabled version
###############################################################################

print_status "Replacing index.html with Joule-enabled version..."

cp earningsai-approuter/resources/earningsai-ui/index_with_joule.html \
   earningsai-approuter/resources/earningsai-ui/index.html

print_success "index.html replaced with Joule UI integration"
echo ""

###############################################################################
# Step 5: Display Changes Summary
###############################################################################

print_status "Deployment Changes Summary:"
echo ""
echo "  📦 Version: ${VERSION}"
echo "  📱 Feature: Joule UI Integration (80/20 Split Layout)"
echo "  📝 Changes:"
echo "     - Official SAP DAS Web Client integration"
echo "     - 80% main application / 20% Joule sidebar"
echo "     - Responsive design for desktop/tablet/mobile"
echo "     - Custom container integration using webclientBridge API"
echo ""

###############################################################################
# Step 6: Build MTA Archive
###############################################################################

print_status "Building MTA archive..."

# Clean previous builds
rm -f earningsai_*.mtar 2>/dev/null || true

# Build MTA
if ! mbt build -t ./; then
    print_error "MTA build failed"
    
    # Restore backup
    print_status "Restoring backup..."
    cp "${BACKUP_DIR}/index.html.backup" earningsai-approuter/resources/earningsai-ui/index.html 2>/dev/null || true
    cp "${BACKUP_DIR}/version.txt.backup" earningsai-backend/version.txt 2>/dev/null || true
    
    exit 1
fi

print_success "MTA build completed successfully"
echo ""

###############################################################################
# Step 7: Deploy to Cloud Foundry
###############################################################################

print_status "Deploying to SAP BTP Cloud Foundry..."
echo ""

MTAR_FILE="earningsai_${VERSION}.mtar"

if [ ! -f "${MTAR_FILE}" ]; then
    print_error "MTAR file not found: ${MTAR_FILE}"
    exit 1
fi

print_status "Deploying ${MTAR_FILE}..."

if ! cf deploy "${MTAR_FILE}"; then
    print_error "Cloud Foundry deployment failed"
    
    # Keep backup for manual restoration if needed
    print_warning "Backup preserved at ${BACKUP_DIR} for manual restoration"
    
    exit 1
fi

print_success "Cloud Foundry deployment completed successfully"
echo ""

###############################################################################
# Step 8: Verify Deployment
###############################################################################

print_status "Verifying deployment..."
echo ""

# Get application URL
APP_URL=$(cf app earningsai-approuter --guid | xargs -I {} cf curl /v3/apps/{}/routes | grep -o '"url":"[^"]*"' | head -1 | cut -d'"' -f4)

if [ -n "${APP_URL}" ]; then
    print_success "Application deployed at: https://${APP_URL}"
else
    print_warning "Could not retrieve application URL automatically"
    print_status "Run 'cf app earningsai-approuter' to get the URL"
fi

echo ""

###############################################################################
# Step 9: Post-deployment Instructions
###############################################################################

print_success "=========================================="
print_success "✅ Deployment Complete - v${VERSION}"
print_success "=========================================="
echo ""
print_status "Next Steps:"
echo ""
echo "  1. 🌐 Open your application in a browser"
echo "  2. ✅ Verify the 80/20 split layout appears"
echo "  3. 💬 Check that Joule sidebar loads on the right (20%)"
echo "  4. 📱 Test responsive design on different screen sizes"
echo "  5. 🔍 Open browser DevTools console to check for errors"
echo ""
print_status "Testing Checklist:"
echo ""
echo "  Desktop (>1280px):"
echo "    ☐ 80/20 split visible"
echo "    ☐ Joule sidebar on right side"
echo "    ☐ Main app content in 80% area"
echo ""
echo "  Tablet (768-1280px):"
echo "    ☐ Layout adjusts to 75/25 or 70/30"
echo "    ☐ Both areas remain functional"
echo ""
echo "  Mobile (<768px):"
echo "    ☐ Stacked layout (app top, Joule bottom)"
echo "    ☐ OR slide-over panel with toggle button"
echo "    ☐ Toggle button appears bottom-right"
echo ""
print_status "If issues occur:"
echo ""
echo "  1. Check browser console for JavaScript errors"
echo "  2. Verify DAS tenant URL is correct in index.html"
echo "  3. Confirm assistant name matches exactly"
echo "  4. Review JOULE_UI_INTEGRATION_GUIDE_v1.0.165.md"
echo "  5. Restore backup from: ${BACKUP_DIR}"
echo ""
print_success "Deployment log completed at: ${TIMESTAMP}"
echo ""