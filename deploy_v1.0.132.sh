#!/bin/bash

# Deployment script for v1.0.132 - Agent Registry Fix
# This version fixes the agent list endpoint to properly return agentCard wrapper

echo "=========================================="
echo "DEPLOYMENT: v1.0.132 - Agent Registry Fix"
echo "=========================================="
echo ""
echo "Changes in this version:"
echo "  - Fixed /api/agents/list endpoint to return agentCard wrapper"
echo "  - Added debug logging for agent data structure"
echo "  - Fixed UI compatibility for Agent Directory display"
echo ""
echo "Issue: Active Agents showing 0, Agent Directory empty"
echo "Root Cause: Endpoint returning flat agent data without agentCard wrapper"
echo "Solution: Updated list_agents() to preserve agentCard structure for UI"
echo ""

# Build and deploy
echo "Building MTA archive..."
mbt build -t ./ 2>&1 | tee build.log

if [ $? -ne 0 ]; then
    echo "❌ Build failed! Check build.log for details."
    exit 1
fi

echo ""
echo "Deploying to Cloud Foundry..."
cf deploy earningsai-platform_1.0.132.mtar 2>&1 | tee deploy.log

if [ $? -ne 0 ]; then
    echo "❌ Deployment failed! Check deploy.log for details."
    exit 1
fi

echo ""
echo "=========================================="
echo "✅ Deployment Complete!"
echo "=========================================="
echo ""
echo "Version: 1.0.132"
echo "Deployment time: $(date)"
echo ""
echo "🔍 Verification Steps:"
echo "1. Check backend logs for agent registration:"
echo "   cf logs earningsai-backend --recent | grep 'Agent registered'"
echo ""
echo "2. Test agent list endpoint:"
echo "   curl https://<backend-url>/api/agents/list"
echo ""
echo "3. Check Home page Active Agents count (should show 3)"
echo ""
echo "4. Check Agent Directory page (should list 3 agents)"
echo ""
echo "Expected Result:"
echo "  - Active Agents: 3"
echo "  - Agent Directory: gatekeeper-agent, local-ai-agent, earningsai-ecosystem-agent"
echo ""
