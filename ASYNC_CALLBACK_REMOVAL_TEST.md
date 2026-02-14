# Testing Without Async Callback (v1.0.163-test)

## Objective

Remove async callback implementation temporarily to test if synchronous responses work better with Joule.

## Changes to Make

### 1. Simplify /api/chat endpoint (server.py)

**Remove**:

- Callback URL detection logic
- Background thread processing
- All `process_query_async()` calls
- Fresh OAuth token logic

**Keep**:

- Simple synchronous query processing
- Direct HTTP 200 response with result

### 2. Modified Code

```python
@app.route('/api/chat', methods=['POST', 'GET', 'HEAD'])
@require_auth
def chat():
    """
    Process chat queries synchronously (SIMPLIFIED - NO ASYNC)
    """
    logger.info("Chat endpoint accessed")
    try:
        data = request.get_json()
        logger.info(f"Received data: {data}")

        if not data or 'message' not in data:
            logger.warning("Missing 'message' in request")
            return jsonify({"error": "Missing 'message' in request body"}), 400

        user_input = data.get('message', '')

        logger.info("🔄 SYNC MODE: Processing query synchronously")

        # Process query directly
        result = process_query(
            user_input,
            transcript_store=transcript_store,
            non_transcript_store=non_transcript_store,
            excel_non_transcript_store=excel_non_transcript_store if excel_non_transcript_store is not None else None,
            ollama_transcript_store=ollama_transcript_store,
            ollama_non_transcript_store=ollama_non_transcript_store,
            ollama_excel_store=ollama_excel_store
        )

        logger.info("✅ Sync processing complete, returning 200 OK")
        return jsonify({"result": result}), 200

    except Exception as e:
        logger.error(f"Error in chat endpoint: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({"error": f"Error processing query: {str(e)}"}), 500
```

## Expected Behavior

### With Joule Request:

1. Joule sends request
2. **Backend processes for 15-20s** (Joule waits)
3. **HTTP 200 OK returned with result** in response body
4. Joule displays result immediately

### Advantages:

- ✅ Simple - no callback complexity
- ✅ Works with Joule's scripting: `<?_token.body.result?>`
- ✅ No OAuth token expiration issues
- ✅ Easier to debug

### Disadvantages:

- ⚠️ Joule UI shows "loading" for full 15-20s
- ⚠️ Risk of timeout if processing > 30s
- ⚠️ Ties up HTTP connection

## Testing Plan

1. Comment out async callback code
2. Deploy simplified version
3. Test with Joule request
4. Check if result appears in Joule chat
5. Compare user experience

## Decision Criteria

**Keep Sync Mode If**:

- Joule receives and displays results correctly
- 15-20s wait time is acceptable
- No timeout errors occur

**Return to Async Mode If**:

- Timeouts are frequent
- Joule UI blocks for too long
- Callbacks can be fixed (401 issue resolved)

## Files to Modify

1. `server.py` - Simplify /api/chat endpoint
2. `version.txt` - Update to 1.0.163-test
3. `deploy_v1.0.163_test.sh` - Create test deployment script
