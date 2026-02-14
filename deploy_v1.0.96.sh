#!/bin/bash
# Deployment script for v1.0.96 - Upload Import Fix

echo "=========================================="
echo "Deploying v1.0.96 - Upload Import Fix"
echo "=========================================="

# Build and deploy
echo "Building MTA archive..."
mbt build

if [ $? -eq 0 ]; then
    echo "✓ Build successful"
    echo "Deploying to Cloud Foundry..."
    cf deploy mta_archives/SCB_Agents_1.0.96.mtar
    
    if [ $? -eq 0 ]; then
        echo ""
        echo "=========================================="
        echo "✓ Deployment v1.0.96 SUCCESSFUL"
        echo "=========================================="
        echo ""
        echo "Changes in this version:"
        echo "- Fixed missing import: process_document_agentic -> SimpleDocumentProcessor"
        echo "- /api/upload endpoint now uses correct document processing function"
        echo "- Added proper file handling with temp directory"
        echo "- Added progress streaming during document processing"
        echo ""
        echo "Testing: Upload a document in Document Library"
        echo ""
    else
        echo "✗ Deployment failed"
        exit 1
    fi
else
    echo "✗ Build failed"
    exit 1
fi
