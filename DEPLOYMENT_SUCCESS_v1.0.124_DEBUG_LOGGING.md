# Deployment v1.0.124 - Debug Logging for Consent Database Update

**Date**: January 19, 2026, 7:00 PM IST  
**Version**: 1.0.124  
**Status**: Deployment In Progress

## Deployment Summary

v1.0.124 adds comprehensive diagnostic logging to `consent_manager.py` to identify why USER_CHOICE remains NULL in the database when users respond to consent requests.

## Problem Being Diagnosed

**Issue**: User types "3" for Local AI consent, UI shows "Submitting your response..." but backend polling loop never detects the consent response in the database.

**Database Evidence**:

```sql
SELECT * FROM EARNINGSAI_ECOSYSTEM.USER_CONSENTS;
-- Shows: USER_CHOICE = NULL, CONSENT_STATUS = pending
-- Expected: USER_CHOICE = local_ai, CONSENT_STATUS = responded
```

## Changes Implemented

### 1. Enhanced Diagnostic Logging in `consent_manager.py`

**Location**: `earningsai-backend/agents/consent_manager.py` (lines 155-237)

**Added Logging Points**:

```python
def record_user_response(self, consent_id: str, user_choice: str, user_reason: Optional[str] = None) -> bool:
    try:
        # 1. Function entry logging
        logger.info(f"🔍 [CONSENT_DEBUG] Starting record_user_response for consent_id={consent_id}, user_choice={user_choice}")

        # 2. Status mapping logging
        status_mapping = {
            'approve_anyway': 'approved',
            'local_processing': 'approved_local',
            'reject': 'rejected',
            'local_ai': 'responded'  # NEW: Added 'local_ai' mapping
        }
        consent_status = status_mapping.get(user_choice, 'responded')
        logger.info(f"🔍 [CONSENT_DEBUG] Mapped user_choice '{user_choice}' to consent_status '{consent_status}'")

        # 3. SQL execution logging
        sql = """UPDATE "USER_CONSENTS" SET "CONSENT_STATUS" = ?, "USER_CHOICE" = ?, "USER_REASON" = ?, "RESPONDED_AT" = CURRENT_TIMESTAMP WHERE "CONSENT_ID" = ?"""
        params = (consent_status, user_choice, user_reason, consent_id)
        logger.info(f"🔍 [CONSENT_DEBUG] Executing UPDATE with params: status={consent_status}, choice={user_choice}, reason={user_reason}, id={consent_id}")

        cursor.execute(sql, params)

        # 4. Row count logging
        rows_affected = cursor.rowcount
        logger.info(f"🔍 [CONSENT_DEBUG] UPDATE affected {rows_affected} rows")

        self.db_connection.commit()
        logger.info(f"🔍 [CONSENT_DEBUG] Transaction committed")

        # 5. Explicit error if no rows affected
        if rows_affected == 0:
            logger.error(f"❌ [CONSENT_DEBUG] UPDATE affected 0 rows - consent_id '{consent_id}' not found!")
            return False

        return True
    except Exception as e:
        logger.error(f"❌ [CONSENT_DEBUG] Exception: {str(e)}", exc_info=True)
        return False
```

### 2. Added Missing 'local_ai' Mapping

**Issue**: The `status_mapping` dict was missing an entry for `'local_ai'`, causing it to default to `'responded'`.

**Fix**: Added explicit mapping: `'local_ai': 'responded'`

### 3. Version Updates

- **Backend**: `earningsai-backend/version.txt` → `1.0.124`
- **MTA**: `mta.yaml` version → `1.0.124`
- **Description**: "DEBUG LOGGING: Added comprehensive logging to consent_manager.py to diagnose why USER_CHOICE remains NULL in database"

## Deployment Process

1. ✅ MTA Build Completed: `earningsai-platform_1.0.124.mtar` (49.7 MB)
2. 🔄 Cloud Foundry Deployment In Progress
3. ⏳ Awaiting deployment completion

## What the Logs Will Reveal

When the user tests the consent workflow after deployment, the backend logs will show:

1. **Whether `record_user_response()` is being called**
   - If no CONSENT_DEBUG logs appear → endpoint not receiving request or exception before function call

2. **What parameters are received**
   - consent_id value
   - user_choice value ('local_ai' expected)
   - Whether they match the database records

3. **SQL execution results**
   - Whether UPDATE statement is executed
   - How many rows are affected (0 = consent_id not found in database)

4. **Any exceptions**
   - Full stack trace if database error occurs
   - Connection issues
   - Transaction failures

## Testing Instructions

After deployment completes:

### 1. Test Consent Workflow

```bash
# User action: Upload copyright-protected document
# User action: Type "3" when prompted for consent
# Expected: Consent should be accepted, processing should continue
```

### 2. Capture Backend Logs

```bash
cf logs earningsai-backend --recent | grep CONSENT_DEBUG > consent_debug_v1.0.124.log
```

### 3. Analyze Log Output

Look for the following patterns:

**Pattern A - Function Not Called**:

```
# NO CONSENT_DEBUG logs → POST /api/consent/respond not reaching record_user_response()
# Root cause: api_proxy.py exception or early return
```

**Pattern B - Consent ID Mismatch**:

```
🔍 [CONSENT_DEBUG] Starting record_user_response for consent_id=abc-123...
🔍 [CONSENT_DEBUG] UPDATE affected 0 rows - consent_id 'abc-123' not found!
# Root cause: consent_id in request doesn't match database records
```

**Pattern C - Exception Before UPDATE**:

```
🔍 [CONSENT_DEBUG] Starting record_user_response for consent_id=abc-123...
❌ [CONSENT_DEBUG] Exception: <error message>
# Root cause: Database connection, parameter validation, or cursor error
```

**Pattern D - Transaction Issue**:

```
🔍 [CONSENT_DEBUG] UPDATE affected 1 rows
🔍 [CONSENT_DEBUG] Transaction committed
# But database still shows NULL → Commit not actually persisting
# Root cause: Transaction isolation or connection pooling issue
```

## Expected Next Steps

Based on log analysis:

### If Pattern A (Function Not Called)

→ v1.0.125: Fix `api_proxy.py` to ensure `record_user_response()` is called

### If Pattern B (ID Mismatch)

→ v1.0.125: Debug consent_id generation and transmission from UI → backend

### If Pattern C (Exception)

→ v1.0.125: Fix specific exception (connection, validation, etc.)

### If Pattern D (Transaction Issue)

→ v1.0.125: Add explicit commit/connection management

## Files Modified

```
earningsai-backend/
├── agents/
│   └── consent_manager.py          # Added debug logging to record_user_response()
└── version.txt                      # Updated to 1.0.124

mta.yaml                             # Updated version to 1.0.124
deploy_v1.0.124.sh                   # Created deployment script
```

## Deployment Commands

```bash
# Build
mbt build

# Deploy
cf deploy mta_archives/earningsai-platform_1.0.124.mtar

# Check status
cf apps | grep earningsai

# Restart backend (after deployment)
cf restart earningsai-backend --strategy rolling

# Capture logs
cf logs earningsai-backend --recent | grep CONSENT_DEBUG
```

## Critical Success Criteria

✅ Deployment completes without errors  
✅ earningsai-backend app starts successfully  
⏳ User tests consent workflow (upload copyright doc → type "3")  
⏳ Backend logs captured with CONSENT_DEBUG entries  
⏳ Log analysis reveals exact failure point  
⏳ v1.0.125 fix implemented based on diagnostic evidence

## Timeline

- **18:56 IST**: MTA build started
- **18:59 IST**: Build completed (49.7 MB archive)
- **19:00 IST**: Deployment to Cloud Foundry initiated
- **19:00+ IST**: Awaiting deployment completion and app restart

---

**Next Action**: Monitor deployment completion, then have user test consent workflow and capture backend logs with `grep CONSENT_DEBUG`.
