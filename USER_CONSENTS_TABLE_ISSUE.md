# CRITICAL: USER_CONSENTS Table Missing - System Hanging

**Status:** 🔴 BLOCKING ISSUE  
**Priority:** P0 - Critical  
**Impact:** Consent flow completely broken, system hangs during document upload

## Problem

The system is **hanging indefinitely** at "Verifying document for security and compliance" because:

1. GateKeeper detects copyright correctly ✅
2. Tries to create consent request in database ❌
3. USER_CONSENTS table doesn't exist ❌
4. Database operation fails ❌
5. System waits for consent that will never be created 🔄 **← HANGS HERE**

## Root Cause

The `consent_manager.py` uses SQL syntax not supported by SAP HANA:

```python
CREATE TABLE IF NOT EXISTS "USER_CONSENTS" (...)  # ❌ Not supported in HANA
```

The table creation fails silently, so when consent is needed, the INSERT fails and the system hangs.

## Evidence from Logs

```
🤖 INTERACTIVE MODE: Copyright detected - requesting user consent
ERROR - Error creating consent table: (257, 'sql syntax error: incorrect syntax near "IF"')
ERROR - Error creating consent request: (259, 'invalid table name: Could not find table/view USER_CONSENTS')
ERROR - Error in validate_document: (259, 'invalid table name: Could not find table/view USER_CONSENTS')
```

Then the system tries to wait for consent response, but since the consent request was never created in the database, it waits forever (300 second timeout).

## Immediate Fix Required

### Step 1: Create the USER_CONSENTS Table

Run this SQL in **HANA Cloud** (SAP BTP Cockpit → HANA Cloud → SQL Console):

```sql
CREATE COLUMN TABLE "EARNINGSAI_ECOSYSTEM"."USER_CONSENTS" (
    "CONSENT_ID" NVARCHAR(36) PRIMARY KEY,
    "TASK_ID" NVARCHAR(36),
    "SESSION_ID" NVARCHAR(50),
    "USER_ID" NVARCHAR(100),
    "FILENAME" NVARCHAR(255),
    "FILE_PATH" NVARCHAR(500),
    "FILE_TYPE" NVARCHAR(50),
    "COPYRIGHT_INFO" NCLOB,
    "VALIDATION_RESULT" NCLOB,
    "CONSENT_STATUS" NVARCHAR(20),
    "USER_CHOICE" NVARCHAR(50),
    "USER_REASON" NVARCHAR(500),
    "CREATED_AT" TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    "RESPONDED_AT" TIMESTAMP,
    "EXPIRES_AT" TIMESTAMP
);

GRANT SELECT, INSERT, UPDATE, DELETE ON "EARNINGSAI_ECOSYSTEM"."USER_CONSENTS" TO DBADMIN;
```

### Step 2: Restart the Backend App

After creating the table, restart the backend to clear any stuck processes:

```bash
cf restart earningsai-backend
```

### Step 3: Test Again

Upload the document again. Now it should:

1. Detect copyright ✅
2. Create consent request in database ✅
3. Show consent dialog in UI ✅
4. Wait for your decision ✅

## How to Create the Table

### Option 1: SAP BTP Cockpit (Recommended)

1. Go to SAP BTP Cockpit
2. Navigate to **Cloud Foundry** → **Spaces** → **Dev**
3. Find **HANA Cloud** instance → **Open in SAP HANA Cockpit**
4. Go to **Database Explorer**
5. Select **EARNINGSAI_ECOSYSTEM** schema
6. Open **SQL Console**
7. Paste and execute the CREATE TABLE SQL above

### Option 2: Python Script

If you have direct database access, I can create a Python script to create the table.

## Why This Happened

1. **Bad SQL Syntax**: The consent_manager.py uses `CREATE TABLE IF NOT EXISTS` which doesn't work in HANA
2. **Silent Failure**: The error was logged but not handled properly
3. **Missing Validation**: System should have checked if table exists before trying to use it
4. **No Timeout Handling**: When consent creation fails, system still waits indefinitely

## Long-term Fix Needed

After the immediate fix, we need to:

1. ✅ **Fix consent_manager.py** to use HANA-compatible table creation
2. ✅ **Add proper error handling** - if consent creation fails, return ERROR instead of hanging
3. ✅ **Add table existence check** before attempting operations
4. ✅ **Implement timeout with fallback** - if consent times out, reject or require manual approval

## Current System State

- ✅ v1.0.82 deployed with correct decision logic
- ✅ Copyright detection working
- ✅ Interactive mode triggering
- ❌ **DATABASE TABLE MISSING**
- ❌ Consent creation failing
- ❌ System hanging on validation

**Action Required:** Create the USER_CONSENTS table immediately to unblock the system.
