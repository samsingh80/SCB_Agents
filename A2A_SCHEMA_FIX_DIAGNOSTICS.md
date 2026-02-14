# A2A Schema Fix - Diagnostics Guide

## Schema Fix Completed ✓

Tables now have correct structure:
- A2A_MESSAGES: 11 columns (was 7) ✓
- A2A_TASKS: 16 columns (was 13) ✓

## But Chat Still Fails - Need to Analyze Logs

### What to Check in Application Logs

When you test chat now, look for these specific log patterns:

#### 1. Task Creation Logs
```
✅ A2A task created: <task_id>
```
If you see this, task creation is working.

#### 2. Database Persistence Logs
```
✓ Task <task_id> persisted to database
```
If you DON'T see this, database writes are still failing.

#### 3. Capability Router Logs
```
🎯 Classified as capability: <capability_name>
Routing to capability: <capability_name>
```
Check which capability it's routing to.

#### 4. Error Logs to Look For

**Error Pattern A - Still Getting Database Errors:**
```
ERROR - Failed to persist task to database: <error>
ERROR - Failed to update task in database: <error>
```
This means schema fix didn't work or wrong database.

**Error Pattern B - CapabilityRouter Failure:**
```
ERROR - Error in route_to_capability: <error>
ERROR - CapabilityRouter not available
```
This means routing is broken.

**Error Pattern C - Empty Result:**
```
✅ A2A task completed: <task_id>
```
But no actual result content - means capability returned empty.

### Critical Questions for Debugging

1. **Are tasks being created?**
   - Look for: "A2A task created: <uuid>"
   - If NO → Problem in create_task() function
   - If YES → Continue to #2

2. **Are tasks being persisted to database?**
   - Look for: "Task <uuid> persisted to database"
   - If NO → Database write still failing (check connection, privileges)
   - If YES → Continue to #3

3. **What capability is being used?**
   - Look for: "Classified as capability: <name>"
   - Should be: vector_search (for most queries)
   - If wrong capability → Check determine_capability_from_query()

4. **Is CapabilityRouter executing?**
   - Look for: "Routing to capability: <name>"
   - If NO → CapabilityRouter not initialized
   - If YES → Continue to #5

5. **What's the execution result?**
   - Look for: "A2A task completed" or "A2A task failed"
   - Check duration_ms value
   - Check if result has actual content

### SQL Queries to Verify Data

After testing chat, run these queries:

```sql
-- Check if any tasks were created
SELECT COUNT(*) FROM EARNINGSAI_ECOSYSTEM.A2A_TASKS;

-- Check latest task details
SELECT TOP 1
    TASK_ID,
    CAPABILITY,
    STATUS,
    CREATED_AT,
    UPDATED_AT,
    ERROR_MESSAGE,
    DURATION_MS
FROM EARNINGSAI_ECOSYSTEM.A2A_TASKS
ORDER BY CREATED_AT DESC;

-- Check if messages were created
SELECT COUNT(*) FROM EARNINGSAI_ECOSYSTEM.A2A_MESSAGES;

-- Check latest message
SELECT TOP 1
    MESSAGE_ID,
    TASK_ID,
    ROLE,
    SUBSTRING(CONTENT, 1, 100) as CONTENT_PREVIEW,
    CREATED_AT
FROM EARNINGSAI_ECOSYSTEM.A2A_MESSAGES
ORDER BY CREATED_AT DESC;
```

### Possible Root Causes (Post-Schema-Fix)

1. **Wrong Database Connection**
   - App might be connecting to different HANA instance
   - Check: Do embeddings work? If yes, same DB. If no, different DB.

2. **Transaction Rollback**
   - Task created but transaction rolled back due to other error
   - Check: Error logs after "Task created"

3. **CapabilityRouter Returns Empty**
   - Router executes but returns no result
   - Check: vector_search capability - are vector stores loaded?

4. **Response Format Issue**
   - Task completes but UI can't parse response
   - Check: Response JSON structure in logs

### Next Steps

**IMMEDIATELY AFTER TESTING CHAT:**

1. Share the complete log section from when you send the chat message
2. Run the SQL queries above and share results
3. Share the exact error message from UI (if any beyond "No response")

This will tell us exactly where in the flow it's breaking.
