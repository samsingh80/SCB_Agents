# Ollama AI Core Connection Issue Analysis

**Date**: January 12, 2026
**Status**: OAuth2 Success ✓ | Endpoint Access Failed ✗

## Summary

OAuth2 authentication with AI Core is successful, but the deployment endpoint is returning 403 RBAC access denied errors.

## Test Results

### ✓ Successful Steps
1. **OAuth2 Authentication**: Successfully obtained access token (expires in 43199s)
2. **Client Initialization**: OllamaClient properly initialized
3. **Token Management**: Token caching working correctly

### ✗ Failed Steps
1. **List Models** (`/api/tags`): 403 Forbidden (expected, this endpoint may not be exposed)
2. **Generate Embeddings** (`/embeddings`): 403 RBAC access denied

## Error Details

```
HTTP error generating embedding: 403 - RBAC: access denied
URL: https://api.ai.prod.us-east-1.aws.ml.hana.ondemand.com/v2/inference/deployments/d7a485ed111f48c2/embeddings
```

## Root Cause Analysis

The 403 RBAC error indicates **Role-Based Access Control** permission issues. Possible causes:

### 1. Deployment Not Started/Running
- AI Core deployments must be in "RUNNING" state to accept inference requests
- Deployment might be in "STOPPED" or "UNKNOWN" state
- Check deployment status in AI Core cockpit

### 2. Service Key Permissions
- The service key might not have proper permissions for this deployment
- Service key needs `aicore_admin_deployer` or similar role
- Check if service key has `ml_operations_viewer` and `scenario_execution_reader` roles

### 3. Wrong Endpoint Structure
- The deployment URL format might be incorrect
- Standard AI Core inference endpoint: `https://{api-host}/v2/inference/deployments/{deployment-id}`
- But Ollama-specific endpoints may differ

### 4. Ollama Not Properly Configured
- The deployment might not have Ollama properly set up
- Models (nomic-embed-text, llama3.1) might not be loaded
- Check deployment logs in AI Core

## Recommended Actions

### Step 1: Verify Deployment Status
Check in SAP AI Launchpad:
1. Navigate to AI Core
2. Find deployment `d7a485ed111f48c2`
3. Verify status is "RUNNING"
4. Check deployment logs for errors

### Step 2: Verify Service Key Permissions
```bash
# Check service key details
{
  "clientid": "sb-1b96193e-7ab9-40af-af9f-b5c038c2bd18!b111507|aicore!b164",
  "serviceurls": {
    "AI_API_URL": "https://api.ai.prod.us-east-1.aws.ml.hana.ondemand.com"
  }
}
```

Required roles:
- `aicore_admin_deployer` or `aicore_admin_user`
- `ml_operations_viewer`
- `scenario_execution_reader`

### Step 3: Test with Different Endpoint Formats

The SAP AI Core Ollama documentation suggests trying these endpoint variations:

**Option A: OpenAI-Compatible Format**
```
POST /v2/inference/deployments/{deployment-id}/v1/embeddings
```

**Option B: Direct Ollama Format**
```
POST /v2/inference/deployments/{deployment-id}/api/embeddings
```

**Option C: Chat Completions Format**
```
POST /v2/inference/deployments/{deployment-id}/v1/chat/completions
```

### Step 4: Check Ollama Model Configuration
Verify in AI Core that:
- `nomic-embed-text` model is pulled/loaded
- `llama3.1` model is pulled/loaded
- Ollama service is running in the deployment

## Alternative: Use Standard AI Core Endpoints

While debugging Ollama setup, you can use standard AI Core embedding services:
- `text-embedding-3-large` (already working)
- `text-embedding-3-small`
- Other available embedding models

## Next Steps for User

**Please provide the following information:**

1. **Deployment Status**: Check AI Launchpad - is deployment `d7a485ed111f48c2` in "RUNNING" state?

2. **Deployment Configuration**: What configuration was used to create this deployment?
   - Serving template used
   - Models configured
   - Any custom settings

3. **Service Key Details**: Can you verify the service key has these roles:
   - `aicore_admin_deployer` or `aicore_admin_user`
   - Access to the specific resource group ("default")

4. **Endpoint Format**: According to SAP AI Core Ollama tutorial, what's the exact endpoint format shown for:
   - Embeddings requests
   - Chat completion requests

5. **Alternative Approach**: Would you like to:
   - Continue debugging Ollama setup
   - Use standard AI Core embeddings (text-embedding-3-large) for now
   - Try a hybrid approach (standard embeddings + experiment with Ollama)

## Temporary Solution

While resolving the Ollama access issue, we can:
1. Keep using `text-embedding-3-large` (current, working)
2. Add the Ollama client code (already complete)
3. Deploy with Ollama disabled initially
4. Enable Ollama once access issues are resolved

This allows the system to continue working while we troubleshoot the Ollama deployment.

## Technical Documentation Reference

- SAP AI Core Ollama Tutorial: https://developers.sap.com/tutorials/ai-core-custom-llm.html
- SAP AI Core Documentation: https://help.sap.com/docs/sap-ai-core
- Ollama API Documentation: https://github.com/ollama/ollama/blob/main/docs/api.md

## Files Ready for Deployment

Even with Ollama issue, these files are ready:
- ✓ `ollama_client.py` - Complete OAuth2 client
- ✓ `test_ollama_connection.py` - Diagnostic test script
- 📝 `embedding_router.py` - Pending (can route to standard embeddings as fallback)
- 📝 `env_config.py` - Needs Ollama environment variables (optional)

The architecture supports graceful fallback to standard AI Core embeddings if Ollama is unavailable.
