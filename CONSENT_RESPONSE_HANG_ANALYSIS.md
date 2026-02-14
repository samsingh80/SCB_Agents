# Consent Response Submission Hanging - Root Cause Analysis

## Problem Statement

User successfully receives consent dialog, but when they click "Submit", the response hangs indefinitely and the document processing never continues.

## Root Cause Identified

### Issue Flow

1. ✅ Backend calls `consent_manager.request_consent()` - creates DB record
2. ✅ Backend emits `user_consent_required` event to ProgressStreamer queue
3. ✅ Generator polls queue and yields event to UI via HTTP streaming
4. ✅ UI receives event and displays consent dialog
5. ✅ User clicks Submit button
6. ✅ UI calls `/api/consent/respond` endpoint via jQuery.ajax()
7. ✅ Backend `consent_respond()` endpoint calls `consent_manager.record_user_response()`
8. ✅ Database record updated with user's choice
9. ❌ **BLOCKING ISSUE**: `consent_manager.wait_for_consent()` never detects the response!

### The Critical Bug

In `earningsai-backend/agents/consent_manager.py`:

```python
def wait_for_consent(self, consent_id: str, timeout_seconds: int = 300) -> Optional[Dict]:
    """Wait for user consent response (polling-based)"""
    import time

    start_time = time.time()
    poll_interval = 2  # Poll every 2 seconds    # ⬅️ THIS IS THE PROBLEM!

    while (time.time() - start_time) < timeout_seconds:
        consent_request = self.get_consent_request(consent_id)

        if consent_request['consent_status'] != 'pending':
            # User has responded
            return consent_request

        time.sleep(poll_interval)    # ⬅️ BLOCKS THE ENTIRE THREAD!
```

**The problem:**

- `time.sleep(2)` blocks the thread executing in `route_to_capability()`
- This is the SAME thread that `upload_progress_generator()` relies on to complete
- While sleeping, the generator CANNOT:
  - Poll ProgressStreamer queue for events
  - Yield progress updates to UI
  - Check if capability execution is done
- The HTTP streaming connection stays open but no data flows

### Architecture Conflict

**Current v1.0.84 Architecture:**

```
api_proxy.py:upload_progress_generator()
  ↓
  Executes in background thread: route_to_capability()
    ↓
    Calls: capability_router.route_capability()
      ↓
      Calls: gatekeeper_agent.validate_document()
        ↓
        Calls: consent_manager.request_consent()
        Queues event: user_consent_required  ✅ WORKS
        Calls: consent_manager.wait_for_consent()
          ↓
          time.sleep(2) ⬅️ BLOCKS THREAD!
          Polls database
          time.sleep(2) ⬅️ BLOCKS THREAD!
          (Repeats for 300 seconds)
```

**Meanwhile:**

```
Generator main loop (api_proxy.py):
  while not result_container['done']:
      # Try to poll queue
      if stream_id in ProgressStreamer._streams:
          yield events  # ⬅️ Can't execute because thread is blocked!
      time.sleep(0.2)
```

## Why v1.0.84 Fix Didn't Work

The v1.0.84 fix successfully:

- ✅ Created background thread for capability execution
- ✅ Implemented generator polling of ProgressStreamer queue
- ✅ Delivered consent event to UI

But failed because:

- ❌ The background thread executing `route_to_capability()` gets BLOCKED by `time.sleep(2)` in `wait_for_consent()`
- ❌ While blocked, it can't queue any new events (like "user responded")
- ❌ The generator keeps polling the queue, but no new events are added
- ❌ Result: HTTP connection stays open, no progress, eventual timeout

## Solution Architecture

### Option 1: Non-Blocking Polling with Event Queuing (Recommended)

Modify `consent_manager.wait_for_consent()` to emit events to ProgressStreamer instead of blocking:

```python
def wait_for_consent(
    self,
    consent_id: str,
    timeout_seconds: int = 300,
    progress_emitter=None  # NEW: Pass ProgressStreamer
) -> Optional[Dict]:
    """Wait for user consent response (non-blocking event-driven)"""
    import time

    start_time = time.time()
    poll_interval = 0.5  # Faster polling
    last_status_time = time.time()

    while (time.time() - start_time) < timeout_seconds:
        consent_request = self.get_consent_request(consent_id)

        if consent_request['consent_status'] != 'pending':
            # User has responded - emit event!
            if progress_emitter:
                progress_emitter.emit_custom_event(
                    event_type='user_consent_received',
                    data={
                        'consent_id': consent_id,
                        'user_choice': consent_request['user_choice'],
                        'status': consent_request['consent_status']
                    }
                )
            return consent_request

        # Emit "still waiting" heartbeat every 10 seconds
        if progress_emitter and (time.time() - last_status_time) > 10:
            progress_emitter.emit_event(
                agent='GateKeeper',
                message='⏳ Still waiting for your response...'
            )
            last_status_time = time.time()

        time.sleep(poll_interval)  # Shorter sleep = more responsive
```

### Option 2: Database Trigger with Event Channel (Complex)

Use database triggers or pub/sub to notify waiting thread immediately when consent is recorded.

### Option 3: Split the Flow (Breaking Change)

Make consent checking async - don't block on response:

1. Request consent, return immediately
2. User responds asynchronously
3. Resume processing in separate request

## Recommended Fix for v1.0.85

### Step 1: Reduce Poll Interval

Change `wait_for_consent()` poll interval from 2 seconds to 0.5 seconds:

- Faster response detection
- Still allows generator to poll queue 4 times per second

### Step 2: Add Event Emission

Emit `user_consent_received` event when response detected:

- Generator immediately yields this to UI
- UI shows "Response recorded" message
- Better UX

### Step 3: Add Heartbeat Events

Every 10 seconds while waiting, emit status update:

- Keeps UI connection alive
- Shows user the system is still working
- Prevents timeout concerns

### Implementation Priority

1. **Critical**: Reduce poll_interval to 0.5s
2. **High**: Add user_consent_received event emission
3. **Medium**: Add heartbeat status updates
4. **Nice-to-have**: Add timeout warning at 4min mark

## Testing Plan

1. Upload SAP document with copyright
2. Verify consent dialog appears
3. Click "Approve anyway"
4. Verify response is submitted
5. Verify processing continues within 1-2 seconds
6. Verify document is saved successfully
7. Verify embeddings are created

## Success Criteria

- ✅ Consent dialog appears
- ✅ User can submit response
- ✅ Processing resumes within 1-2 seconds
- ✅ UI shows "Response recorded" message
- ✅ Document processing completes
- ✅ No hanging or timeout errors
