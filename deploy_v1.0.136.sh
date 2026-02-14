#!/bin/bash

# Deployment Script for v1.0.136 - Data Inconsistency Fix
# Fixes agent registry showing 0 agents (should show 3)
# Date: January 25, 2026

set -e  # Exit on error

echo "=========================================="
echo "Deploying v1.0.136 - Data Inconsistency Fix"
echo "=========================================="
echo ""
echo "Changes in this version:"
echo "- Fixed agent registry to show all 3 agents"
echo "- Consolidated agent registration to single function"
echo "- Disabled auto-registration in registry.py module load"
echo "- All 3 agents now register on every backend startup"
echo ""

# Build MTA
echo "Step 1: Building MTA..."
mbt build

# Deploy to Cloud Foundry
echo ""
echo "Step 2: Deploying to Cloud Foundry..."
cf deploy mta_archives/SCB_Agents_1.0.136.mtar

echo ""
echo "=========================================="
echo "✅ Deployment Complete!"
echo "=========================================="
echo ""
echo "Expected Results:"
echo "- Agent Directory should show 3 agents"
echo "- Active Agents tile should show '3'"
echo "- All features persist after logout/login"
echo ""
echo "Testing Steps:"
echo "1. Navigate to Agent Directory"
echo "2. Verify 3 agents are visible:"
echo "   - EarningsAI Ecosystem Agent"
echo "   - GateKeeper Agent"
echo "   - Local AI Agent"
echo "3. Check Home dashboard - Active Agents should show '3'"
echo "4. Logout and login again"
echo "5. Verify all 3 agents still visible"
echo ""
echo "Check backend logs for registration messages:"
echo "cf logs earningsai-backend --recent | grep 'Agent Registration'"
echo ""