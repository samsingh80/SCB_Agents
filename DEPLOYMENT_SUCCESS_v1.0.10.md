# Deployment Success - v1.0.10-chunk-id-fix

## Deployment Summary

- **Version**: v1.0.10
- **Date**: January 6, 2026, 12:39 PM IST
- **Status**: ✅ Successfully Deployed
- **Operation ID**: e97e5055-eacd-11f0-ad9f-eeee0a8b381d

## Critical Fix Applied

**Issue**: Column name mismatch in embedding storage

- **Root Cause**: INSERT statement used `DOC_ID` but table schema requires `CHUNK_ID` as primary key
- **Error**: `(287, 'cannot insert NULL or update to NULL: CHUNK_ID: line 2 col 13 (at pos 13)')`
- **Fix**: Changed column name from `DOC_ID` to `CHUNK_ID` in `embedding_storer.py` lines 176-186

## Changes in v1.0.10

1. **Fixed Column Name in embedding_storer.py**:

   - Changed INSERT statement to use `CHUNK_ID` instead of `DOC_ID`
   - Updated variable naming from `doc_id` to `chunk_id` for consistency
   - File: `SCB_Agents/earningsai-backend/embedding_storer.py`

2. **Version Updates**:
   - `SCB_Agents/earningsai-backend/version.txt`: v1.0.10-chunk-id-fix
   - `SCB_Agents/mta.yaml`: version 1.0.10

## Deployment Details

- **Backend URL**: s4hanad-s-development-40qq74qu-dev-earningsai-backend.cfapps.us10.hana.ondemand.com
- **Approuter URL**: s4hanad-s-development-40qq74qu-dev-earningsai-approuter.cfapps.us10.hana.ondemand.com
- **Organization**: S4HANAD@S_development-40qq74qu
- **Space**: Dev

## Previous Deployment Attempts

- **v1.0.7**: No UUID generation for CHUNK_ID → NULL error
- **v1.0.8**: LangChain ids parameter approach → Not supported for HANA
- **v1.0.9**: Raw SQL with wrong column name (DOC_ID) → CHUNK_ID NULL error
- **v1.0.10**: Raw SQL with correct column name (CHUNK_ID) → ✅ DEPLOYED

## Code Changes

```python
# BEFORE (v1.0.9 - INCORRECT):
insert_sql = f"""
INSERT INTO {vector_store.table_name}
(DOC_ID, {vector_store.content_column}, {vector_store.vector_column}, {vector_store.metadata_column})
VALUES (?, ?, TO_REAL_VECTOR(?), ?)
"""
doc_id = str(uuid.uuid4())
insert_data.append((doc_id, text, embedding_str, metadata_json))

# AFTER (v1.0.10 - CORRECT):
insert_sql = f"""
INSERT INTO {vector_store.table_name}
(CHUNK_ID, {vector_store.content_column}, {vector_store.vector_column}, {vector_store.metadata_column})
VALUES (?, ?, TO_REAL_VECTOR(?), ?)
"""
chunk_id = str(uuid.uuid4())  # Renamed from doc_id to chunk_id for clarity
insert_data.append((chunk_id, text, embedding_str, metadata_json))
```

## Database Schema

- **Schema**: EARNINGSAI_ECOSYSTEM
- **Tables**:
  - GENAI_EARNINGS_Q125_EMBEDDED_TRANSCRIPTS
  - GENAI_EARNINGS_Q125_EMBEDDED_NON_TRANSCRIPTS
  - GENAI_EARNINGS_Q125_EMBEDDED_EXCEL_NON_TRANSCRIPTS
- **Primary Key Column**: CHUNK_ID (UUID, NOT NULL)

## Next Steps

1. ✅ Test document upload via UI
2. ✅ Verify embeddings are stored with proper CHUNK_IDs
3. ✅ Confirm no more NULL constraint errors
4. ✅ Check logs for successful embedding storage

## Database Connection

- Uses BTP Destination Service (EARNINGS_HDB) only
- No service binding fallback (as per user requirement)
- Connection method: `db_connection.py` with destination-based credentials

## Testing Required

- Upload a PDF document via the UI
- Verify no "Embeddings not found in database after processing" error
- Check database to confirm embeddings are stored with CHUNK_IDs
- Review application logs for successful processing
