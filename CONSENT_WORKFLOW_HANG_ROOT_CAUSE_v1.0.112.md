# Consent Workflow Hang Issue - Root Cause Analysis v1.0.112

## Issue Report

**Date**: 2026-01-17  
**Version**: v1.0.111  
**Reporter**: User  
**Symptom**: After selecting "Local AI" consent option for copyrighted document, system shows "Processing..." indefinitely with no progress

## Log Analysis

### Timeline

```
08:42:47 - Upload started: Business AI & Joule Factory for S4 PCE - Joule  1.pdf
08:42:49 - Copyright detected, consent request created: 849e12b2-98e5-450b-899e-69f3489946e3
08:43:47 - Stream timeout after 60s (⏱️ Stream stream-1768639342802-339jx7qsg timeout after 60s)
08:43:47 - Stream closed (🔒 Closed stream: stream-1768639342802-339jx7qsg)
08:43:47 - Consent response received: 849e12b2 -> local_ai
08:43:47 - ERROR: Database permission error (258, "insufficient privilege")
08:43:47+ - NO FURTHER PROCESSING (LocalAI agent never invoked)
```

### Critical Findings

1. **Stream Timeout Issue**:

   ```
   2026-01-17T14:13:47.49 - ⏱️ Stream stream-1768639342802-339jx7qsg timeout after 60s
   2026-01-17T14:13:47.49 - ✓ Stream complete
   2026-01-17T14:13:47.49 - 🔒 Closed stream: stream-1768639342802-339jx7qsg
   ```

   - Stream reached 60-second timeout
   - Stream was closed by ProgressStreamer
   - This happens BEFORE consent response arrives

2. **Consent Response (Too Late)**:

   ```
   2026-01-17T14:13:47.49 - 📝 Consent response: 849e12b2-98e5-450b-899e-69f3489946e3 -> local_ai
   2026-01-17T14:13:47.50 - ERROR - Error recording user response: (258, "insufficient privilege")
   ```

   - Consent response arrived at same timestamp as stream close
   - Database permission error prevented saving consent
   - But even if saved, the background thread was already terminated

3. **No Local AI Processing**:
   - No "Local AI Agent" activity logs after consent
   - No Ollama processing
   - No embeddings created
   - User stuck on "Processing..." UI state

## Root Cause

### Primary Issue: Stream Timeout Race Condition

The consent workflow has a **critical race condition**:

```python
# api_proxy.py lines 64-470
def generate():
    def process_file():
        # Validate with GateKeeper - this creates consent request
        validation_result = gatekeeper.validate_document(...)

        # Lines 159-205: Wait for consent
        if decision == 'NEEDS_REVIEW' and validation_result.get('requires_user_consent'):
            consent_id = validation_result.get('consent_id')

            # Wait up to 300 seconds for consent
            consent_response = consent_mgr.wait_for_consent(
                consent_id, timeout_seconds=300
            )
```

**The Problem**:

1. GateKeeper creates consent request at ~08:42:49
2. **Stream has 60-second hard timeout** (from ProgressStreamer)
3. User takes 58 seconds to respond (perfectly reasonable)
4. At 60 seconds, ProgressStreamer closes the stream
5. Background thread (`process_file`) is terminated
6. Consent response arrives 2 seconds later but NO ONE IS LISTENING
7. Even if consent is saved to DB, the processing thread is dead

### Secondary Issue: Database Permission Error

```
Error recording user response: (258, "insufficient privilege: Detailed info for this error can be found with guid 'B7A01E9804B24B4D8F4024B7A650E68B'")
```

The consent couldn't even be saved to the database due to insufficient privileges. This is a secondary issue - even if fixed, the primary stream timeout issue would still cause the hang.

## Why User Sees "Processing..." Forever

1. UI shows consent dialog ✅
2. User selects "Local AI" option ✅
3. UI sends consent response to `/api/consent/respond` ✅
4. Backend receives consent (HTTP 202 Accepted) ✅
5. **BUT**: Background processing thread already died from stream timeout ❌
6. **AND**: Consent not saved to DB due to permission error ❌
7. UI never receives completion event ❌
8. UI stuck showing "Processing..." ❌

## Comparison with Working Scenario

**Normal File (No Copyright - Works)**:

```
08:37:31 - Upload starts
08:37:47 - PDF extraction (16s)
08:38:40 - Batch processing starts
08:39:19 - Embeddings stored (total: ~112s)
```

- No consent needed
- Completes within 60s stream timeout
- ✅ Works perfectly

**Copyrighted File (Consent Required - Hangs)**:

```
08:42:47 - Upload starts
08:42:49 - Copyright detected, consent requested
[User takes 58 seconds to review and respond]
08:43:47 - Stream timeout (60s limit exceeded)
08:43:47 - Stream closed
08:43:47 - Consent response arrives (TOO LATE)
08:43:47+ - No processing (thread dead)
```

- Requires user interaction
- **User decision time NOT accounted for in stream timeout**
- ❌ Fails due to race condition

## Technical Analysis

### Stream Timeout Configuration

From `ProgressStreamer` class:

```python
DEFAULT_TIMEOUT = 60  # seconds
```

This 60-second timeout is **too short** for interactive workflows where:

- User must read consent details
- User must make informed decision
- User interaction time is unpredictable (10-300 seconds)

### Consent Wait Configuration

From `api_proxy.py` line 172:

```python
consent_response = consent_mgr.wait_for_consent(
    consent_id, timeout_seconds=300  # 5 minutes
)
```

The consent wait timeout (300s) is **longer than stream timeout** (60s), creating the race condition.

## Fix Requirements

### Fix 1: Disable Stream Timeout for Interactive Workflows

When consent is requested, the stream timeout must be disabled or significantly extended:

```python
# When consent is required, disable stream timeout
if validation_result.get('requires_user_consent'):
    ProgressStreamer.disable_timeout(stream_id)  # or extend to 600s
```

### Fix 2: Fix Database Permission Error

The `USER_CONSENTS` table needs proper write permissions for the application user.

### Fix 3: Decouple Consent from Stream

Alternative approach: Make consent truly asynchronous:

1. Stream closes after consent request is sent
2. Consent response triggers NEW processing stream
3. UI polls for processing status separately

## Impact

**Severity**: CRITICAL  
**User Impact**: Complete workflow failure for any document requiring consent  
**Workaround**: None - user cannot proceed  
**Affected Workflows**: All Local AI processing for copyrighted content

## Recommended Solution

**OPTION 1** (Quick Fix): Extend stream timeout when consent is required

- Pros: Minimal code changes, preserves current architecture
- Cons: Still has timeout limit, not truly async

**OPTION 2** (Better): Decouple consent from streaming

- Pros: Truly asynchronous, no timeout issues, better UX
- Cons: More code changes, requires new polling mechanism

**RECOMMENDED**: Implement OPTION 1 immediately as hotfix, then OPTION 2 for v1.0.113

## Next Steps

1. ✅ Document root cause (this file)
2. [ ] Implement stream timeout extension for interactive workflows
3. [ ] Fix database permission error (error 258)
4. [ ] Test full consent → Local AI processing flow
5. [ ] Deploy hotfix v1.0.112
6. [ ] Verify fix with user testing
