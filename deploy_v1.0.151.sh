#!/bin/bash

# Deployment script for v1.0.151 - Debug logging for AI Core similarity scores
# This adds logging to diagnose why Ollama documents are outranking AI Core documents

set -e

echo "=========================================="
echo "Deploying v1.0.151 - AI Core Similarity Debug Logging"
echo "=========================================="

# Update version
echo "1.0.151" > earningsai-backend/version.txt

# Build and deploy
echo "Building MTA archive..."
mbt build

echo "Deploying to Cloud Foundry..."
cf deploy mta_archives/earningsai-platform_1.0.151.mtar

echo "=========================================="
echo "Deployment complete!"
echo "=========================================="
echo ""
echo "Changes in v1.0.151:"
echo "  - Added debug logging to show AI Core similarity scores"
echo "  - Will help diagnose why Gajula resume query returns wrong documents"
echo "  - Logs top 5 AI Core results with similarity scores"
echo ""
echo "Testing:"
echo "  1. Query: 'what are core skills of Gajula'"
echo "  2. Check logs for AI Core similarity scores"
echo "  3. Compare with Ollama scores (already logged)"
echo "  4. Determine why Ollama outranks AI Core"
echo ""
echo "Root cause documented in: V1.0.151_QUERY_RETRIEVAL_ROOT_CAUSE.md"
echo ""