# Joule Async Callback Implementation - v1.0.161

## Problem Statement

Joule expects an **async callback pattern** for API integration:

1. Immediate HTTP 202 ACCEPTED response
2. Background processing
3. POST result to callback URL when complete

Our current `/api/chat` endpoint returns HTTP 200 synchronously, causing Joule to not display responses.

## Solution Architecture

### Dual Mode Support

The endpoint will support BOTH patterns:

**ASYNC MODE (Joule)**:

```
Request → Detect callback_url → HTTP 202 ACCEPTED
          ↓
Background Thread → Process query (15-20s)
          ↓
POST to callback_url → Joule receives result
```

**SYNC MODE (Postman/Bruno)**:

```
Request → No callback_url → Process query → HTTP 200 OK + result
```

## Implementation Plan

### 1. Request Detection (Joule vs Postman)

```python
def is_joule_request(request):
    """Detect if request is from Joule"""
    # Check for callback URL in request body
    data = request.get_json()
    callback_url = data.get('callback_url')

    # Check User-Agent header
    user_agent = request.headers.get('User-Agent', '')
    is_joule_ua = 'axios' in user_agent.lower()

    return callback_url is not None or is_joule_ua
```

### 2. Callback URL Handling

```python
@app.route('/api/chat', methods=['POST', 'GET', 'HEAD'])
@require_auth
def chat():
    """Process chat queries with async callback support"""
    try:
        data = request.get_json()
        user_input = data.get('message', '')
        callback_url = data.get('callback_url')

        # ASYNC MODE: Return 202 and process in background
        if callback_url:
            request_id = str(uuid.uuid4())

            # Start background processing
            thread = threading.Thread(
                target=process_query_async,
                args=(request_id, user_input, callback_url, request.headers)
            )
            thread.daemon = True
            thread.start()

            # Return 202 ACCEPTED immediately
            return jsonify({
                "request_id": request_id,
                "status": "accepted",
                "message": "Request accepted for processing"
            }), 202

        # SYNC MODE: Process and return result
        else:
            result = process_query(user_input, ...)
            return jsonify({"result": result}), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500
```

### 3. Background Processing

```python
def process_query_async(request_id, user_input, callback_url, headers):
    """Process query in background and POST to callback URL"""
    try:
        logger.info(f"[{request_id}] Starting async processing")
        start_time = time.time()

        # Process query (15-20s)
        result = process_query(
            user_input,
            transcript_store=transcript_store,
            non_transcript_store=non_transcript_store,
            excel_non_transcript_store=excel_non_transcript_store,
            ollama_transcript_store=ollama_transcript_store,
            ollama_non_transcript_store=ollama_non_transcript_store,
            ollama_excel_store=ollama_excel_store
        )

        duration = time.time() - start_time
        logger.info(f"[{request_id}] Processing complete ({duration:.2f}s)")

        # POST result to callback URL
        post_to_callback(request_id, callback_url, result, headers)

    except Exception as e:
        logger.error(f"[{request_id}] Async processing failed: {e}")
        # Try to notify callback URL of error
        try:
            post_error_to_callback(request_id, callback_url, str(e), headers)
        except:
            pass
```

### 4. Callback POST Implementation

```python
def post_to_callback(request_id, callback_url, result, original_headers):
    """POST result to Joule callback URL with OAuth token"""
    try:
        # Extract OAuth token from original request
        auth_header = original_headers.get('Authorization', '')

        # Prepare callback payload (match Joule's expected format)
        payload = {
            "request_id": request_id,
            "status": "completed",
            "result": result,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }

        # POST to callback URL
        response = requests.post(
            callback_url,
            json=payload,
            headers={
                'Authorization': auth_header,
                'Content-Type': 'application/json'
            },
            timeout=30
        )

        if response.status_code == 200:
            logger.info(f"[{request_id}] Callback successful: {callback_url}")
        else:
            logger.warning(f"[{request_id}] Callback failed: {response.status_code}")

    except Exception as e:
        logger.error(f"[{request_id}] Callback POST failed: {e}")
        raise
```

## Code Changes

### Modified Files

1. **earningsai-backend/server.py**
   - Lines ~577-597: `/api/chat` endpoint
   - Add: `is_joule_request()` detection function
   - Add: `process_query_async()` background processor
   - Add: `post_to_callback()` callback handler
   - Add: `post_error_to_callback()` error handler

### New Modules (Optional)

Consider creating `earningsai-backend/callback_handler.py` for better organization:

- `CallbackHandler` class
- OAuth token management
- Retry logic for failed callbacks
- Callback URL validation

## Testing Plan

### Test Case 1: Joule Request (Async)

```bash
# Request with callback URL
curl -X POST https://your-api.com/api/chat \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Analyze document",
    "callback_url": "https://sapdas.us10.sapdas.cloud.sap/api/joule/v1/callback"
  }'

# Expected: HTTP 202 ACCEPTED immediately
# Background: Query processed, result POSTed to callback URL
```

### Test Case 2: Postman Request (Sync)

```bash
# Request without callback URL
curl -X POST https://your-api.com/api/chat \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Analyze document"
  }'

# Expected: HTTP 200 OK with result in response body
```

### Test Case 3: Error Handling

- Network timeout to callback URL
- Invalid callback URL format
- Query processing error in async mode

## Performance Considerations

1. **Thread Pool**: Consider using ThreadPoolExecutor for better thread management
2. **Callback Timeout**: Set reasonable timeout (30s) for callback POST
3. **Memory**: Background threads should clean up after completion
4. **Monitoring**: Log all callback attempts and their status

## Deployment Steps

1. Update `earningsai-backend/server.py` with async callback support
2. Update `earningsai-backend/version.txt` to `1.0.161`
3. Update `mta.yaml` version to `1.0.161`
4. Create deployment script `deploy_v1.0.161.sh`
5. Deploy and test with both Joule and Postman

## Rollback Plan

If async callback causes issues:

1. Keep sync mode working (no impact to existing users)
2. Add feature flag to disable async mode if needed
3. Fall back to v1.0.160 if critical issues

## Success Criteria

- ✅ Joule requests receive HTTP 202 ACCEPTED immediately
- ✅ Background processing completes in 15-20s
- ✅ Callback POST successful to Joule URL
- ✅ Joule displays response correctly
- ✅ Postman/Bruno sync mode still works
- ✅ No regression in performance metrics

## Next Steps

1. Implement async callback in `/api/chat` endpoint
2. Add comprehensive error handling
3. Test with Joule integration
4. Monitor callback success rate
5. Document Joule integration for other developers
