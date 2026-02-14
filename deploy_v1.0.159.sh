#!/bin/bash

# Deployment Script for v1.0.159
# JOULE SCOPE FIX: Allow uaa.resource scope for client_credentials tokens

echo "=========================================="
echo "Starting Deployment v1.0.159"
echo ""
echo "JOULE SCOPE FIX: External API Access"
echo "=========================================="
echo ""
echo "Changes in this deployment:"
echo "- Modified xsuaa_srv.py to accept uaa.resource scope"
echo "- Enables client_credentials tokens from Joule/SAP Build"
echo "- Temporary fix until proper role collection assignment"
echo ""

# Step 1: Build MTA
echo "Step 1: Building MTA archive..."
mbt build -t mta_archives

if [ $? -ne 0 ]; then
    echo "ERROR: MTA build failed"
    exit 1
fi

# Step 2: Deploy to Cloud Foundry
echo ""
echo "Step 2: Deploying to Cloud Foundry..."
cf deploy mta_archives/earningsai-platform_1.0.159.mtar

if [ $? -ne 0 ]; then
    echo "ERROR: Deployment failed"
    exit 1
fi

echo ""
echo "=========================================="
echo "Deployment Complete!"
echo "Version: 1.0.159"
echo "=========================================="
echo ""
echo "IMPORTANT: OAuth fix now allows uaa.resource scope for external systems."
echo ""
echo "Next steps:"
echo "1. Test OAuth token generation:"
echo "   curl -X POST \\"
echo "     'https://development-40qq74qu.authentication.us10.hana.ondemand.com/oauth/token' \\"
echo "     -H 'Content-Type: application/x-www-form-urlencoded' \\"
echo "     -d 'grant_type=client_credentials' \\"
echo "     -d 'client_id=sb-earningsai-platform-Dev!t111507' \\"
echo "     -d 'client_secret=68aff55b-3c24-4904-bd87-bd89777385c3\$iRIg4QZWzhEdMaTvV2WDnufKYqcYL-JGhpvfpMyZkwY='"
echo ""
echo "2. Test Chat API (with token from step 1):"
echo "   TOKEN=\"<your_token>\""
echo "   curl -X POST \\"
echo "     'https://s4hanad-s-development-40qq74qu-dev-earningsai-approuter.cfapps.us10.hana.ondemand.com/api/chat/query' \\"
echo "     -H \"Authorization: Bearer \$TOKEN\" \\"
echo "     -H 'Content-Type: application/json' \\"
echo "     -d '{\"message\": \"Test query\"}'"
echo ""
echo "3. Configure Joule skill with BTP Destination"
echo ""