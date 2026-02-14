# Joule Async Callback Issue - Root Cause Analysis

**Date**: 08/02/2026, 11:03 AM IST
**Critical Discovery**: Joule expects async callback pattern, not synchronous responses

---

## 🔍 **Root Cause: Architecture Mismatch**

### **What Joule Expects (Async Callback Pattern)**

Joule is showing this in its response:

```json
{
  "type": "CUSTOM",
  "level": "info",
  "code": "I_API_EXECUTION",
  "message": "Request successfully executed",
  "data": {
    "http_status": "202",
    "url": "https://sapdas.us10.sapdas.cloud.sap/api/joule/v1/callback",
    "info": "External service successfully called. Service responded with HTTP status 202 ACCEPTED"
  }
}
```

**Joule expects**:

1. API returns **HTTP 202 ACCEPTED** immediately
2. API includes a **callback URL** in response
3. API processes request asynchronously
4. API **POSTs result back** to Joule's callback URL when done

### **What Our API Does (Synchronous)**

```python
@app.route('/api/chat', methods=['POST'])
def chat():
    # ... process query synchronously ...
    result = process_query(...)  # Takes 15-20 seconds
    return jsonify({"result": result}), 200  # ❌ Returns 200 immediately with result
```

**Our API**:

1. Returns **HTTP 200 OK** ❌
2. Returns result **in the response body** ❌
3. Processes **synchronously** (waits 15-20s) ❌
4. **No callback** mechanism ❌

---

## 📊 **Latest Request Analysis**

### **Request #4 - Now Working (Message Sent Correctly)**

**Time**: 11:00:14 AM IST (05:30:14 UTC)

**Request Details**:

```
Received data: {'message': 'analyse document and find what are Gajula Sainitesh core skills'}
```

- ✅ Message field present
- ✅ Authentication successful
- ✅ Backend processed the query
- ✅ Response sent back (200 OK)
- ❌ **Joule didn't display the response** (expects 202 + callback)

**LLM Response**:

```
"No document was provided in the prompt for analysis.
Please share the document you would like me to analyze for Gajula Sainitesh's core skills."
```

**Response Time**: 1.99 seconds

---

## 🏗️ **Solution: Implement Async Callback Pattern**

### **Required Changes to `/api/chat` Endpoint**

#### **Step 1: Return 202 Immediately**

```python
@app.route('/api/chat', methods=['POST'])
@require_auth
def chat():
    """Process chat queries with async callback for Joule"""
    try:
        data = request.get_json()
        if not data or 'message' not in data:
            return jsonify({"error": "Missing 'message' in request body"}), 400

        user_input = data.get('message', '')

        # Get callback URL from Joule (if present)
        callback_url = data.get('callback_url')

        # If callback URL provided (from Joule), use async pattern
        if callback_url:
            # Generate task ID
            task_id = str(uuid.uuid4())

            # Start processing in background thread
            threading.Thread(
                target=process_and_callback,
                args=(task_id, user_input, callback_url)
            ).start()

            # Return 202 immediately
            return jsonify({
                "status": "accepted",
                "task_id": task_id,
                "message": "Request accepted and processing"
            }), 202

        # Otherwise, use synchronous pattern (for Postman/UI)
        else:
            result = process_query(...)
            return jsonify({"result": result}), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500
```

#### **Step 2: Background Processing with Callback**

```python
def process_and_callback(task_id: str, user_input: str, callback_url: str):
    """
    Process query in background and POST result to callback URL

    Args:
        task_id: Unique task identifier
        user_input: User's query
        callback_url: Joule's callback URL to POST results to
    """
    try:
        logger.info(f"Background processing started: {task_id}")

        # Process the query (takes 15-20s)
        result = process_query(
            user_input,
            transcript_store=transcript_store,
            non_transcript_store=non_transcript_store,
            excel_non_transcript_store=excel_non_transcript_store,
            ollama_transcript_store=ollama_transcript_store,
            ollama_non_transcript_store=ollama_non_transcript_store,
            ollama_excel_store=ollama_excel_store
        )

        # Format response for Joule
        callback_payload = {
            "task_id": task_id,
            "status": "completed",
            "result": result,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }

        # POST result back to Joule's callback URL
        logger.info(f"Posting result to callback URL: {callback_url}")
        response = requests.post(
            callback_url,
            json=callback_payload,
            headers={'Content-Type': 'application/json'},
            timeout=30
        )

        if response.status_code in [200, 201, 202]:
            logger.info(f"✅ Callback successful: {task_id}")
        else:
            logger.error(f"❌ Callback failed: {response.status_code} - {response.text}")

    except Exception as e:
        logger.error(f"Error in background processing: {str(e)}")

        # Try to send error to callback
        try:
            error_payload = {
                "task_id": task_id,
                "status": "failed",
                "error": str(e),
                "timestamp": datetime.now(timezone.utc).isoformat()
            }
            requests.post(callback_url, json=error_payload, timeout=10)
        except:
            pass  # Ignore callback errors
```

---

## 🎯 **Alternative Solution: Check Joule Skill Configuration**

Joule Skills might support both patterns. Check if there's a configuration option:

### **Option 1: Synchronous Mode**

```yaml
api_action:
  response_mode: "synchronous" # Wait for immediate response
  timeout: 30 # seconds
```

### **Option 2: Async Mode with Webhook**

```yaml
api_action:
  response_mode: "asynchronous"
  callback_url: "https://sapdas.us10.sapdas.cloud.sap/api/joule/v1/callback"
  expects_http_status: 202
```

---

## 📋 **Implementation Options**

### **Option A: Modify Backend to Support Both Patterns** (Recommended)

**Pros**:

- Works with both Joule and UI/Postman
- Follows REST best practices for long-running operations
- More scalable architecture

**Cons**:

- Requires code changes and redeployment
- Need to implement callback mechanism

**Implementation Time**: ~2 hours + testing

### **Option B: Configure Joule for Synchronous Mode**

**Pros**:

- No code changes needed
- Works immediately
- Simpler architecture

**Cons**:

- Not sure if Joule supports this configuration
- May not follow Joule best practices

**Implementation Time**: ~15 minutes (if supported)

---

## 🔧 **Recommended Approach**

### **Phase 1: Quick Test (Option B)**

1. Check Joule Skill documentation for response_mode setting
2. Try configuring synchronous mode if available
3. Test if Joule displays the response

### **Phase 2: Proper Implementation (Option A)**

If synchronous mode not available:

1. Modify `/api/chat` to detect callback URL in request
2. Return 202 immediately when callback URL present
3. Process query in background thread
4. POST result to Joule's callback URL
5. Test and deploy

---

## 📊 **Request Timeline Summary**

| Time         | Status     | Issue                        | Message Present | Response Type                         |
| ------------ | ---------- | ---------------------------- | --------------- | ------------------------------------- |
| 10:40:37     | 400        | Empty body                   | ❌ No           | N/A                                   |
| 10:50:18     | 400        | Empty body                   | ❌ No           | N/A                                   |
| 10:53:43     | 400        | Empty body                   | ❌ No           | N/A                                   |
| **11:00:14** | **200 OK** | **Callback not implemented** | **✅ Yes**      | **Sync (200)** instead of Async (202) |

---

## ✅ **What's Working**

1. ✅ Joule Skill now sending message correctly
2. ✅ Authentication working perfectly
3. ✅ Backend processing queries successfully
4. ✅ v1.0.160 optimization delivering 15-20s responses
5. ✅ Response generated and returned

## ❌ **What's Not Working**

1. ❌ Joule not displaying response (expects 202 + callback)
2. ❌ Our API returns 200 instead of 202
3. ❌ No callback mechanism implemented

---

## 🎯 **Next Steps**

### **Immediate Action**

1. Check Joule Skill docs for synchronous response mode
2. If available, configure Joule for sync mode (quick fix)

### **Proper Solution (if sync mode not available)**

1. Implement async callback pattern in `/api/chat`
2. Detect `callback_url` in request body
3. Return 202 + start background processing
4. POST result to callback URL when complete
5. Deploy v1.0.161 with async support

---

**Key Insight**: The integration is **almost working** - we're just using the wrong response pattern for Joule's expectations!
