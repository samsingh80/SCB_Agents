# Database Permission Issue - v1.0.45

## Issue Summary

The "Tasks Today" count shows 0 and Agent Health screen shows no data because the application user doesn't have SELECT privileges on the A2A_TASKS table.

## Error Details

```
ERROR - Error getting dashboard stats: (258, "insufficient privilege: Detailed info for this error can be found with guid '0660B38C17825B4BBF161A0294FB1FC4'")
cursor.execute("SELECT COUNT(*) FROM A2A_TASKS")
hdbcli.dbapi.Error: (258, "insufficient privilege")
```

## Root Cause

When the A2A tables were created by `initialize_a2a_tables()` in `table_initializer.py`, they were created in the EARNINGSAI_ECOSYSTEM schema, but the application user (from HANA service binding) was not granted SELECT permissions.

## Solution

You need to connect to HANA as DBADMIN (or schema owner) and grant the necessary permissions.

### Step 1: Get the Application User Name

The application user is defined in your HANA service binding. You can find it in Cloud Foundry:

```bash
cf env earningsai-backend | grep -A 20 "hana"
```

Look for the `user` field - it will be something like `EARNINGSAI_USER` or similar.

### Step 2: Grant Permissions

Connect to HANA as DBADMIN and run these SQL commands (replace `<YOUR_APP_USER>` with the actual username):

```sql
-- Grant SELECT permissions on A2A tables
GRANT SELECT ON EARNINGSAI_ECOSYSTEM.A2A_TASKS TO "<YOUR_APP_USER>";
GRANT SELECT ON EARNINGSAI_ECOSYSTEM.A2A_MESSAGES TO "<YOUR_APP_USER>";
GRANT SELECT ON EARNINGSAI_ECOSYSTEM.AGENT_REGISTRY TO "<YOUR_APP_USER>";

-- Grant INSERT/UPDATE for task creation and message persistence
GRANT INSERT ON EARNINGSAI_ECOSYSTEM.A2A_TASKS TO "<YOUR_APP_USER>";
GRANT UPDATE ON EARNINGSAI_ECOSYSTEM.A2A_TASKS TO "<YOUR_APP_USER>";
GRANT INSERT ON EARNINGSAI_ECOSYSTEM.A2A_MESSAGES TO "<YOUR_APP_USER>";
GRANT INSERT ON EARNINGSAI_ECOSYSTEM.AGENT_REGISTRY TO "<YOUR_APP_USER>";
GRANT UPDATE ON EARNINGSAI_ECOSYSTEM.AGENT_REGISTRY TO "<YOUR_APP_USER>";

-- Verify grants were successful
SELECT GRANTEE, OBJECT_NAME, PRIVILEGE
FROM GRANTED_PRIVILEGES
WHERE GRANTEE = '<YOUR_APP_USER>'
AND SCHEMA_NAME = 'EARNINGSAI_ECOSYSTEM'
AND OBJECT_NAME IN ('A2A_TASKS', 'A2A_MESSAGES', 'AGENT_REGISTRY');
```

### Step 3: Restart Application (if needed)

After granting permissions, you may need to restart the backend app:

```bash
cf restart earningsai-backend
```

### Step 4: Verify Fix

1. Refresh the browser (hard refresh: Cmd+Shift+R on Mac, Ctrl+Shift+R on Windows)
2. Check the Home screen - "Tasks Today" should show actual count
3. Click the "Tasks Today" tile - should navigate to Agent Health screen with data

## Affected Endpoints

1. `/api/dashboard/stats` - Returns 500 error → Shows 0 in UI
2. `/api/agent-health/metrics` - Returns 500 error → Shows "No data" in Agent Health

## Code Locations

- **Backend API**: `earningsai-backend/server.py` lines 2315-2380 (`get_dashboard_stats()`)
- **UI Controller**: `earningsai-ui/webapp/controller/Home.controller.js` (`loadDashboardStats()`)
- **UI View**: `earningsai-ui/webapp/view/Home.view.xml` (Tasks Today tile)

## Long-term Fix

Update `initialize_a2a_tables()` in `earningsai-backend/agents/table_initializer.py` to automatically grant permissions when creating tables:

```python
def initialize_a2a_tables(connection):
    cursor = connection.cursor()

    # ... existing table creation code ...

    # Grant permissions to application user
    app_user = os.environ.get('HANA_USER')  # Get from environment
    if app_user:
        cursor.execute(f"GRANT SELECT ON EARNINGSAI_ECOSYSTEM.A2A_TASKS TO {app_user}")
        cursor.execute(f"GRANT INSERT ON EARNINGSAI_ECOSYSTEM.A2A_TASKS TO {app_user}")
        # ... other grants ...
```

## Impact

- **Severity**: High (dashboard shows incorrect data)
- **User Impact**: Cannot see task statistics or agent metrics
- **Workaround**: None - requires database permission fix
- **Status**: ⚠️ REQUIRES MANUAL DATABASE FIX

## Timeline

- **Deployed**: v1.0.45 at 12:19 PM IST on 09/01/2026
- **Issue Detected**: 12:22 PM IST (user reported "still showing zero")
- **Root Cause Found**: 12:26 PM IST (database permission error in logs)
