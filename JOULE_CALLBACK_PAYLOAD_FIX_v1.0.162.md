# Joule Callback Payload Structure Fix - v1.0.162

## Issue Discovery

Joule Skill logs show scripting error when trying to parse callback response:

```json
{
  "timestamp": 1770532486258,
  "error": "EL1008E: Property or field 'output' cannot be found on object of type 'Map'",
  "invalid_expression": "<?_cb5d744c_ee3e_3152_8357_660442850dca.body.output.result.result?>"
}
```

## Root Cause

**Current Callback Payload (v1.0.161):**

```python
payload = {
    "request_id": request_id,
    "status": "completed",
    "result": result,  # ❌ WRONG - flat structure
    "metadata": {...}
}
```

**Joule Expectation:**
Joule scripting engine expects: `body.output.result.result`

This means the nested path must be:

```
response.body
  └── output
      └── result
          └── result: "<actual AI result here>"
```

## Solution

Update `post_to_callback()` function in `server.py`:

```python
def post_to_callback(request_id, callback_url, result, auth_header, duration):
    """POST successful result to Joule callback URL with correct nested structure"""
```
