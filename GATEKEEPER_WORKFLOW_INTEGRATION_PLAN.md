# GateKeeper Workflow Integration & Real-Time Status Plan

## Overview

Integrating GateKeeper validation into document processing workflow and adding real-time agent status messages to chat UI.

## Current State Analysis

### Document Processing Flow (Without GateKeeper)

```
Upload → Save Command → promote_session_document_internal() → HANA Save → Embedding Creation
```

### Chat Processing Flow (Without Status Messages)

```
User Query → "Processing..." → A2A Call → Response
```

## Implementation Plan

### Phase 1: GateKeeper Integration into Document Workflow

#### 1.1 Modify `promote_session_document_internal()` in server.py

- Add GateKeeper validation call BEFORE HANA save
- Use A2A client to call `validate_document` capability
- Handle three validation outcomes:
  - **APPROVED**: Continue with normal flow (HANA save → embedding creation)
  - **REJECTED**: Log rejection, skip embedding creation, notify user
  - **NEEDS_REVIEW**: Prompt user with options, wait for override

#### 1.2 A2A Client Integration

```python
from a2a.a2a_client import A2AClient

# Call GateKeeper validation
validation_result = A2AClient.call_capability(
    agent_id="gatekeeper-agent",
    capability_name="validate_document",
    parameters={
        "file_path": file_path,
        "file_name": file_name,
        "metadata": metadata_dict
    }
)
```

#### 1.3 Decision Handling

```python
if validation_result["decision"] == "APPROVED":
    # Continue normal flow
    pass
elif validation_result["decision"] == "REJECTED":
    # Log and notify user
    return {"status": "rejected", "reason": validation_result["reason"]}
elif validation_result["decision"] == "NEEDS_REVIEW":
    # Store for user review (new table or session state)
    # Return options to user
    return {"status": "needs_review", "options": validation_result["options"]}
```

### Phase 2: Real-Time Agent Status Messages

#### 2.1 Backend: Streaming Status Updates

**Option A: Server-Sent Events (SSE)** - RECOMMENDED

- Change `/api/chat` endpoint to return SSE stream
- Send status messages as events during processing
- Final message contains complete response

**Option B: WebSocket**

- More complex, requires additional infrastructure
- Overkill for one-way status updates

#### 2.2 Status Message Format

```json
{
  "type": "status",
  "agent": "gatekeeper-agent",
  "message": "🔍 Validating document with GateKeeper Agent...",
  "timestamp": "2026-01-10T11:30:00Z"
}
```

#### 2.3 Frontend: Display Status Messages

- Modify Chat.controller.js to handle SSE
- Display status messages in chat feed as they arrive
- Show spinner/progress indicator during status updates
- Replace with final response when complete

### Phase 3: Implementation Details

#### 3.1 Backend Changes (server.py)

```python
from flask import Response, stream_with_context
import json
import time

@app.route('/api/chat', methods=['POST'])
def chat():
    def generate_status_stream():
        try:
            # Initial status
            yield f"data: {json.dumps({'type': 'status', 'message': '🔄 Processing your request...', 'agent': 'system'})}\n\n"

            # GateKeeper validation status
            yield f"data: {json.dumps({'type': 'status', 'message': '🔍 Validating with GateKeeper Agent...', 'agent': 'gatekeeper-agent'})}\n\n"

            # Call GateKeeper
            validation_result = A2AClient.call_capability(...)

            # Validation result status
            if validation_result["decision"] == "APPROVED":
                yield f"data: {json.dumps({'type': 'status', 'message': f'✅ Validation: APPROVED (confidence: {validation_result.get('confidence', 0)}%)', 'agent': 'gatekeeper-agent'})}\n\n"

            # Document processing status
            yield f"data: {json.dumps({'type': 'status', 'message': '📝 Creating embeddings with Document Agent...', 'agent': 'document-agent'})}\n\n"

            # Call document processing agent
            result = A2AClient.call_capability(...)

            # Final result
            yield f"data: {json.dumps({'type': 'response', 'content': result['answer']})}\n\n"

        except Exception as e:
            yield f"data: {json.dumps({'type': 'error', 'message': str(e)})}\n\n"

    return Response(stream_with_context(generate_status_stream()),
                    mimetype='text/event-stream',
                    headers={
                        'Cache-Control': 'no-cache',
                        'X-Accel-Buffering': 'no'
                    })
```

#### 3.2 Frontend Changes (Chat.controller.js)

```javascript
onSendMessage: function() {
    const message = this.getView().byId("messageInput").getValue();

    // Add user message to chat
    this._addMessageToChat(message, "user");

    // Create status message placeholder
    const statusMessageId = this._addStatusMessage("🔄 Processing...");

    // Create EventSource for SSE
    const eventSource = new EventSource(`/api/chat?message=${encodeURIComponent(message)}`);

    eventSource.addEventListener('message', (event) => {
        const data = JSON.parse(event.data);

        if (data.type === 'status') {
            // Update status message
            this._updateStatusMessage(statusMessageId, data.message, data.agent);
        } else if (data.type === 'response') {
            // Remove status message, add final response
            this._removeStatusMessage(statusMessageId);
            this._addMessageToChat(data.content, "assistant");
            eventSource.close();
        } else if (data.type === 'error') {
            this._removeStatusMessage(statusMessageId);
            this._addMessageToChat(`Error: ${data.message}`, "error");
            eventSource.close();
        }
    });

    eventSource.addEventListener('error', () => {
        this._removeStatusMessage(statusMessageId);
        this._addMessageToChat("Connection error occurred", "error");
        eventSource.close();
    });
}
```

## Status Message Examples

### Document Upload Flow

```
🔄 Processing document upload...
🔍 Validating with GateKeeper Agent...
✅ Validation: APPROVED (confidence: 92%)
📝 Extracting metadata...
💾 Storing in HANA database...
🧩 Creating embeddings with Document Agent...
✅ Document processed: 12 chunks created
```

### Chat Query Flow

```
🔄 Processing your query...
🔍 Searching vector database...
📊 Found 5 relevant chunks
🤖 Generating response with Query Agent...
✅ Response ready
```

### Validation Needs Review

```
🔄 Processing document upload...
🔍 Validating with GateKeeper Agent...
⚠️ Manual review required: Potential copyright detected
📋 Options available: Override, Reject, or Use Local Model
```

## Error Handling

### Backend Errors

- Wrap all A2A calls in try-catch
- Send error status messages
- Log detailed errors for debugging
- Return user-friendly error messages

### Frontend Errors

- Handle EventSource errors
- Show error messages in chat
- Provide retry option
- Close connections properly

## Testing Checklist

### Backend Testing

- [ ] GateKeeper called during document upload
- [ ] APPROVED validation proceeds normally
- [ ] REJECTED validation stops processing
- [ ] NEEDS_REVIEW prompts user correctly
- [ ] Status messages sent in correct order
- [ ] SSE connection handles errors properly

### Frontend Testing

- [ ] Status messages display in real-time
- [ ] Messages update smoothly
- [ ] Final response replaces status messages
- [ ] Error messages display correctly
- [ ] Multiple concurrent requests work
- [ ] Connection cleanup on errors

### Integration Testing

- [ ] End-to-end document upload with GateKeeper
- [ ] End-to-end chat query with status updates
- [ ] User override flow works
- [ ] All existing functionality still works

## Deployment Notes

### Version: v1.0.57

- GateKeeper workflow integration
- Real-time agent status messages
- SSE support for chat endpoint

### Configuration Changes

- None required (uses existing A2A infrastructure)

### Database Changes

- May need table for NEEDS_REVIEW pending documents (TBD)

## Implementation Order

1. **First**: Implement SSE backend for status messages (test with simple messages)
2. **Second**: Update frontend to handle SSE and display status messages
3. **Third**: Integrate GateKeeper into document workflow
4. **Fourth**: Add detailed status messages for each step
5. **Fifth**: Test all flows end-to-end
6. **Sixth**: Deploy and verify in CF

## Success Criteria

✅ GateKeeper validation runs before document save
✅ Users see real-time status messages in chat
✅ All three validation outcomes work correctly
✅ Status messages are clear and helpful
✅ No regression in existing functionality
✅ Performance remains acceptable (< 3s for status updates)
