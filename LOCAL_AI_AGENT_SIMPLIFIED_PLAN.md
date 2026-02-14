# Local AI Agent - Simplified Implementation Plan

**Date**: January 12, 2026  
**Key Insight**: Use existing tables with metadata flags - NO new tables needed!

## Why This Works

### Vector Dimension Flexibility

HANA's REAL_VECTOR columns can store **variable-length vectors**:

- AI Core embeddings: 3072 dimensions
- Ollama embeddings: 768 dimensions
- **Same table, different metadata flag**

### Metadata-Based Differentiation

```json
{
  "source_file": "report.pdf",
  "embedding_provider": "ollama", // NEW: "aicore" or "ollama"
  "embedding_model": "nomic-embed-text", // NEW: track which model
  "embedding_dimensions": 768, // NEW: for search filtering
  "copyright_protected": true, // NEW: flag for local AI docs
  "user_consent_id": "uuid", // NEW: link to consent
  "processing_agent": "local-ai-agent" // NEW: which agent processed
}
```

## Simplified Architecture

### Use Existing Tables

```
GENAI_EARNINGS_Q125_EMBEDDED_TRANSCRIPTS
GENAI_EARNINGS_Q125_EMBEDDED_NON_TRANSCRIPTS
GENAI_EARNINGS_Q125_EMBEDDED_EXCEL_NON_TRANSCRIPTS
```

**Add metadata fields only** - NO schema changes needed!

### Search Strategy

```python
# Normal search (AI Core, 3072 dim)
WHERE JSON_VALUE(CHUNK_METADATA, '$.embedding_provider') = 'aicore'

# Local AI search (Ollama, 768 dim)
WHERE JSON_VALUE(CHUNK_METADATA, '$.embedding_provider') = 'ollama'
AND JSON_VALUE(CHUNK_METADATA, '$.copyright_protected') = 'true'
```

### Consent Tracking

**Option 1**: Use A2A task metadata (simplest)

- Store consent in task['user_info']['local_ai_consent']
- No new table needed

**Option 2**: Add simple consent table (if audit trail required)

```sql
CREATE TABLE EARNINGSAI_ECOSYSTEM.USER_CONSENT_LOG (
    CONSENT_ID NVARCHAR(36) PRIMARY KEY,
    USER_ID NVARCHAR(200),
    FILE_NAME NVARCHAR(500),
    CONSENT_TYPE NVARCHAR(50),  -- 'local_ai_processing'
    CONSENT_GIVEN BOOLEAN,
    TIMESTAMP TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    TASK_ID NVARCHAR(36)
);
```

## Implementation (2 Sprints Instead of 4!)

### Sprint 1: Local AI Agent Core (Week 1)

#### 1. Create Agent Structure

```
earningsai-backend/agents/local_ai/
├── __init__.py
├── local_ai_agent.py           # Main agent
├── ollama_processor.py         # Use existing ollama_client
├── agent_card.json
└── server.py                   # A2A endpoint
```

#### 2. Local AI Agent Implementation

```python
# local_ai_agent.py
from ollama_client import get_ollama_client
from embedding_storer import store_embeddings  # Reuse existing!

class LocalAIAgent:
    def process_document(self, file_content, filename, copyright_info,
                         user_consent, task_id):
        """Process copyright-protected document with Ollama"""

        # 1. Get Ollama client
        ollama = get_ollama_client()

        # 2. Extract text (reuse existing processors)
        if filename.endswith('.pdf'):
            from pdf_processor import extract_text_from_pdf
            text = extract_text_from_pdf(file_content)

        # 3. Generate embeddings with Ollama
        embedding = ollama.embed_text(text, model="nomic-embed-text")

        # 4. Enhanced metadata (KEY CHANGE)
        metadata = {
            "source_file": filename,
            "embedding_provider": "ollama",  # NEW
            "embedding_model": "nomic-embed-text",  # NEW
            "embedding_dimensions": 768,  # NEW
            "copyright_protected": True,  # NEW
            "user_consent_id": user_consent.get('consent_id'),  # NEW
            "processing_agent": "local-ai-agent",  # NEW
            "copyright_info": copyright_info,  # NEW
            "content_hash": compute_hash(file_content),
            "page": 0
        }

        # 5. Store in EXISTING table with enhanced metadata
        table_name = "GENAI_EARNINGS_Q125_EMBEDDED_NON_TRANSCRIPTS"
        store_embeddings(vector_store, [text], [embedding], [metadata])

        return {"status": "success", "chunks_stored": 1}

    def search_local(self, query, top_k=5):
        """Search only in Ollama-processed documents"""
        ollama = get_ollama_client()

        # 1. Generate query embedding with Ollama
        query_embedding = ollama.embed_text(query)

        # 2. Search with provider filter
        results = vector_store.similarity_search_by_vector(
            query_embedding,
            k=top_k,
            filter={
                "embedding_provider": "ollama",
                "copyright_protected": True
            }
        )

        return results
```

### Sprint 2: Integration & UI (Week 2)

#### 1. Update Gatekeeper Decision

```python
# gatekeeper_agent.py - decision_engine.py
def make_decision(self, metadata):
    if self._detect_copyright(metadata):
        return {
            "approved": False,
            "reason": "copyright",
            "copyright_details": {
                "detected_source": "Third-party content",
                "confidence": 0.85
            },
            "requires_user_consent": True,  # NEW
            "local_ai_available": True  # NEW
        }
```

#### 2. Update server.py - Add Consent Flow

```python
# server.py
def upload_progress_generator(...):
    # ... existing gatekeeper check ...

    if not gatekeeper_result['approved']:
        if gatekeeper_result.get('requires_user_consent'):
            # Send consent request to UI
            yield json.dumps({
                "type": "consent_required",
                "stage": "gatekeeper_rejection",
                "copyright_info": gatekeeper_result['copyright_details'],
                "message": "This document contains copyright-protected content. "
                          "Would you like to process it using Local AI?"
            }) + '\n'

            # Wait for user response (via separate endpoint)
            consent = wait_for_user_consent(task_id, timeout=300)

            if consent['approved']:
                # Route to Local AI Agent
                yield json.dumps({
                    "type": "progress",
                    "stage": "local_ai_processing",
                    "message": "Processing with Local AI (Ollama)..."
                }) + '\n'

                local_ai_result = route_to_capability(
                    'local-ai-agent',
                    'process_document',
                    {
                        'file_content': file_content,
                        'filename': filename,
                        'copyright_info': gatekeeper_result['copyright_details'],
                        'user_consent': consent,
                        'task_id': task_id
                    }
                )
            else:
                yield json.dumps({
                    "type": "error",
                    "message": "Upload cancelled by user"
                }) + '\n'
```

#### 3. Add Consent Endpoint

```python
# server.py
@app.route('/api/upload/consent/<task_id>', methods=['POST'])
def handle_consent(task_id):
    """Handle user consent response"""
    consent_data = request.json

    # Store consent in task metadata
    task = get_task(task_id)
    task['user_consent'] = {
        'consent_id': str(uuid.uuid4()),
        'approved': consent_data['approved'],
        'timestamp': datetime.now().isoformat()
    }
    update_task(task_id, task)

    # Optional: Log to consent table for audit
    if ENABLE_CONSENT_AUDIT_LOG:
        log_consent(task_id, consent_data)

    return jsonify({"status": "recorded"})
```

#### 4. UI Consent Dialog

```javascript
// Chat.controller.js
_onProgressUpdate: function(progressData) {
    if (progressData.type === "consent_required") {
        this._showConsentDialog(progressData);
    }
},

_showConsentDialog: function(data) {
    const dialog = new sap.m.Dialog({
        title: "Copyright Protected Content Detected",
        type: "Message",
        state: "Warning",
        content: [
            new sap.m.Text({
                text: data.message +
"\n\nDetected: " + data.copyright_info.detected_source
            }),
            new sap.m.Text({
                text: "\n\nLocal AI processing keeps your data secure and " +
                      "on-premise using Ollama models."
            }).addStyleClass("sapUiTinyMarginTop")
        ],
        beginButton: new sap.m.Button({
            text: "Use Local AI",
            type: "Emphasized",
            icon: "sap-icon/shield",
            press: () => {
                this._sendConsentResponse(true);
                dialog.close();
            }
        }),
        endButton: new sap.m.Button({
            text: "Cancel Upload",
            press: () => {
                this._sendConsentResponse(false);
                dialog.close();
                this._resetUpload();
            }
        })
    });
    dialog.open();
},

_sendConsentResponse: function(approved) {
    const taskId = this._currentTaskId;

    fetch(`/api/upload/consent/${taskId}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ approved: approved })
    });
}
```

#### 5. Search Updates

```python
# query_processor.py
def search_documents(query, include_local_ai=True, user_id=None):
    """Search across both AI Core and Local AI documents"""

    results = []

    # Search AI Core documents (3072 dim)
    aicore_results = search_with_aicore(query)
    results.extend(aicore_results)

    # Search Local AI documents (768 dim) if enabled
    if include_local_ai:
        local_ai_results = search_with_ollama(query, user_id)
        results.extend(local_ai_results)

    # Mark sources in results
    for result in results:
        result['source_type'] = result.metadata.get('embedding_provider', 'aicore')
        result['is_local_ai'] = result.metadata.get('copyright_protected', False)

    return results
```

## Database Changes: NONE!

**Just enhanced metadata in existing tables:**

- `embedding_provider`: "aicore" or "ollama"
- `embedding_model`: Model name
- `embedding_dimensions`: 3072 or 768
- `copyright_protected`: true/false
- `user_consent_id`: UUID
- `processing_agent`: Agent ID

## Configuration

```python
# env_config.py (additions)
LOCAL_AI_ENABLED = os.getenv('LOCAL_AI_ENABLED', 'true')
ENABLE_CONSENT_AUDIT_LOG = os.getenv('ENABLE_CONSENT_AUDIT_LOG', 'false')
LOCAL_AI_CONSENT_TIMEOUT = int(os.getenv('LOCAL_AI_CONSENT_TIMEOUT', '300'))
```

## Agent Card

```json
{
  "id": "local-ai-agent",
  "name": "Local AI Agent",
  "version": "1.0.0",
  "description": "Processes copyright-protected documents using Ollama",
  "capabilities": [
    {
      "name": "process_document",
      "description": "Process document with Ollama embeddings",
      "parameters": {
        "file_content": "string",
        "filename": "string",
        "copyright_info": "object",
        "user_consent": "object",
        "task_id": "string"
      }
    },
    {
      "name": "search_local",
      "description": "Search Ollama-processed documents",
      "parameters": {
        "query": "string",
        "top_k": "integer"
      }
    }
  ]
}
```

## Benefits of Simplified Approach

### 1. No Schema Changes ✅

- Use existing tables
- Just enhanced metadata
- No migration needed

### 2. Unified Search ✅

- Search across both providers
- Filter by metadata
- Single codebase

### 3. Faster Implementation ✅

- 2 sprints instead of 4
- Reuse existing infrastructure
- Less testing surface

### 4. Data Consistency ✅

- All documents in same tables
- Consistent metadata structure
- Easier backup/restore

### 5. Flexible Scaling ✅

- Easy to add more providers
- Metadata-driven routing
- No table proliferation

## Timeline

**Sprint 1** (Week 1):

- Day 1-2: Local AI Agent core
- Day 3-4: Gatekeeper integration
- Day 5: Testing

**Sprint 2** (Week 2):

- Day 1-2: Server.py consent flow
- Day 3-4: UI consent dialog
- Day 5: End-to-end testing

## Testing Checklist

- [ ] Upload copyright-protected document
- [ ] Receive consent dialog
- [ ] Approve → processes with Ollama
- [ ] Embeddings stored with correct metadata
- [ ] Search finds Local AI documents
- [ ] Search filters work correctly
- [ ] UI shows "Local AI" badge
- [ ] Reject consent → upload fails gracefully

## Success Criteria

1. ✅ Uses existing tables (no new tables)
2. ✅ Metadata-based differentiation
3. ✅ User consent workflow
4. ✅ Search across both providers
5. ✅ Clear UI indication
6. ✅ 2-week implementation

---

**Status**: Ready for Implementation  
**Estimated Effort**: 2 sprints (2 weeks)  
**Advantage**: No database changes, faster delivery, simpler maintenance
