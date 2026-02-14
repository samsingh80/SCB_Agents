# SAP Joule A2A Integration - Architecture Design

**Date:** February 9, 2026  
**Version:** 1.0  
**Status:** Design Phase - No Code Changes Yet

---

## 🎯 Executive Summary

Design for integrating your LangGraph-based multi-agent system with SAP Joule using A2A protocol (JSON-RPC 0.3.0) **without modifying any existing code**. This is a parallel integration that adds a new Joule-specific endpoint alongside existing functionality.

### Key Principles

- ✅ **Zero breaking changes** - All existing endpoints remain unchanged
- ✅ **Parallel architecture** - New layer sits alongside current system
- ✅ **Protocol compliant** - Full A2A JSON-RPC 0.3.0 support
- ✅ **Reuse everything** - Leverages existing LangGraph agents and session management
- ✅ **Joule-ready** - Supports synchronous + multi-turn conversations

---

## 📋 Current Architecture (Unchanged)

```
Existing System:
├─ /chat                    → UI-based chat (LangGraph processing)
├─ /a2a/capabilities        → A2A capability discovery
├─ /a2a/agents/*            → Individual agent A2A endpoints
│   ├─ /gatekeeper          → Gatekeeper agent
│   ├─ /local_ai            → Local AI agent
│   └─ /dublin_core         → Dublin Core metadata
└─ LangGraph Workflow       → agent_system.py (multi-agent orchestration)
```

**Existing Agents (All Reusable):**

- Orchestrator Agent (workflow planning)
- Research Agent (RAG/vector search)
- Financial Expert Agent (data validation)
- Report Writer Agent (response formatting)
- Critic Agent (quality review)
- Document Promoter Agent (persistence)

---

## 🆕 New Architecture Addition

```
New Joule Integration Layer:
├─ /joule/message/send      → JSON-RPC 0.3.0 endpoint (NEW)
│   ├─ Receives Joule A2A requests
│   ├─ Translates to internal format
│   ├─ Routes to existing LangGraph agents
│   ├─ Formats A2A JSON-RPC response
│   └─ Returns within 60-second timeout
│
└─ joule/ module (NEW)
    ├─ joule_gateway.py         → Main entry point
    ├─ joule_protocol.py        → JSON-RPC handler
    ├─ joule_context_manager.py → Context/Task ID mapping
    └─ joule_models.py          → Pydantic validation models
```

---

## 🔄 Complete System Flow

```
┌─────────────────────────────────────────────────────────────┐
│                       SAP Joule                              │
│   Dialog Functions with "agent-request" action              │
└──────────────────┬──────────────────────────────────────────┘
                   │
                   │ A2A JSON-RPC 0.3.0
                   │ POST /joule/message/send
                   │ {
                   │   "jsonrpc": "2.0",
                   │   "method": "message/send",
                   │   "params": {
                   │     "message": {...},
                   │     "contextId": "ctx_123",  // Optional
                   │     "taskId": "task_456"     // Optional
                   │   },
                   │   "id": 1
                   │ }
                   ↓
┌─────────────────────────────────────────────────────────────┐
│              NEW: Joule Gateway Layer                        │
│  ┌───────────────────────────────────────────────────┐     │
│  │  1. JouleGateway (joule_gateway.py)               │     │
│  │     • Receives JSON-RPC request                    │     │
│  │     • Validates against A2A protocol v0.3.0        │     │
│  │     • Extracts user message text                   │     │
│  └───────────────────────────────────────────────────┘     │
│  ┌───────────────────────────────────────────────────┐     │
│  │  2. JouleContextManager (joule_context_manager.py)│     │
│  │     • Maps contextId → session_id                  │     │
│  │     • Manages taskId for multi-turn tracking      │     │
│  │     • Stores context in existing session storage  │     │
│  └───────────────────────────────────────────────────┘     │
│  ┌───────────────────────────────────────────────────┐     │
│  │  3. Call Existing LangGraph System                 │     │
│  │     • process_query_with_agents(query, session_id) │     │
│  │     • Reuses all existing agents (NO CHANGES)      │     │
│  │     • Session-aware processing                     │     │
│  └───────────────────────────────────────────────────┘     │
│  ┌───────────────────────────────────────────────────┐     │
│  │  4. Format JSON-RPC Response                       │     │
│  │     • Convert LangGraph output to A2A format       │     │
│  │     • Return contextId and taskId                  │     │
│  │     • Ensure < 60 second response time             │     │
│  └───────────────────────────────────────────────────┘     │
└──────────────────┬──────────────────────────────────────────┘
                   │
                   ↓
┌─────────────────────────────────────────────────────────────┐
│         EXISTING: LangGraph Multi-Agent System               │
│                 (COMPLETELY UNCHANGED)                       │
│  ┌───────────────────────────────────────────────────┐     │
│  │  agent_system.py                                   │     │
│  │  • Orchestrator → Research → Financial Expert      │     │
│  │  • Report Writer → Critic                          │     │
│  │  • External Agent Node (for A2A agents)            │     │
│  │  • Session-aware document handling                 │     │
│  └───────────────────────────────────────────────────┘     │
│                                                              │
│  Existing Components (All Reused):                          │
│  • AgentTools.session_storage (context persistence)         │
│  • Vector stores (HanaDB)                                   │
│  • Document processing pipeline                             │
│  • A2A agent registry                                       │
└─────────────────────────────────────────────────────────────┘
```

---

## 📝 Protocol Specifications

### Joule A2A Request Format (JSON-RPC 0.3.0)

**Initial Request (No Context):**

```json
{
  "jsonrpc": "2.0",
  "method": "message/send",
  "params": {
    "message": {
      "role": "user",
      "content": [
        {
          "type": "text",
          "text": "What is HDFC Bank's Q3 2024 revenue?"
        }
      ]
    }
  },
  "id": 1
}
```

**Follow-up Request (With Context):**

```json
{
  "jsonrpc": "2.0",
  "method": "message/send",
  "params": {
    "message": {
      "role": "user",
      "content": [
        {
          "type": "text",
          "text": "Compare it with Q2 2024"
        }
      ]
    },
    "contextId": "session_hdfc_20240209_001",
    "taskId": "task_revenue_analysis_001"
  },
  "id": 2
}
```

### Your System's Response Format

**Success Response:**

```json
{
  "jsonrpc": "2.0",
  "result": {
    "message": {
      "role": "assistant",
      "content": [
        {
          "type": "text",
          "text": "HDFC Bank's Q3 2024 revenue was ₹45,000 Cr, representing a 12% increase from Q2 2024 (₹40,178 Cr). Key drivers: retail lending growth and fee income expansion."
        }
      ]
    },
    "contextId": "session_hdfc_20240209_001",
    "taskId": "task_revenue_analysis_001"
  },
  "id": 1
}
```

**Error Response:**

```json
{
  "jsonrpc": "2.0",
  "error": {
    "code": -32603,
    "message": "Internal error: Query processing failed",
    "data": {
      "details": "Vector store connection timeout"
    }
  },
  "id": 1
}
```

---

## 🗂️ File Structure

### New Files to Create

```
earningsai-backend/
├─ joule/
│  ├─ __init__.py                   # Package initialization
│  ├─ joule_gateway.py              # Main entry point (300 lines)
│  ├─ joule_protocol.py             # JSON-RPC handler (200 lines)
│  ├─ joule_context_manager.py     # Context/Task ID mapping (250 lines)
│  └─ joule_models.py               # Pydantic models (150 lines)
│
└─ server.py                        # ADD ONE ROUTE (5 lines)
    # @app.post("/joule/message/send")
```

### Files to Modify (Minimal Changes)

```
earningsai-backend/
├─ server.py                        # Add 1 route import + registration
├─ env_config.py                    # Add 3 Joule config variables (optional)
└─ requirements.txt                 # Already has all dependencies
```

**Total New Code:** ~900 lines  
**Total Modified Code:** ~10 lines  
**Existing Code Changed:** 0 lines

---

## 🔧 Implementation Components

### 1. JouleGateway (joule_gateway.py)

**Responsibilities:**

- Receive POST requests at `/joule/message/send`
- Validate JSON-RPC 0.3.0 format
- Extract user message text from content array
- Coordinate with context manager
- Call existing LangGraph system
- Format responses
- Handle errors

**Key Methods:**

```python
class JouleGateway:
    async def handle_message_send(self, request: JouleRequest) -> JouleResponse
    def _extract_user_text(self, message: Message) -> str
    def _call_langgraph_agents(self, text: str, session_id: str) -> Dict
    def _format_response(self, result: Dict, context_id: str, task_id: str) -> JouleResponse
    def _handle_error(self, error: Exception, request_id: int) -> JSONRPCError
```

### 2. JouleProtocol (joule_protocol.py)

**Responsibilities:**

- Validate JSON-RPC 2.0 format
- Parse message/send method
- Handle JSON-RPC errors
- Format responses per spec

**Key Methods:**

```python
class JSONRPCHandler:
    def validate_request(self, data: Dict) -> ValidationResult
    def parse_message_send(self, params: Dict) -> MessageSendParams
    def format_success(self, result: Dict, request_id: int) -> Dict
    def format_error(self, code: int, message: str, request_id: int) -> Dict
```

**JSON-RPC Error Codes:**

- `-32700`: Parse error
- `-32600`: Invalid request
- `-32601`: Method not found (only support message/send)
- `-32602`: Invalid params
- `-32603`: Internal error

### 3. JouleContextManager (joule_context_manager.py)

**Responsibilities:**

- Map Joule contextId ↔ internal session_id
- Track taskId for multi-turn conversations
- Store context in existing AgentTools.session_storage
- Handle context expiry (24 hour default)
- Generate new IDs when needed

**Key Methods:**

```python
class JouleContextManager:
    def get_or_create_session(self, context_id: Optional[str]) -> Tuple[str, str]
    def store_context(self, context_id: str, task_id: str, data: Dict)
    def retrieve_context(self, context_id: str) -> Optional[Dict]
    def cleanup_expired_contexts(self)
```

**Context Storage Format:**

```python
{
    "contextId": "ctx_abc123",
    "taskId": "task_xyz789",
    "session_id": "internal_session_001",
    "created_at": "2024-02-09T14:30:00Z",
    "last_accessed": "2024-02-09T14:35:00Z",
    "conversation_history": [
        {"role": "user", "content": "What is HDFC revenue?"},
        {"role": "assistant", "content": "HDFC Q3 revenue: ₹45,000 Cr"}
    ]
}
```

### 4. JouleModels (joule_models.py)

**Pydantic Models for Validation:**

```python
class ContentItem(BaseModel):
    type: Literal["text"]
    text: str

class Message(BaseModel):
    role: Literal["user", "assistant"]
    content: List[ContentItem]

class MessageSendParams(BaseModel):
    message: Message
    contextId: Optional[str] = None
    taskId: Optional[str] = None

class JouleRequest(BaseModel):
    jsonrpc: Literal["2.0"]
    method: Literal["message/send"]
    params: MessageSendParams
    id: int

class JouleResult(BaseModel):
    message: Message
    contextId: str
    taskId: str

class JouleResponse(BaseModel):
    jsonrpc: Literal["2.0"]
    result: JouleResult
    id: int
```

---

## ⏱️ Timeout Handling (60-Second Joule Limit)

### Strategy

**Current Performance:**

- Your LangGraph agents typically respond in 5-15 seconds
- Well within Joule's 60-second timeout

**Safeguards:**

```python
JOULE_TIMEOUT_SECONDS = 55  # 5-second buffer

async def handle_message_send(self, request: JouleRequest):
    try:
        # Set internal timeout
        async with timeout(JOULE_TIMEOUT_SECONDS):
            result = await self._process_with_agents(request)
            return self._format_response(result)
    except asyncio.TimeoutError:
        return self._format_error(-32603, "Processing timeout")
```

**If Timeouts Occur:**

1. **Option A:** Return partial results with status
2. **Option B:** Queue task and poll (requires async callback)
3. **Option C:** Optimize agent workflow
4. **Recommendation:** Start with Option A, monitor performance

---

## 🔄 Multi-Turn Conversation Flow

### Turn 1: Initial Query

**Joule → Your System:**

```
User: "Analyze HDFC Bank's Q3 2024 performance"

Request:
{
  "method": "message/send",
  "params": {
    "message": {"role": "user", "content": [{"type": "text", "text": "..."}]}
  }
}
```

**Processing:**

1. JouleGateway receives request
2. No contextId → Create new session: `session_hdfc_20240209_143000`
3. Call `process_query_with_agents(query, session_id)`
4. LangGraph agents process: Orchestrator → Research → Financial Expert → Report Writer
5. Result: "HDFC Q3 2024: Revenue ₹45,000 Cr (+12% YoY), NII ₹23,500 Cr..."

**Your System → Joule:**

```json
{
  "result": {
    "message": {
      "role": "assistant",
      "content": [{ "type": "text", "text": "..." }]
    },
    "contextId": "session_hdfc_20240209_143000",
    "taskId": "task_hdfc_analysis_001"
  }
}
```

### Turn 2: Follow-up Query

**Joule → Your System:**

```
User: "How does this compare to competitors?"

Request:
{
  "method": "message/send",
  "params": {
    "message": {"role": "user", "content": [{"type": "text", "text": "..."}]},
    "contextId": "session_hdfc_20240209_143000",  ← From previous turn
    "taskId": "task_hdfc_analysis_001"            ← From previous turn
  }
}
```

**Processing:**

1. JouleContextManager finds existing session
2. Retrieves conversation history
3. Enriches query with context: "Previous: HDFC Q3 analysis. Now: Compare to competitors"
4. LangGraph agents have session context via AgentTools.session_storage
5. Result: "Compared to peers: HDFC leads with 18% RoE vs ICICI (16%), Axis (14%)..."

**Your System → Joule:**

```json
{
  "result": {
    "message": {"role": "assistant", "content": [{"type": "text", "text": "..."}]},
    "contextId": "session_hdfc_20240209_143000",  ← Same session
    "taskId": "task_hdfc_analysis_001"            ← Same task
  }
}
```

---

## 🔌 Integration Points with Existing System

### 1. Reuse LangGraph Agents (Zero Changes)

```python
# In joule_gateway.py
from agent_system import process_query_with_agents

async def _process_with_agents(self, text: str, session_id: str):
    """Call existing LangGraph system - NO CHANGES NEEDED"""
    result = process_query_with_agents(
        query=text,
        transcript_store=self.transcript_store,
        non_transcript_store=self.non_transcript_store,
        excel_non_transcript_store=self.excel_store,
        session_id=session_id  # Maps from Joule contextId
    )
    return result
```

### 2. Reuse Session Storage (Zero Changes)

```python
# Existing AgentTools.session_storage is already perfect for this
# Just map contextId → session_id and use existing methods

from agent_system import AgentTools

# Store session docs (already works)
AgentTools.store_session_document(session_id, document)

# Retrieve session docs (already works)
docs = AgentTools.get_session_documents(session_id)

# Search session docs (already works)
results = AgentTools.search_session_documents(query, session_id, k=5)
```

### 3. Reuse Vector Stores (Zero Changes)

```python
# All vector stores are passed through - no changes needed
class JouleGateway:
    def __init__(
        self,
        transcript_store,        # From existing initialization
        non_transcript_store,    # From existing initialization
        excel_store             # From existing initialization
    ):
        self.transcript_store = transcript_store
        self.non_transcript_store = non_transcript_store
        self.excel_store = excel_store
```

---

## 🔐 Authentication & Security

### Joule Authentication

**Joule sends requests with OAuth 2.0 token:**

```
Authorization: Bearer <joule_token>
```

**Your Implementation:**

```python
@app.post("/joule/message/send")
async def joule_message_send(
    request: Request,
    authorization: str = Header(None)
):
    # Validate Joule token (if required)
    if JOULE_AUTH_REQUIRED:
        validate_joule_token(authorization)

    # Process request
    gateway = JouleGateway(...)
    return await gateway.handle_message_send(request_data)
```

**Configuration:**

```bash
# .env additions
JOULE_INTEGRATION_ENABLED=true
JOULE_AUTH_REQUIRED=true
JOULE_ALLOWED_ORIGINS=["https://joule.sap.com"]
```

---

## 📊 Monitoring & Logging

### Request Logging

```python
logger.info(
    "Joule request received",
    extra={
        "request_id": request.id,
        "method": request.method,
        "context_id": request.params.contextId,
        "task_id": request.params.taskId,
        "message_preview": text[:100]
    }
)
```

### Performance Metrics

```python
{
    "joule_request_duration_seconds": 12.5,
    "langgraph_agents_used": ["orchestrator", "research", "financial_expert"],
    "response_tokens": 450,
    "session_id": "session_hdfc_20240209_143000"
}
```

### Error Tracking

```python
{
    "error_type": "timeout",
    "error_code": -32603,
    "request_id": 1,
    "context_id": "ctx_abc123",
    "processing_stage": "financial_expert_agent"
}
```

---

## 🧪 Testing Strategy

### Phase 1: Local Unit Tests

```bash
# Test JSON-RPC protocol parsing
pytest tests/joule/test_protocol.py

# Test context management
pytest tests/joule/test_context_manager.py

# Test gateway integration
pytest tests/joule/test_gateway.py
```

### Phase 2: Integration Tests

```bash
# Test with mock Joule requests
curl -X POST http://localhost:8080/joule/message/send \
  -H "Content-Type: application/json" \
  -d '{
    "jsonrpc": "2.0",
    "method": "message/send",
    "params": {
      "message": {
        "role": "user",
        "content": [{"type": "text", "text": "What is HDFC revenue?"}]
      }
    },
    "id": 1
  }'
```

### Phase 3: Joule Dialog Function Testing

```yaml
# Joule capability configuration
-actions:
  - type: agent-request
    system_alias: earnings_ai_agent
    agent_type: remote
    path: /joule/message/send
    result_variable: "apiResponse"
```

### Phase 4: Multi-Turn Conversation Tests

Test scenarios:

1. ✅ Initial query (no context)
2. ✅ Follow-up query (with context)
3. ✅ Context expiry handling
4. ✅ Invalid contextId handling
5. ✅ Timeout scenarios
6. ✅ Error recovery

---

## 📈 Performance Expectations

### Response Times

| Scenario                  | Expected Time | Timeout |
| ------------------------- | ------------- | ------- |
| Simple query (no context) | 5-10 seconds  | 55s     |
| Complex query (with RAG)  | 10-15 seconds | 55s     |
| Multi-turn (with context) | 8-12 seconds  | 55s     |
| Document processing       | 15-25 seconds | 55s     |

### Throughput

- **Concurrent requests:** Handled by existing Flask worker pool
- **Session limits:** Based on existing `AgentTools.session_storage`
- **Context cleanup:** Every 24 hours (configurable)

---

## 🚀 Deployment Plan

### Step 1: Code Implementation (When Ready)

1. Create `earningsai-backend/joule/` module
2. Implement 4 core files (~900 lines total)
3. Add route to `server.py` (~5 lines)
4. Add config to `env_config.py` (~3 lines)

### Step 2: Local Testing

1. Run unit tests
2. Test with curl/Postman
3. Verify multi-turn conversations
4. Check timeout handling

### Step 3: Staging Deployment

1. Deploy to staging environment
2. Configure Joule test capability
3. Run integration tests
4. Performance validation

### Step 4: Production Deployment

1. Deploy to production
2. Configure Joule production capability
3. Monitor metrics
4. Gradual rollout

---

## ✅ Success Criteria

### Technical

- ✅ JSON-RPC 0.3.0 protocol compliance
- ✅ < 60 second response times
- ✅ Multi-turn context preservation
- ✅ Error handling coverage
- ✅ Zero impact on existing endpoints

### Business

- ✅ Joule users can query financial data
- ✅ Seamless multi-turn conversations
- ✅ Same quality as UI chat experience
- ✅ Proper error messages in Joule UI

---

## 🔮 Future Enhancements

### Phase 2 Features (Post-Initial Launch)

1. **Async callback support** - For queries > 60 seconds
2. **Streaming responses** - Real-time agent progress
3. **Rich content** - Images, charts, tables
4. **File attachments** - Document upload via Joule
5. **Action buttons** - Interactive UI elements

### Monitoring Enhancements

1. **Joule-specific dashboards** - Request patterns, popular queries
2. **A/B testing** - Compare Joule vs UI performance
3. **User analytics** - Adoption metrics

---

## 📞 Joule Configuration Example

### Dialog Function Configuration

```yaml
capabilities:
  - name: financial_analysis
    description: Analyze financial reports and data

    dialog_functions:
      - name: analyze_with_ai_agent
        steps:
          - actions:
              - type: agent-request
                system_alias: earnings_ai_agent # Your system
                agent_type: remote
                path: /joule/message/send
                body:
                  contextId: <? context_ID ?> # Optional, auto-managed
                  taskId: <? task_ID ?> # Optional, auto-managed
                result_variable: "aiResponse"

          - type: respond
            message: "<? aiResponse.result.message.content[0].text ?>"
```

### System Alias Configuration

```json
{
  "system_alias": "earnings_ai_agent",
  "endpoint": "https://your-app.cfapps.us10.hana.ondemand.com/joule/message/send",
  "authentication": {
    "type": "oauth2",
    "token_url": "...",
    "client_id": "...",
    "client_secret": "..."
  }
}
```

---

## 🎓 Key Takeaways

### Architecture Principles

1. **Non-invasive** - New layer, not modifications
2. **Reusable** - Leverages all existing components
3. **Protocol-compliant** - Strict A2A JSON-RPC 0.3.0
4. **Tested** - Comprehensive test strategy
5. **Monitored** - Full observability

### Implementation Strategy

1. **Start small** - Core functionality first
2. **Test thoroughly** - Before Joule integration
3. **Monitor closely** - Track performance
4. **Iterate quickly** - Based on real usage

### Success Factors

1. **Response time** - Must be < 60 seconds
2. **Context preservation** - Multi-turn conversations
3. **Error handling** - Graceful failures
4. **User experience** - Same as UI chat

---

## 📚 References

- [A2A Protocol v0.3.0 Specification](https://a2a-protocol.org/v0.3.0/specification/)
- [JSON-RPC 2.0 Specification](https://www.jsonrpc.org/specification)
- [SAP Joule Documentation](https://help.sap.com/docs/joule)
- [LangGraph Documentation](https://python.langchain.com/docs/langgraph)

---

## 📝 Document History

| Version | Date       | Changes                 | Author       |
| ------- | ---------- | ----------------------- | ------------ |
| 1.0     | 2024-02-09 | Initial design document | AI Assistant |

---

**Status:** Ready for review and implementation approval  
**Next Step:** Review design → Approve → Begin implementation
