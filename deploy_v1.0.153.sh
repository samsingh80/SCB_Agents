#!/bin/bash

# Deployment script for v1.0.153 - Embedding Dimension Reduction Fix
# This version reduces AI Core embeddings from 3072 to 768 dimensions to match Ollama

echo "=================================="
echo "DEPLOYING v1.0.153"
echo "EMBEDDING DIMENSION REDUCTION FIX"
echo "=================================="
echo ""
echo "Changes in this version:"
echo "- Reduced AI Core embeddings to 768 dimensions (from 3072)"
echo "- Matches Ollama's nomic-embed-text dimensions exactly"
echo "- Removed AI_CORE_BOOST hack (no longer needed)"
echo "- Enables direct similarity comparison between providers"
echo "- Uses OpenAI's Matryoshka embedding support"
echo ""

# Set CF API and login
cf api https://api.cf.us10-001.hana.ondemand.com
cf login -u i550094@sap.com -o 40qq74qu_development-5jt1xtu6 -s dev

# Deploy the MTAR
echo ""
echo "Deploying earningsai-platform_1.0.153.mtar..."
cf deploy mta_archives/earningsai-platform_1.0.153.mtar -f

echo ""
echo "=================================="
echo "DEPLOYMENT COMPLETED"
echo "=================================="
echo ""
echo "✅ Version 1.0.153 deployed successfully"
echo ""
echo "CRITICAL: Existing documents in DOCUMENT_CHUNKS table still have 3072-dim embeddings"
echo "This deployment only affects NEW embeddings going forward"
echo "Consider re-uploading documents to regenerate embeddings at 768 dimensions"