# Chat → A2A Migration Analysis

**Date**: January 8, 2026  
**Issue**: Chat interface using OLD LangGraph system instead of A2A protocol  
**Reporter**: User screenshot showing wrong agents and empty A2A tables

---

## ROOT CAUSE CONFIRMED ✅

### Evidence from Code Analysis

1. **server.py Line 689-762**: `/api/chat/agentic` endpoint

   ```python
   @app.route('/api/chat/agentic', methods=['POST'])
   def chat_agentic():
       result = process_query_with_agents(...)  # ← Calls LangGraph!
   ```

2. **server.py Line 720**: Calls `process_query_with_agents()` from `agent_system.py`

   - This is the OLD LangGraph multi-agent system
   - Contains 4 agents: orchestrator, research, financial_expert, report_writer
   - Does NOT use A2A protocol
   - Does NOT create A2A_TASKS or A2A_MESSAGES entries

3. **User's Screenshot Evidence**:

   - Shows "Agent Workflow: orchestrator → research → financial_expert → report_writer"
   - Shows "Agent Count: 4 agents"
   - These are the OLD LangGraph agents, NOT the new "Document Processing Agent"

4. **api_proxy.py (Sprint 7)**:
   - Has A2A task tracking for `/api/upload` route
   - But Chat interface bypasses this entirely
   - Chat uses `/api/chat/agentic` → `process_query_with_agents()` → LangGraph

### Why A2A Tables Are Empty

**Direct Upload Flow** (Working - has A2A tracking):

```
UI → POST /api/upload → api_proxy.upload_document()
   → create_task() → A2A_TASKS table ✅
   → route_to_capability() → A2A execution
   → update_task_status() → A2A_TASKS updated ✅
```

**Chat Flow** (Broken - bypasses A2A):

```
UI → POST /api/chat/agentic → server.py chat_agentic()
   → process_query_with_agents() → LangGraph system
   → No A2A tasks created ❌
   → No A2A messages created ❌
   → Shows wrong agents (orchestrator/research/etc) ❌
```

---

## SYSTEM ARCHITECTURE

### Current Dual-System State

**System 1: LangGraph (OLD)** - Located in `agent_system.py`

- 4 Agents: orchestrator, research, financial_expert, report_writer
- State management via LangGraph StateGraph
- Session-based document handling
- **Currently Used By**: Chat interface

**System 2: A2A Protocol (NEW)** - Located in `a2a/` directory

- 1 Agent: Document Processing Agent
- 4 Capabilities: document_processing, vector_search, excel_analysis, dublin_core_metadata
- Database persistence via A2A_TASKS and A2A_MESSAGES tables
- **Currently Used By**: Direct upload (api_proxy.py)

---

## MIGRATION STRATEGY

### Option A: Replace Chat Endpoint (RECOMMENDED)

**Pros**:

- Clean migration path
- Single system to maintain
- All features use A2A protocol
- Database persistence for all operations

**Cons**:

- Need to ensure feature parity
- More testing required

**Implementation**:

1. Modify `/api/chat/agentic` to use A2A protocol
2. Create task for each chat query
3. Route to appropriate A2A capability
4. Store messages in A2A_MESSAGES table
5. Deprecate `process_query_with_agents()`

### Option B: Parallel Systems (NOT RECOMMENDED)

**Pros**:

- No breaking changes
- Both systems available

**Cons**:

- Maintenance nightmare
- Confusing for users
- Two different agent architectures

---

## IMPLEMENTATION PLAN

### Phase 1: Create Chat-to-A2A Adapter ✅ (NEXT STEP)

**File**: `earningsai-backend/server.py`

Modify `/api/chat/agentic` endpoint:

```python
@app.route('/api/chat/agentic', methods=['POST'])
@require_auth
def chat_agentic():
    """Process chat queries using A2A protocol"""
    data = request.get_json()
    user_input = data.get('message', '')
    session_id = data.get('session_id', 'default')

    # Create A2A task for chat query
    from a2a.a2a_server import create_task, update_task_status
    from a2a.capability_router import route_to_capability

    # Determine capability based on query
    capability = determine_capability_from_query(user_input)

    # Create task
    task = create_task(
        capability=capability,
        parameters={'query': user_input, 'session_id': session_id},
        session_id=session_id
    )

    # Execute via A2A
    result = route_to_capability(
        capability=capability,
        parameters={'query': user_input},
        session_id=session_id,
        task_id=task['task_id']
    )

    # Update task status
    update_task_status(task['task_id'], 'completed', result=result)

    return jsonify(result), 200
```

### Phase 2: Add Query Classification Helper

Create `determine_capability_from_query()` function to route queries:

- Document upload → `document_processing`
- Search queries → `vector_search`
- Excel questions → `excel_analysis`
- Metadata requests → `dublin_core_metadata`

### Phase 3: Update UI Response Format

Ensure response format matches what Chat.controller.js expects:

- `result`: Response text
- `metadata`: Agent workflow info (update to show A2A agent)

### Phase 4: Testing & Validation

1. Upload file via Chat
2. Query the file
3. Verify A2A_TASKS table has entries
4. Verify A2A_MESSAGES table has entries
5. Verify UI shows "Document Processing Agent" not "orchestrator/research/etc"

### Phase 5: Deprecate LangGraph System

Once migration confirmed working:

1. Mark `agent_system.py` as deprecated
2. Remove from imports
3. Document migration in CHANGELOG

---

## EXPECTED OUTCOMES

After migration:

✅ **A2A_TASKS table**: Populated with chat queries  
✅ **A2A_MESSAGES table**: Populated with agent interactions  
✅ **UI Agent Workflow**: Shows "Document Processing Agent"  
✅ **Agent Count**: Shows 1 agent (not 4)  
✅ **Single System**: All operations use A2A protocol

---

## RISKS & MITIGATION

**Risk 1**: Feature loss during migration

- **Mitigation**: Comprehensive testing, feature parity checklist

**Risk 2**: Breaking existing functionality

- **Mitigation**: Gradual rollout, feature flags if needed

**Risk 3**: Performance impact

- **Mitigation**: A2A protocol already proven with direct upload

---

## NEXT STEPS

1. ✅ Create this analysis document
2. ⏳ Implement Chat-to-A2A adapter in server.py
3. ⏳ Test with user's scenario (upload → query)
4. ⏳ Verify database persistence
5. ⏳ Deploy as v1.0.35
6. ⏳ Validate with user

---

**Status**: Ready for implementation  
**Priority**: HIGH (blocking A2A adoption)  
**Estimated Effort**: 2-3 hours
