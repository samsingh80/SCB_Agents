# Agent-Based Document Processing Integration Guide

## Overview

This guide explains how to integrate the intelligent Document Processing Agent system into your EarningsAI application. The system makes autonomous decisions about document processing workflows.

## What We've Built

### 1. Agent Components

**Location**: `earningsai-backend/agents/`

- **`document_processing_agent.py`**: Makes intelligent decisions about:
  - Dublin Core metadata validation (should we validate this document?)
  - Chunking strategy (500, 1000, or 1500 tokens based on document type)
  - Document categorization (transcript vs non-transcript vs excel)

- **`embedding_agent.py`**: Handles:
  - Document chunking with configurable strategies
  - Embedding generation via OpenAI API
  - Storage in appropriate HANA vector tables

- **`document_orchestrator.py`**: Coordinates the complete workflow:
  - Upload → Agent Decision → Dublin Core (if needed) → Store File → Generate Embeddings

### 2. Database Tables

**Location**: `database/agent_tables_schema.sql`

Four new tables for agent learning and tracking:
- `AGENT_USER_PREFERENCES`: Stores learned user preferences
- `AGENT_DECISIONS_LOG`: Logs all agent decisions for learning
- `AGENT_PERFORMANCE_METRICS`: Tracks agent performance
- `AGENT_USER_FEEDBACK`: Collects user feedback on decisions
- `DOCUMENT_PROCESSING_STATUS`: Tracks document processing stages

## Integration Steps

### Step 1: Create Database Tables

Execute the SQL script to create required tables:

```bash
# Connect to your HANA database and execute:
cd /Users/i550094/agents/scb_pa_final/SCB_Agents
# Execute database/agent_tables_schema.sql
```

**SQL Execution**:
```sql
-- Run this in HANA Studio or via hdbcli:
-- File: database/agent_tables_schema.sql
```

Verify tables created:
```sql
SELECT TABLE_NAME FROM SYS.TABLES
WHERE SCHEMA_NAME = 'EARNINGSAI_ECOSYSTEM'
AND TABLE_NAME LIKE 'AGENT_%';
```

### Step 2: Configure OpenAI Client

Add OpenAI configuration to your environment:

**File**: `earningsai-backend/.env`

```bash
# Add OpenAI API key for embeddings
OPENAI_API_KEY=your_openai_api_key_here
```

**File**: `earningsai-backend/server.py` (add near top)

```python
# Add OpenAI client initialization
from openai import OpenAI

# Initialize OpenAI client for embeddings
openai_client = None
if os.getenv('OPENAI_API_KEY'):
    openai_client = OpenAI(api_key=os.getenv('OPENAI_API_KEY'))
    logger.info("OpenAI client initialized for embeddings")
else:
    logger.warning("OpenAI API key not found - embedding generation will not work")
```

### Step 3: Integrate Text Extraction

The orchestrator needs a text extraction function. You have two options:

**Option A: Use Existing SimpleDocumentProcessor**

Modify `document_orchestrator.py` line 247 (`_extract_text_placeholder` function):

```python
def _extract_text_placeholder(self, file_content: bytes, file_type: str) -> str:
    """Extract text using SimpleDocumentProcessor"""
    from content_scanner_orchestrator import SimpleDocumentProcessor
    import tempfile
    import os

    # Create temporary file
    with tempfile.NamedTemporaryFile(delete=False, suffix=f".{file_type}") as tmp_file:
        tmp_file.write(file_content)
        tmp_path = tmp_file.name

    try:
        processor = SimpleDocumentProcessor()
        result = processor.process(tmp_path)

        if result and 'text' in result:
            return result['text']
        else:
            raise ValueError("Failed to extract text from document")
    finally:
        # Clean up temp file
        if os.path.exists(tmp_path):
            os.remove(tmp_path)
```

**Option B: Use API-based extraction** (if you have a service)

```python
def _extract_text_placeholder(self, file_content: bytes, file_type: str) -> str:
    """Extract text via API"""
    response = requests.post(
        "https://your-text-extraction-service.com/extract",
        files={"file": file_content},
        data={"file_type": file_type}
    )
    return response.json()["text"]
```

### Step 4: Integrate with Upload Endpoint

**File**: `earningsai-backend/server.py`

Add orchestrator initialization (near top of file after imports):

```python
# Import agent modules
from agents.document_orchestrator import DocumentProcessingOrchestrator
from agents.document_processing_agent import DocumentProcessingAgent
from agents.embedding_agent import EmbeddingAgent

# Initialize orchestrator (after database and OpenAI client setup)
document_orchestrator = None

def initialize_document_orchestrator():
    """Initialize document processing orchestrator"""
    global document_orchestrator

    if not openai_client:
        logger.warning("OpenAI client not available - orchestrator will not be initialized")
        return

    # Get DB connection
    db_conn = get_db_connection()

    # Initialize orchestrator
    document_orchestrator = DocumentProcessingOrchestrator(
        db_connection=db_conn,
        openai_client=openai_client,
        blob_manager=blob_manager,
        dublin_core_validator=None  # TODO: Add your Dublin Core validator if available
    )
    logger.info("Document processing orchestrator initialized")

# Call initialization after app setup
initialize_document_orchestrator()
```

Modify the upload endpoint (around line 720):

```python
@app.route('/api/upload', methods=['POST'])
@require_auth
def upload_file():
    # ... existing code up to line 727 ...

    logger.info(f"File {filename} saved to HANA with doc_id={doc_id}")

    # === NEW: Trigger agent-based processing ===
    processing_result = None
    if document_orchestrator:
        try:
            logger.info(f"Starting agent-based processing for {filename}")

            # Get session ID from request or generate new
            session_id = request.form.get('session_id', str(uuid.uuid4()))

            # Process document with agents
            processing_result = document_orchestrator.process_uploaded_document(
                file_content=file_content,
                filename=filename,
                file_type=file_ext.lstrip('.'),
                file_size=file_size,
                user_id=user_id,
                session_id=session_id
            )

            logger.info(f"Agent processing completed for {filename}: {processing_result['status']}")

        except Exception as e:
            logger.error(f"Agent processing failed for {filename}: {str(e)}")
            # Don't fail the upload if processing fails
            processing_result = {
                "status": "error",
                "error": str(e)
            }

    # Prepare response
    response_data = {
        "success": True,
        "message": f"File '{filename}' uploaded successfully",
        "doc_id": doc_id,
        "filename": filename,
        "file_type": file_ext.lstrip('.'),
        "file_size": file_size,
        "file_category": 'image' if file_ext in IMAGE_EXTENSIONS else 'document',
        "status": "uploaded"
    }

    # Add agent processing results if available
    if processing_result:
        response_data["processing"] = {
            "status": processing_result.get("status"),
            "decisions": processing_result.get("decisions", []),
            "stages": processing_result.get("stages", {}),
            "error": processing_result.get("error")
        }

        # Update status based on processing result
        if processing_result.get("status") == "success":
            response_data["status"] = "complete"
            response_data["message"] = f"File '{filename}' uploaded and processed successfully"
        elif processing_result.get("status") == "error":
            response_data["status"] = "processing_error"
            response_data["message"] = f"File uploaded but processing failed: {processing_result.get('error')}"
    else:
        response_data["status"] = "processing_pending"
        response_data["message"] = f"File uploaded. Processing will begin shortly."

    logger.info(f"Upload successful: {filename} (doc_id={doc_id}, status={response_data['status']})")
    return jsonify(response_data), 200
```

### Step 5: Add Processing Status Endpoint

Add new endpoint to check processing status:

**File**: `earningsai-backend/server.py`

```python
@app.route('/api/documents/<doc_id>/processing-status', methods=['GET'])
@require_auth
def get_processing_status(doc_id):
    """Get document processing status"""
    try:
        if not document_orchestrator:
            return jsonify({
                "error": "Document orchestrator not initialized"
            }), 503

        status = document_orchestrator.get_processing_status(doc_id)

        if not status:
            return jsonify({
                "error": "No processing status found for this document"
            }), 404

        return jsonify(status), 200

    except Exception as e:
        logger.error(f"Error getting processing status for {doc_id}: {str(e)}")
        return jsonify({
            "error": "Failed to retrieve processing status"
        }), 500
```

### Step 6: Test the Integration

1. **Upload a document**:
   ```bash
   curl -X POST http://localhost:8080/api/upload \
     -H "Authorization: Bearer YOUR_JWT_TOKEN" \
     -F "file=@test_earnings_report.pdf"
   ```

2. **Check response**:
   ```json
   {
     "success": true,
     "doc_id": "abc-123-def",
     "filename": "test_earnings_report.pdf",
     "status": "complete",
     "processing": {
       "status": "success",
       "decisions": [
         {
           "type": "dublin_core_validation",
           "value": "yes",
           "reasoning": "Document appears to be a formal earnings report...",
           "confidence": 0.85
         },
         {
           "type": "chunking_strategy",
           "value": {"strategy": "medium_chunks", "chunk_size": 1000},
           "reasoning": "Standard document...",
           "confidence": 0.70
         }
       ],
       "stages": {
         "file_storage": {"status": "completed"},
         "embeddings": {
           "status": "completed",
           "chunks_generated": 45,
           "embeddings_stored": 45,
           "document_category": "non_transcript"
         }
       }
     }
   }
   ```

3. **Check database**:
   ```sql
   -- View agent decisions
   SELECT * FROM EARNINGSAI_ECOSYSTEM.AGENT_DECISIONS_LOG
   ORDER BY CREATED_DATE DESC LIMIT 10;

   -- View processing status
   SELECT * FROM EARNINGSAI_ECOSYSTEM.DOCUMENT_PROCESSING_STATUS
   WHERE DOC_ID = 'abc-123-def'
   ORDER BY CREATED_DATE;

   -- View embeddings
   SELECT COUNT(*), DOC_ID
   FROM EARNINGSAI_ECOSYSTEM.GENAI_EARNINGS_Q125_EMBEDDED_NON_TRANSCRIPTS
   GROUP BY DOC_ID;
   ```

## Agent Decision Examples

### Example 1: Formal Earnings Report (45 pages)

**Agent Decision - Dublin Core**:
- **Decision**: YES
- **Confidence**: 0.85
- **Reasoning**: "Document appears to be a formal earnings report. Dublin Core metadata will improve searchability and organization. Estimated complexity: medium."

**Agent Decision - Chunking**:
- **Strategy**: medium_chunks (1000 tokens)
- **Confidence**: 0.70
- **Reasoning**: "Standard document. Using medium chunks (1000 tokens) for balanced context preservation and search granularity."

### Example 2: Excel Financial Spreadsheet

**Agent Decision - Dublin Core**:
- **Decision**: NO
- **Confidence**: 0.70
- **Reasoning**: "Excel files have limited benefit from Dublin Core metadata. Direct processing will be more efficient."

**Agent Decision - Chunking**:
- **Strategy**: small_chunks (500 tokens)
- **Confidence**: 0.85
- **Reasoning**: "Excel file detected. Using small chunks (500 tokens) to preserve table structure and cell relationships."

### Example 3: Earnings Call Transcript

**Agent Decision - Dublin Core**:
- **Decision**: YES
- **Confidence**: 0.85
- **Reasoning**: "Document appears to be a formal transcript. Dublin Core metadata will improve searchability and organization. Estimated complexity: high."

**Agent Decision - Chunking**:
- **Strategy**: large_chunks (1500 tokens)
- **Confidence**: 0.80
- **Reasoning**: "Transcript detected. Using large chunks (1500 tokens) to maintain conversational context and speaker continuity."

## Workflow Diagram

```
User Uploads File (via /api/upload)
         ↓
  Save to HANA BLOB
         ↓
┌─────────────────────────────────┐
│ DocumentProcessingAgent.analyze │
│ - File type, size, name         │
│ - Estimate pages, complexity    │
└─────────────────────────────────┘
         ↓
┌─────────────────────────────────┐
│ Decision: Dublin Core Needed?   │
│ Confidence: 0.0 - 1.0           │
│ Log to AGENT_DECISIONS_LOG      │
└─────────────────────────────────┘
         ↓
    YES ─┼─ NO
         │
    ┌────┴────┐
    │ Dublin  │   (Skip)
    │  Core   │
    │Validate │
    └────┬────┘
         │
         ↓
┌─────────────────────────────────┐
│ Decision: Chunking Strategy?    │
│ - small (500)                   │
│ - medium (1000)                 │
│ - large (1500)                  │
└─────────────────────────────────┘
         ↓
┌─────────────────────────────────┐
│ EmbeddingAgent.process          │
│ 1. Extract text                 │
│ 2. Chunk document               │
│ 3. Generate embeddings (OpenAI) │
│ 4. Store in HANA vector table   │
└─────────────────────────────────┘
         ↓
   Update Status: "complete"
         ↓
   Return Response to User
```

## Future Enhancements

### Phase B: Preference Learning (Optional)

Once basic workflow is stable, you can enable preference learning:

1. **Collect User Feedback**:
   - Add thumbs up/down UI for agent decisions
   - Store feedback in `AGENT_USER_FEEDBACK` table

2. **Learn Preferences**:
   - Agent checks `AGENT_USER_PREFERENCES` before making decisions
   - Auto-applies preferences with confidence >= 0.75
   - Updates preferences based on user feedback

3. **LangGraph Integration**:
   - Add full LangGraph orchestration
   - Multi-agent coordination
   - Real-time WebSocket updates

## Troubleshooting

### Issue 1: "OpenAI client not configured"

**Solution**: Add `OPENAI_API_KEY` to `.env` file

### Issue 2: "Table does not exist"

**Solution**: Execute `database/agent_tables_schema.sql` in HANA

### Issue 3: "Text extraction failed"

**Solution**: Implement `_extract_text_placeholder` function using your SimpleDocumentProcessor

### Issue 4: Embeddings not stored

**Check**:
```sql
SELECT TABLE_NAME, COUNT(*)
FROM SYS.TABLES
WHERE SCHEMA_NAME = 'EARNINGSAI_ECOSYSTEM'
AND TABLE_NAME LIKE '%EMBEDDED%'
GROUP BY TABLE_NAME;
```

Verify vector tables exist and have correct schema (REAL_VECTOR column).

## Summary

You now have:
- ✅ Intelligent agent that makes decisions about document processing
- ✅ Autonomous Dublin Core validation decisions
- ✅ Adaptive chunking strategies based on document type
- ✅ Complete embedding generation and storage pipeline
- ✅ Database tables for decision logging and learning
- ✅ Integration-ready orchestrator

**Next Steps**:
1. Create database tables
2. Configure OpenAI API key
3. Integrate text extraction
4. Test with sample documents
5. Monitor agent decisions in database
6. (Optional) Add preference learning UI

---

**Questions?** Check the agent code comments or review decision logs in `AGENT_DECISIONS_LOG` table.
