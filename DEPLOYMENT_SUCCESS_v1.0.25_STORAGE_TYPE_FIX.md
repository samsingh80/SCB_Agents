# Deployment Success: v1.0.25 - Storage Type Implementation

**Date**: January 8, 2026, 12:30 PM IST
**Version**: 1.0.25
**Status**: ✅ DEPLOYED SUCCESSFULLY
**Deployment Time**: ~8 minutes (12:30:56 - 12:39:15 IST)

## Problem Fixed

**User Report**: "the original design as that if I select option 1, we store the file in just session and allow user to ask question on top of the file.. now whether I select option 1 or 2, its uploading the file and creating embedding"

### Original Design Intent

**Option 1 - Session Only (🟡)**:

- Quick analysis
- NO embeddings creation
- File available ONLY in current session
- Temporary storage for Q&A

**Option 2 - Permanent Storage (🟢)**:

- Create embeddings
- Store in HANA vector tables
- Searchable across all sessions

### The Bug

Both options were creating embeddings! The `storage_type` parameter was being sent by UI but ignored by backend.

## Root Cause Analysis

### 1. UI Sent storage_type Correctly ✅

```javascript
// Chat.controller.js line 389-392
var oFormData = new FormData();
oFormData.append("file", oFile);
oFormData.append("storage_type", storageType); // "session_only" or "create_embeddings"
oFormData.append("session_id", sessionId);
```

### 2. API Proxy Ignored storage_type ❌

```python
# api_proxy.py (v1.0.24 - BROKEN)
# PROBLEM: storage_type NOT extracted from request.form
# It was sent but never read!
```

### 3. Capability Router Had No Branching Logic ❌

```python
# capability_router.py (v1.0.24 - BROKEN)
# Always executed: save_to_hana() + create_embeddings()
# No conditional logic based on storage_type
```

## Solution Implemented

### Fix 1: API Proxy Now Extracts storage_type

**File**: `earningsai-backend/api_proxy.py`

```python
# ADDED: Extract storage_type and session_id from form data
storage_type = request.form.get('storage_type', 'create_embeddings')
session_id = request.form.get('session_id')

logger.info(f"  Storage Type: {storage_type}")
logger.info(f"  Session ID: {session_id}")

# ADDED: Pass to A2A request
a2a_request = {
    'capability': 'document_processing',
    'input': {
        'document_url': filename,
        'document_type': document_type,
        'document_content': file_content,
        'storage_type': storage_type,  # ← Now passed!
        'session_id': session_id,      # ← Now passed!
        'processing_options': {...}
    }
}
```

### Fix 2: Capability Router Now Branches on storage_type

**File**: `earningsai-backend/a2a/capability_router.py`

```python
def _handle_document_processing(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
    # ADDED: Extract storage_type
    storage_type = parameters.get('storage_type', 'create_embeddings')
    session_id = parameters.get('session_id')

    logger.info(f"  Storage Type: {storage_type}")

    # ADDED: Branch based on storage_type
    if storage_type == 'session_only':
        logger.info("  → Session-only upload (NO embeddings)")
        return self._handle_session_only_upload(
            parameters, document_url, document_type, session_id
        )
    else:
        logger.info("  → Permanent storage upload (WITH embeddings)")
        return self._handle_permanent_storage(
            parameters, document_url, document_type
        )
```

### Fix 3: New Session-Only Handler

**File**: `earningsai-backend/a2a/capability_router.py`

```python
def _handle_session_only_upload(self, parameters, document_url, document_type, session_id):
    """
    Handle session-only upload (Option 1)
    - No embeddings creation
    - Store file temporarily for session Q&A
    """
    # Decode base64 file content
    document_content_b64 = parameters.get('document_content')
    file_content = base64.b64decode(document_content_b64)

    # Store in temp location with session_id
    temp_dir = "/tmp/session_files"
    os.makedirs(temp_dir, exist_ok=True)

    temp_file_path = os.path.join(temp_dir, f"session_{session_id}_{filename}")
    with open(temp_file_path, 'wb') as f:
        f.write(file_content)

    # Return success WITHOUT creating embeddings
    return {
        'success': True,
        'session_id': session_id,
        'filename': filename,
        'storage_type': 'session_only',
        'temp_file_path': temp_file_path,
        'message': f'Document {filename} available for this session only (no embeddings created)',
        'processing_complete': True
    }
```

### Fix 4: Permanent Storage Handler (Refactored)

**File**: `earningsai-backend/a2a/capability_router.py`

```python
def _handle_permanent_storage(self, parameters, document_url, document_type):
    """
    Handle permanent storage upload (Option 2)
    - Save to HANA DOCUMENTS table
    - Create embeddings
    - Store in vector tables
    """
    # Initialize blob manager
    blob_manager = HanaBlobManager()

    # Save to HANA
    doc_id = blob_manager.save_file_to_hana(...)

    # Update status to processing
    blob_manager.update_document_status(doc_id, "processing")

    # Create temp file
    temp_file_path = blob_manager.create_temp_file(doc_id)

    # Process and create embeddings
    process_and_store_embeddings(
        directory_path=temp_dir,
        force_overwrite_files={basename},
        doc_id=doc_id
    )

    # Update status to complete
    blob_manager.update_document_status(doc_id, "complete")

    return {
        'success': True,
        'doc_id': doc_id,
        'storage_type': 'embedded',
        'message': f'Document {filename} processed successfully'
    }
```

## Expected Behavior After Fix

### Option 1 - Session Only (🟡)

```
User selects "1" or "session"
    ↓
storage_type = "session_only"
    ↓
_handle_session_only_upload()
    ↓
Store in /tmp/session_files/session_{session_id}_{filename}
    ↓
Return: storage_type='session_only'
    ↓
NO embeddings created ✅
NO HANA vector storage ✅
File available for Q&A in current session only ✅
```

**UI Display**:

```
✅ File uploaded successfully!
File: example.pdf
Size: 120.56 KB
Type: pdf
Storage: 🟡 Session Only
Session ID: abc123...
```

### Option 2 - Permanent Storage (🟢)

```
User selects "2" or "embeddings"
    ↓
storage_type = "create_embeddings"
    ↓
_handle_permanent_storage()
    ↓
Save to HANA DOCUMENTS table
    ↓
Extract text & create chunks
    ↓
Generate embeddings (AI Core)
    ↓
Store in GENAI_EARNINGS_Q125_EMBEDDED_NON_TRANSCRIPTS
    ↓
Return: storage_type='embedded', doc_id=uuid
    ↓
Embeddings created ✅
HANA vector storage ✅
Searchable across all sessions ✅
```

**UI Display**:

```
✅ File uploaded successfully!
File: example.pdf
Size: 120.56 KB
Type: pdf
Storage: 🟢 Embedded
Document ID: dddd8448-...
```

## Files Modified

1. **earningsai-backend/api_proxy.py**

   - Added extraction of `storage_type` and `session_id` from FormData
   - Pass these parameters to A2A request

2. **earningsai-backend/a2a/capability_router.py**

   - Added storage_type parameter extraction
   - Added branching logic for session_only vs create_embeddings
   - Created `_handle_session_only_upload()` method
   - Refactored existing logic into `_handle_permanent_storage()` method

3. **mta.yaml**
   - Version bump: 1.0.24 → 1.0.25

## Deployment Steps

1. ✅ Fixed api_proxy.py to extract storage_type
2. ✅ Fixed capability_router.py to handle both storage types
3. ✅ Created session-only upload handler
4. ✅ Updated version to 1.0.25
5. ✅ Built MTA archive (47.28 MB)
6. ✅ Deployed to BTP successfully
7. ✅ Backend running: 1/1 instances (330.8M memory usage)
8. ✅ Approuter running: s4hanad-s-development-40qq74qu-dev-earningsai-approuter.cfapps.us10.hana.ondemand.com

## Testing Plan

After deployment completes:

### Test 1: Option 1 - Session Only

1. Upload PDF file
2. Select "1" or "session"
3. **Expected**:
   - UI shows "🟡 Session Only"
   - NO embeddings created
   - File stored in /tmp/session_files/
   - Can ask questions about file in current session
   - File NOT searchable in other sessions

### Test 2: Option 2 - Permanent Storage

1. Upload PDF file
2. Select "2" or "embeddings"
3. **Expected**:
   - UI shows "🟢 Embedded"
   - Embeddings created
   - Stored in HANA vector tables
   - Can ask questions in any session
   - File searchable across all sessions

### Test 3: Verify Logs

Check backend logs for:

```
Storage Type: session_only
→ Session-only upload (NO embeddings)
Processing session-only upload - NO embeddings
Saved session file: /tmp/session_files/session_...
```

Or for permanent:

```
Storage Type: create_embeddings
→ Permanent storage upload (WITH embeddings)
Processing permanent storage upload - WITH embeddings
File saved to HANA: doc_id=...
Created 11 embeddings for ...
✅ Inserted 11 embeddings into GENAI_EARNINGS_Q125_EMBEDDED_NON_TRANSCRIPTS
```

## Version History

- **v1.0.20**: Phase 1 - Agent Discovery Integration
- **v1.0.21**: Bug Fix - Timeout (HTTP → Direct calls)
- **v1.0.22**: Real Agent Integration
- **v1.0.23**: File Content Handling (Base64 decode)
- **v1.0.24**: UI Response Format (Added success field)
- **v1.0.25**: Storage Type Implementation (Option 1 vs 2) ← **Current**

---

## Deployment Summary

**Operation ID**: 3944054e-ec60-11f0-9a8c-eeee0a960c3f

**Applications Deployed**:

- ✅ earningsai-backend: Running (1/1 instances, 330.8M/6G memory)
- ✅ earningsai-approuter: Running

**URLs**:

- Backend: https://s4hanad-s-development-40qq74qu-dev-earningsai-backend.cfapps.us10.hana.ondemand.com
- Approuter: https://s4hanad-s-development-40qq74qu-dev-earningsai-approuter.cfapps.us10.hana.ondemand.com

**Next Steps**: Test both storage options (session_only vs create_embeddings) to verify the fix works as expected.
