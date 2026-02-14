# File Upload Timeout Analysis - v1.0.20

## Issue Summary

**File**: `2025-2026-Rename.pdf`  
**Upload Time**: 07:16:19 AM  
**Error Time**: 07:18:21 AM (2 minutes later)  
**Status**: **TIMEOUT - 120 seconds**

## Error Details

### Timeline

1. **07:16:19** - File uploaded to `/api/upload`
2. **07:16:21** - Routed to A2A `/a2a/execute` (internal call with 120s timeout)
3. **07:18:21** - **TIMEOUT ERROR** after exactly 120 seconds

### Error Logs

```
2026-01-08 01:48:21 - ERROR - API Proxy upload error:
HTTPSConnectionPool(host='s4hanad-s-development-40qq74qu-dev-earningsai-backend.cfapps.us10.hana.ondemand.com', port=443):
Read timed out. (read timeout=120)

Response codes:
- /a2a/execute: 400 (Bad Request due to timeout)
- /api/upload: 500 (Internal Server Error)
- Response time: 120.096751 seconds
- Response size: 578,986 bytes (579KB error message)
```

## Root Cause

The issue is in `earningsai-backend/api_proxy.py`:

```python
# Line ~200-250 in api_proxy.py
response = requests.post(
    internal_url,
    headers=headers,
    files=files,
    data=data,
    timeout=120,  # ← PROBLEM: 120 second timeout
    verify=False
)
```

**Why It Times Out**:

- PDF processing (text extraction + embedding generation) can take **2-5 minutes** for larger files
- The 120-second timeout is too short
- When timeout occurs, the processing is interrupted, causing data corruption

## Previous Occurrences

This is **NOT a new issue**. See `SPRINT7_UPLOAD_ERROR_ANALYSIS.md`:

- Same problem occurred in Sprint 7
- Timeout value was already increased from 60s to 120s
- Still insufficient for large PDF files

## Impact

1. **User Experience**: File uploads fail silently after 2 minutes
2. **Data Integrity**: Partial processing may leave orphaned records
3. **Phase 1 Testing**: Cannot validate agent discovery with real file uploads

## Solution Options

### Option 1: Increase Timeout (Quick Fix)

Change timeout from 120s to 300s (5 minutes):

```python
# api_proxy.py
response = requests.post(
    internal_url,
    timeout=300,  # Increase to 5 minutes
    ...
)
```

**Pros**: Simple, one-line fix  
**Cons**: Still synchronous, blocks request for 5 minutes

### Option 2: Async Processing (Proper Fix)

Implement async file upload with status polling:

1. Return immediate response with `upload_id`
2. Process file asynchronously
3. UI polls `/api/documents/{upload_id}/status` for progress
4. Update UI when complete

**Pros**: Better UX, no timeouts, shows progress  
**Cons**: Requires UI changes, more complex

### Option 3: Increase Cloud Foundry Timeout

Configure CF to allow longer requests:

```yaml
# mta.yaml
- name: earningsai-backend
  parameters:
    health-check-timeout: 300
    health-check-type: process
```

**Pros**: No code changes  
**Cons**: Affects entire app, not just uploads

## Recommendation

**IMMEDIATE**: Apply Option 1 (increase timeout to 300s)  
**NEXT SPRINT**: Implement Option 2 (async processing)

## Files to Fix

1. **earningsai-backend/api_proxy.py** (Line ~230)

   - Change `timeout=120` to `timeout=300`

2. **mta.yaml** (Optional)
   - Add `health-check-timeout: 300` if CF timeout needed

## Testing Required

After fix:

1. Upload small PDF (< 1 MB) - should complete in < 30s
2. Upload medium PDF (1-5 MB) - should complete in 1-2 minutes
3. Upload large PDF (> 5 MB) - should complete in 2-5 minutes
4. Verify embeddings stored correctly
5. Verify document appears in UI

## Status

- [x] Root cause identified
- [x] Solution options documented
- [ ] Fix applied
- [ ] Tested and verified
- [ ] Phase 1 validation completed

## Related Documents

- SPRINT7_UPLOAD_ERROR_ANALYSIS.md (Previous occurrence)
- DEPLOYMENT_SUCCESS_v1.0.20_PHASE1.md (Current deployment)
- PHASE1_IMPLEMENTATION_COMPLETE.md (Phase 1 features)
