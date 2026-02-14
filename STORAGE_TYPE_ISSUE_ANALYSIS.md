# Storage Type Issue Analysis - Option 1 vs Option 2

**Date**: January 8, 2026
**Issue**: Both Option 1 (Session Only) and Option 2 (Embeddings) are creating embeddings
**Expected**: Option 1 should NOT create embeddings, only keep file in session for quick Q&A

## User's Original Design Intent

### Option 1 - Session Only (🟡)

- **Purpose**: Quick analysis, document available ONLY in current session
- **Behavior**:
  - Store file temporarily (in memory or temp storage)
  - Allow user to ask questions about the file
  - NO embeddings creation
  - NO permanent storage in HANA vector tables
  - File discarded when session ends

### Option 2 - Permanent Storage (🟢)

- **Purpose**: Long-term searchable storage
- **Behavior**:
  - Save file to HANA DOCUMENTS table
  - Extract text and create chunks
  - Generate embeddings using AI Core
  - Store embeddings in HANA vector tables
  - Searchable across all sessions forever

## Current Behavior (WRONG)

**Both options are doing the same thing** - creating embeddings!

From the screenshot, user selected "Session Only (Option 1)" but still got:

- Status: "Embedded" (should be "Session Only")
- Storage type: "Permanent" (should be "Session")
- The system created embeddings (should NOT have)

## Root Cause Analysis

### 1. UI Sends storage_type Correctly ✅

**File**: `Chat.controller.js` (line 350-355)

```javascript
// User selects "1" or "session"
if (sMessageLower === "1" || sMessageLower === "session" || ...) {
    storageChoice = "session_only";  // ✅ Correctly set
}

// Line 389-392
var oFormData = new FormData();
oFormData.append("file", oFile);
oFormData.append("storage_type", storageType);  // ✅ "session_only" sent
oFormData.append("session_id", sessionId);
```

**Evidence**: FormData contains `storage_type: "session_only"`

---

### 2. API Proxy IGNORES storage_type ❌

**File**: `api_proxy.py` (line 88-163)

```python
@api_proxy_bp.route('/api/upload', methods=['POST'])
def upload_document():
    # Get file from request
    file_data = request.files['file']
    filename = file_data.filename

    # ❌ PROBLEM: storage_type NOT extracted from request!
    # Should have: storage_type = request.form.get('storage_type', 'create_embeddings')

    file_content = base64.b64encode(file_data.read()).decode('utf-8')

    # Prepare A2A request
    a2a_request = {
        'capability': 'document_processing',
        'input': {
            'document_url': filename,
            'document_type': document_type,
            'document_content': file_content,
            'processing_options': {
                'ocr_enabled': True,
                'extract_tables': True,
                'extract_images': False
                # ❌ storage_type NOT included here!
            }
        }
    }

    # Call A2A capability
    result = route_to_capability(capability, parameters)
```

**Problem**:

- UI sends `storage_type: "session_only"` in FormData
- API Proxy receives it but **never reads it**
- API Proxy doesn't pass it to A2A request
- Capability router never sees the storage_type choice

---

### 3. Capability Router Has No storage_type Info ❌

**File**: `capability_router.py` (line 81-235)

```python
def _handle_document_processing(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
    document_url = parameters.get('document_url', '')
    document_type = parameters.get('document_type', 'pdf')
    processing_options = parameters.get('processing_options', {})

    # ❌ No storage_type in parameters!
    # storage_type = parameters.get('storage_type')  # This doesn't exist

    # Always does the same thing:
    # 1. Save to HANA
    blob_manager.save_file_to_hana(...)

    # 2. Create embeddings (ALWAYS!)
    process_and_store_embeddings(...)

    # No conditional logic based on storage_type
```

**Problem**:

- No storage_type parameter received
- Always executes full embedding workflow
- No way to distinguish between session-only vs permanent storage

---

## The Missing Data Flow

### What Should Happen:

```
User selects "1" (session_only)
    ↓
UI: FormData.append("storage_type", "session_only")
    ↓
API Proxy: storage_type = request.form.get('storage_type')
    ↓
API Proxy: a2a_request['input']['storage_type'] = storage_type
    ↓
Capability Router: storage_type = parameters.get('storage_type')
    ↓
Capability Router: if storage_type == 'session_only':
                      # Skip embeddings, just store in session
                   elif storage_type == 'create_embeddings':
                      # Full workflow: HANA + embeddings
```

### What Actually Happens:

```
User selects "1" (session_only)
    ↓
UI: FormData.append("storage_type", "session_only") ✅
    ↓
API Proxy: storage_type lost! ❌ Never extracted
    ↓
API Proxy: a2a_request doesn't include storage_type ❌
    ↓
Capability Router: Always does full workflow ❌
    ↓
Result: Embeddings created for BOTH options ❌
```

---

## Code Changes Needed

### Fix 1: API Proxy Must Extract storage_type

**File**: `api_proxy.py` (line ~135-145)

```python
@api_proxy_bp.route('/api/upload', methods=['POST'])
def upload_document():
    # Get file from request
    file_data = request.files['file']
    filename = file_data.filename

    # ADD THIS: Extract storage_type from form data
    storage_type = request.form.get('storage_type', 'create_embeddings')
    session_id = request.form.get('session_id')

    logger.info(f"  Storage Type: {storage_type}")
    logger.info(f"  Session ID: {session_id}")

    # Prepare A2A request
    a2a_request = {
        'capability': 'document_processing',
        'input': {
            'document_url': filename,
            'document_type': document_type,
            'document_content': file_content,
            'storage_type': storage_type,  # ADD THIS
            'session_id': session_id,      # ADD THIS
            'processing_options': {
                'ocr_enabled': True,
                'extract_tables': True,
                'extract_images': False
            }
        }
    }
```

### Fix 2: Capability Router Must Check storage_type

**File**: `capability_router.py` (line ~81-235)

```python
def _handle_document_processing(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
    document_url = parameters.get('document_url', '')
    document_type = parameters.get('document_type', 'pdf')
    storage_type = parameters.get('storage_type', 'create_embeddings')  # ADD THIS
    session_id = parameters.get('session_id')  # ADD THIS

    logger.info(f"Storage type: {storage_type}")

    # ADD THIS: Branch based on storage_type
    if storage_type == 'session_only':
        # Option 1: Session only - NO embeddings
        return self._handle_session_only_upload(
            file_content, filename, document_type, session_id
        )

    elif storage_type == 'create_embeddings':
        # Option 2: Permanent storage - WITH embeddings
        return self._handle_permanent_storage(
            file_content, filename, document_type, doc_id
        )
```

### Fix 3: Add Session-Only Handler

**File**: `capability_router.py` (NEW method)

```python
def _handle_session_only_upload(self, file_content, filename, document_type, session_id):
    """
    Handle session-only upload (Option 1)
    No embeddings, just keep file available for Q&A in current session
    """
    # Store file content in session cache (Redis, memory, or temp file)
    # For now, could use temp file with session_id prefix

    temp_file = f"/tmp/session_{session_id}_{filename}"
    with open(temp_file, 'wb') as f:
        f.write(file_content)

    return {
        'success': True,
        'session_id': session_id,
        'filename': filename,
        'file_type': document_type,
        'file_size': len(file_content),
        'storage_type': 'session_only',
        'message': f'Document {filename} available for this session only',
        'processing_complete': True,
        'capability': 'document_processing'
    }
```

---

## Summary

### Current Behavior (WRONG)

```
Option 1 → Creates embeddings ❌
Option 2 → Creates embeddings ✅
```

### Expected Behavior

```
Option 1 (session_only) → NO embeddings, session storage only
Option 2 (create_embeddings) → YES embeddings, permanent HANA storage
```

### Root Cause

1. **API Proxy**: Doesn't extract `storage_type` from FormData
2. **API Proxy**: Doesn't pass `storage_type` to capability router
3. **Capability Router**: Has no conditional logic for storage_type
4. **Capability Router**: Always executes full embedding workflow

### Fix Required

1. Extract `storage_type` and `session_id` in api_proxy.py
2. Pass these parameters to capability router
3. Add conditional logic in capability router
4. Implement session-only upload handler
5. Skip embeddings for session_only option

---

**User is 100% correct** - the current implementation treats both options the same way, which defeats the purpose of having two options!
