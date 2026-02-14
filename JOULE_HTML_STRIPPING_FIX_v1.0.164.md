# Joule HTML Stripping Issue - Root Cause Found (v1.0.164)

## Root Cause Identified ✅

You found it! The issue is:

1. **Response generation triggered**: Receives full HTML content ✅
2. **Joule's LLM processes the HTML**: Attempts to generate a "better" response
3. **Response generation completed**: Returns empty `data: {}` ❌

**Problem**: Joule's generative AI layer is **consuming the HTML** but failing to process it, resulting in empty output.

## Why This Happens

Joule's response generation pipeline:

1. Gets your API response (HTML)
2. Feeds it to an LLM to "generate" a formatted response
3. LLM sees HTML tags and either:
   - Strips them out → empty result
   - Fails to parse → empty result
   - Treats HTML as tokens to process → generates gibberish

## Solution: Return Plain Text

The fix is simple - return **plain text without HTML tags**:

```python
@app.route('/api/chat', methods=['POST', 'GET', 'HEAD'])
@require_auth
def chat():
    """Process chat queries synchronously - PLAIN TEXT for Joule"""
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

        # CRITICAL FIX: Strip HTML tags for Joule's LLM
        # Joule's generative AI layer can't handle HTML
        import re
        clean_result = re.sub(r'<[^>]+>', '', result)  # Remove HTML tags
        clean_result = clean_result.replace('&nbsp;', ' ')
        clean_result = clean_result.replace('&lt;', '<')
        clean_result = clean_result.replace('&gt;', '>')
        clean_result = clean_result.strip()

        logger.info("✅ Sync processing complete, returning plain text")
        return jsonify({"result": clean_result}), 200

    except Exception as e:
        logger.error(f"Error in chat endpoint: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({"error": f"Error processing query: {str(e)}"}), 500
```

## Alternative: Check if query_processor.py Returns HTML

If `process_query()` is adding HTML formatting, we should fix it there instead:

```python
# In query_processor.py
def process_query(...):
    # ... existing code ...

    # Return plain text instead of HTML
    return plain_text_result  # NOT html_formatted_result
```

## Implementation Plan

1. **Check query_processor.py**: Does it return HTML or plain text?
2. **Strip HTML in server.py**: Add HTML tag removal
3. **Test with Joule**: Verify plain text displays correctly

## Expected Behavior After Fix

**Before (with HTML)**:

```
Response triggered: data[0].result = "<p>HTML content</p>"
Response completed: data = {}  ❌ (LLM fails to process HTML)
```

**After (plain text)**:

```
Response triggered: data[0].result = "Plain text content"
Response completed: data = "Plain text content"  ✅ (LLM passes through)
```

## Files to Modify

1. **server.py** - Add HTML stripping in `/api/chat` endpoint
2. **query_processor.py** (optional) - Return plain text instead of HTML
3. **version.txt** - Update to 1.0.164
