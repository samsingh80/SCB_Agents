#!/bin/bash

# Deployment Script for v1.0.174
# SAP Joule A2A: Fixed JSON-RPC 2.0 id field to accept string/number/null types

echo "======================================"
echo "Deployment v1.0.174"
echo "SAP Joule A2A: Fixed JSON-RPC 2.0 id field to accept string/number/null types"
echo "======================================"

# Build MTA archive
echo "Building MTA archive..."
mbt build -t ./

if [ $? -ne 0 ]; then
    echo "ERROR: MTA build failed"
    exit 1
fi

# Deploy to Cloud Foundry
echo "Deploying to Cloud Foundry..."
cf deploy mta_archives/earningsai-platform_1.0.174.mtar

if [ $? -ne 0 ]; then
    echo "ERROR: Deployment failed"
    exit 1
fi

echo "======================================"
echo "Deployment v1.0.174 completed successfully"
echo "======================================"
echo ""
echo "Changes in this version:"
echo "- Fixed JouleRequest.id: Changed from 'int' to 'Union[str, int, None]'"
echo "- Fixed JouleResponse.id: Changed from 'int' to 'Union[str, int, None]'"
echo "- Fixed JouleErrorResponse.id: Changed from 'Optional[int]' to 'Union[str, int, None]'"
echo "- Removed id validation that required positive integers"
echo "- Now compliant with JSON-RPC 2.0 spec which allows string/number/null for id field"
echo ""
echo "Testing:"
echo "1. Test with string ID: curl with id='test-001'"
echo "2. Test with integer ID: curl with id=1"
echo "3. Verify 200 OK responses for both cases"