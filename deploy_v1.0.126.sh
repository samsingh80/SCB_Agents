#!/bin/bash

# ========================================
# Deployment Script for v1.0.126
# ROUTING BUG FIX: Fixed xs-app.json route rewrite
# /consent/respond now goes directly to backend /consent/respond (not /api/consent/respond)
# to avoid HTTP/2 connection pool conflicts
# ========================================

set -e  # Exit on any error

VERSION="1.0.126"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
LOG_FILE="deploy_${VERSION}_${TIMESTAMP}.log"

echo "========================================" | tee -a "$LOG_FILE"
echo "Starting deployment for version $VERSION" | tee -a "$LOG_FILE"
echo "Timestamp: $TIMESTAMP" | tee -a "$LOG_FILE"
echo "========================================" | tee -a "$LOG_FILE"
echo "" | tee -a "$LOG_FILE"

# Function to log with timestamp
log() {
    echo "[$(date +%H:%M:%S)] $1" | tee -a "$LOG_FILE"
}

# Function to handle errors
handle_error() {
    log "❌ ERROR: $1"
    log "Deployment failed. Check $LOG_FILE for details."
    exit 1
}

# Verify we're in the correct directory
if [ ! -f "mta.yaml" ]; then
    handle_error "mta.yaml not found. Please run this script from the project root directory."
fi

log "✓ Found mta.yaml in current directory"

# Check if logged into CF
log "Checking Cloud Foundry login status..."
if ! cf target >/dev/null 2>&1; then
    handle_error "Not logged into Cloud Foundry. Please run 'cf login' first."
fi

log "✓ Logged into Cloud Foundry"
cf target | tee -a "$LOG_FILE"
echo "" | tee -a "$LOG_FILE"

# Verify version in mta.yaml
log "Verifying version in mta.yaml..."
if ! grep -q "version: $VERSION" mta.yaml; then
    handle_error "Version mismatch in mta.yaml. Expected $VERSION"
fi
log "✓ Version $VERSION confirmed in mta.yaml"

# Verify version in version.txt
log "Verifying version in earningsai-backend/version.txt..."
if ! grep -q "^$VERSION$" earningsai-backend/version.txt; then
    handle_error "Version mismatch in version.txt. Expected $VERSION"
fi
log "✓ Version $VERSION confirmed in version.txt"

# List key changes
log ""
log "Key changes in v1.0.126:"
log "  1. Fixed xs-app.json routing bug"
log "     - Changed: \"target\": \"/api/consent/\$1\""
log "     - To: \"target\": \"/consent/\$1\""
log "  2. Created consent_proxy.py with separate blueprint"
log "  3. Registered consent routes at /consent prefix in server.py"
log ""

# Clean previous build artifacts
log "Cleaning previous build artifacts..."
rm -f earningsai-platform.mtar 2>/dev/null || true
rm -rf .mta_* 2>/dev/null || true
log "✓ Cleaned build artifacts"

# Build MTA archive
log ""
log "Building MTA archive..."
log "This may take several minutes..."
if ! mbt build 2>&1 | tee -a "$LOG_FILE"; then
    handle_error "MTA build failed"
fi

# Verify .mtar file was created
if [ ! -f "mta_archives/earningsai-platform_${VERSION}.mtar" ]; then
    handle_error "MTAR file not found after build"
fi

log "✓ MTA archive built successfully"
log "  File: mta_archives/earningsai-platform_${VERSION}.mtar"

# Deploy to Cloud Foundry
log ""
log "Deploying to Cloud Foundry..."
log "This may take 10-15 minutes..."
if ! cf deploy mta_archives/earningsai-platform_${VERSION}.mtar 2>&1 | tee -a "$LOG_FILE"; then
    handle_error "Deployment failed"
fi

log ""
log "✓ Deployment completed successfully"

# Get application status
log ""
log "Application Status:"
cf apps | grep earningsai | tee -a "$LOG_FILE"

# Get approuter URL
log ""
log "Getting application URL..."
APPROUTER_URL=$(cf app earningsai-approuter | grep "routes:" | awk '{print $2}')
log "  Approuter URL: https://$APPROUTER_URL"

# Restart backend to ensure new code is loaded
log ""
log "Restarting backend to ensure new code is active..."
if ! cf restart earningsai-backend 2>&1 | tee -a "$LOG_FILE"; then
    log "⚠️  Warning: Backend restart failed, but deployment succeeded"
else
    log "✓ Backend restarted successfully"
fi

# Wait for backend to stabilize
log ""
log "Waiting 30 seconds for backend to stabilize..."
sleep 30

# Final status check
log ""
log "Final status check..."
cf app earningsai-backend | tee -a "$LOG_FILE"

# Summary
log ""
log "========================================"
log "Deployment Summary for v1.0.126"
log "========================================"
log "Status: ✓ SUCCESS"
log "Version: $VERSION"
log "Timestamp: $TIMESTAMP"
log "Log file: $LOG_FILE"
log ""
log "Access your application at:"
log "  https://$APPROUTER_URL"
log ""
log "CRITICAL FIX:"
log "  ✓ Fixed xs-app.json routing bug"
log "  ✓ /consent/respond now uses separate HTTP path"
log "  ✓ No longer shares connection pool with /api/* requests"
log ""
log "TESTING INSTRUCTIONS:"
log "  1. Clear browser cache completely (Ctrl+Shift+Del)"
log "  2. Log out and log in again"
log "  3. Upload a copyright document"
log "  4. Type '3' for Local AI consent"
log "  5. Verify response received within 2 seconds"
log "  6. Check database: USER_CHOICE should be 'local_ai'"
log "  7. Check database: CONSENT_STATUS should be 'responded'"
log ""
log "Database verification command:"
log "  SELECT CONSENT_ID, USER_CHOICE, CONSENT_STATUS"
log "  FROM EARNINGSAI_ECOSYSTEM.USER_CONSENTS"
log "  ORDER BY CREATED_AT DESC LIMIT 5;"
log ""
log "========================================"

echo ""
echo "Deployment complete! Check $LOG_FILE for full details."
