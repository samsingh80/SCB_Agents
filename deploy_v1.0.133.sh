#!/bin/bash

# Deployment Script for v1.0.133 - OLLAMA STORAGE FIX
# Fixed ImportError in ollama_processor.py - replaced non-existent store_embeddings_in_hana with correct store_embeddings function

echo "=========================================="
echo "Deploying v1.0.133 - OLLAMA STORAGE FIX"
echo "=========================================="
echo ""
echo "Changes in this version:"
echo "  ✓ Fixed ImportError: store_embeddings_in_hana -> store_embeddings"
echo "  ✓ Added required imports: HanaDB, init_embedding_model, destination services"
echo "  ✓ Properly structured metadata with source_file, content_hash, page fields"
echo "  ✓ Correct function signature: store_embeddings(vector_store, texts, embeddings, metadatas)"
echo ""

# Set error handling
set -e

# Check if logged into CF
echo "Checking Cloud Foundry login status..."
cf target >/dev/null 2>&1 || {
    echo "❌ Not logged into Cloud Foundry. Please run 'cf login' first."
    exit 1
}

echo "✓ Logged into Cloud Foundry"
echo ""

# Get current target info
echo "Current CF target:"
cf target
echo ""

# Build MTA
echo "Building MTA archive..."
mbt build -t ./
if [ $? -ne 0 ]; then
    echo "❌ MTA build failed"
    exit 1
fi
echo "✓ MTA build successful"
echo ""

# Deploy
echo "Deploying to Cloud Foundry..."
cf deploy mta_archives/earningsai-platform_1.0.133.mtar

if [ $? -eq 0 ]; then
    echo ""
    echo "=========================================="
    echo "✅ Deployment v1.0.133 successful!"
    echo "=========================================="
    echo ""
    echo "Fixed Issues:"
    echo "  ✓ ImportError when storing embeddings with Ollama"
    echo "  ✓ Function call now uses correct store_embeddings signature"
    echo "  ✓ Proper metadata structure for HANA storage"
    echo ""
    echo "Next Steps:"
    echo "  1. Test document upload with copyright detection"
    echo "  2. Verify Ollama processing completes without errors"
    echo "  3. Confirm embeddings are stored in HANA database"
    echo "  4. Check that 'Document processing complete' message appears"
    echo ""
else
    echo ""
    echo "❌ Deployment failed"
    exit 1
fi
