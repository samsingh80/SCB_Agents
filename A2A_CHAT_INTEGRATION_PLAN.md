# A2A Chat Integration Plan - Unified Architecture

**Date**: January 7, 2026, 6:31 AM IST  
**Goal**: Route chat queries through A2A protocol for complete unified architecture  
**Current Status**: Chat uses direct `/api/chat/agentic`, bypassing A2A layer

---

## Current Architecture Analysis

### What Works (File Upload)

```
UI Upload → /api/upload → api_proxy.py → /a2a/execute → CapabilityRouter → document_processing
         └─ X-Internal-Call: true
         └─ Auth bypass working (v1.0.19)
```

### What Needs Fixing (Chat)

```
UI Chat → /api/chat/agentic → agent_system.py (direct, bypasses A2A)
       └─ PROBLEM: Not using A2A protocol
       └─ GOAL: Should route through A2A like uploads
```

---

## Proposed Unified Architecture

### New Chat Flow (Through A2A)

```
┌─────────────────────────────────────────────────────────────┐
│  UI: Chat.controller.js                                      │
│  User types: "What are the earnings for Q1 2025?"           │
└────────────────────────┬────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────┐
│  NEW: POST /api/chat (proxied endpoint)                     │
│  Instead of: POST /api/chat/agentic (direct)                │
└────────────────────────┬────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────┐
│  API Proxy: earningsai-backend/api_proxy.py                  │
│  New route: @api_proxy_bp.route('/api/chat', methods=['POST'])│
│                                                               │
│  • Receives: { message, session_id }                         │
│  • Adds: X-Internal-Call: true                               │
│  • Transforms to A2A format:                                 │
│    {                                                          │
│      "capability": "conversational_query",                   │
│      "input": {                                               │
│        "query": message,                                      │
│        "session_id": session_id,                             │
│        "context": {...}                                       │
│      }                                                        │
│    }                                                          │
└────────────────────────┬────────────────────────────────────┘
                         │ X-Internal-Call: true
                         ▼
┌─────────────────────────────────────────────────────────────┐
│  A2A Server: /a2a/execute                                    │
│  @require_a2a_auth decorator                                 │
│                                                               │
│  • Detects X-Internal-Call header                            │
│  • Bypasses org authorization (v1.0.19)                      │
│  • Routes to capability_router                               │
└────────────────────────┬────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────┐
│  CapabilityRouter: capability_router.py                      │
│  New method: _handle_conversational_query()                  │
│                                                               │
│  • Receives A2A formatted request                            │
│  • Calls agent_system.process_query_with_agents()            │
│  • Formats response back to A2A format                       │
└────────────────────────┬────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────┐
│  Agent System: agent_system.py                               │
│  process_query_with_agents()                                 │
│                                                               │
│  • LangGraph multi-agent orchestration                       │
│  • Supervisor decides which agents to use                    │
│  • Returns: { result, metadata }                             │
└────────────────────────┬────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────┐
│  Response flows back through layers                          │
│  A2A format → API Proxy → UI                                 │
└─────────────────────────────────────────────────────────────┘
```

---

## Implementation Steps

### Step 1: Add Chat Capability to CapabilityRouter ✅ (New Code Needed)

**File**: `earningsai-backend/a2a/capability_router.py`

```python
def _handle_conversational_query(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
    """
    Handle conversational_query capability - chat queries.

    Expected parameters:
    - query: str (user's question)
    - session_id: str (session identifier)
    - context: dict (optional conversation context)
    """
    logger.info("Handling conversational_query capability")

    try:
        query = parameters.get('query', '')
        session_id = parameters.get('session_id', 'default')
        context = parameters.get('context', {})

        if not query:
            return {
                'status': 'error',
                'error': 'Missing required parameter: query',
                'capability': 'conversational_query'
            }

        # Import agent system
        from agent_system import process_query_with_agents

        # Get stores from global scope (imported at module level)
        # These should be initialized at module load time
        from server import (
            transcript_store,
            non_transcript_store,
            excel_non_transcript_store
        )

        logger.info(f"Processing conversational query: '{query[:50]}...' (session: {session_id})")

        # Call agent system (existing code)
        result = process_query_with_agents(
            user_input=query,
            transcript_store=transcript_store,
            non_transcript_store=non_transcript_store,
            excel_non_transcript_store=excel_non_transcript_store,
            session_id=session_id
        )

        # Extract result and metadata
        response_text = result.get('result', '')
        metadata = result.get('metadata', {})

        logger.info("Conversational query completed successfully")

        # Return in A2A format
        return {
            'status': 'success',
            'response': response_text,
            'query': query,
            'session_id': session_id,
            'metadata': metadata,
            'message': 'Query processed successfully',
            'capability': 'conversational_query'
        }

    except Exception as e:
        logger.error(f"Conversational query error: {e}", exc_info=True)
        return {
            'status': 'error',
            'error': str(e),
            'query': parameters.get('query', ''),
            'capability': 'conversational_query'
        }
```

**Update `route_capability()` method**:

```python
def route_capability(self, capability: str, parameters: Dict[str, Any]) -> Dict[str, Any]:
    # ... existing code ...

    if capability == 'document_processing':
        return self._handle_document_processing(parameters)

    elif capability == 'conversational_query':  # NEW
        return self._handle_conversational_query(parameters)

    elif capability == 'vector_search':
        return self._handle_vector_search(parameters)

    # ... rest of code ...
```

---

### Step 2: Add Chat Route to API Proxy ✅ (New Code Needed)

**File**: `earningsai-backend/api_proxy.py`

```python
@api_proxy_bp.route('/api/chat', methods=['POST'])
@requires_session_auth
def proxy_chat():
    """
    Proxy chat queries to A2A conversational_query capability

    Legacy endpoint: /api/chat/agentic (direct)
    New endpoint: /api/chat (via A2A proxy)
    A2A capability: conversational_query
    """
    logger.info("=" * 60)
    logger.info("API Proxy: Chat Query Request")

    try:
        data = request.json or {}

        message = data.get('message', '')
        session_id = data.get('session_id', 'default')

        if not message:
            return jsonify({
                'status': 'error',
                'message': 'Missing message parameter'
            }), 400

        # Prepare A2A request (capability goes in body, not URL)
        a2a_request = {
            'capability': 'conversational_query',
            'input': {
                'query': message,
                'session_id': session_id,
                'context': data.get('context', {})
            }
        }

        logger.info(f"  Query: {message[:50]}...")
        logger.info(f"  Session: {session_id}")
        logger.info(f"  → Routing to A2A: POST /a2a/execute (internal)")

        # Get session headers for pass-through authentication
        headers = get_session_headers()

        # Call A2A endpoint internally
        base_url = get_base_url()
        a2a_url = f"{base_url}/a2a/execute"

        logger.info(f"  Calling: {a2a_url}")
        logger.info(f"  Using internal call bypass (X-Internal-Call: true)")

        response = requests.post(
            a2a_url,
            headers=headers,
            json=a2a_request,
            timeout=60  # 60 second timeout for chat
        )

        if response.status_code == 200:
            logger.info("  ✅ Chat query successful via A2A")
            a2a_response = response.json()

            # Transform A2A response back to legacy format for UI compatibility
            # UI expects: { result, metadata }
            # A2A returns: { status, response, metadata, ... }

            legacy_response = {
                'result': a2a_response.get('result', {}).get('response', ''),
                'metadata': a2a_response.get('result', {}).get('metadata', {})
            }

            return jsonify(legacy_response), 200
        else:
            logger.error(f"  ❌ A2A call failed: {response.status_code}")
            logger.error(f"  Response: {response.text}")
            return jsonify({
                'status': 'error',
                'message': f'A2A query failed: {response.text}'
            }), response.status_code

    except Exception as e:
        logger.error(f"API Proxy chat error: {e}", exc_info=True)
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500
```

**Update health endpoint**:

```python
@api_proxy_bp.route('/api/proxy/health', methods=['GET'])
def proxy_health():
    # ... existing code ...
    return jsonify({
        'status': 'healthy',
        'proxy_version': '1.0.3',  # Increment version
        'authentication_method': 'internal_call_bypass',
        'a2a_endpoint_status': a2a_status,
        'base_url': base_url,
        'proxied_endpoints': [
            '/api/chat → POST /a2a/execute (conversational_query)',  # NEW
            '/api/upload → POST /a2a/execute (document_processing)',
            '/api/search → POST /a2a/execute (vector_search)',
            '/api/analyze-excel → POST /a2a/execute (excel_analysis)',
            '/api/metadata → POST /a2a/execute (dublin_core_metadata)'
        ]
    }), 200
```

---

### Step 3: Update UI to Use New Chat Endpoint ✅ (Minor Change)

**File**: `earningsai-ui/webapp/controller/Chat.controller.js`

**Change line 141-155**:

```javascript
// OLD:
fetch("/api/chat/agentic", {

// NEW:
fetch("/api/chat", {  // Use proxied endpoint
    method: "POST",
    headers: {
        "Content-Type": "application/json"
    },
    body: JSON.stringify({
        message: sMessage,
        session_id: sessionId
    }),
    credentials: "same-origin"
})
```

**That's it!** The rest of the UI code stays the same since the response format is preserved.

---

### Step 4: Keep Legacy Endpoint as Fallback (Optional)

**File**: `earningsai-backend/server.py`

Keep `/api/chat/agentic` endpoint as-is for backward compatibility during transition period.
Can be deprecated later once `/api/chat` (via A2A) is proven stable.

---

## Benefits of Unified Architecture

### 1. **Consistency**

- All operations (chat, upload, search) use same A2A protocol
- Uniform error handling and logging
- Single authentication/authorization pattern

### 2. **Scalability**

- Easy to add new capabilities to CapabilityRouter
- External agents can call same `/a2a/execute` endpoint
- Capability-based routing is extensible

### 3. **Observability**

- All requests flow through A2A layer
- Centralized logging and monitoring
- Performance tracking per capability

### 4. **Security**

- Single authentication point (A2A server)
- Internal call bypass already working (v1.0.19)
- External calls still require full auth

### 5. **A2A Protocol Compliance**

- Ready for multi-agent collaboration
- External agents can discover capabilities
- Standard request/response format

---

## Implementation Phases

### Phase 1: Add Capability to Router (30 min)

- Modify `capability_router.py`
- Add `_handle_conversational_query()` method
- Update `route_capability()` routing logic
- Test with direct A2A calls

### Phase 2: Add Proxy Route (20 min)

- Modify `api_proxy.py`
- Add `/api/chat` route
- Transform legacy ↔ A2A formats
- Update health endpoint

### Phase 3: Update UI (10 min)

- Modify `Chat.controller.js`
- Change endpoint from `/api/chat/agentic` to `/api/chat`
- Test end-to-end flow

### Phase 4: Deploy & Test (30 min)

- Build and deploy v1.0.20
- Test chat functionality
- Verify logs show A2A routing
- Monitor performance

### Phase 5: Deprecate Legacy (Future)

- Remove `/api/chat/agentic` after transition period
- Update documentation
- Complete A2A migration

---

## Testing Strategy

### 1. Unit Tests

```python
# Test CapabilityRouter
def test_conversational_query_capability():
    router = CapabilityRouter()
    result = router.route_capability('conversational_query', {
        'query': 'What are the earnings?',
        'session_id': 'test-123'
    })
    assert result['status'] == 'success'
    assert 'response' in result
```

### 2. Integration Tests

```bash
# Test A2A endpoint directly
curl -X POST https://[backend-url]/a2a/execute \
  -H "Content-Type: application/json" \
  -H "X-Internal-Call: true" \
  -d '{
    "capability": "conversational_query",
    "input": {
      "query": "What are the earnings for Q1 2025?",
      "session_id": "test-session"
    }
  }'
```

### 3. E2E Tests

- Open UI
- Type chat message
- Verify response appears
- Check logs for A2A routing
- Confirm no errors

---

## Rollback Plan

If issues arise:

1. **Immediate**: UI can revert to `/api/chat/agentic` (legacy endpoint still exists)
2. **Proxy**: Can disable `/api/chat` route in api_proxy.py
3. **Full Rollback**: Deploy previous version (v1.0.19)

Legacy endpoint preserved for safety during transition.

---

## Success Criteria

- [x] v1.0.19 deployed with auth bypass
- [ ] CapabilityRouter has conversational_query handler
- [ ] API Proxy has /api/chat route
- [ ] UI uses new /api/chat endpoint
- [ ] Chat queries route through A2A
- [ ] Logs show "A2A auth bypassed for internal call"
- [ ] No performance degradation
- [ ] All chat features working (agents, context, metadata)

---

## Next Steps

1. Implement Step 1 (CapabilityRouter changes)
2. Implement Step 2 (API Proxy changes)
3. Implement Step 3 (UI changes)
4. Deploy as v1.0.20
5. Test thoroughly
6. Monitor in production

**Estimated Time**: 1.5 hours implementation + 30 min deployment + testing

---

**Question for Architect**: Should we implement this now as v1.0.20, or wait for additional requirements?
