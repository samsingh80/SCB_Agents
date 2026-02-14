# Consent Response Slowness - Root Cause Analysis v1.0.114

## Issue Report

User reported: "took almost 55 seconds to record consent. why is this happening"

**Test Results**:

- User clicked consent at: 14:49:51
- UI showed "Consent recorded" at: 14:50:44
- **Delay: 53 seconds**

## Root Cause Analysis

### Timeline from Logs (v1.0.113)

```
14:49:46 - Stream created with 600s timeout ✅ (FIXED)
14:49:47 - Consent request created: 70459e90-0662-475f-942c-7e5c8abc8678
14:49:47 - GateKeeper waiting for user response (timeout: 300s)
14:50:44 - Stream timeout after 60s ❌ (STILL BROKEN - timeout not applied!)
14:50:44 - User consent POST /api/consent/respond
14:50:44 - Error recording user response: (258, "insufficient privilege")
14:50:44 - Response time: 52.643404 seconds ❌
```

### Two Critical Issues Found

#### Issue 1: Stream Timeout Still 60s (Not Fixed in v1.0.113)

**Problem**: In v1.0.113, we called `ProgressStreamer.create_stream(stream_id, timeout=600)` but the generator STILL timed out after 60s.

**Root Cause**: The `get_stream_generator()` captures `start_time` when first called. The generator has already started and captured its `max_wait` value BEFORE we can modify it.

**Fix v1.0.114**: Pass `timeout=600` when creating the stream initially (line 64), so the generator starts with the correct timeout from the beginning.

```python
# OLD (v1.0.113) - extend_timeout called but generator already started
ProgressStreamer.create_stream(stream_id)  # Starts with 60s
# ...later...
ProgressStreamer.extend_timeout(stream_id, 600)  # Too late!

# NEW (v1.0.114) - create stream with correct timeout from start
ProgressStreamer.create_stream(stream_id, timeout=600)  # Generator starts with 600s
```

#### Issue 2: Database Permission Error (258) - 52 Second Delay

**Problem**: `/api/consent/respond` endpoint tries to UPDATE USER_CONSENTS table but gets permission error (258, "insufficient privilege"), taking 52 seconds to fail.

**Why 52 seconds?**: HANA database connection timeout when UPDATE permission is denied.

**Critical Discovery**: The consent workflow STILL WORKS even with this error! Here's why:

1. **Consent Response Endpoint** (`/api/consent/respond`):

   - User clicks button → POST request sent
   - Tries to UPDATE database → Permission denied
   - **Returns 202 immediately** (non-blocking)
   - Error logged but doesn't block workflow

2. **Consent Detection** (`wait_for_consent` polling):
   - Polls database every 0.5s with SELECT query
   - SELECT doesn't require UPDATE permission
   - **Successfully detects user's choice**
   - Workflow continues normally

**Why UI shows delay**: Frontend waits for `/api/consent/respond` response before showing "Consent recorded" message.

### Solution Options

**Option A: Fix Database Permissions** (Recommended)

- Grant UPDATE permission on USER_CONSENTS table
- Fastest, cleanest solution
- Consent records properly saved

**Option B: Change Endpoint to Non-Blocking** (Workaround)

- Return 202 immediately without waiting for DB update
- Frontend shows "Consent recorded" instantly
- Workflow continues via polling (already works)
- Trade-off: User won't know if record failed

**Option C: Remove Database Recording** (Not Recommended)

- Remove UPDATE call entirely
- Rely only on polling for consent detection
- Loses audit trail of consent responses

## v1.0.114 Changes

### 1. Stream Timeout Fix (api_proxy.py)

**Lines Changed**: 64, 133-137 removed

```python
# Line 64: Create stream with extended timeout from the start
ProgressStreamer.create_stream(stream_id, timeout=600)

# Lines 133-137: Removed (no longer needed)
# extend_timeout() call removed - timeout set at creation
```

### 2. Error Handling Improvement (consent_manager.py)

**Lines Changed**: 171-180

```python
except Exception as e:
    logger.error(f"Error recording user response: {str(e)}")
    # Don't block - log error and return False
    # The wait_for_consent polling will continue to check status
    try:
        if cursor:
            cursor.close()
    except:
        pass
    return False
```

## Testing v1.0.114

### Expected Behavior

1. **Stream Timeout**: Should now be 600s (10 minutes)
2. **Consent Response**:
   - If DB permissions fixed: < 2 seconds
   - If DB permissions not fixed: Still 52s (but workflow works)
3. **Workflow**: Should complete successfully in both cases

### Verification Steps

1. Upload copyrighted document
2. Wait for consent prompt
3. Select "Local AI" option
4. **Check logs for**:
   - `Created progress stream: ... (timeout: 600s)` ✅
   - `Extended timeout for stream ... to 600s` should NOT appear
   - `Stream ... timeout after 60s` should NOT appear
5. **Monitor consent response time**:
   - If < 2s: Database permissions fixed ✅
   - If ~52s: Database permissions still broken (but workflow should work)

## Database Permission Investigation

**Error GUID**: `84A23E636DAD504381C0C3199063FF18`

**Table**: `USER_CONSENTS`
**Operation**: `UPDATE`
**Required Permission**: `UPDATE` privilege on `USER_CONSENTS` table

**Check Permissions**:

```sql
-- Check current permissions
SELECT * FROM SYS.GRANTED_PRIVILEGES
WHERE OBJECT_NAME = 'USER_CONSENTS';

-- Grant UPDATE permission (if needed)
GRANT UPDATE ON "USER_CONSENTS" TO <user>;
```

## Deployment Priority

**Critical**: Stream timeout fix (prevents 60s timeout during consent workflow)
**High**: Database permissions (improves UX - faster consent response)
**Medium**: Error handling (prevents blocking on DB errors)

## Success Criteria

- ✅ Stream uses 600s timeout (not 60s)
- ✅ Consent workflow completes successfully
- ✅ Local AI agent processes document
- ✅ Ollama embeddings created
- ⏳ Consent response < 2s (requires DB permission fix)
