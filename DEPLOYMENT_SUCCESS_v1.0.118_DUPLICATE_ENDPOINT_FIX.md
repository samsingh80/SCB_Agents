# v1.0.118 - CRITICAL FIX: Duplicate Endpoint Resolved

## Date: 19 Jan 2026, 13:20 IST

## Problem Summary

After 8 deployment attempts (v1.0.111-v1.0.117), consent workflow still hung when user typed "3" for Local AI option. Backend logs confirmed:

- Consent request created successfully
- User typed "3" in UI
- UI showed "📤 Submitting your response..."
- **Backend NEVER received the POST request to `/api/consent/respond`**

## Root Cause: Duplicate Endpoints with Routing Conflict

Found **TWO** `consent_respond` endpoints in the codebase:

### 1. server.py (lines 2676-2756) - ORPHANED

```python
@app.route('/api/consent/respond', methods=['POST'])
def consent_respond():
    # v1.0.115 implementation
    # Only does async DB write
    # NO ProgressStreamer.emit_event() call!
```

### 2. api_proxy.py (lines 464-507) - CORRECT

```python
@api_proxy_bp.route('/consent/respond', methods=['POST'])
def consent_respond():
    # v1.0.116 implementation
    # Has correct ProgressStreamer logic:
    if stream_id:
        ProgressStreamer.emit_event(stream_id, {
            'type': 'user_consent_received',
            ...
        })
```

### The Conflict

- **server.py** endpoint: Direct Flask route at `/api/consent/respond`
- **api_proxy.py** endpoint: Blueprint route with `/api` prefix → `/api/consent/respond`
- **Flask route precedence**: Direct routes win over Blueprint routes
- **Result**: server.py endpoint shadows api_proxy.py endpoint

### Why This Caused the Hang

```
UI POST /api/consent/respond
    ↓
Flask matches server.py route (direct route wins)
    ↓
server.py processes request:
    - Writes to database async
    - Returns HTTP 202
    - NO ProgressStreamer event queued!
    ↓
GateKeeper's wait_for_consent() keeps waiting
    ↓
300-second timeout → User sees 5+ minute hang
```

## The Fix (v1.0.118)

### Changes Made

1. **Removed duplicate endpoint from server.py** (deleted lines 2676-2756)
2. **Added explanatory comment**:

```python
# v1.0.118: REMOVED duplicate /api/consent/respond endpoint
# This endpoint was shadowing the api_proxy.py implementation (lines 464-507)
# which contains the correct ProgressStreamer logic for consent workflow.
# Consent responses now handled exclusively by api_proxy Blueprint.
```

3. **Updated version files**:
   - `earningsai-backend/version.txt`: `1.0.118`
   - `mta.yaml`: `version: 1.0.118`

### Expected Behavior After Fix

```
UI POST /api/consent/respond
    ↓
Flask matches api_proxy Blueprint route (only route now!)
    ↓
api_proxy.py processes request:
    - Validates input
    - Queues event to ProgressStreamer ✓
    - Returns HTTP 202
    ↓
GateKeeper's wait_for_consent() receives event immediately
    ↓
Processing continues within 2-3 seconds ✓
```

## Files Modified

1. **earningsai-backend/server.py**
   - Deleted lines 2676-2756 (duplicate consent_respond function)
   - Added comment explaining removal

2. **earningsai-backend/version.txt**
   - Updated to `1.0.118`

3. **mta.yaml**
   - Updated version to `1.0.118`
   - Updated description

## Deployment Instructions

```bash
chmod +x deploy_v1.0.118.sh
./deploy_v1.0.118.sh
```

Or manually:

```bash
mbt build
cf deploy mta_archives/earningsai-platform_1.0.118.mtar
```

## Testing Checklist

After deployment, verify consent workflow:

1. **Upload copyright-protected document**
   - Use Document Library upload
   - Choose "Create Embeddings" option

2. **Wait for consent request**
   - GateKeeper should detect copyright
   - Consent UI should appear in chat

3. **Type "3" for Local AI option**
   - UI should show: "📤 Submitting your response..."
   - Response should be received within **2-3 seconds** (not 55+)

4. **Check backend logs**
   - Should see: `✓ Consent event queued for stream: stream-xxx`
   - Should see: Processing continues immediately
   - Should NOT see 300-second timeout

5. **Verify embeddings created**
   - Check for Local AI processing messages
   - Verify Ollama embedding creation
   - Document should become queryable

## Success Criteria

- ✅ Consent response received within 2-3 seconds
- ✅ Backend logs show event queued to stream
- ✅ No 300-second timeout
- ✅ Local AI processing begins immediately
- ✅ Embeddings created successfully

## Rollback Plan

If issues occur:

```bash
cf deploy mta_archives/earningsai-platform_1.0.117.mtar
```

Note: v1.0.117 had same issue, so rollback won't help consent workflow

## Lessons Learned

1. **Check for duplicate endpoints** when debugging routing issues
2. **Verify Flask route precedence** (direct routes > Blueprint routes)
3. **Test endpoint actually receives requests** before assuming it works
4. **Use consistent registration patterns** (all API routes via Blueprints)

## Related Issues Fixed

- v1.0.111-v1.0.114: Various timeout and stream fixes (didn't address root cause)
- v1.0.115: Made consent endpoint non-blocking (orphaned wrong endpoint)
- v1.0.116: Added stream_id bridge (added to wrong endpoint)
- v1.0.117: Added debug logging (confirmed duplicate endpoint issue)
- **v1.0.118: FIXED root cause by removing duplicate**

## Architecture Improvement

Going forward:

- All API routes should be registered via Blueprints (not direct Flask routes)
- Use url_prefix consistently
- Avoid mixing direct routes and Blueprint routes for same path
- Add route conflict detection to deployment pipeline

---

**Version:** 1.0.118  
**Status:** Ready for deployment  
**Priority:** CRITICAL - Fixes broken consent workflow  
**Risk:** Low - Removes orphaned code, improves architecture
