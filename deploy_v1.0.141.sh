#!/bin/bash
# Deploy v1.0.141 - Fixed missing get_ollama_embedding_model() function

echo "=================================="
echo "Deploying v1.0.141"
echo "Fix: Missing get_ollama_embedding_model() function for Ollama vector store initialization"
echo "=================================="

# Deploy the MTAR
echo "Deploying MTAR..."
cf deploy earningsai-platform_1.0.141.mtar

# Check deployment status
if [ $? -eq 0 ]; then
    echo "✅ Deployment successful"
    
    # Restart backend to ensure Ollama vector stores load
    echo "Restarting backend application..."
    cf restart earningsai-backend
    
    if [ $? -eq 0 ]; then
        echo "✅ Backend restarted successfully"
        echo ""
        echo "=================================="
        echo "v1.0.141 Deployment Complete"
        echo "=================================="
        echo ""
        echo "Changes:"
        echo "- Added OllamaLangChainEmbeddings class to ollama_client.py"
        echo "- Implemented get_ollama_embedding_model() function"
        echo "- Function returns LangChain-compatible Ollama embeddings"
        echo "- Enables Ollama vector stores to load properly"
        echo ""
        echo "Next Steps:"
        echo "1. Test query: 'what is sap joule studio' (should find data from Ollama tables)"
        echo "2. Test query: 'what is SAP business AI' (should NOT trigger prompt attack)"
        echo ""
        echo "Expected Behavior:"
        echo "- Multi-table search across both AI Core and Ollama tables"
        echo "- No 'get_ollama_embedding_model' import errors"
        echo "- Results from both embedding sources merged by similarity"
        echo "=================================="
    else
        echo "❌ Backend restart failed"
        exit 1
    fi
else
    echo "❌ Deployment failed"
    exit 1
fi