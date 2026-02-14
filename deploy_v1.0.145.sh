#!/bin/bash

# Deployment Script for v1.0.145 - Chat Query 504 Timeout Fix
# Fix: Added explicit 600s timeout to approuter for long-running queries

echo "========================================"
echo "Deploying EarningsAI Platform v1.0.145"
echo "Fix: Chat query 504 timeout"
echo "========================================"

# Set error handling
set -e

# Build MTA archive
echo ""
echo "Step 1: Building MTA archive..."
mbt build -t .

# Deploy
echo ""
echo "Step 2: Deploying to Cloud Foundry..."
cf deploy earningsai-platform_1.0.145.mtar

echo ""
echo "========================================"
echo "✅ Deployment Complete!"
echo "========================================"
echo ""
echo "Changes in v1.0.145:"
echo "  1. Added explicit 600s timeout to /api/* route in approuter"
echo "  2. Prevents 504 Gateway Timeout for long-running chat queries"
echo "  3. Matches Gunicorn backend timeout (600s)"
echo ""
echo "What was fixed:"
echo "  - Chat queries after file upload were timing out at ~2 minutes"
echo "  - Requests never reached backend (approuter default timeout ~180s)"
echo "  - Vector search + LLM response exceeded default timeout"
echo ""
echo "Next steps:"
echo "  1. Wait for application to restart"
echo "  2. Upload a file (e.g., Salesforce Q1 2025 earnings)"
echo "  3. Ask question: 'how was salesforce Q1 earning'"
echo "  4. Verify query reaches backend (check logs)"
echo "  5. Verify response completes successfully"
echo ""
echo "Verification commands:"
echo "  cf app earningsai-backend"
echo "  cf logs earningsai-backend --recent | tail -50"