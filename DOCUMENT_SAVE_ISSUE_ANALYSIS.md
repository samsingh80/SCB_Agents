# Document Save Functionality Issue - Post A2A Migration

## Problem Statement

After migrating to A2A protocol, the "save the file" and "save with embedding" chat commands stopped working.

## Root Cause Analysis

### Before A2A Migration (`/api/chat/agentic_old`)

```python
# In server.py - OLD endpoint
result = process_query_with_agents(...)  # Uses agent_system.py

# Then checks result for document_promotion request
if "document_promotion" in result_text:
    promotion_data = json.loads(result_text)
    promotion_result = promote_session_document_internal(
        session_id=promotion_data["session_id"],
        filename=promotion_data["filename"],
        action=promotion_data["action"]
    )
```

The old system:

1. Agent system (agent_system.py) would detect save commands
2. Return a JSON response with `type: "document_promotion"`
3. Server.py would intercept this and call `promote_session_document_internal()`

### After A2A Migration (`/api/chat/agentic`)

```python
# In server.py - NEW endpoint
capability = determine_capability_from_query(user_input)  # ❌ Doesn't detect save commands
router = CapabilityRouter(...)
result = router.route_capability(capability, parameters)  # Goes to vector_search
```

The new system:

1. ❌ `determine_capability_from_query()` doesn't recognize "save" commands
2. ❌ Defaults to `vector_search` capability
3. ❌ No document promotion logic is triggered
4. ❌ User gets search results instead of save confirmation

## Missing Components

### 1. Save Command Detection

`determine_capability_from_query()` in server.py needs to detect:

- "save the file"
- "save it"
- "save with embedding"
- "save with embeddings"
- "create embeddings"
- etc.

### 2. Document Save Capability

Options:

- **Option A**: Add special handling in `/api/chat/agentic` before routing to A2A
- **Option B**: Create a new `document_save` capability in A2A protocol
- **Option C**: Extend `document_processing` capability to handle session document promotion

### 3. Session Document Context

The save command needs:

- `session_id`: To find the document in session storage
- `filename`: Which document to save
- `action`: "save_only" or "save_with_embeddings"

This context needs to be:

- Detected from the chat query
- Retrieved from session storage
- Passed to promotion function

## Recommended Solution

### Approach: Detect Save Commands Before A2A Routing

1. **In `/api/chat/agentic` endpoint**, check for save commands BEFORE routing to A2A:

   ```python
   # Detect save commands
   if is_save_command(user_input):
       # Get session documents
       session_docs = AgentTools.get_session_documents(session_id)

       # Determine action from query
       action = "save_with_embeddings" if "embedding" in user_input.lower() else "save_only"

       # Get filename from context (most recent document or extract from query)
       filename = extract_filename_from_query(user_input, session_docs)

       # Promote document
       result = promote_session_document_internal(session_id, filename, action, user_id)

       # Return formatted response
       return format_save_response(result)

   # Otherwise, route to A2A as normal
   capability = determine_capability_from_query(user_input)
   ...
   ```

2. **Helper Functions Needed**:

   - `is_save_command(query)`: Detect save intent
   - `extract_filename_from_query(query, session_docs)`: Get target filename
   - `format_save_response(result)`: Format success/error message

3. **Integration with Existing Code**:
   - Reuse `promote_session_document_internal()` (already exists)
   - Reuse `AgentTools.get_session_documents()` (already exists)
   - Keep A2A routing for all other queries

## Implementation Files

### Files to Modify

1. **earningsai-backend/server.py**
   - Add save command detection in `/api/chat/agentic`
   - Add helper functions for save command handling

### Files to Keep Unchanged

- `a2a/capability_router.py` - No changes needed
- `a2a/a2a_server.py` - No changes needed
- `agent_system.py` - No changes needed

## Testing Checklist

- [ ] "save the file" command saves document without embeddings
- [ ] "save with embedding" command saves document with embeddings
- [ ] "save it with embeddings" alternative phrasing works
- [ ] Error handling for no documents in session
- [ ] Error handling for duplicate documents
- [ ] Success message displays document ID
- [ ] Vector stores reload after embedding creation
- [ ] Regular queries still work (not affected by save logic)

## Version

- Fix Version: 1.0.54
- Description: Restore document save functionality post-A2A migration
