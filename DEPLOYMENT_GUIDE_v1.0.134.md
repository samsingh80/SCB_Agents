# Deployment Guide - v1.0.134: OLLAMA DIMENSION FIX

**Version:** 1.0.134  
**Critical Fix:** Dimension mismatch error (768 vs 3072)  
**Requires:** Manual HANA table creation BEFORE deployment

---

## 🚨 CRITICAL: The Real Problem

**Error from v1.0.133:**
```
Error: (270, 'not enough values: the input dimension 768 does not match 
the vector dimension constraint of 3072 in "EMBEDDING" column')
```

**Root Cause:**
- Ollama (nomic-embed-text) generates **768-dimension** embeddings
- Existing HANA tables are configured for **3072-dimension** embeddings (AI Core text-embedding-3-large)
- Cannot store 768-dim vectors in 3072-dim table columns

**Solution:**
- Create **separate Ollama-specific tables** with 768-dim vector columns
- Use direct SQL insertion (bypassing HanaDB wrapper complexity)
- Simplify storage logic significantly

---

## 📋 Pre-Deployment Steps (MANDATORY)

### Step 1: Create Ollama Tables in HANA

**IMPORTANT:** These tables MUST be created BEFORE deploying v1.0.134

Connect to HANA database and run:

```sql
-- Create Ollama-specific embedding tables with 768-dimension vectors

-- Table for non-transcript PDFs (768-dim Ollama embeddings)
CREATE COLUMN TABLE EARNINGSAI_ECOSYSTEM.GENAI_EARNINGS_OLLAMA_EMBEDDED_NON_TRANSCRIPTS (
    CHUNK_ID NVARCHAR(36) PRIMARY KEY,
    CHUNK_TEXT NCLOB,
    EMBEDDING REAL_VECTOR(768),
    CHUNK_METADATA NCLOB
);

-- Table for transcript PDFs (768-dim Ollama embeddings)  
CREATE COLUMN TABLE EARNINGSAI_ECOSYSTEM.GENAI_EARNINGS_OLLAMA_EMBEDDED_TRANSCRIPTS (
    CHUNK_ID NVARCHAR(36) PRIMARY KEY,
    CHUNK_TEXT NCLOB,
    EMBEDDING REAL_VECTOR(768),
    CHUNK_METADATA NCLOB
);

-- Table for Excel files (768-dim Ollama embeddings)
CREATE COLUMN TABLE EARNINGSAI_ECOSYSTEM.GENAI_EARNINGS_OLLAMA_EMBEDDED_EXCEL_NON_TRANSCRIPTS (
    CHUNK_ID NVARCHAR(36) PRIMARY KEY,
    CHUNK_TEXT NCLOB,
    EMBEDDING REAL_VECTOR(768),
    CHUNK_METADATA NCLOB
);
```

### Step 2: Verify Tables Were Created

```sql
SELECT TABLE_NAME, COLUMN_NAME, DATA_TYPE_NAME 
FROM SYS.TABLE_COLUMNS 
WHERE SCHEMA_NAME = 'EARNINGSAI_ECOSYSTEM' 
  AND TABLE_NAME LIKE 'GENAI_EARNINGS_OLLAMA%'
ORDER BY TABLE_NAME, POSITION;
```

Expected output: 12 rows (4 columns × 3 tables)

---

## ✅ Changes Implemented in v1.0.134

### 1. Added Ollama Table Names (env_config.py)

```python
# Ollama-specific table names (768-dimension embeddings from nomic-embed-text)
OLLAMA_TABLE_NAMES = {
    "transcript": "GENAI_EARNINGS_OLLAMA_EMBEDDED_TRANSCRIPTS",
    "non_transcript": "GENAI_EARNINGS_OLLAMA_EMBEDDED_NON_TRANSCRIPTS",
    "excel_non_transcript": "GENAI_EARNINGS_OLLAMA_EMBEDDED_EXCEL_NON_TRANSCRIPTS"
}
```

### 2. Simplified Storage Logic (ollama_processor.py)

**Removed:**
- HanaDB wrapper initialization
- AI Core embedding model setup
- Destination service credential fetching
- Complex GenAIHubProxyClient initialization
- ~100 lines of unnecessary complexity

**New Approach:**
- Direct SQL INSERT with `TO_REAL_VECTOR()` for 768-dim embeddings
- Batch insert for efficiency
- Proper transaction management (commit/rollback)
- Uses dedicated Ollama tables

**Key Code:**
```python
insert_query = f"""
INSERT INTO {full_table_name} 
(CHUNK_ID, CHUNK_TEXT, EMBEDDING, CHUNK_METADATA)
VALUES (?, ?, TO_REAL_VECTOR(?), ?)
"""

cursor.executemany(insert_query, batch_data)
conn.commit()
```

---

## 📊 Table Comparison

| Aspect | AI Core Tables | Ollama Tables |
|--------|---------------|---------------|
| Embedding Dimensions | 3072 | 768 |
| Model | text-embedding-3-large | nomic-embed-text |
| Table Prefix | `GENAI_EARNINGS_Q125_` | `GENAI_EARNINGS_OLLAMA_` |
| Storage Method | HanaDB wrapper | Direct SQL |
| Use Case | Standard documents | Copyright-protected docs |

---

## 🚀 Deployment Process

### Build and Deploy

```bash
# Navigate to project
cd /Users/i550094/agents/scb_pa_final/SCB_Agents

# Build MTA
mbt build -t ./

# Deploy
cf deploy earningsai-platform_1.0.134.mtar
```

---

## 🔍 Post-Deployment Verification

### 1. Upload Copyright Document

Upload a document with copyright notice to trigger:
- GateKeeper detection
- Auto-routing to Local AI
- Ollama embedding generation
- Storage in Ollama tables

### 2. Check Progress Messages

Expected sequence:
```
✓ Extracting document content...
✓ Chunking document content...
✓ Generating embeddings for X chunks...
✓ Embedded X/X chunks...
✓ Storing embeddings in database...
✓ Document processing complete
```

**NO MORE:**
- ❌ Dimension mismatch errors
- ❌ "network error" after processing
- ❌ False "complete" messages

### 3. Verify Database Storage

```sql
-- Check Ollama embeddings were stored
SELECT 
    COUNT(*) as total_chunks,
    JSON_VALUE(CHUNK_METADATA, '$.source_file') as filename,
    JSON_VALUE(CHUNK_METADATA, '$.embedding_provider') as provider
FROM EARNINGSAI_ECOSYSTEM.GENAI_EARNINGS_OLLAMA_EMBEDDED_NON_TRANSCRIPTS
GROUP BY JSON_VALUE(CHUNK_METADATA, '$.source_file'),
         JSON_VALUE(CHUNK_METADATA, '$.embedding_provider');
```

Expected: Rows with `provider = 'ollama'`

---

## 📝 Files Modified

| File | Changes | Lines |
|------|---------|-------|
| `env_config.py` | Added OLLAMA_TABLE_NAMES | 15-20 |
| `ollama_processor.py` | Simplified _store_embeddings method | 220-340 |
| `version.txt` | Updated to 1.0.134 | 1 |
| `mta.yaml` | Updated version and description | 3-4 |
| `database/create_ollama_tables.sql` | New file for table creation | All |

---

## 🎯 Key Improvements

1. **Correct Dimensions**: 768-dim tables for 768-dim embeddings
2. **Simplified Code**: Removed 100+ lines of unnecessary complexity
3. **Direct SQL**: Faster, more reliable storage
4. **Better Separation**: Ollama embeddings in dedicated tables
5. **Proper Error Handling**: Real errors, no false positives

---

## 🔄 Version History

- v1.0.132 → v1.0.133: Fixed ImportError (wrong function name)
- v1.0.133 → v1.0.134: Fixed dimension mismatch (768 vs 3072) ✅

---

## ⚠️ Important Notes

1. **Tables MUST exist before deployment** - Code will fail otherwise
2. **Dimension must match** - 768 for Ollama, 3072 for AI Core
3. **Separate tables** - Ollama and AI Core embeddings isolated
4. **Direct SQL** - No HanaDB wrapper needed for Ollama storage
5. **Metadata tracking** - All chunks tagged with `embedding_provider: 'ollama'`

---

**Prepared by:** Cline AI Assistant  
**Date:** January 22, 2026  
**Status:** Ready for deployment after table creation
