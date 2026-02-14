# Hybrid Search Implementation Plan
## Querying Both Ollama (768-dim) and AI Core (3072-dim) Embeddings

### 🚨 The Core Challenge

**Mathematical Constraint:**
- Cosine similarity requires **matching dimensions**
- You CANNOT compute similarity between 768-dim and 3072-dim vectors
- Each embedding space is independent

**Why Different Dimensions?**
- Ollama (nomic-embed-text): 768 dimensions
- AI Core (text-embedding-3-large): 3072 dimensions
- Different models, different semantic spaces

---

### ✅ Solution: Hybrid Search Architecture

```
User Question: "What are the earnings for Q4?"
         ↓
    ┌────────────────┐
    │ Dual Embedding │
    ├────────────────┤
    │ 1. AI Core     │ → 3072-dim embedding
    │ 2. Ollama      │ → 768-dim embedding
    └────────────────┘
         ↓
    ┌─────────────────────────────────────┐
    │      Parallel Search                │
    ├─────────────────────────────────────┤
    │ AI Core Tables (3072-dim)           │
    │  → Similarity search with AI Core   │
    │     embedding                       │
    │  → Returns top-K results (Score A)  │
    ├─────────────────────────────────────┤
    │ Ollama Tables (768-dim)             │
    │  → Similarity search with Ollama    │
    │     embedding                       │
    │  → Returns top-K results (Score B)  │
    └─────────────────────────────────────┘
         ↓
    ┌────────────────┐
    │ Result Merger  │
    ├────────────────┤
    │ • Normalize    │
    │ • Re-rank      │
    │ • Deduplicate  │
    └────────────────┘
         ↓
    Top-K Combined Results
```

---

### 📋 Implementation Steps

#### Phase 1: Create Ollama Tables ✅ (Already Done in v1.0.134)

Tables with 768-dim vectors:
- `GENAI_EARNINGS_OLLAMA_EMBEDDED_NON_TRANSCRIPTS`
- `GENAI_EARNINGS_OLLAMA_EMBEDDED_TRANSCRIPTS`
- `GENAI_EARNINGS_OLLAMA_EMBEDDED_EXCEL_NON_TRANSCRIPTS`

#### Phase 2: Implement Hybrid Query Engine

**2.1 Extend db_connection.py to Load Both Vector Stores**

```python
def load_all_vector_stores():
    """Load both AI Core and Ollama vector stores"""
    
    # Existing AI Core stores (3072-dim)
    ai_core_stores = {
        'transcript': load_ai_core_store('transcript'),
        'non_transcript': load_ai_core_store('non_transcript'),
        'excel': load_ai_core_store('excel_non_transcript')
    }
    
    # New: Ollama stores (768-dim)
    ollama_stores = {
        'transcript': load_ollama_store('transcript'),
        'non_transcript': load_ollama_store('non_transcript'),
        'excel': load_ollama_store('excel_non_transcript')
    }
    
    return {
        'ai_core': ai_core_stores,
        'ollama': ollama_stores
    }

def load_ollama_store(store_type):
    """Load Ollama vector store with 768-dim embeddings"""
    from langchain_community.vectorstores import HanaDB
    from env_config import OLLAMA_TABLE_NAMES, SCHEMA_NAME
    
    conn = get_db_connection()
    
    # Use a dummy embedding model (we'll provide embeddings directly)
    # Or initialize Ollama embedding model
    from ollama_client import OllamaClient
    ollama_client = OllamaClient()
    
    # Create custom embedding wrapper
    class OllamaEmbeddingWrapper:
        def embed_query(self, text):
            return ollama_client.embed_text(text)
        def embed_documents(self, texts):
            return [ollama_client.embed_text(t) for t in texts]
    
    embedding = OllamaEmbeddingWrapper()
    
    table_name = OLLAMA_TABLE_NAMES[store_type]
    
    vector_store = HanaDB(
        connection=conn,
        embedding=embedding,
        table_name=table_name,
        content_column="CHUNK_TEXT",
        metadata_column="CHUNK_METADATA",
        vector_column="EMBEDDING"
    )
    
    return vector_store
```

**2.2 Create Hybrid Search Function**

```python
def hybrid_search(
    question: str,
    vector_stores: dict,
    k: int = 5,
    alpha: float = 0.5  # Weight: 0=all Ollama, 1=all AI Core
) -> List[Document]:
    """
    Perform hybrid search across both AI Core and Ollama embeddings
    
    Args:
        question: User's query
        vector_stores: Dict with 'ai_core' and 'ollama' stores
        k: Number of results to return
        alpha: Weighting factor for combining scores
    
    Returns:
        Combined and re-ranked results
    """
    from ollama_client import OllamaClient
    
    # Step 1: Generate embeddings for question using BOTH models
    ai_core_embedding = ai_core_model.embed_query(question)
    
    ollama_client = OllamaClient()
    ollama_embedding = ollama_client.embed_text(question)
    
    # Step 2: Search AI Core tables (3072-dim)
    ai_core_results = []
    for store_name, store in vector_stores['ai_core'].items():
        try:
            results = store.similarity_search_by_vector(
                ai_core_embedding,
                k=k
            )
            # Tag with source and model
            for r in results:
                r.metadata['embedding_source'] = 'ai_core'
                r.metadata['store_type'] = store_name
            ai_core_results.extend(results)
        except Exception as e:
            logger.warning(f"AI Core search failed for {store_name}: {e}")
    
    # Step 3: Search Ollama tables (768-dim)
    ollama_results = []
    for store_name, store in vector_stores['ollama'].items():
        try:
            results = store.similarity_search_by_vector(
                ollama_embedding,
                k=k
            )
            # Tag with source and model
            for r in results:
                r.metadata['embedding_source'] = 'ollama'
                r.metadata['store_type'] = store_name
            ollama_results.extend(results)
        except Exception as e:
            logger.warning(f"Ollama search failed for {store_name}: {e}")
    
    # Step 4: Combine and re-rank results
    combined_results = merge_and_rerank(
        ai_core_results,
        ollama_results,
        k=k,
        alpha=alpha
    )
    
    return combined_results

def merge_and_rerank(
    ai_core_results: List,
    ollama_results: List,
    k: int,
    alpha: float
) -> List:
    """
    Merge results from both embedding spaces
    
    Strategies:
    1. Simple: Concatenate and take top-K by score
    2. Weighted: Apply alpha weighting
    3. Reciprocal Rank Fusion (RRF)
    """
    # Strategy 3: Reciprocal Rank Fusion (Most robust)
    from collections import defaultdict
    
    rrf_scores = defaultdict(float)
    K = 60  # RRF constant
    
    # Score AI Core results
    for rank, result in enumerate(ai_core_results):
        doc_id = get_doc_id(result)
        rrf_scores[doc_id] += alpha / (K + rank + 1)
    
    # Score Ollama results
    for rank, result in enumerate(ollama_results):
        doc_id = get_doc_id(result)
        rrf_scores[doc_id] += (1 - alpha) / (K + rank + 1)
    
    # Deduplicate and sort by RRF score
    all_docs = {get_doc_id(r): r for r in ai_core_results + ollama_results}
    
    sorted_doc_ids = sorted(
        rrf_scores.keys(),
        key=lambda x: rrf_scores[x],
        reverse=True
    )
    
    # Return top-K
    return [all_docs[doc_id] for doc_id in sorted_doc_ids[:k]]

def get_doc_id(result):
    """Generate unique ID for document chunk"""
    return f"{result.metadata.get('source_file', '')}_{result.metadata.get('chunk_index', '')}"
```

**2.3 Update server.py Query Endpoint**

```python
@app.route('/api/chat/query', methods=['POST'])
def query_documents():
    """Query with hybrid search across both embedding types"""
    data = request.json
    question = data.get('query', '')
    k = data.get('top_k', 5)
    
    # Load both vector stores
    all_stores = load_all_vector_stores()
    
    # Perform hybrid search
    results = hybrid_search(
        question=question,
        vector_stores=all_stores,
        k=k,
        alpha=0.5  # Equal weight to both sources
    )
    
    # Generate response using combined context
    response = generate_response(question, results)
    
    return jsonify({
        'answer': response,
        'sources': [
            {
                'text': r.page_content,
                'metadata': r.metadata,
                'embedding_source': r.metadata.get('embedding_source')
            }
            for r in results
        ]
    })
```

---

### 📊 Performance Considerations

**Costs:**
- 2x embedding generation per query (AI Core + Ollama)
- 2x vector searches (both table sets)
- Result merging overhead

**Benefits:**
- Complete document coverage
- No data silos
- Best-of-both-worlds approach

**Optimization:**
- Cache frequent embeddings
- Parallel search execution
- Smart alpha tuning based on query type

---

### 🎯 Recommendation

**Step 1: Create Ollama Tables (Do This Now)**

```sql
-- Run in HANA Database Explorer
CREATE COLUMN TABLE EARNINGSAI_ECOSYSTEM.GENAI_EARNINGS_OLLAMA_EMBEDDED_NON_TRANSCRIPTS (
    CHUNK_ID NVARCHAR(36) PRIMARY KEY,
    CHUNK_TEXT NCLOB,
    EMBEDDING REAL_VECTOR(768),
    CHUNK_METADATA NCLOB
);

CREATE COLUMN TABLE EARNINGSAI_ECOSYSTEM.GENAI_EARNINGS_OLLAMA_EMBEDDED_TRANSCRIPTS (
    CHUNK_ID NVARCHAR(36) PRIMARY KEY,
    CHUNK_TEXT NCLOB,
    EMBEDDING REAL_VECTOR(768),
    CHUNK_METADATA NCLOB
);

CREATE COLUMN TABLE EARNINGSAI_ECOSYSTEM.GENAI_EARNINGS_OLLAMA_EMBEDDED_EXCEL_NON_TRANSCRIPTS (
    CHUNK_ID NVARCHAR(36) PRIMARY KEY,
    CHUNK_TEXT NCLOB,
    EMBEDDING REAL_VECTOR(768),
    CHUNK_METADATA NCLOB
);
```

**Step 2: Deploy v1.0.134 (Fixes Storage)**
- This enables Ollama documents to be stored
- Copyright-protected documents go to Ollama tables

**Step 3: Test Local AI Processing**
- Upload copyright document
- Verify storage in Ollama tables
- Confirm embeddings are 768-dim

**Step 4: Implement Hybrid Search (v1.0.135)**
- Add Ollama vector store loading
- Implement dual embedding + merge logic
- Update query endpoints
- ~300 lines of code

---

### 💡 Alternative: Single Embedding Model

**Instead of hybrid search, standardize on one model:**

**Option A: All Ollama (768-dim)**
- Simpler architecture
- True local AI
- May sacrifice some quality

**Option B: All AI Core (3072-dim)**
- Best quality
- No local processing
- Defeats purpose of copyright separation

**Not Recommended** - Hybrid search is better.

---

### ✅ Action Plan

1. **Now:** Create Ollama tables in HANA
2. **Now:** Deploy v1.0.134 to fix storage
3. **Test:** Upload copyright document, verify storage
4. **Next:** Implement hybrid search in v1.0.135
5. **Verify:** Query across both sources works

This approach gives you:
- ✅ Proper storage (v1.0.134)
- ✅ Complete searchability (v1.0.135)
- ✅ No data loss
- ✅ Best of both worlds
