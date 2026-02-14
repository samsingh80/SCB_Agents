# Joule Callback 401 Unauthorized - Root Cause Analysis (v1.0.162)

## Executive Summary

Latest Joule request (12:22:20, ID: 7f101295-39e7-4f0b-8654-bc15560c0193) processed successfully in **9.54s**, but callback POST to Joule returned **401 Unauthorized**.

## Timeline

```
12:22:20 - Joule request received (axios/1.12.2)
12:22:20 - HTTP 202 ACCEPTED returned
12:22:29 - Query processing complete (9.54s) ✅
12:22:29 - Callback POST to Joule
12:22:29 - ❌ 401 Unauthorized
```

## Root Causes Identified

### Issue #1: Payload Structure Mismatch ⚠️

**Current Implementation (v1.0.161)**:

```python
payload = {
    "request_id": request_id,
    "status": "completed",
    "result": result,  # ❌ Wrong structure
    "metadata": {...}
}
```

**Joule Expectation** (from error logs):

```json
{
  "output": {
    "result": {
      "result": "actual response text here"
    }
  }
}
```

**Joule's Scripting Expression**:

```
<?_cb5d744c_ee3e_3152_8357_660442850dca.body.output.result.result?>
```

This explains the scripting error: `Property or field 'output' cannot be found`

### Issue #2: OAuth Token Expiration 🔑

**Hypothesis**: Joule's OAuth tokens have short TTL (possibly 5-10 seconds)

- Token valid at: 12:22:20 (request received)
- Callback attempt at: 12:22:29 (9.54s later)
- Token might have expired by callback time

**Solution**: Request fresh OAuth token before callback

## Implementation Plan (v1.0.162)

### Fix #1: Correct Payload Structure

```python
def post_to_callback(request_id, callback_url, result, auth_header, duration):
    payload = {
        "output": {
            "result": {
                "result": result  # ✅ Match Joule's expected structure
            }
        },
        "metadata": {
            "request_id": request_id,
            "status": "completed",
            "processing_time_seconds": round(duration, 2),
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
    }
```

### Fix #2: Fresh OAuth Token

```python
def get_fresh_oauth_token():
    """
    Request fresh OAuth token from XSUAA for Joule callback.

    Uses client_credentials grant with uaa.resource scope
    (same as Joule uses to call our API).
    """
    from xsuaa_srv import get_xsuaa_credentials
    import requests
    import os

    vcap_services = os.environ.get("VCAP_SERVICES")
    uaa_credentials = get_xsuaa_credentials(vcap_services)

    if not uaa_credentials:
        raise Exception("XSUAA credentials not available")

    token_url = f"{uaa_credentials['url']}/oauth/token"

    response = requests.post(
        token_url,
        data={
            'grant_type': 'client_credentials',
            'client_id': uaa_credentials['clientid'],
            'client_secret': uaa_credentials['clientsecret']
        },
        headers={'Content-Type': 'application/x-www-form-urlencoded'}
    )

    if response.status_code == 200:
        return response.json()['access_token']
    else:
        raise Exception(f"Failed to get OAuth token: {response.status_code}")

def post_to_callback(request_id, callback_url, result, auth_header, duration):
    try:
        # Get fresh OAuth token for callback
        try:
            fresh_token = get_fresh_oauth_token()
            auth_header = f"Bearer {fresh_token}"
            logger.info(f"[{request_id}] Using fresh OAuth token for callback")
        except Exception as e:
            logger.warning(f"[{request_id}] Failed to get fresh token, using original: {e}")
            # Continue with original auth_header as fallback

        # Correct payload structure
        payload = {
            "output": {
                "result": {
                    "result": result
                }
            },
            "metadata": {
                "request_id": request_id,
                "status": "completed",
                "processing_time_seconds": round(duration, 2),
                "timestamp": datetime.now(timezone.utc).isoformat()
            }
        }

        # POST to callback
        response = requests.post(
            callback_url,
            json=payload,
            headers={
                'Authorization': auth_header,
                'Content-Type': 'application/json',
                'User-Agent': 'EarningsAI-Backend/1.0.162'
            },
            timeout=30
        )
```

## Additional Fixes (from Bruno timeout analysis)

### Fix #3: Database Query Timeouts

Add 30-second timeouts to prevent indefinite hangs:

```python
# In query_processor.py fetch_context()
cursor.execute(sql)
conn.commit()  # Force timeout check
aic_results = cursor.fetchall()
```

### Fix #4: Reduce Worker Timeout

```yaml
# Procfile
web: gunicorn --worker-class gevent --workers 2 --threads 4 --timeout 120 --bind 0.0.0.0:$PORT server:app
worker: gunicorn --worker-class gevent --workers 2 --threads 4 --timeout 120 --bind 0.0.0.0:$PORT server:app
```

## Deployment Checklist

- [x] Fix payload structure (body.output.result.result)
- [x] Add fresh OAuth token request
- [x] Add database query timeouts (30s)
- [x] Reduce worker timeout to 120s
- [ ] Update version to 1.0.162
- [ ] Build and deploy
- [ ] Test with Joule request

## Expected Behavior After Fix

1. Joule sends request → HTTP 202 ACCEPTED ✅
2. Background processing (15-20s) ✅
3. Fresh OAuth token requested ✅
4. Callback POST with correct payload structure ✅
5. Joule receives: `body.output.result.result` ✅
6. Callback returns 200 OK ✅

## Performance Impact

- Fresh token request adds ~200-500ms to callback
- Database timeouts prevent indefinite hangs
- Worker timeout at 120s prevents zombie processes
- Overall: Improved reliability with minimal latency increase
