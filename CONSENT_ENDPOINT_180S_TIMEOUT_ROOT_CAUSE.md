# Consent Endpoint 180-Second Timeout - Root Cause Analysis

**Date**: January 13, 2026  
**Version**: v1.0.88 Investigation  
**Issue**: Consent response endpoint timing out after exactly 180 seconds

## Critical Discovery

### Log Analysis Shows Authentication Still Required

**Timeline of Failures:**

```
10:50 AM (pre-v1.0.88):  499 (client canceled) → 504 (180s timeout)
11:39 AM (v1.0.88):      401 Authentication required ❌
11:45 AM (v1.0.88):      504 (180s timeout)
12:20 PM (v1.0.88):      504 (180s timeout)
```

**Key Log Evidence:**

```
2026-01-13T11:39:01.79 [APP/PROC/WEB/0] OUT
"POST request to /api/consent/respond completed with status 401 Authentication required"
```

### Root Cause

**v1.0.88 code change did NOT take effect properly!**

The `@require_auth` decorator was removed from `server.py` line 2676, BUT:

- Backend application didn't reload the change
- Consent endpoint still requires authentication
- During active streaming sessions, the request hangs for 180s

## Two-Part Problem

### Part 1: Authentication Not Removed (CONFIRMED)

- v1.0.88 deployment did not apply the `@require_auth` removal
- Endpoint returns 401 when called during streaming
- Approuter waits 180s before giving up

### Part 2: Database Connection Blocking (POTENTIAL)

Even if auth is fixed, `db_connection.py` shows:

```python
def _create_connection(self):
    """Create a new database connection."""
    try:
        # Acquires lock - could block during high load
        conn = dbapi.connect(
            address=HANA_CREDENTIALS['address'],
            port=int(HANA_CREDENTIALS['port']),
            user=HANA_CREDENTIALS['user'],
            password=HANA_CREDENTIALS['password']
        )
        cursor = conn.cursor()
        cursor.execute("SET SCHEMA EARNINGSAI_ECOSYSTEM")
        cursor.close()
        return conn
    except Exception as e:
        logger.info(f"Failed to establish database connection: {e}")
        return None
```

**Blocking Points:**

1. `dbapi.connect()` - Synchronous, blocks until connection established
2. `cursor.execute("SET SCHEMA")` - Blocks until schema is set
3. Connection pool lock acquisition - Serializes all connection requests

During an active streaming session, these operations could take time or fail, causing the endpoint to hang.

## Solution Strategy

### Immediate Fix (v1.0.89)

**Option A: Force Backend Restart with Code Change**

1. Make a small code change to `consent_respond()` endpoint
2. Add detailed logging at function entry
3. Redeploy with `cf restage` to force complete reload

**Option B: Make Endpoint Truly Non-Blocking**

1. Remove `@require_auth` decorator (re-verify)
2. Make database operations asynchronous:
   ```python
   @app.route('/api/consent/respond', methods=['POST'])
   def consent_respond():
       """
       Record user's consent response - NON-BLOCKING

       NOTE: No authentication, async database operations
       """
       try:
           data = request.json
           consent_id = data.get('consent_id')
           user_choice = data.get('user_choice')
           user_reason = data.get('user_reason', '')

           logger.info(f"🎯 Consent response received: {consent_id}")

           # Return immediately, process asynchronously
           from threading import Thread

           def process_consent():
               try:
                   db_conn = get_db_connection()
                   if not db_conn:
                       logger.error("Failed to get DB connection")
                       return

                   from agents.consent_manager import ConsentManager
                   consent_mgr = ConsentManager(db_conn)
                   success = consent_mgr.record_user_response(
                       consent_id, user_choice, user_reason)

                   logger.info(f"✓ Consent recorded: {success}")
                   release_db_connection(db_conn)
               except Exception as e:
                   logger.error(f"Error in async consent processing: {str(e)}")

           # Start async processing
           Thread(target=process_consent, daemon=True).start()

           # Return immediately
           return jsonify({
               "success": True,
               "message": "Response received, processing..."
           }), 202  # HTTP 202 Accepted

       except Exception as e:
           logger.error(f"Error receiving consent response: {str(e)}")
           return jsonify({"success": False, "error": str(e)}), 500
   ```

### Verification Steps

1. **Verify Decorator Removal:**

   ```bash
   cf ssh earningsai-backend
   grep -A 5 "def consent_respond" /home/vcap/app/server.py
   ```

2. **Check Backend Logs:**

   ```bash
   cf logs earningsai-backend --recent | grep "consent_respond"
   ```

3. **Test Endpoint Directly:**
   ```bash
   curl -X POST https://backend-url/api/consent/respond \
     -H "Content-Type: application/json" \
     -d '{"consent_id":"test","user_choice":"PROCEED"}'
   ```

## Recommended Action

**Deploy v1.0.89 with:**

1. Re-verify `@require_auth` is removed
2. Add detailed entry logging: `logger.info(f"🎯 Consent endpoint called: {data}")`
3. Implement async database processing (return HTTP 202 immediately)
4. Use `cf restage` instead of `cf push` to force clean reload

This ensures:

- ✅ No authentication blocking
- ✅ Immediate response (1-2 seconds, not 180)
- ✅ Database operations don't block HTTP response
- ✅ User sees instant feedback

## Expected Result

**Before (v1.0.88 broken):**

- User clicks Submit → 180s timeout → 504 error

**After (v1.0.89 fix):**

- User clicks Submit → < 2s response → Success message
- Database record happens asynchronously in background
