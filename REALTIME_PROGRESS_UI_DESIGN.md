# 🎯 Real-Time Progress Update System - Design Document

## Executive Summary

Implement real-time progress updates to show users what's happening during document processing and chat queries, replacing the generic "Processing..." indicator with detailed agent activity visibility.

---

## Current State (Problem)

### Document Upload Flow

```
User clicks Upload
    ↓
"Processing..." (generic spinner)
    ↓
(Black box - no visibility for 5-10 seconds)
    ↓
"Success" or "Error"
```

### What's Actually Happening (Hidden from User)

```
1. [0.0s] Orchestrator receives file
2. [0.1s] 🔍 GateKeeper validates document
3. [0.2s] ✅ GateKeeper approves (no copyright)
4. [0.3s] 💾 Saves to HANA database
5. [2.0s] 🧠 Generates embeddings
6. [5.0s] ✨ Processing complete
```

**User sees NONE of this valuable information!**

---

## Proposed Solution: Three-Tier Approach

### Tier 1: Document Upload (Simple Progress Messages)

**Use Case**: File upload in Document Library
**Complexity**: Low
**User Benefit**: Clear visibility into stages

```
┌─────────────────────────────────────┐
│ Uploading: financial_report.pdf     │
├─────────────────────────────────────┤
│ ✅ File uploaded                    │
│ 🔍 Validating with GateKeeper...   │
│ ✅ Document approved                │
│ 💾 Saving to library...             │
│ 🧠 Creating embeddings...           │
│ ✨ Processing complete!             │
└─────────────────────────────────────┘
```

### Tier 2: Chat Queries (Agent Activity Timeline)

**Use Case**: Chat-based document analysis
**Complexity**: Medium
**User Benefit**: See which agents are working

```
┌─────────────────────────────────────┐
│ 🤖 Agent Activity Timeline          │
├─────────────────────────────────────┤
│ [16:45:53] 🎯 Orchestrator          │
│   Received query: "What's the       │
│   revenue for Q1?"                   │
│                                      │
│ [16:45:54] 🔍 Search Agent          │
│   ⏳ Searching vector database...   │
│   ✅ Found 5 relevant sections      │
│                                      │
│ [16:45:55] 📊 Analysis Agent        │
│   ⏳ Analyzing financial data...    │
│   ✅ Revenue: $45.2M (Q1 2024)      │
│                                      │
│ [16:45:56] 💬 Response Agent        │
│   ✅ Generating response...         │
└─────────────────────────────────────┘
```

### Tier 3: Multi-Agent Orchestration (Advanced)

**Use Case**: Complex queries involving multiple agents
**Complexity**: High
**User Benefit**: Full transparency

```
┌─────────────────────────────────────┐
│ 🎭 Multi-Agent Collaboration        │
├─────────────────────────────────────┤
│ Query: "Compare Q1 vs Q2 revenue    │
│        and show growth trend"        │
│                                      │
│ ┌─ GateKeeper Agent                │
│ │  ✅ Documents validated           │
│ │                                    │
│ ├─ Search Agent (Parallel)         │
│ │  ⏳ Finding Q1 data...            │
│ │  ✅ Q1: $45.2M found              │
│ │                                    │
│ ├─ Search Agent (Parallel)         │
│ │  ⏳ Finding Q2 data...            │
│ │  ✅ Q2: $52.1M found              │
│ │                                    │
│ ├─ Analysis Agent                  │
│ │  ⏳ Calculating growth...         │
│ │  ✅ Growth: +15.3% QoQ            │
│ │                                    │
│ └─ Visualization Agent             │
│    ✅ Chart generated               │
└─────────────────────────────────────┘
```

---

## Technical Architecture

### Backend: Server-Sent Events (SSE)

#### Why SSE?

- ✅ **Real-time**: Server pushes updates to client
- ✅ **Simple**: Built into HTTP, no WebSocket complexity
- ✅ **Reconnection**: Automatic reconnect on disconnect
- ✅ **Browser support**: All modern browsers
- ✅ **Firewall friendly**: Uses standard HTTP

#### Implementation Pattern

**New endpoint**: `/api/upload-with-progress`

```python
from flask import Response
import json
import time

@app.route('/api/upload-with-progress', methods=['POST'])
def upload_with_progress():
    """Upload document with real-time progress updates via SSE."""

    def generate_progress():
        """Generator function that yields progress events."""
        try:
            # Get file from request
            file = request.files['file']
            filename = file.filename

            # Event 1: Upload started
            yield f"data: {json.dumps({
                'stage': 'upload',
                'status': 'started',
                'message': f'📤 Uploading {filename}...',
                'progress': 10
            })}\n\n"

            # Event 2: Validation
            yield f"data: {json.dumps({
                'stage': 'validation',
                'status': 'started',
                'message': '🔍 Validating with GateKeeper...',
                'progress': 20
            })}\n\n"

            # Call GateKeeper with progress callback
            validation_result = validate_with_gatekeeper(file)

            # Event 3: Validation result
            if validation_result['decision'] == 'APPROVED':
                yield f"data: {json.dumps({
                    'stage': 'validation',
                    'status': 'complete',
                    'message': '✅ Document approved - No copyright issues',
                    'progress': 40,
                    'details': validation_result['reasoning']
                })}\n\n"
            else:
                yield f"data: {json.dumps({
                    'stage': 'validation',
                    'status': 'rejected',
                    'message': f'❌ Document rejected: {validation_result["reasoning"]}',
                    'progress': 100
                })}\n\n"
                return

            # Event 4: Saving to HANA
            yield f"data: {json.dumps({
                'stage': 'storage',
                'status': 'started',
                'message': '💾 Saving to document library...',
                'progress': 50
            })}\n\n"

            doc_id = save_to_hana(file)

            yield f"data: {json.dumps({
                'stage': 'storage',
                'status': 'complete',
                'message': '✅ Saved to library',
                'progress': 60,
                'doc_id': doc_id
            })}\n\n"

            # Event 5: Embedding generation
            yield f"data: {json.dumps({
                'stage': 'embeddings',
                'status': 'started',
                'message': '🧠 Generating embeddings...',
                'progress': 70
            })}\n\n"

            # Process embeddings (this takes time)
            embedding_result = generate_embeddings(doc_id)

            yield f"data: {json.dumps({
                'stage': 'embeddings',
                'status': 'complete',
                'message': '✅ Embeddings created',
                'progress': 90,
                'chunk_count': embedding_result['chunks']
            })}\n\n"

            # Event 6: Complete
            yield f"data: {json.dumps({
                'stage': 'complete',
                'status': 'complete',
                'message': '✨ Document processing complete!',
                'progress': 100,
                'doc_id': doc_id
            })}\n\n"

        except Exception as e:
            # Event: Error
            yield f"data: {json.dumps({
                'stage': 'error',
                'status': 'error',
                'message': f'❌ Error: {str(e)}',
                'progress': 100
            })}\n\n"

    return Response(
        generate_progress(),
        mimetype='text/event-stream',
        headers={
            'Cache-Control': 'no-cache',
            'X-Accel-Buffering': 'no'  # Disable nginx buffering
        }
    )
```

### Frontend: EventSource API

#### Implementation in DocumentLibrary.controller.js

```javascript
onUploadWithProgress: function(oFile) {
    var that = this;
    var formData = new FormData();
    formData.append('file', oFile);
    formData.append('storage_type', 'create_embeddings');

    // Create progress dialog
    if (!this._progressDialog) {
        this._progressDialog = new sap.m.Dialog({
            title: "Document Upload Progress",
            type: "Message",
            content: [
                new sap.m.VBox({
                    items: [
                        new sap.m.ProgressIndicator({
                            id: "uploadProgress",
                            percentValue: 0,
                            displayValue: "0%",
                            showValue: true,
                            width: "100%"
                        }),
                        new sap.m.List({
                            id: "progressMessageList",
                            items: []
                        })
                    ]
                })
            ],
            endButton: new sap.m.Button({
                text: "Close",
                enabled: false,  // Disabled until complete
                press: function() {
                    that._progressDialog.close();
                }
            })
        });
    }

    this._progressDialog.open();

    // Use fetch to upload file first
    fetch('/api/upload-file', {
        method: 'POST',
        body: formData,
        credentials: 'include'
    })
    .then(function(response) {
        return response.json();
    })
    .then(function(data) {
        if (data.upload_id) {
            // Now connect to SSE for progress updates
            that._connectToProgressStream(data.upload_id);
        }
    })
    .catch(function(error) {
        that.showErrorMessage("Upload failed: " + error.message);
        that._progressDialog.close();
    });
},

_connectToProgressStream: function(uploadId) {
    var that = this;
    var eventSource = new EventSource('/api/upload-progress/' + uploadId);

    eventSource.onmessage = function(event) {
        var data = JSON.parse(event.data);

        // Update progress bar
        sap.ui.getCore().byId("uploadProgress").setPercentValue(data.progress);
        sap.ui.getCore().byId("uploadProgress").setDisplayValue(data.progress + "%");

        // Add message to list
        var messageList = sap.ui.getCore().byId("progressMessageList");
        var statusIcon = that._getStatusIcon(data.status);

        messageList.addItem(new sap.m.StandardListItem({
            title: data.message,
            icon: statusIcon,
            info: new Date().toLocaleTimeString(),
            type: "Inactive"
        }));

        // Scroll to bottom
        messageList.scrollToIndex(messageList.getItems().length - 1);

        // Enable close button when complete
        if (data.stage === 'complete' || data.stage === 'error') {
            that._progressDialog.getEndButton().setEnabled(true);
            eventSource.close();

            // Refresh document list
            setTimeout(function() {
                that.loadDocuments();
            }, 1000);
        }
    };

    eventSource.onerror = function(error) {
        console.error("SSE Error:", error);
        that.showErrorMessage("Connection lost. Please refresh.");
        eventSource.close();
        that._progressDialog.getEndButton().setEnabled(true);
    };
},

_getStatusIcon: function(status) {
    switch(status) {
        case 'complete':
            return 'sap-icon://sys-enter-2';  // Green checkmark
        case 'started':
            return 'sap-icon://pending';       // Orange clock
        case 'error':
        case 'rejected':
            return 'sap-icon://error';         // Red X
        default:
            return 'sap-icon://sys-help';
    }
}
```

---

## Progress Stages Definition

### Document Upload Stages

| Stage      | Status   | Message                          | Progress % | Duration |
| ---------- | -------- | -------------------------------- | ---------- | -------- |
| upload     | started  | 📤 Uploading {filename}...       | 10%        | <1s      |
| validation | started  | 🔍 Validating with GateKeeper... | 20%        | 1s       |
| validation | complete | ✅ Document approved             | 40%        | -        |
| storage    | started  | 💾 Saving to library...          | 50%        | 1s       |
| storage    | complete | ✅ Saved to library              | 60%        | -        |
| embeddings | started  | 🧠 Generating embeddings...      | 70%        | 3-5s     |
| embeddings | complete | ✅ Embeddings created            | 90%        | -        |
| complete   | complete | ✨ Processing complete!          | 100%       | -        |

### Chat Query Stages

| Agent        | Action     | Message                  | Icon |
| ------------ | ---------- | ------------------------ | ---- |
| Orchestrator | Received   | Query received           | 🎯   |
| GateKeeper   | Validating | Checking document access | 🔍   |
| Search       | Searching  | Searching knowledge base | 🔎   |
| Analysis     | Analyzing  | Analyzing data           | 📊   |
| Response     | Generating | Preparing response       | 💬   |
| Complete     | Done       | Response ready           | ✨   |

---

## UI/UX Design Specifications

### Progress Dialog Layout

```
┌─────────────────────────────────────────────┐
│ Document Upload Progress                    │
├─────────────────────────────────────────────┤
│                                              │
│ [████████████░░░░░░] 70%                   │
│                                              │
│ ┌─────────────────────────────────────────┐│
│ │ ✅ File uploaded                        ││
│ │    16:45:53                              ││
│ │                                          ││
│ │ ✅ Document approved                    ││
│ │    16:45:54                              ││
│ │                                          ││
│ │ ✅ Saved to library                     ││
│ │    16:45:54                              ││
│ │                                          ││
│ │ ⏳ Generating embeddings...             ││
│ │    16:45:55                              ││
│ └─────────────────────────────────────────┘│
│                                              │
│                               [Close (disabled)]│
└─────────────────────────────────────────────┘
```

### Chat Agent Timeline

```
┌─────────────────────────────────────────────┐
│ Your question: "What's the Q1 revenue?"     │
├─────────────────────────────────────────────┤
│ 🤖 Agents are working on your request...    │
│                                              │
│ 🎯 Orchestrator                             │
│   └─ Received query                         │
│                                              │
│ 🔍 Search Agent                             │
│   └─ Found 5 relevant sections              │
│                                              │
│ 📊 Analysis Agent                           │
│   └─ Analyzing financial data...            │
│                                              │
│ [Response will appear here]                 │
└─────────────────────────────────────────────┘
```

---

## Implementation Phases

### Phase 1: Document Upload Progress (Week 1)

**Scope**: Basic progress for file upload in Document Library

**Backend Tasks**:

- [ ] Create `/api/upload-with-progress` SSE endpoint
- [ ] Modify `capability_router.py` to send progress events
- [ ] Add progress stages for: upload, validation, storage, embeddings
- [ ] Test SSE streaming with multiple concurrent uploads

**Frontend Tasks**:

- [ ] Create progress dialog component
- [ ] Implement EventSource connection
- [ ] Add progress bar and message list
- [ ] Handle completion and error states
- [ ] Add reconnection logic

**Deliverable**: Users see real-time progress when uploading documents

---

### Phase 2: Chat Query Progress (Week 2)

**Scope**: Show agent activity during chat queries

**Backend Tasks**:

- [ ] Create `/api/chat-progress/{session_id}` SSE endpoint
- [ ] Modify agent orchestrator to emit events
- [ ] Track agent invocations and results
- [ ] Stream agent thinking/reasoning

**Frontend Tasks**:

- [ ] Add agent activity timeline to chat
- [ ] Show which agents are active
- [ ] Display agent responses inline
- [ ] Animate agent transitions

**Deliverable**: Users see which agents are working on their queries

---

### Phase 3: Advanced Features (Week 3)

**Scope**: Enhanced UX and multi-agent visualization

**Features**:

- [ ] Parallel agent execution visualization
- [ ] Agent dependency graph
- [ ] Time tracking per agent
- [ ] Performance metrics
- [ ] Historical activity log

**Deliverable**: Full transparency into multi-agent orchestration

---

## Success Metrics

### User Experience

- ✅ **Reduced perceived wait time** - Users feel engaged, not blocked
- ✅ **Increased trust** - Users see what's happening
- ✅ **Better error understanding** - Clear failure points
- ✅ **Educational** - Users learn about agents

### Technical

- ✅ **<100ms latency** for progress updates
- ✅ **<1% SSE connection failures**
- ✅ **Zero impact on processing time**
- ✅ **Graceful degradation** if SSE not supported

---

## Fallback Strategy

If SSE fails or isn't supported:

1. **Polling fallback**: Poll `/api/status/{upload_id}` every 500ms
2. **Silent mode**: Just show "Processing..." (current behavior)
3. **Log warning**: Track SSE failures for monitoring

---

## Security Considerations

1. **Authentication**: SSE endpoints require same auth as API
2. **Session isolation**: Each upload_id is unique and session-bound
3. **Rate limiting**: Limit SSE connections per user
4. **Timeout**: Close SSE connections after 5 minutes
5. **XSS prevention**: Sanitize all progress messages

---

## Next Steps

Would you like me to:

1. **Start with Phase 1** - Implement document upload progress?
2. **Create a prototype** - Quick POC to visualize?
3. **Refine the design** - Adjust based on your feedback?

This design gives users full visibility into the agent workflow while maintaining performance and reliability!
