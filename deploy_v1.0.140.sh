#!/bin/bash

# Deployment Script for v1.0.140
# Multi-table vector search (AI Core + Ollama) and disabled PromptShield

echo "=================================================="
echo "Deploying EarningsAI Platform v1.0.140"
echo "=================================================="
echo ""
echo "Changes in this version:"
echo "- Added load_ollama_vector_stores() to db_connection.py"
echo "- Modified server.py to load both AI Core and Ollama vector stores at startup"
echo "- Updated query_processor.py to search BOTH AI Core and Ollama tables"
echo "- Disabled PromptShield in llm_client.py to fix false positives"
echo "- Updated capability_router.py for A2A multi-table compatibility"
echo ""
echo "Target: earningsai-platform_1.0.140.mtar"
echo "=================================================="
echo ""

# Deploy the MTAR
cf deploy earningsai-platform_1.0.140.mtar

echo ""
echo "=================================================="
echo "Deployment Complete!"
echo "=================================================="
echo ""
echo "Next steps:"
echo "1. Restart the backend application"
echo "2. Test query: 'what is sap joule studio' (should find data from Ollama tables)"
echo "3. Test query: 'what is SAP business AI' (should NOT trigger prompt attack)"
echo ""