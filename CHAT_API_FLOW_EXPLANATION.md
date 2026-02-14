# Chat API Flow Explanation

## Question: Is it Flask API or A2A API?

**Answer: It's BOTH - Flask API that internally uses A2A protocol**

## Complete Request Flow

### 1. UI Layer (Chat.controller.js)

```javascript
// Line 203-211 in Chat.controller.js
fetch("/api/chat/agentic", {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify({
    message: sMessage,
    session_id: sessionId,
  }),
});
```

**Entry Point**: `/api/chat/agentic` (Flask endpoint)

### 2. Flask Server Layer (server.py)

#### Route Handler

```python
@app.route('/api/chat/agentic', methods=['POST'])
@require_auth
def chat_agentic():
```

**Location**: `server.py`, line 551

#### What It Does:

1. **Receives** the user's chat message
2. **Classifies** the query into a capability type:
   - `vector_search` (default for most queries)
   - `excel_analysis` (Excel-related queries)
   - `dublin_core_metadata` (metadata queries)
   - `document_processing` (upload commands)

3. **Creates A2A Task** with tracking:

   ```python
   from a2a.a2a_server import create_task
   task = create_task(
       capability=capability,
       parameters={'query': user_input, 'session_id': session_id},
       session_id=session_id
   )
   ```

4. **Routes to Capability Router**:

   ```python
   from a2a.capability_router import CapabilityRouter
   router = CapabilityRouter(
       transcript_store=transcript_store,
       non_transcript_store=non_transcript_store,
       # ... other vector stores
   )
   result = router.route_capability(
       capability=capability,
       parameters={'query': user_input, 'session_id': session_id}
   )
   ```

5. **Persists messages** to database (A2A protocol requirement)
6. **Returns** formatted response to UI

### 3. A2A Capability Router (capability_router.py)

#### For Vector Search Queries (Most Common)

```python
def _handle_vector_search(self, parameters: Dict[str, Any]):
    # Calls process_query() with pre-loaded vector stores
    from query_processor import process_query
    response = process_query(
        query=query,
        transcript_store=self.transcript_store,
        non_transcript_store=self.non_transcript_store,
        # ... other stores
    )
```

**Location**: `capability_router.py`, line 207

#### What Happens:

- Routes to `query_processor.process_query()`
- Uses **pre-loaded vector stores** (AI Core + Ollama)
- Performs semantic search across embeddings
- Returns formatted HTML response

### 4. Query Processor (query_processor.py)

Performs actual vector search:

- Queries AI Core vector tables (3072-dim embeddings)
- Queries Ollama vector tables (768-dim embeddings)
- Ranks results by relevance
- Formats response as HTML

## Architecture Summary

```
┌─────────────────────────────────────────────────────────────┐
│                        USER INPUT                            │
│                  "What were Q1 earnings?"                    │
└────────────────────────┬────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────┐
│                    UI LAYER (JavaScript)                     │
│         POST /api/chat/agentic                              │
│         { message: "...", session_id: "..." }               │
└────────────────────────┬────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────┐
│                   FLASK API (Python)                         │
│                    server.py:551                            │
│  ┌──────────────────────────────────────────────────────┐  │
│  │ 1. Classify query → "vector_search"                  │  │
│  │ 2. Create A2A task → track in A2A_TASKS table       │  │
│  │ 3. Persist user message → A2A_MESSAGES table        │  │
│  │ 4. Route to CapabilityRouter                         │  │
│  └──────────────────────────────────────────────────────┘  │
└────────────────────────┬────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────┐
│              A2A CAPABILITY ROUTER (Python)                  │
│                capability_router.py:207                      │
│  ┌──────────────────────────────────────────────────────┐  │
│  │ 1. Route to _handle_vector_search()                  │  │
│  │ 2. Call query_processor.process_query()              │  │
│  │ 3. Use pre-loaded vector stores                      │  │
│  └──────────────────────────────────────────────────────┘  │
└────────────────────────┬────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────┐
│                  QUERY PROCESSOR (Python)                    │
│                   query_processor.py                         │
│  ┌──────────────────────────────────────────────────────┐  │
│  │ 1. Generate query embeddings (AI Core)               │  │
│  │ 2. Search AI Core vector tables (3072-dim)          │  │
│  │ 3. Search Ollama vector tables (768-dim)            │  │
│  │ 4. Rank results by similarity                        │  │
│  │ 5. Format as HTML response                           │  │
│  └──────────────────────────────────────────────────────┘  │
└────────────────────────┬────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────┐
│                    VECTOR DATABASES                          │
│  ┌──────────────────────────────────────────────────────┐  │
│  │ • TRANSCRIPT_VECTORS_AI (3072-dim)                   │  │
│  │ • NON_TRANSCRIPT_VECTORS_AI (3072-dim)               │  │
│  │ • EXCEL_VECTORS_AI (3072-dim)                        │  │
│  │ • TRANSCRIPT_VECTORS_OLLAMA (768-dim)                │  │
│  │ • NON_TRANSCRIPT_VECTORS_OLLAMA (768-dim)            │  │
│  │ • EXCEL_VECTORS_OLLAMA (768-dim)                     │  │
│  └──────────────────────────────────────────────────────┘  │
└────────────────────────┬────────────────────────────────────┘
                         │
                         ▼
                  RESPONSE RETURNS
                  (Same path backwards)
```

## Key Points

### 🔵 It's Flask API

- **Primary interface**: Flask REST endpoint at `/api/chat/agentic`
- **Authentication**: XSUAA-protected with `@require_auth` decorator
- **Standard HTTP**: POST request with JSON body

### 🟢 It Uses A2A Protocol Internally

- **Task Tracking**: Creates A2A task in `A2A_TASKS` table
- **Message Persistence**: Stores messages in `A2A_MESSAGES` table
- **Capability Routing**: Uses `CapabilityRouter` to route to appropriate handler
- **Protocol Compliance**: Follows A2A message format and lifecycle

### 🔴 Why Both?

**Flask API** provides:

- HTTP endpoint for UI to call
- Authentication & authorization
- Request validation
- Response formatting

**A2A Protocol** provides:

- Task lifecycle tracking
- Message persistence
- Agent orchestration
- Standard capability routing

## Comparison: Chat vs Upload

| Aspect        | Chat Query                           | File Upload                     |
| ------------- | ------------------------------------ | ------------------------------- |
| **Endpoint**  | `/api/chat/agentic`                  | `/api/upload`                   |
| **Method**    | POST (JSON)                          | POST (FormData)                 |
| **Handler**   | Flask → A2A Router → query_processor | Flask → api_proxy → A2A Router  |
| **Streaming** | No streaming (single response)       | Yes (HTTP chunked streaming)    |
| **A2A Task**  | Created & tracked                    | Created & tracked               |
| **Protocol**  | Flask wrapper over A2A               | Direct A2A with progress events |

## Answer Summary

When you enter a prompt in chat to generate a response:

1. **Primary API**: **Flask API** (`/api/chat/agentic`)
2. **Internal Protocol**: **A2A Protocol** (for task tracking and routing)
3. **Actual Processing**: `query_processor.py` (vector search)
4. **Data Source**: HANA vector databases (AI Core + Ollama embeddings)

**The answer is: Flask API that internally uses A2A protocol for orchestration and task tracking.**
