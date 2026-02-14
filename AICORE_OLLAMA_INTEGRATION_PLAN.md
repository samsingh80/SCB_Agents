# SAP AI Core Ollama Integration - Technical Specification

**Status**: Design Phase - No Implementation Yet  
**Date**: January 10, 2026  
**Purpose**: Plan integration of SAP AI Core Ollama deployment for embeddings and inference

---

## Overview

You have successfully deployed Ollama in SAP AI Core with the `nomic-embed-text` embedding model. This document outlines how to integrate this deployment into the multi-agent system.

## What You Have Deployed

### AI Core Ollama Configuration

- **Platform**: SAP AI Core
- **Model Deployed**: `nomic-embed-text` (Ollama embedding model)
- **Output Dimensions**: 768-dimensional vectors
- **Authentication**: OAuth2 (Client Credentials Flow)

### Required Credentials

```
AICORE_DEPLOYMENT_URL - Deployment endpoint URL
AICORE_AUTH_URL - OAuth2 token endpoint
AICORE_CLIENT_ID - OAuth2 client ID
AICORE_CLIENT_SECRET - OAuth2 client secret
AICORE_RESOURCE_GROUP - Resource group name (e.g., "default")
```

---

## Integration Architecture

### Current State

```
Document Upload → Document Agent → transformer_inference.py (local model)
                                 → Generate embeddings
                                 → Store in HANA Vector DB
```

### Proposed State (Option 1: Dedicated Agent)

```
Document Upload → Document Agent → AI Core Embedding Agent
                                 → OAuth2 auth with AI Core
                                 → Call nomic-embed-text
                                 → Return 768-dim vectors
                                 → Store in HANA Vector DB
```

### Proposed State (Option 2: Hybrid Approach)

```
Document Upload → Document Agent → Embedding Router
                                 ├→ AI Core (for important docs)
                                 └→ Local transformer (for quick processing)
```

---

## API Integration Specification

### Step 1: OAuth2 Authentication

**Endpoint**: `{AICORE_AUTH_URL}/oauth/token`

**Request**:

```http
POST /oauth/token
Content-Type: application/x-www-form-urlencoded

grant_type=client_credentials
&client_id={AICORE_CLIENT_ID}
&client_secret={AICORE_CLIENT_SECRET}
```

**Response**:

```json
{
  "access_token": "eyJhbGc...",
  "token_type": "Bearer",
  "expires_in": 3600
}
```

**Caching Strategy**:

- Cache token in memory/Redis
- Refresh 5 minutes before expiry
- Handle 401 errors with automatic token refresh

### Step 2: Generate Embeddings

**Endpoint**: `{AICORE_DEPLOYMENT_URL}/embeddings`

**Request**:

```http
POST /embeddings
Authorization: Bearer {access_token}
AI-Resource-Group: {AICORE_RESOURCE_GROUP}
Content-Type: application/json

{
  "model": "nomic-embed-text",
  "input": "Your text to embed here"
}
```

**OR for batch processing**:

```http
POST /embeddings
{
  "model": "nomic-embed-text",
  "input": [
    "First text chunk",
    "Second text chunk",
    "Third text chunk"
  ]
}
```

**Response** (single):

```json
{
  "object": "embedding",
  "model": "nomic-embed-text",
  "embedding": [0.123, -0.456, 0.789, ...],  // 768 dimensions
  "usage": {
    "prompt_tokens": 50,
    "total_tokens": 50
  }
}
```

**Response** (batch):

```json
{
  "object": "list",
  "data": [
    {
      "object": "embedding",
      "index": 0,
      "embedding": [0.123, ...]
    },
    {
      "object": "embedding",
      "index": 1,
      "embedding": [-0.456, ...]
    }
  ],
  "model": "nomic-embed-text"
}
```

### Step 3: LLM Inference (If LLM Models Deployed)

**Endpoint**: `{AICORE_DEPLOYMENT_URL}/chat/completions`

**Request**:

```http
POST /chat/completions
Authorization: Bearer {access_token}
AI-Resource-Group: {AICORE_RESOURCE_GROUP}
Content-Type: application/json

{
  "model": "llama3.1:8b",
  "messages": [
    {
      "role": "system",
      "content": "You are a financial analyst..."
    },
    {
      "role": "user",
      "content": "Analyze this earnings report..."
    }
  ],
  "temperature": 0.7,
  "max_tokens": 2000
}
```

**Response**:

```json
{
  "id": "chatcmpl-123",
  "object": "chat.completion",
  "created": 1234567890,
  "model": "llama3.1:8b",
  "choices": [
    {
      "index": 0,
      "message": {
        "role": "assistant",
        "content": "Based on the earnings report..."
      },
      "finish_reason": "stop"
    }
  ],
  "usage": {
    "prompt_tokens": 150,
    "completion_tokens": 200,
    "total_tokens": 350
  }
}
```

---

## Agent Design Options

### **Option 1: AI Core Embedding Agent** (Recommended First)

**Purpose**: Dedicated agent for generating embeddings via AI Core

**A2A Capabilities**:

```json
{
  "capabilities": [
    {
      "name": "generate_embeddings",
      "description": "Generate vector embeddings using AI Core nomic-embed-text model",
      "input_schema": {
        "type": "object",
        "properties": {
          "text": {
            "type": "string",
            "description": "Text to embed"
          },
          "model": {
            "type": "string",
            "default": "nomic-embed-text"
          }
        },
        "required": ["text"]
      },
      "output_schema": {
        "type": "object",
        "properties": {
          "embedding": {
            "type": "array",
            "items": { "type": "number" },
            "minItems": 768,
            "maxItems": 768
          },
          "model": { "type": "string" },
          "dimensions": { "type": "integer" }
        }
      }
    },
    {
      "name": "batch_embed",
      "description": "Generate embeddings for multiple texts in one call",
      "input_schema": {
        "type": "object",
        "properties": {
          "texts": {
            "type": "array",
            "items": { "type": "string" },
            "maxItems": 100
          }
        },
        "required": ["texts"]
      }
    }
  ]
}
```

**Integration Points**:

1. Document Agent calls AI Core Embedding Agent for each chunk
2. Supervisor coordinates the workflow
3. Results stored in HANA vector store

**Benefits**:

- ✅ Clean separation of concerns
- ✅ Can deploy/scale independently
- ✅ Easy to test
- ✅ Follows A2A protocol

### **Option 2: Privacy Guardian Agent** (If LLMs Also Deployed)

**Purpose**: Full-featured agent for embeddings + private LLM inference

**A2A Capabilities**:

```json
{
  "capabilities": [
    {
      "name": "generate_embeddings",
      "description": "Generate embeddings via AI Core"
    },
    {
      "name": "confidential_inference",
      "description": "Run LLM inference on confidential data using AI Core Llama",
      "input_schema": {
        "type": "object",
        "properties": {
          "query": { "type": "string" },
          "context": { "type": "string" },
          "model": {
            "type": "string",
            "enum": ["llama3.1:8b", "llama3.1:70b", "mistral:7b"],
            "default": "llama3.1:8b"
          },
          "temperature": { "type": "number", "default": 0.7 },
          "max_tokens": { "type": "integer", "default": 2000 }
        },
        "required": ["query"]
      }
    },
    {
      "name": "pii_detection",
      "description": "Detect personally identifiable information"
    },
    {
      "name": "data_classification",
      "description": "Classify data sensitivity level"
    }
  ]
}
```

**Use Cases**:

- Process employee compensation data
- Analyze internal forecasts
- Handle confidential strategic documents
- Query sensitive customer information

---

## Technical Components

### 1. OAuth2 Client Module

**Responsibilities**:

- Obtain access tokens
- Cache tokens until near expiry
- Handle token refresh
- Retry on authentication failures

**Key Functions**:

```python
class AICoreOAuthClient:
    def get_access_token() -> str
    def is_token_valid() -> bool
    def refresh_token() -> str
    def handle_auth_error(response) -> str
```

**Token Lifecycle**:

- Get token on first request
- Cache for 55 minutes (expires at 60)
- Auto-refresh on 401 errors
- Thread-safe token management

### 2. Embedding Client Module

**Responsibilities**:

- Call AI Core embedding endpoint
- Handle single/batch requests
- Retry logic for transient failures
- Response validation

**Key Functions**:

```python
class AICoreEmbeddingClient:
    def embed_text(text: str) -> List[float]
    def embed_batch(texts: List[str]) -> List[List[float]]
    def validate_embedding(embedding: List[float]) -> bool
    def handle_rate_limit(response) -> None
```

**Performance Considerations**:

- Batch size: 10-50 texts per request
- Timeout: 30 seconds per request
- Retry: 3 attempts with exponential backoff
- Concurrent requests: 5 maximum

### 3. LLM Inference Client Module (Optional)

**Responsibilities**:

- Call AI Core chat completion endpoint
- Stream responses if supported
- Context management
- Temperature/parameter tuning

**Key Functions**:

```python
class AICoreInferenceClient:
    def chat_completion(messages: List[Dict]) -> str
    def streaming_completion(messages: List[Dict]) -> Generator
    def validate_response(response) -> bool
```

---

## Error Handling Strategy

### Error Types & Responses

#### 1. Authentication Errors (401, 403)

**Cause**: Invalid/expired token
**Response**:

- Auto-refresh token
- Retry request once
- If still fails, return error to caller

#### 2. Rate Limit Errors (429)

**Cause**: Too many requests
**Response**:

- Wait based on Retry-After header
- Use exponential backoff (1s, 2s, 4s)
- Maximum 3 retries
- Consider queueing if persistent

#### 3. Service Unavailable (503)

**Cause**: AI Core deployment down
**Response**:

- Fallback to local transformer model
- Log incident for monitoring
- Notify user of degraded mode

#### 4. Invalid Input (400)

**Cause**: Bad request format
**Response**:

- Validate input before sending
- Return clear error message
- Don't retry (won't succeed)

#### 5. Timeout Errors

**Cause**: Slow response
**Response**:

- 30s timeout per request
- Cancel and retry once
- If persistent, fallback to local

### Fallback Strategy

```
Primary: AI Core Ollama (nomic-embed-text)
    ↓ (if fails)
Fallback 1: Retry with exponential backoff
    ↓ (if still fails)
Fallback 2: Local transformer model
    ↓ (if catastrophic failure)
Fallback 3: Error response to user
```

---

## Performance & Monitoring

### Metrics to Track

1. **Latency Metrics**:

   - Token acquisition time
   - Embedding generation time (per text)
   - Batch processing time
   - End-to-end request time

2. **Success Metrics**:

   - Success rate (%)
   - Error rate by type
   - Fallback activation count
   - Token refresh count

3. **Cost Metrics** (if applicable):

   - API calls per day
   - Tokens processed
   - Cost per embedding

4. **Quality Metrics**:
   - Embedding dimension validation
   - Similarity score comparisons (AI Core vs local)

### Logging Strategy

```python
logger.info("AI_CORE_EMBEDDING", extra={
    "deployment_url": deployment_url,
    "model": "nomic-embed-text",
    "input_length": len(text),
    "output_dimensions": len(embedding),
    "latency_ms": latency,
    "token_cached": token_was_cached,
    "batch_size": batch_size
})
```

---

## Configuration Management

### Environment Variables Required

```bash
# AI Core OAuth2
AICORE_AUTH_URL=https://auth.region.aws.ml.hana.ondemand.com/oauth/token
AICORE_CLIENT_ID=your-client-id-here
AICORE_CLIENT_SECRET=your-secret-here

# AI Core Deployment
AICORE_EMBEDDING_URL=https://api.ai.region.aws.ml.hana.ondemand.com/v2/inference/deployments/{deployment-id}
AICORE_RESOURCE_GROUP=default

# Optional: LLM Inference
AICORE_LLM_URL=https://api.ai.region.aws.ml.hana.ondemand.com/v2/inference/deployments/{llm-deployment-id}
AICORE_LLM_MODEL=llama3.1:8b

# Configuration
AICORE_TIMEOUT=30
AICORE_MAX_RETRIES=3
AICORE_BATCH_SIZE=10
AICORE_ENABLE_FALLBACK=true
```

### Configuration File (Alternative)

```json
{
  "aicore": {
    "auth": {
      "url": "{AICORE_AUTH_URL}",
      "client_id": "{from_env}",
      "client_secret": "{from_env}",
      "token_cache_ttl": 3300
    },
    "embedding": {
      "deployment_url": "{AICORE_EMBEDDING_URL}",
      "resource_group": "default",
      "model": "nomic-embed-text",
      "dimensions": 768,
      "max_input_tokens": 8192,
      "batch_size": 10,
      "timeout": 30
    },
    "llm": {
      "deployment_url": "{AICORE_LLM_URL}",
      "resource_group": "default",
      "models": {
        "small": "llama3.1:8b",
        "large": "llama3.1:70b"
      }
    },
    "retry": {
      "max_attempts": 3,
      "backoff_factor": 2,
      "timeout": 30
    },
    "fallback": {
      "enabled": true,
      "provider": "local_transformer"
    }
  }
}
```

---

## Agent Design Options

### **Option 1: AI Core Embedding Agent** (Simplest)

**Purpose**: Dedicated embedding generation via AI Core

**Scope**:

- Only handle embeddings
- OAuth2 authentication
- Error handling & fallback
- Performance monitoring

**Components**:

```
aicore-embedding-agent/
├── server.py              # Flask A2A server
├── aicore_client.py       # OAuth2 + API client
├── agent_card.json        # A2A capabilities
├── requirements.txt       # Dependencies
├── manifest.yml           # BTP deployment
└── config.json           # Configuration
```

**When to Use**:

- You only have nomic-embed-text deployed
- Focus on embedding quality improvement
- Simple, focused agent

### **Option 2: Privacy Guardian Agent** (Full-Featured)

**Purpose**: Embeddings + confidential LLM inference

**Scope**:

- Embedding generation
- LLM inference for sensitive data
- PII detection
- Data classification
- All via AI Core (no external cloud)

**Components**:

```
privacy-guardian-agent/
├── server.py              # Flask A2A server
├── aicore_client.py       # OAuth2 + API client
├── pii_detector.py        # PII detection logic
├── data_classifier.py     # Sensitivity classification
├── agent_card.json        # A2A capabilities
├── requirements.txt
├── manifest.yml
└── config.json
```

**When to Use**:

- You have LLM models deployed in AI Core
- Need to process confidential data
- Want to showcase enterprise security
- More impressive for demos

### **Option 3: Hybrid Enhancement** (Minimal Changes)

**Purpose**: Enhance existing embedding_storer.py with AI Core option

**Scope**:

- Add AI Core as embedding provider
- Keep existing local transformer
- Router decides which to use

**Changes Required**:

- Modify `embedding_storer.py`
- Add `aicore_client.py` module
- Update configuration

**When to Use**:

- Want fastest integration
- Less interested in multi-agent architecture
- Prefer enhancement over new services

---

## Synchronous Workflow Patterns

### Pattern 1: Sequential Embedding Generation

```
User uploads document
    ↓
Document Agent extracts text & chunks
    ↓
For each chunk:
    Supervisor → AI Core Embedding Agent
              → Authenticate with AI Core
              → Call nomic-embed-text
              → Return embedding
              → Wait for response
    ↓
Store all embeddings in HANA
    ↓
Respond to user
```

**Characteristics**:

- Blocking/synchronous calls
- One chunk at a time
- Predictable latency
- Easy to debug

### Pattern 2: Batch Embedding Generation

```
User uploads document
    ↓
Document Agent extracts text & chunks (e.g., 100 chunks)
    ↓
Supervisor → AI Core Embedding Agent
          → Batch chunks (10 at a time)
          → Call AI Core 10 times
          → Wait for all responses
    ↓
Store all embeddings in HANA
    ↓
Respond to user
```

**Characteristics**:

- Synchronous but batched
- 10x faster than sequential
- Still waits for completion
- Better resource utilization

### Pattern 3: Confidential Query Processing

```
User: "Analyze our internal salary structure"
    ↓
Supervisor classifies as CONFIDENTIAL
    ↓
Supervisor → Privacy Guardian Agent
          → Detect PII in query
          → Call AI Core Llama (not external cloud)
          → Generate analysis
          → Wait for response
    ↓
Return analysis (never touched external cloud)
```

---

## Data Flow Diagrams

### Embedding Generation Flow

```
┌─────────────┐
│   User      │
│   Upload    │
└──────┬──────┘
       │
       ▼
┌─────────────────────┐
│  Document Agent     │
│  - Extract text     │
│  - Split into chunks│
└──────┬──────────────┘
       │ chunks[]
       ▼
┌─────────────────────────────────┐
│  Supervisor Agent               │
│  - Plan workflow                │
│  - Route to embedding agent     │
└──────┬──────────────────────────┘
       │ request
       ▼
┌─────────────────────────────────┐
│  AI Core Embedding Agent        │
│  ┌────────────────────────────┐ │
│  │ 1. Get OAuth2 token        │ │
│  │    (cached if available)   │ │
│  └────────────┬───────────────┘ │
│               ▼                  │
│  ┌────────────────────────────┐ │
│  │ 2. Call AI Core API        │ │
│  │    POST /embeddings        │ │
│  └────────────┬───────────────┘ │
│               ▼                  │
│  ┌────────────────────────────┐ │
│  │ 3. Receive 768-dim vector  │ │
│  └────────────┬───────────────┘ │
└───────────────┼──────────────────┘
                │ embedding
                ▼
┌─────────────────────────────────┐
│  HANA Vector Store              │
│  - Store embedding              │
│  - Link to document chunk       │
└─────────────────────────────────┘
```

### Confidential Query Flow

```
┌─────────────┐
│   User      │
│   Query     │
└──────┬──────┘
       │ "Analyze salary data"
       ▼
┌─────────────────────┐
│  Supervisor Agent   │
│  - Classify query   │
│  - Detect SENSITIVE │
└──────┬──────────────┘
       │ route to Privacy Guardian
       ▼
┌───────────────────────────────────┐
│  Privacy Guardian Agent           │
│  ┌──────────────────────────────┐ │
│  │ 1. Detect PII in query       │ │
│  │    (names, IDs, etc.)        │ │
│  └──────────┬───────────────────┘ │
│             ▼                      │
│  ┌──────────────────────────────┐ │
│  │ 2. Classify data sensitivity │ │
│  │    CONFIDENTIAL detected     │ │
│  └──────────┬───────────────────┘ │
│             ▼                      │
│  ┌──────────────────────────────┐ │
│  │ 3. Call AI Core Llama        │ │
│  │    (NOT external cloud LLM)  │ │
│  │    POST /chat/completions    │ │
│  └──────────┬───────────────────┘ │
│             ▼                      │
│  ┌──────────────────────────────┐ │
│  │ 4. Mask PII in response      │ │
│  └──────────┬───────────────────┘ │
└─────────────┼────────────────────┘
              │ masked analysis
              ▼
┌─────────────────────────────────┐
│  Supervisor Agent               │
│  - Return to user               │
│  - Log: "Data never left BTP"   │
└─────────────────────────────────┘
```

---

## Decision Matrix

### Should You Build Option 1 or Option 2?

| Criteria                | Option 1: Embedding Agent | Option 2: Privacy Guardian | Recommendation              |
| ----------------------- | ------------------------- | -------------------------- | --------------------------- |
| **Have LLM deployed?**  | Not required              | Required                   | If YES → Option 2           |
| **Implementation time** | 2-3 days                  | 4-5 days                   | Faster → Option 1           |
| **Demo impact**         | Medium                    | High                       | More impressive → Option 2  |
| **Security value**      | Low                       | High                       | Enterprise focus → Option 2 |
| **Complexity**          | Low                       | Medium                     | Simpler → Option 1          |
| **Reusability**         | High                      | High                       | Both good                   |

### **My Recommendation**:

**If you have LLM models deployed** → Build **Privacy Guardian Agent** (Option 2)

- More impressive
- Shows end-to-end private processing
- Embedding generation is included anyway

**If only nomic-embed-text deployed** → Build **AI Core Embedding Agent** (Option 1)

- Get embedding integration working first
- Add LLM capabilities later when deployed

---

## Implementation Phases

### **Phase 1: Planning & Design** (Current Phase - No Code)

**Deliverables**:

- [x] Technical specification (this document)
- [ ] Decide: Option 1 vs Option 2
- [ ] Confirm: LLM models deployed in AI Core?
- [ ] Finalize: Configuration parameters
- [ ] Design: API call sequences
- [ ] Design: Error handling flows
- [ ] Design: Testing strategy

**Questions to Answer**:

1. Do you have LLM models deployed (Llama, Mistral)?
2. What's the exact format of your deployment URL?
3. Any rate limits or quotas on your AI Core deployment?
4. Should we replace current embeddings or run parallel?

### **Phase 2: Core Client Implementation** (Once Approved)

**Deliverables**:

- OAuth2 client module
- AI Core API client
- Token caching mechanism
- Error handling & retry logic
- Unit tests

**No Agent Yet** - Just the client library

### **Phase 3: Agent Service** (Build Chosen Option)

**Deliverables**:

- Flask server with A2A protocol
- Agent card with capabilities
- Capability routing
- Request/response handling
- Integration tests

### **Phase 4: Supervisor Integration**

**Deliverables**:

- Register agent with supervisor
- Update workflow plans
- Add routing logic
- End-to-end testing

### **Phase 5: Production Deployment**

**Deliverables**:

- Deploy agent to BTP
- Configure credentials
- Monitor initial usage
- Performance tuning

---

## Questions for You to Answer (No Code Until These Are Clear)

### **Critical Questions**:

1. **LLM Models**: Besides nomic-embed-text, do you have any LLM models deployed in AI Core?

   - Yes → We build Privacy Guardian Agent (Option 2)
   - No → We build AI Core Embedding Agent (Option 1)
   - Unsure → Please check your AI Core deployments

2. **Deployment URL Format**: Can you share the format? (placeholder values OK)

   ```
   Example: https://api.ai.{region}.aws.ml.hana.ondemand.com/v2/inference/deployments/{id}
   Or: https://{custom-domain}/v2/inference/deployments/{id}
   ```

3. **Authentication Details**:

   - Is it standard OAuth2 client credentials?
   - Any special headers required (AI-Resource-Group)?
   - Token expiry time (default 3600 seconds)?

4. **Rate Limits**:

   - Requests per minute limit?
   - Concurrent request limit?
   - Any quotas or costs per request?

5. **Current Embedding System**:
   - Where do you generate embeddings now?
   - Want to replace or keep as fallback?
   - Quality comparison needed?

### **Design Preferences**:

6. **Agent Architecture**:

   - Prefer Option 1 (simple embedding agent)?
   - Or Option 2 (full Privacy Guardian)?
   - Or Option 3 (enhance existing code)?

7. **Deployment**:

   - New standalone agent service?
   - Or module within existing backend?

8. **Testing**:
   - Can you provide test credentials?
   - Or should I use placeholders for now?

---

## Next Steps

Once you answer these questions, I will:

1. **Create detailed agent specification** - Exact capabilities, API contracts
2. **Design OAuth2 client** - Authentication flow, token management
3. **Plan error handling** - Every failure scenario covered
4. **Create testing strategy** - Unit tests, integration tests, load tests
5. **Design deployment plan** - Step-by-step deployment to BTP

Then when you're satisfied with the design, you toggle to ACT MODE and I'll build it step-by-step, agent-by-agent.

**What would you like to share about your AI Core deployment first?**
