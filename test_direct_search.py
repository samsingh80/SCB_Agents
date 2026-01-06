#!/usr/bin/env python3
"""Direct vector similarity search test - bypassing LangChain"""

import os
import sys
sys.path.insert(0, '/Users/i550094/agents/scb_pa_final/SCB_Agents/earningsai-backend')

from hdbcli import dbapi
from gen_ai_hub.proxy.native.openai import OpenAI
from gen_ai_hub.proxy.core.proxy_clients import get_proxy_client
import json

# Get HANA credentials from VCAP or environment
vcap = json.loads(os.environ.get('VCAP_SERVICES', '{}'))
if not vcap:
    print("ERROR: No VCAP_SERVICES found. Run: export VCAP_SERVICES=$(cf env earningsai-backend | sed -n '/VCAP_SERVICES/,/^$/p' | tail -n +2)")
    sys.exit(1)

hana = vcap.get('hana', [{}])[0]
creds = hana.get('credentials', {})

# Connect to HANA
conn = dbapi.connect(
    address=creds.get('host'),
    port=int(creds.get('port', 443)),
    user=creds.get('user'),
    password=creds.get('password'),
    encrypt=True,
    sslValidateCertificate=False
)
cursor = conn.cursor()

# Test 1: Check embeddings exist
print("=" * 80)
print("TEST 1: Checking if embeddings exist in database")
print("=" * 80)
cursor.execute("""
    SELECT
        COUNT(*) as total,
        COUNT(EMBEDDING) as non_null,
        MIN(VEC_LENGTH(EMBEDDING)) as min_dim,
        MAX(VEC_LENGTH(EMBEDDING)) as max_dim
    FROM EARNINGSAI_ECOSYSTEM.GENAI_EARNINGS_Q125_EMBEDDED_NON_TRANSCRIPTS
""")
row = cursor.fetchone()
print(f"Total rows: {row[0]}")
print(f"Non-NULL embeddings: {row[1]}")
print(f"Min dimension: {row[2]}")
print(f"Max dimension: {row[3]}")

if row[1] == 0:
    print("\n❌ CRITICAL: All embeddings are NULL! This is the problem!")
    sys.exit(1)

# Test 2: Generate embedding for test query
print("\n" + "=" * 80)
print("TEST 2: Generating embedding for query 'salesforce Q1 2025'")
print("=" * 80)

proxy_client = get_proxy_client("gen-ai-hub")
openai_client = OpenAI(proxy_client=proxy_client)

response = openai_client.embeddings.create(
    input="salesforce Q1 2025 earnings revenue",
    model="text-embedding-3-large"
)
query_embedding = response.data[0].embedding
print(f"Query embedding dimension: {len(query_embedding)}")
print(f"First 5 values: {query_embedding[:5]}")

# Test 3: Direct HANA vector similarity search
print("\n" + "=" * 80)
print("TEST 3: Direct HANA vector similarity search (TOP 5)")
print("=" * 80)

# Convert embedding to string format for SQL
embedding_str = "[" + ",".join(map(str, query_embedding)) + "]"

cursor.execute(f"""
    SELECT TOP 5
        CHUNK_ID,
        SUBSTRING(CHUNK_TEXT, 1, 200) as text_preview,
        COSINE_SIMILARITY(EMBEDDING, TO_REAL_VECTOR('{embedding_str}')) as similarity
    FROM EARNINGSAI_ECOSYSTEM.GENAI_EARNINGS_Q125_EMBEDDED_NON_TRANSCRIPTS
    WHERE EMBEDDING IS NOT NULL
    ORDER BY similarity DESC
""")

results = cursor.fetchall()
print(f"\nFound {len(results)} results:")
for i, row in enumerate(results, 1):
    print(f"\n{i}. Similarity: {row[2]:.4f}")
    print(f"   Text: {row[1][:150]}...")

cursor.close()
conn.close()

print("\n" + "=" * 80)
print("TEST COMPLETE")
print("=" * 80)
