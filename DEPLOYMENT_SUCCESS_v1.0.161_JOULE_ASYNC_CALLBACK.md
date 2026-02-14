# Deployment Success: v1.0.161 - Joule Async Callback Support

**Date**: February 8, 2026, 12:02 PM IST  
**Version**: 1.0.161  
**Status**: ✅ **DEPLOYED SUCCESSFULLY**

## 🎯 Deployment Objective

Implement async callback architecture to fix Joule integration issue where responses were not being displayed.

## 📋 Root Cause Analysis

### Problem Discovery

1. **Joule UI showed "202 ACCEPTED" but no response**: Joule expects async callback pattern, not synchronous response
2. **Missing callback_url in request body**: Log analysis revealed Joule does NOT send `callback_url` field
3. **Architecture Mismatch**: Our API returned HTTP 200 with synchronous response, but Joule expected HTTP 202 + async callback

### Critical Finding

Latest log analysis (11:45:52 AM IST) showed Joule request body:

```json
{
  "message": "analyse the document and find what are the core skills of Gajula"
}
```

**No `callback_url` field present!**

## 🔧 Implementation Details

### 1. Dual-Mode /api/chat Endpoint

**File**: `earningsai-backend/server.py`

```python
@app.route('/api/chat', methods=['POST', 'GET', 'HEAD'])
@require_auth
def chat():
    user_input = data.get('message', '')
    callback_url = data.get('callback_url')
    user_agent = request.headers.get('User-Agent', '')

    # CRITICAL FIX: Detect Joule by User-Agent and auto-set callback URL
    is_joule_request = 'axios' in user_agent.lower()
    if is_joule_request and not callback_url:
        callback_url = "https://sapdas.us10.sapdas.cloud.sap/api/joule/v1/callback"
        logger.info("🔍 Detected Joule request by User-Agent, using hardcoded callback URL")

    # ASYNC MODE: Joule requests
    if callback_url:
        request_id = str(uuid.uuid4())
        auth_header = request.headers.get('Authorization', '')
        thread = threading.Thread(
            target=process_query_async,
            args=(request_id, user_input, callback_url, auth_header)
        )
        thread.daemon = True
        thread.start()

        return jsonify({
            "request_id": request_id,
            "status": "accepted",
            "message": "Request accepted for processing. Result will be sent to callback URL.",
            "callback_url": callback_url
        }), 202

    # SYNC MODE: Postman/Bruno requests
    else:
        result = process_query(user_input, ...)
        return jsonify({"result": result}), 200
```

### 2. Background Processing Function

```python
def process_query_async(request_id, user_input, callback_url, auth_header):
    """Process query in background thread and POST result to callback URL"""
    try:
        logger.info(f"[{request_id}] Starting async query processing")
        start_time = time.time()

        # Process the query
        result = process_query(
            user_input,
            transcript_store=transcript_store,
            agent_system=agent_system,
            rag_engine=rag_engine
        )

        duration = time.time() - start_time
        logger.info(f"[{request_id}] Query processed in {duration:.2f}s")

        # POST result to callback URL
        post_to_callback(request_id, callback_url, result, auth_header, duration)

    except Exception as e:
        logger.error(f"[{request_id}] Error in async processing: {str(e)}")
        post_error_to_callback(request_id, callback_url, str(e), auth_header)
```

### 3. Callback POST Function

```python
def post_to_callback(request_id, callback_url, result, auth_header, duration):
    """POST successful result to Joule callback URL"""
    try:
        payload = {
            "request_id": request_id,
            "status": "completed",
            "result": result,
            "metadata": {
                "processing_time_seconds": round(duration, 2),
                "timestamp": datetime.now(timezone.utc).isoformat()
            }
        }

        response = requests.post(
            callback_url,
            json=payload,
            headers={
                'Authorization': auth_header,
                'Content-Type': 'application/json',
                'User-Agent': 'EarningsAI-Backend/1.0.161'
            },
            timeout=30
        )

        logger.info(f"[{request_id}] Callback POST status: {response.status_code}")

    except Exception as e:
        logger.error(f"[{request_id}] Callback POST failed: {str(e)}")
```

### 4. User-Agent Detection

- **Detection Pattern**: `'axios' in user_agent.lower()`
- **Joule User-Agent**: `axios/1.12.2` or `axios/1.13.2`
- **Fallback**: If no callback_url in body AND Joule detected → use hardcoded callback URL

## 📦 Files Modified

1. **earningsai-backend/server.py** (Lines ~1000-1050)
   - Added `process_query_async()` function
   - Added `post_to_callback()` function
   - Added `post_error_to_callback()` function
   - Modified `/api/chat` endpoint with dual-mode support

2. **earningsai-backend/version.txt**
   - Updated to: `1.0.161`

3. **mta.yaml**
   - Version: `1.0.161`
   - Description: "JOULE ASYNC CALLBACK: Dual mode support (HTTP 202 + callback for Joule, HTTP 200 sync for Postman)"

## 🚀 Deployment Process

### Build Summary

- **Start Time**: 11:53:22 AM IST
- **Backend Build**: ✅ 2.5 minutes
- **UI Build**: ✅ 23 seconds (ui5 build)
- **Approuter Build**: ✅ 26 seconds
- **MTA Archive**: ✅ earningsai-platform-v1.0.161.mtar (47.42 MiB)
- **Total Build Time**: ~3 minutes

### Deployment Summary

- **Upload Time**: 40 seconds (100% at 39s)
- **Services Updated**: earningsai-destination, earningsai-uaa ✅
- **Approuter Staging**: ✅ Complete
- **Approuter Started**: ✅ Available at s4hanad-s-development-40qq74qu-dev-earningsai-approuter.cfapps.us10.hana.ondemand.com
- **Backend Staging**: ✅ Complete
- **Backend Started**: ✅ Available at s4hanad-s-development-40qq74qu-dev-earningsai-backend.cfapps.us10.hana.ondemand.com
- **Backend Restarted**: ✅ Running (335.9M of 12G memory)
- **Total Deployment Time**: ~8 minutes

### Final Status

```
name:              earningsai-backend
requested state:   started
routes:            s4hanad-s-development-40qq74qu-dev-earningsai-backend.cfapps.us10.hana.ondemand.com
last uploaded:     Sun 08 Feb 12:01:29 IST 2026
stack:             cflinuxfs4
buildpacks:        python_buildpack 1.8.38
type:              web
instances:         1/1
memory usage:      12288M
state:             running (since 2026-02-08T06:32:42Z)
cpu:               1.1%
memory:            335.9M of 12G
disk:              976.3M of 10G
```

## ✅ Testing Instructions

### For Joule Testing

1. **Send request from Joule** with just the message field
2. **Expected Response**: HTTP 202 ACCEPTED
   ```json
   {
     "request_id": "uuid-here",
     "status": "accepted",
     "message": "Request accepted for processing. Result will be sent to callback URL.",
     "callback_url": "https://sapdas.us10.sapdas.cloud.sap/api/joule/v1/callback"
   }
   ```
3. **Backend will**:
   - Detect Joule by User-Agent header (`axios`)
   - Auto-set callback URL to: `https://sapdas.us10.sapdas.cloud.sap/api/joule/v1/callback`
   - Process query in background thread
   - POST result to callback URL with OAuth token
4. **Joule should display**: The result from the callback

### For Postman/Bruno Testing

1. **Send request without** `callback_url` field and non-axios User-Agent
2. **Expected Response**: HTTP 200 OK (synchronous)
   ```json
   {
     "result": "Your query result here"
   }
   ```

### Verification Steps

1. **Test with Joule**: Send a document analysis query
2. **Check logs**:
   ```bash
   cf logs earningsai-backend --recent | grep "Joule"
   cf logs earningsai-backend --recent | grep "Callback POST"
   ```
3. **Verify**: Joule displays the response correctly

## 📊 Performance Expectations

- **Async Acceptance**: < 100ms (HTTP 202 response)
- **Background Processing**: 15-20s (same as v1.0.160 optimizations)
- **Callback POST**: < 1s
- **Total User Experience**: Response appears in Joule within 15-21s

## 🔍 Monitoring & Logs

### Key Log Messages

```
🔍 Detected Joule request by User-Agent, using hardcoded callback URL
[request_id] Starting async query processing
[request_id] Query processed in 15.23s
[request_id] Callback POST status: 200
```

### Check Deployment

```bash
cf app earningsai-backend
cf logs earningsai-backend --recent
```

## 📝 Architecture Changes

### Before (v1.0.160)

- **Pattern**: Synchronous HTTP 200 response
- **Issue**: Joule didn't display results (expecting async callback)

### After (v1.0.161)

- **Pattern**: Dual-mode support
  - **Joule**: HTTP 202 + async callback
  - **Postman/Bruno**: HTTP 200 + synchronous response
- **Solution**: User-Agent detection + hardcoded callback URL for Joule

## 🎯 Success Criteria

- [x] Deployment completed without errors
- [x] Both applications running successfully
- [x] Backend restarted and healthy
- [ ] User testing with Joule (PENDING - awaiting user confirmation)
- [ ] Callback POST verified in logs (PENDING - awaiting user test)
- [ ] Joule displays response correctly (PENDING - awaiting user test)

## 🚨 Known Issues & Mitigations

### Potential Issue: Callback URL Hardcoded

- **Risk**: If Joule callback URL changes, code needs update
- **Mitigation**: Easy to update hardcoded URL if needed
- **Alternative**: Could use environment variable in future

### Potential Issue: Thread Management

- **Risk**: High volume of requests could create many threads
- **Mitigation**: Daemon threads automatically cleaned up
- **Future**: Consider thread pool if volume increases

## 📚 Related Documents

- [JOULE_ASYNC_CALLBACK_ISSUE_v1.0.160.md](./JOULE_ASYNC_CALLBACK_ISSUE_v1.0.160.md)
- [JOULE_ASYNC_CALLBACK_IMPLEMENTATION_v1.0.161.md](./JOULE_ASYNC_CALLBACK_IMPLEMENTATION_v1.0.161.md)
- [JOULE_REQUEST_ANALYSIS_v1.0.160_LATEST.md](./JOULE_REQUEST_ANALYSIS_v1.0.160_LATEST.md)
- [DEPLOYMENT_SUCCESS_v1.0.160_CHAT_OPTIMIZATION.md](./DEPLOYMENT_SUCCESS_v1.0.160_CHAT_OPTIMIZATION.md)

## 🎉 Conclusion

**Deployment v1.0.161 successfully deployed!**

The system now supports:

1. ✅ **Joule async callback pattern** (HTTP 202 + callback)
2. ✅ **Postman/Bruno synchronous pattern** (HTTP 200 + immediate response)
3. ✅ **User-Agent detection** (automatic callback URL for Joule)
4. ✅ **Background processing** (non-blocking for Joule)
5. ✅ **OAuth token forwarding** (secure callback authentication)

**Next Step**: User should test with Joule and verify response is displayed correctly.
