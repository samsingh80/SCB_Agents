# Local AI Agent Implementation Plan

**Date**: January 12, 2026  
**Purpose**: Process copyright-restricted documents using on-premise Ollama models  
**Trigger**: Gatekeeper agent rejects document due to copyright violations

## Workflow Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                   User Uploads Document                          │
└────────────────────────┬────────────────────────────────────────┘
                         │
                         ▼
           ┌─────────────────────────────┐
           │   Gatekeeper Agent          │
           │   (Copyright Check)         │
           └─────────────┬───────────────┘
                         │
          ┌──────────────┴──────────────┐
          │                             │
    ✅ APPROVED                    ❌ REJECTED
          │                        (Copyright)
          ▼                             │
┌──────────────────────┐                 │
│  Normal Processing   │                 │
│  (AI Core Embeddings)│                 │
└──────────────────────┘                 │
                                         ▼
                         ┌────────────────────────────────┐
                         │  User Consent Dialog           │
                         │  "Use Local AI for processing?"│
                         └─────────────┬──────────────────┘
                                       │
                         ┌─────────────┴─────────────┐
                         │                           │
                    ✅ YES                       ❌ NO
                         │                           │
                         ▼                           ▼
          ┌──────────────────────────┐    ┌──────────────────┐
          │  Local AI Agent          │    │  Upload Rejected │
          │  (Ollama Processing)     │    │  Return Error    │
          │  - nomic-embed-text      │    └──────────────────┘
          │  - llama3.1              │
          │  - Local vector store    │
          └──────────────────────────┘
```

## Architecture Design

### 1. Local AI Agent (New A2A Agent)

**Location**: `earningsai-backend/agents/local_ai/`

**Capabilities**:

- `process_document` - Process document with Ollama embeddings
- `search_local` - Search in local Ollama vector store
- `chat_local` - Chat using llama3.1 LLM

**Features**:

- Separate vector store for Ollama embeddings (768 dimensions)
- Privacy-focused: Data stays in AI Core (on-premise equivalent)
- User consent tracking
- Isolated processing pipeline

### 2. Integration Points

#### A. Gatekeeper Agent Updates

- Add response option for copyright rejection
- Include "use_local_ai" option in decision
- Track user consent in A2A task metadata

#### B. Server.py Updates

- Handle user consent flow
- Route to Local AI agent on approval
- Update progress streaming for user consent dialog

#### C. UI Updates (Chat.controller.js)

- Show consent dialog when copyright rejected
- Display "Local AI" badge for processed documents
- Separate search for local AI documents

### 3. Database Schema

**New Tables**:

```sql
-- Ollama embeddings table (768 dimensions)
CREATE TABLE EARNINGSAI_ECOSYSTEM.LOCAL_AI_EMBEDDINGS (
    CHUNK_ID NVARCHAR(36) PRIMARY KEY,
    CHUNK_TEXT NCLOB,
    EMBEDDING REAL_VECTOR(768),  -- nomic-embed-text dimension
    CHUNK_METADATA NVARCHAR(5000),
    SOURCE_FILE NVARCHAR(500),
    PROCESSING_DATE TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    USER_CONSENT_ID NVARCHAR(36),  -- Link to consent record
    COPYRIGHT_INFO NVARCHAR(5000)  -- Store copyright metadata
);

-- User consent tracking
CREATE TABLE EARNINGSAI_ECOSYSTEM.LOCAL_AI_CONSENT (
    CONSENT_ID NVARCHAR(36) PRIMARY KEY,
    USER_ID NVARCHAR(200),
    FILE_NAME NVARCHAR(500),
    COPYRIGHT_REASON NVARCHAR(5000),
    CONSENT_GIVEN BOOLEAN,
    CONSENT_TIMESTAMP TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    TASK_ID NVARCHAR(36)
);
```

### 4. Agent Card Definition

```json
{
  "id": "local-ai-agent",
  "name": "Local AI Agent",
  "version": "1.0.0",
  "description": "Processes copyright-restricted documents using on-premise Ollama models",
  "capabilities": [
    {
      "name": "process_document",
      "description": "Process document with Ollama embeddings (nomic-embed-text)",
      "parameters": {
        "file_content": "string (base64)",
        "filename": "string",
        "copyright_info": "object",
        "user_consent": "boolean",
        "task_id": "string"
      }
    },
    {
      "name": "search_local",
      "description": "Search in local Ollama vector store",
      "parameters": {
        "query": "string",
        "top_k": "integer",
        "filter_by_user": "boolean"
      }
    },
    {
      "name": "chat_local",
      "description": "Chat using llama3.1 LLM for local documents",
      "parameters": {
        "messages": "array",
        "context_docs": "array",
        "temperature": "float"
      }
    }
  ],
  "triggers": {
    "on_copyright_rejection": {
      "source": "gatekeeper-agent",
      "condition": "decision.approved == false && decision.reason == 'copyright'"
    }
  },
  "privacy": {
    "data_residency": "on_premise",
    "compliance": ["GDPR", "copyright_safe"]
  }
}
```

## Implementation Steps

### Phase 1: Local AI Agent Core (Sprint 1)

1. **Create agent structure**

   ```
   earningsai-backend/agents/local_ai/
   ├── __init__.py
   ├── local_ai_agent.py
   ├── ollama_processor.py
   ├── consent_manager.py
   ├── agent_card.json
   ├── config.json
   └── server.py
   ```

2. **Implement document processing**

   - Extract text from document
   - Generate embeddings with nomic-embed-text
   - Store in LOCAL_AI_EMBEDDINGS table
   - Link to user consent record

3. **Create consent manager**
   - Track user consent decisions
   - Link consent to specific documents
   - Audit trail for compliance

### Phase 2: Gatekeeper Integration (Sprint 2)

1. **Update Gatekeeper decision output**

   ```python
   {
       "approved": False,
       "reason": "copyright",
       "copyright_details": {
           "detected_source": "Third-party report",
           "confidence": 0.85,
           "recommendation": "use_local_ai"
       },
       "requires_user_consent": True,
       "local_ai_available": True
   }
   ```

2. **Add consent workflow to capability_router**
   - Pause processing on copyright rejection
   - Send consent request to UI
   - Resume with Local AI on approval

### Phase 3: User Consent Flow (Sprint 3)

1. **Update server.py progress streaming**

   ```python
   def handle_copyright_rejection(task_id, copyright_info):
       # Send consent request to UI
       yield {
           "type": "consent_required",
           "stage": "gatekeeper_rejection",
           "copyright_info": copyright_info,
           "options": {
               "use_local_ai": True,
               "reject_upload": True
           }
       }

       # Wait for user response
       consent = await wait_for_consent(task_id)

       if consent:
           # Route to Local AI Agent
           yield from process_with_local_ai(task_id, file_data)
   ```

2. **UI Consent Dialog (Chat.controller.js)**
   ```javascript
   _showConsentDialog: function(copyrightInfo) {
       const dialog = new Dialog({
           title: "Copyright Protected Content Detected",
           type: "Message",
           state: "Warning",
           content: new VBox({
               items: [
                   new Text({
                       text: "This document contains copyrighted material:\n" +
                             copyrightInfo.detected_source
                   }),
                   new Text({
                       text: "\nWould you like to process it using our secure " +
                             "Local AI system? Data will stay on-premise."
                   })
               ]
           }),
           beginButton: new Button({
               text: "Use Local AI",
               type: "Emphasized",
               press: () => {
                   this._handleConsentGiven(true);
                   dialog.close();
               }
           }),
           endButton: new Button({
               text: "Cancel Upload",
               press: () => {
                   this._handleConsentGiven(false);
                   dialog.close();
               }
           })
       });
       dialog.open();
   }
   ```

### Phase 4: Search & Query (Sprint 4)

1. **Separate search paths**

   - Normal search: AI Core embeddings (3072 dim)
   - Local AI search: Ollama embeddings (768 dim)
   - UI badge to indicate document source

2. **Hybrid chat**
   - Use llama3.1 for queries involving local AI documents
   - Use Claude 3.5 Sonnet for normal documents
   - Clear indication of which LLM is responding

## File Structure

```
earningsai-backend/agents/local_ai/
├── __init__.py                 # Package initialization
├── local_ai_agent.py          # Main agent implementation
├── ollama_processor.py        # Document processing with Ollama
├── consent_manager.py         # User consent tracking
├── vector_store.py            # Local AI vector store management
├── agent_card.json            # A2A agent registration
├── config.json                # Configuration
└── server.py                  # A2A server endpoint
```

## Configuration

```python
# config.json
{
    "agent_id": "local-ai-agent",
    "ollama_config": {
        "embedding_model": "nomic-embed-text",
        "embedding_dimensions": 768,
        "chat_model": "llama3.1",
        "deployment_url": "${OLLAMA_DEPLOYMENT_URL}"
    },
    "storage": {
        "table_name": "LOCAL_AI_EMBEDDINGS",
        "consent_table": "LOCAL_AI_CONSENT",
        "schema": "EARNINGSAI_ECOSYSTEM"
    },
    "consent": {
        "timeout_seconds": 300,
        "default_action": "reject",
        "require_explicit_approval": true
    }
}
```

## Security & Privacy

### Data Isolation

- Separate vector store for local AI documents
- No mixing with cloud-processed documents
- Clear user identification of data source

### Consent Management

- Explicit user consent required
- Consent tied to specific documents
- Audit trail maintained
- Consent can be revoked

### Compliance

- GDPR-compliant consent workflow
- Copyright-safe processing
- Data residency tracking
- User data portability

## Testing Strategy

### Unit Tests

- Ollama client integration
- Consent manager logic
- Vector store operations
- Agent capability routing

### Integration Tests

- End-to-end copyright rejection flow
- User consent workflow
- Document processing pipeline
- Search across both stores

### User Acceptance Tests

- Upload copyrighted document
- Receive consent dialog
- Approve local AI processing
- Search and query local documents
- Verify data isolation

## Success Criteria

1. ✅ Gatekeeper detects copyright violations
2. ✅ User receives clear consent dialog
3. ✅ Local AI processes document with Ollama
4. ✅ Embeddings stored in separate table (768 dim)
5. ✅ Search works for local AI documents
6. ✅ Chat uses llama3.1 for local documents
7. ✅ Clear UI indication of document source
8. ✅ Consent audit trail maintained

## Timeline

- **Sprint 1** (Week 1): Local AI Agent core + database schema
- **Sprint 2** (Week 2): Gatekeeper integration + consent manager
- **Sprint 3** (Week 3): UI consent flow + progress streaming
- **Sprint 4** (Week 4): Search & query integration + testing

## Next Steps

1. Create database tables (LOCAL_AI_EMBEDDINGS, LOCAL_AI_CONSENT)
2. Implement Local AI Agent core functionality
3. Update Gatekeeper agent decision structure
4. Implement consent workflow in server.py
5. Create UI consent dialog
6. Test end-to-end flow

---

**Status**: Ready for Implementation  
**Estimated Effort**: 4 sprints (4 weeks)  
**Dependencies**: Ollama client (✅ complete), Gatekeeper agent (✅ complete)
