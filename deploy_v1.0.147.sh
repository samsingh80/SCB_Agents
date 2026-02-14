#!/bin/bash

echo "======================================"
echo "Deploying v1.0.147 - Gunicorn Worker Timeout Fix"
echo "======================================"
echo ""
echo "Changes:"
echo "  - Increased Gunicorn worker timeout from 30s to 600s"
echo "  - Matches destination timeout (600s) and backend timeout (600s)"
echo "  - Prevents WORKER TIMEOUT kills during long operations"
echo ""

# Build the MTA archive
echo "Building MTA archive..."
mbt build -p cf

# Check if build was successful
if [ $? -eq 0 ]; then
    echo ""
    echo "Build successful!"
    echo ""
    echo "Deploying to Cloud Foundry..."
    cf deploy mta_archives/SCB_Agents_1.0.147.mtar
    
    if [ $? -eq 0 ]; then
        echo ""
        echo "======================================"
        echo "✅ Deployment v1.0.147 successful!"
        echo "======================================"
        echo ""
        echo "Next steps:"
        echo "1. Test file upload with embeddings (should complete without timeout)"
        echo "2. Verify no WORKER TIMEOUT errors in logs"
        echo "3. Monitor worker health and memory usage"
    else
        echo ""
        echo "❌ Deployment failed"
        exit 1
    fi
else
    echo ""
    echo "❌ Build failed"
    exit 1
fi