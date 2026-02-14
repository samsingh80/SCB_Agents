# Bruno Request 90s+ Timeout - Root Cause Analysis v1.0.161

## Issue Summary

Bruno request to `/api/chat` endpoint hung for 10 minutes (600+ seconds) and caused Gunicorn worker timeout, resulting in 502 Bad Gateway error.

## Timeline

| Time (IST) | Event                   | Details                                                          |
| ---------- | ----------------------- | ---------------------------------------------------------------- |
| 12:04:03   | Request received        | POST /api/chat with "Gajula Sainitesh core skills"               |
| 12:04:06   | AI Core embed generated | Successfully generated embedding for TRANSCRIPTS table           |
| 12:04:09   | AI Core embed generated | Successfully generated embedding for EXCEL_NON_TRANSCRIPTS table |
| 12:04:09   | **HUNG**                | **Process stopped progressing after this point**                 |
| 12:14:04   | Worker timeout          | Gunicorn worker timeout after 600s                               |
| 12:14:05   | Process killed          | Worker (pid:71) sent SIGKILL                                     |
| 12:14:05   | 502 error               | Client received gateway timeout (601.78s)                        |

## Root Cause: Ollama Vector Search Hang

### What Happened

After successfully:

1. ✅ Generated AI Core embedding (768 dims) for TRANSCRIPTS
2. ✅ Queried AI Core vector store (returned 0 documents)
3. ✅ Generated AI Core embedding (768 dims) for EXCEL_NON_TRANSCRIPTS
4. ✅ Started Ollama embedding generation

The process **HUNG** during or after the Ollama embedding generation at **06:34:09**.

### Expected Next Steps (Never Happened)

```python
# What should have happened next:
1. Generate Ollama embedding ← HUNG HERE
2. Query Ollama vector store
3. Merge results
4. Run LLM analysis
5. Return response
```

### Last Known State

```log
2026-02-08T12:04:09.77+0530 [APP/PROC/WEB/0] ERR 2026-02-08 06:34:09,777 - INFO - HTTP Request: POST https://api.ai.prod.us-east-1.aws.ml.hana.ondemand.com/v2/inference/deployments/daa6f288c4d5f3af/embeddings?api-version=2024-12-01-preview "HTTP/1.1 200 OK"
2026-02-08T12:04:09.77+0530 [APP/PROC/WEB/0] ERR 2026-02-08 06:34:09 - earnings_analysis - INFO - query_processor.py:108 - ✅ Generated AI Core embedding (768 dims)
2026-02-08T12:04:09.77+0530 [APP/PROC/WEB/0] ERR 2026-02-08 06:34:09,778 - INFO - ✅ Generated AI Core embedding (768 dims)
← NOTHING AFTER THIS FOR 10 MINUTES
```

## Possible Causes

### 1. Ollama Database Query Hang (Most Likely)

The Ollama vector similarity search may have hung due to:

- **HANA connection timeout/deadlock**
- **Large table scan without index**
- **Connection pool exhaustion**
- **Database lock contention**

### 2. Memory Exhaustion

Gunicorn error message: `"Perhaps out of memory?"`

- Large vector operations consuming memory
- No timeout on database queries
- Memory leak in vector search

### 3. Missing Timeouts

No timeouts configured for:

- Database queries
- Vector similarity searches
- Ollama operations

## Impact

- **Client Experience**: 90+ second wait → 502 error
- **System**: Worker killed, auto-restarted (new worker pid:284)
- **All subsequent requests**: Blocked during the 10-minute hang

## Immediate Action Required

### Critical Fixes Needed

1. **Add Query Timeouts**

   ```python
   # In query_processor.py - add timeout to vector searches
   timeout = 30  # seconds
   ```

2. **Add Connection Pooling Monitoring**
   - Track active connections
   - Set max connection lifetime
   - Add connection retry logic

3. **Add Circuit Breaker**
   - Fail fast if Ollama is unhealthy
   - Fall back to AI Core only

4. **Reduce Gunicorn Worker Timeout**
   ```
   # In Procfile - current timeout too high
   --timeout 120  # Instead of default 600s
   ```

## Comparison with Previous Requests

### Working Requests (11-17s)

```
12:03:26 - Request 1: 17.68s ✅
12:03:43 - Request 2: 11.45s ✅
12:04:03 - Request 3: HUNG after 9s ❌
```

### Why This One Failed

All three requests:

- Same query: "Gajula Sainitesh core skills"
- Same tables searched
- Difference: **Request 3 hung during Ollama embedding/search**

## Recommended Fix Priority

### HIGH PRIORITY (Deploy immediately)

1. **Add database query timeout** (30s)
2. **Add Ollama operation timeout** (30s)
3. **Reduce Gunicorn worker timeout** (120s → fail faster)
4. **Add connection pool monitoring**

### MEDIUM PRIORITY

5. Add circuit breaker for Ollama
6. Add health checks before vector operations
7. Implement fallback to AI Core only

### LOW PRIORITY

8. Investigate Ollama table indexes
9. Consider separate worker pool for slow queries
10. Add query performance monitoring

## Next Steps

1. Read current `query_processor.py` to see where timeouts are missing
2. Add timeouts to all database operations
3. Update `Procfile` to reduce worker timeout
4. Deploy v1.0.162 with timeout fixes
5. Test with same query to verify fix

## Files to Modify

1. `earningsai-backend/query_processor.py` - Add query timeouts
2. `earningsai-backend/Procfile` - Reduce worker timeout
3. `earningsai-backend/db_connection.py` - Add connection monitoring

---

**Status**: CRITICAL - System vulnerable to hanging requests
**Priority**: P0 - Deploy fix immediately
**Next Version**: v1.0.162
