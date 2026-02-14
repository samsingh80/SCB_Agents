# Ollama Agent Implementation Plan

**Date:** January 12, 2026  
**Status:** Ready for Implementation  
**Based on:** Actual system analysis

---

## Current System Analysis

### What You Have NOW

#### 1. **AI Core Setup (Already Deployed)**

```python
# From embedding_storer.py - Currently using AI Core
EMBEDDING_MODEL = "text-embedding-3-large"  # OpenAI model via AI Core
EMBEDDING_DEPLOYMENT_ID = "d1bb463143d833e2"

# AI Core credentials fetched from destination service
AIC_CREDENTIALS = {
    'aic_base_url': '...',
    'aic_auth_url': '...',
    'clientid': '...',
    'clientsecret': '...',
    'resource_group': '...',
    'ORCHESTRATION_SERVICE_URL': '...'
}
```

#### 2. **Current LLM Usage**

- **Model**: Claude 3.5 Sonnet via AI Core Orchestration Service
- **Purpose**: Chat, analysis, CODA processing
- **Implementation**: `llm_client.py` using `gen_ai_hub` SDK

#### 3. **Current Embedding Usage**

- **Model**: `text-embedding-3-large` (OpenAI) via AI Core
- **Purpose**: Document embeddings stored in HANA Vector DB
- **Implementation**: `embedding_storer.py` using `gen_ai_hub.proxy.langchain.init_embedding_model`

### What You Want to ADD

Based on your statement "I have the Ollama endpoint and service keys ready", you want to:

1. **Add Ollama as an alternative/additional embedding provider**
2. **Potentially add Ollama LLM models** (if deployed)

---

## Recommended Approach: Hybrid Enhancement Strategy

### Why This Approach?

✅ **Fastest to implement** (1-2 days vs 4-5 days for new agent)  
✅ **No disruption to existing system**  
✅ **Gradual migration** - test Ollama alongside current AI Core  
✅ **Flexible routing** - choose embedding provider per use case

### Architecture

```
Document Upload
    ↓
Document Agent
    ↓
Embedding Router (NEW)
    ├─→ AI Core (text-embedding-3-large) [Current - Keep as primary]
    │   └─ For: Production documents, critical data
    │
    └─→ Ollama (nomic-embed-text) [NEW - Add as alternative]
        └─ For: Testing, development, cost optimization
```

---

## Implementation Plan

### Phase 1: Ollama Client Module (Day 1)

#### Step 1.1: Create Ollama Client

**File**: `earningsai-backend/ollama_client.py`

```python
"""
Ollama Client for Embeddings and LLM Inference
Supports both direct Ollama API and AI Core-hosted Ollama
"""

import requests
import os
import json
import logging
from typing import List, Dict, Any, Optional
import time

logger = logging.getLogger(__name__)

class OllamaClient:
    """
    Client for Ollama API - works with both:
    1. Direct Ollama deployment (http://localhost:11434)
    2. AI Core-hosted Ollama (OAuth2 authentication)
    """

    def __init__(
        self,
        base_url: str = None,
        auth_url: str = None,
        client_id: str = None,
        client_secret: str = None,
        resource_group: str = None,
        timeout: int = 30
    ):
        """
        Initialize Ollama client.

        Args:
            base_url: Ollama API URL
            auth_url: OAuth2 auth URL (for AI Core)
            client_id: OAuth2 client ID (for AI Core)
            client_secret: OAuth2 client secret (for AI Core)
            resource_group: AI Core resource group
            timeout: Request timeout in seconds
        """
        self.base_url = base_url or os.getenv('OLLAMA_URL', 'http://localhost:11434')
        self.auth_url = auth_url
        self.client_id = client_id
        self.client_secret = client_secret
        self.resource_group = resource_group
        self.timeout = timeout

        # Token management
        self.access_token = None
        self.token_expiry = 0

        # Check if AI Core mode (requires OAuth)
        self.aicore_mode = bool(auth_url and client_id and client_secret)

        logger.info(f"OllamaClient initialized: {self.base_url}, AI Core mode: {self.aicore_mode}")

    def _get_access_token(self) -> str:
        """Get OAuth2 access token (AI Core mode only)."""
        if not self.aicore_mode:
            return None

        # Check if token is still valid (with 5 min buffer)
        if self.access_token and time.time() < (self.token_expiry - 300):
            return self.access_token

        # Request new token
        try:
            response = requests.post(
                f"{self.auth_url}/oauth/token",
                data={
                    'grant_type': 'client_credentials',
                    'client_id': self.client_id,
                    'client_secret': self.client_secret
                },
                timeout=self.timeout
            )
            response.raise_for_status()

            token_data = response.json()
            self.access_token = token_data['access_token']
            self.token_expiry = time.time() + token_data.get('expires_in', 3600)

            logger.info("OAuth2 token obtained successfully")
            return self.access_token

        except Exception as e:
            logger.error(f"Failed to get OAuth2 token: {e}")
            raise

    def _get_headers(self) -> Dict[str, str]:
        """Get request headers."""
        headers = {'Content-Type': 'application/json'}

        if self.aicore_mode:
            token = self._get_access_token()
            headers['Authorization'] = f'Bearer {token}'
            if self.resource_group:
                headers['AI-Resource-Group'] = self.resource_group

        return headers

    def embed_text(self, text: str, model: str = "nomic-embed-text") -> List[float]:
        """
        Generate embedding for a single text.

        Args:
            text: Text to embed
            model: Embedding model name

        Returns:
            List of floats representing the embedding vector
        """
        try:
            response = requests.post(
                f"{self.base_url}/api/embeddings",
                headers=self._get_headers(),
                json={
                    "model": model,
                    "prompt": text
                },
                timeout=self.timeout
            )
            response.raise_for_status()

            data = response.json()
            return data['embedding']

        except Exception as e:
            logger.error(f"Failed to generate embedding: {e}")
            raise

    def embed_batch(self, texts: List[str], model: str = "nomic-embed-text") -> List[List[float]]:
        """
        Generate embeddings for multiple texts.

        Args:
            texts: List of texts to embed
            model: Embedding model name

        Returns:
            List of embedding vectors
        """
        embeddings = []
        for text in texts:
            emb = self.embed_text(text, model)
            embeddings.append(emb)
        return embeddings

    def chat_completion(
        self,
        messages: List[Dict[str, str]],
        model: str = "llama3.1:8b",
        temperature: float = 0.7,
        max_tokens: int = 2000
    ) -> str:
        """
        Generate chat completion.

        Args:
            messages: List of message dicts with 'role' and 'content'
            model: LLM model name
            temperature: Sampling temperature
            max_tokens: Maximum tokens to generate

        Returns:
            Generated text response
        """
        try:
            # Convert messages to Ollama format
            prompt = "\n".join([f"{m['role']}: {m['content']}" for m in messages])

            response = requests.post(
                f"{self.base_url}/api/generate",
                headers=self._get_headers(),
                json={
                    "model": model,
                    "prompt": prompt,
                    "options": {
                        "temperature": temperature,
                        "num_predict": max_tokens
                    }
                },
                timeout=self.timeout * 3  # Longer timeout for generation
            )
            response.raise_for_status()

            data = response.json()
            return data['response']

        except Exception as e:
            logger.error(f"Failed to generate chat completion: {e}")
            raise

    def list_models(self) -> List[str]:
        """List available models."""
        try:
            response = requests.get(
                f"{self.base_url}/api/tags",
                headers=self._get_headers(),
                timeout=self.timeout
            )
            response.raise_for_status()

            data = response.json()
            return [model['name'] for model in data.get('models', [])]

        except Exception as e:
            logger.error(f"Failed to list models: {e}")
            return []
```

#### Step 1.2: Update Environment Configuration

**File**: `earningsai-backend/env_config.py`

Add Ollama configuration:

```python
# Ollama configuration
OLLAMA_URL = os.getenv('OLLAMA_URL', 'http://localhost:11434')
OLLAMA_AUTH_URL = os.getenv('OLLAMA_AUTH_URL', '')  # For AI Core-hosted Ollama
OLLAMA_CLIENT_ID = os.getenv('OLLAMA_CLIENT_ID', '')
OLLAMA_CLIENT_SECRET = os.getenv('OLLAMA_CLIENT_SECRET', '')
OLLAMA_RESOURCE_GROUP = os.getenv('OLLAMA_RESOURCE_GROUP', 'default')
OLLAMA_EMBEDDING_MODEL = os.getenv('OLLAMA_EMBEDDING_MODEL', 'nomic-embed-text')

# Embedding provider selection
EMBEDDING_PROVIDER = os.getenv('EMBEDDING_PROVIDER', 'aicore')  # 'aicore' or 'ollama'
```

### Phase 2: Embedding Router (Day 1-2)

#### Step 2.1: Create Embedding Router

**File**: `earningsai-backend/embedding_router.py`

```python
"""
Embedding Router
Routes embedding requests to appropriate provider (AI Core or Ollama)
"""

import logging
from typing import List, Dict, Any
from enum import Enum

logger = logging.getLogger(__name__)

class EmbeddingProvider(Enum):
    AICORE = "aicore"
    OLLAMA = "ollama"

class EmbeddingRouter:
    """Routes embedding requests to appropriate provider."""

    def __init__(self, default_provider: str = "aicore"):
        """
        Initialize router.

        Args:
            default_provider: Default provider ('aicore' or 'ollama')
        """
        self.default_provider = EmbeddingProvider(default_provider)
        self.aicore_client = None
        self.ollama_client = None

        logger.info(f"EmbeddingRouter initialized with default: {default_provider}")

    def set_aicore_client(self, client):
        """Set AI Core embedding client."""
        self.aicore_client = client
        logger.info("AI Core client registered")

    def set_ollama_client(self, client):
        """Set Ollama client."""
        self.ollama_client = client
        logger.info("Ollama client registered")

    def embed_text(
        self,
        text: str,
        provider: str = None,
        model: str = None
    ) -> List[float]:
        """
        Generate embedding for text.

        Args:
            text: Text to embed
            provider: Provider to use ('aicore' or 'ollama'), defaults to default_provider
            model: Model name (optional)

        Returns:
            Embedding vector
        """
        provider = EmbeddingProvider(provider or self.default_provider.value)

        try:
            if provider == EmbeddingProvider.AICORE:
                if not self.aicore_client:
                    raise ValueError("AI Core client not initialized")
                # AI Core uses LangChain interface
                return self.aicore_client.embed_query(text)

            elif provider == EmbeddingProvider.OLLAMA:
                if not self.ollama_client:
                    raise ValueError("Ollama client not initialized")
                return self.ollama_client.embed_text(text, model=model or "nomic-embed-text")

        except Exception as e:
            logger.error(f"Embedding failed with {provider.value}: {e}")
            # Fallback to other provider
            if provider == EmbeddingProvider.OLLAMA and self.aicore_client:
                logger.warning("Falling back to AI Core")
                return self.aicore_client.embed_query(text)
            raise

    def embed_batch(
        self,
        texts: List[str],
        provider: str = None,
        model: str = None
    ) -> List[List[float]]:
        """
        Generate embeddings for multiple texts.

        Args:
            texts: List of texts to embed
            provider: Provider to use
            model: Model name (optional)

        Returns:
            List of embedding vectors
        """
        provider = EmbeddingProvider(provider or self.default_provider.value)

        try:
            if provider == EmbeddingProvider.AICORE:
                if not self.aicore_client:
                    raise ValueError("AI Core client not initialized")
                return self.aicore_client.embed_documents(texts)

            elif provider == EmbeddingProvider.OLLAMA:
                if not self.ollama_client:
                    raise ValueError("Ollama client not initialized")
                return self.ollama_client.embed_batch(texts, model=model or "nomic-embed-text")

        except Exception as e:
            logger.error(f"Batch embedding failed with {provider.value}: {e}")
            # Fallback
            if provider == EmbeddingProvider.OLLAMA and self.aicore_client:
                logger.warning("Falling back to AI Core for batch")
                return self.aicore_client.embed_documents(texts)
            raise
```

#### Step 2.2: Update embedding_storer.py

Modify to use the router:

```python
# At top of file, add:
from embedding_router import EmbeddingRouter
from ollama_client import OllamaClient
from env_config import (
    EMBEDDING_PROVIDER,
    OLLAMA_URL, OLLAMA_AUTH_URL,
    OLLAMA_CLIENT_ID, OLLAMA_CLIENT_SECRET,
    OLLAMA_RESOURCE_GROUP
)

# In process_and_store_embeddings function, replace embedding model init:
# Initialize embedding router
embedding_router = EmbeddingRouter(default_provider=EMBEDDING_PROVIDER)

# Initialize AI Core client (existing)
proxy_client = GenAIHubProxyClient(...)
aicore_embedding = init_embedding_model(model_name=EMBEDDING_MODEL, proxy_client=proxy_client)
embedding_router.set_aicore_client(aicore_embedding)

# Initialize Ollama client (new)
if OLLAMA_URL:
    try:
        ollama_client = OllamaClient(
            base_url=OLLAMA_URL,
            auth_url=OLLAMA_AUTH_URL if OLLAMA_AUTH_URL else None,
            client_id=OLLAMA_CLIENT_ID if OLLAMA_CLIENT_ID else None,
            client_secret=OLLAMA_CLIENT_SECRET if OLLAMA_CLIENT_SECRET else None,
            resource_group=OLLAMA_RESOURCE_GROUP
        )
        embedding_router.set_ollama_client(ollama_client)
        logger.info("Ollama client initialized and registered")
    except Exception as e:
        logger.warning(f"Failed to initialize Ollama client: {e}")

# Use router for embedding
# embedding_model = embedding_router  # Can use router directly with HanaDB
```

### Phase 3: Testing & Configuration (Day 2)

#### Step 3.1: Add Configuration

Update `mta.yaml` or environment variables:

```yaml
# For AI Core-hosted Ollama
OLLAMA_URL: https://api.ai.region.aws.ml.hana.ondemand.com/v2/inference/deployments/{deployment-id}
OLLAMA_AUTH_URL: https://auth.region.aws.ml.hana.ondemand.com
OLLAMA_CLIENT_ID: <your-client-id>
OLLAMA_CLIENT_SECRET: <your-secret>
OLLAMA_RESOURCE_GROUP: default
EMBEDDING_PROVIDER: ollama  # Switch to Ollama

# For direct Ollama
OLLAMA_URL: http://your-ollama-service:11434
EMBEDDING_PROVIDER: ollama
```

#### Step 3.2: Test Script

**File**: `earningsai-backend/test_ollama.py`

```python
"""Test Ollama integration"""

import logging
from ollama_client import OllamaClient
from embedding_router import EmbeddingRouter

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def test_ollama_direct():
    """Test direct Ollama connection."""
    print("\n=== Testing Direct Ollama ===")

    client = OllamaClient(base_url="http://localhost:11434")

    # List models
    models = client.list_models()
    print(f"Available models: {models}")

    # Test embedding
    text = "This is a test document for embeddings."
    embedding = client.embed_text(text)
    print(f"Embedding dimensions: {len(embedding)}")
    print(f"First 5 values: {embedding[:5]}")

def test_ollama_aicore():
    """Test AI Core-hosted Ollama."""
    print("\n=== Testing AI Core Ollama ===")

    # TODO: Fill in your credentials
    client = OllamaClient(
        base_url="YOUR_DEPLOYMENT_URL",
        auth_url="YOUR_AUTH_URL",
        client_id="YOUR_CLIENT_ID",
        client_secret="YOUR_CLIENT_SECRET",
        resource_group="default"
    )

    # Test embedding
    text = "This is a test for AI Core Ollama."
    embedding = client.embed_text(text)
    print(f"Embedding dimensions: {len(embedding)}")

def test_router():
    """Test embedding router."""
    print("\n=== Testing Embedding Router ===")

    router = EmbeddingRouter(default_provider="ollama")

    ollama_client = OllamaClient(base_url="http://localhost:11434")
    router.set_ollama_client(ollama_client)

    # Test routing
    text = "Test routing to Ollama"
    embedding = router.embed_text(text, provider="ollama")
    print(f"Routed embedding dimensions: {len(embedding)}")

if __name__ == "__main__":
    # Uncomment the test you want to run
    # test_ollama_direct()
    # test_ollama_aicore()
    test_router()
```

---

## Next Steps

### Information Needed from You

Please provide:

1. **Ollama Deployment Details**:

   ```
   OLLAMA_URL=?
   OLLAMA_AUTH_URL=? (if AI Core-hosted)
   OLLAMA_CLIENT_ID=? (if AI Core-hosted)
   OLLAMA_CLIENT_SECRET=? (if AI Core-hosted)
   OLLAMA_RESOURCE_GROUP=? (if AI Core-hosted)
   ```

2. **Which Models Are Deployed?**:

   - Just `nomic-embed-text` (embeddings)?
   - Also LLM models (llama3.1, mistral, etc.)?

3. **Deployment Type?**:
   - Direct Ollama deployment (http://localhost:11434 style)?
   - OR AI Core-hosted Ollama (OAuth2 authentication)?

### Once You Provide Info

I will:

1. ✅ Create `ollama_client.py` with your specific configuration
2. ✅ Create `embedding_router.py` for provider selection
3. ✅ Update `embedding_storer.py` to use router
4. ✅ Add configuration to `env_config.py`
5. ✅ Create test script to verify connection
6. ✅ Update deployment files (mta.yaml)

### Deployment Plan

After implementation:

```bash
# 1. Test locally (if possible)
python earningsai-backend/test_ollama.py

# 2. Update version
# mta.yaml → 1.0.77
# version.txt → 1.0.77

# 3. Build and deploy
mbt build -p cf
cf deploy mta_archives/earningsai-platform_1.0.77.mtar

# 4. Test in production
# Upload document with EMBEDDING_PROVIDER=ollama
```

---

## Benefits of This Approach

✅ **No Breaking Changes** - Existing AI Core embeddings keep working  
✅ **Flexible** - Choose provider per document or globally  
✅ **Fallback** - Auto-fallback to AI Core if Ollama fails  
✅ **Cost Optimization** - Use Ollama for dev/test, AI Core for production  
✅ **Future-Proof** - Easy to add more providers (local transformers, etc.)

---

**Ready to implement! Please share your Ollama endpoint details and I'll start building.**
