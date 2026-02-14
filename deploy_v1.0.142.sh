#!/bin/bash

echo "======================================"
echo "Deploying EarningsAI Platform v1.0.142"
echo "Fix: Ollama vector search now working"
echo "======================================"
echo ""

# Change to script directory
cd "$(dirname "$0")"

# Verify version
echo "Verifying version..."
VERSION=$(cat earningsai-backend/version.txt)
if [ "$VERSION" != "1.0.142" ]; then
    echo "❌ Version mismatch! Expected 1.0.142, got $VERSION"
    exit 1
fi
echo "✓ Version verified: $VERSION"
echo ""

# Build and deploy
echo "Building MTA archive..."
mbt build -p cf
if [ $? -ne 0 ]; then
    echo "❌ Build failed!"
    exit 1
fi
echo "✓ Build successful"
echo ""

echo "Deploying to Cloud Foundry..."
cf deploy mta_archives/earningsai-platform_1.0.142.mtar
if [ $? -ne 0 ]; then
    echo "❌ Deployment failed!"
    exit 1
fi
echo "✓ Deployment successful"
echo ""

echo "======================================"
echo "✓ v1.0.142 Deployed Successfully"
echo "======================================"
echo ""
echo "CRITICAL FIX DEPLOYED:"
echo "• process_analysis_type() now passes ollama_non_transcript_store to fetch_context()"
echo "• All query types (financial, trend, general, callouts, consensus, Stock) now search BOTH AI Core and Ollama tables"
echo "• Ollama-processed documents are now findable in search results"
echo ""
echo "TECHNICAL DETAILS:"
echo "• Added ollama_non_transcript_store parameter to process_analysis_type() function signature"
echo "• Created ollama_retriever in non-transcript queries and passed to fetch_context()"
echo "• Updated all 3 call sites in process_query() to pass the new parameter"
echo ""
echo "TESTING:"
echo "1. Upload a document via Local AI Agent (should show '✅ Processed N chunks')"
echo "2. Verify data in EARNINGSAI_ECOSYSTEM.GENAI_EARNINGS_OLLAMA_EMBEDDED_* tables"
echo "3. Perform search queries - should now return results from Ollama-processed documents"
echo "4. Check that search results include matches from both AI Core and Ollama tables"
echo ""