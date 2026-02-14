#!/bin/bash

echo "=========================================="
echo "Starting Deployment v1.0.158"
echo "OAUTH FIX: Client Credentials Grant Type"
echo "=========================================="
echo ""
echo "Changes in this deployment:"
echo "- Added 'client_credentials' grant type to xs-security.json"
echo "- Enables OAuth2 client credentials flow for Joule/external API access"
echo "- Allows BTP Destinations to use OAuth2ClientCredentials authentication"
echo "- Required for SAP Build and Joule skills to call Chat API"
echo ""

# Step 1: Build MTA
echo "Step 1: Building MTA archive..."
mbt build -p=cf

if [ $? -ne 0 ]; then
    echo "❌ Build failed!"
    exit 1
fi

# Step 2: Deploy to Cloud Foundry
echo ""
echo "Step 2: Deploying to Cloud Foundry..."
cf deploy mta_archives/earningsai-platform_1.0.158.mtar

if [ $? -ne 0 ]; then
    echo "❌ Deployment failed!"
    exit 1
fi

echo ""
echo "=========================================="
echo "Deployment Complete!"
echo "Version: 1.0.158"
echo "=========================================="
echo ""
echo "IMPORTANT: XSUAA service has been updated with new grant type."
echo ""
echo "Next steps:"
echo "1. Test OAuth client credentials flow:"
echo "   TOKEN=\$(curl -s -X POST \\"
echo "     'https://development-40qq74qu.authentication.us10.hana.ondemand.com/oauth/token' \\"
echo "     -H 'Content-Type: application/x-www-form-urlencoded' \\"
echo "     -d 'grant_type=client_credentials' \\"
echo "     -d 'client_id=sb-earningsai-platform-Dev!t111507' \\"
echo "     -d 'client_secret=63aca8b1-b86d-4c08-bb04-f4e695587df9\$ssqC7jIDJcetQaFYgHQYpJf5QMS5T43yqt7yNGkGEFY=' \\"
echo "     | jq -r '.access_token')"
echo ""
echo "2. Test Chat API:"
echo "   curl -X POST \\"
echo "     'https://s4hanad-s-development-40qq74qu-dev-earningsai-approuter.cfapps.us10.hana.ondemand.com/api/chat/query' \\"
echo "     -H \"Authorization: Bearer \$TOKEN\" \\"
echo "     -H 'Content-Type: application/json' \\"
echo "     -d '{\"query\":\"Test query\",\"max_results\":5}'"
echo ""
echo "3. Retry BTP Destination configuration in Joule/SAP Build"
echo ""