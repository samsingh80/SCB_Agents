#!/usr/bin/env python3
"""Test direct SQL similarity search"""

import os
import sys
sys.path.insert(0, '/Users/i550094/agents/scb_pa_final/SCB_Agents/earningsai-backend')

from gen_ai_hub.proxy.native.openai import OpenAI
from gen_ai_hub.proxy import GenAIHubProxyClient
from db_connection import get_db_connection, release_db_connection, AIC_CREDENTIALS_FROM_DEST
import json

print("=" * 80)
print("DIRECT SQL SIMILARITY SEARCH TEST")
print("=" * 80)

# Test query
test_query = "How did Salesforce perform in Q1 2025?"
print(f"\nTest Query: {test_query}")

print("\n1. Initializing AI Core proxy client...")
try:
    proxy_client = GenAIHubProxyClient(
        base_url=AIC_CREDENTIALS_FROM_DEST['aic_base_url'],
        auth_url=AIC_CREDENTIALS_FROM_DEST['aic_auth_url'],
        client_id=AIC_CREDENTIALS_FROM_DEST['clientid'],
        client_secret=AIC_CREDENTIALS_FROM_DEST['clientsecret'],
        resource_group=AIC_CREDENTIALS_FROM_DEST['resource_group']
    )
    print("✅ Proxy client initialized")
except Exception as e:
    print(f"❌ Failed to initialize proxy client: {e}")
    sys.exit(1)

print("\n2. Generating embedding for query...")
try:
    openai_client = OpenAI(proxy_client=proxy_client)
    response = openai_client.embeddings.create(input=test_query, model="text-embedding-3-large")
    query_embedding = response.data[0].embedding
    print(f"✅ Query embedding generated: {len(query_embedding)} dimensions")
    print(f"   First 5 values: {query_embedding[:5]}")
except Exception as e:
    print(f"❌ Failed to generate embedding: {e}")
    sys.exit(1)

print("\n3. Getting database connection...")
try:
    conn = get_db_connection()
    if not conn:
        print("❌ Failed to get database connection")
        sys.exit(1)
    cursor = conn.cursor()
    print("✅ Database connection established")
except Exception as e:
    print(f"❌ Database connection failed: {e}")
    sys.exit(1)

print("\n4. Executing direct SQL COSINE_SIMILARITY search...")
try:
    table_name = "EARNINGSAI_ECOSYSTEM.GENAI_EARNINGS_Q125_EMBEDDED_NON_TRANSCRIPTS"
    embedding_str = "[" + ",".join(map(str, query_embedding)) + "]"

    sql = f"""
        SELECT TOP 5
            CHUNK_TEXT,
            CHUNK_METADATA,
            COSINE_SIMILARITY(EMBEDDING, TO_REAL_VECTOR('{embedding_str}')) as similarity
        FROM {table_name}
        WHERE EMBEDDING IS NOT NULL
        ORDER BY similarity DESC
    """

    cursor.execute(sql)
    results = cursor.fetchall()
    cursor.close()
    release_db_connection(conn)

    print(f"✅ SQL query executed successfully")
    print(f"📊 Found {len(results)} results:")
    print()

    for i, row in enumerate(results, 1):
        text, metadata_str, similarity = row[0], row[1], row[2]

        # Parse metadata if it's JSON
        try:
            metadata = json.loads(metadata_str) if metadata_str else {}
            source = metadata.get('source_file', 'Unknown')
        except:
            source = "Unknown"

        print(f"{i}. Similarity: {similarity:.4f}")
        print(f"   Source: {source}")
        print(f"   Text: {text[:200]}...")
        print()

    if len(results) > 0:
        print("\n✅ SUCCESS: Direct SQL similarity search is working!")
        print(f"   Retrieved {len(results)} relevant chunks from HANA")
    else:
        print("\n❌ WARNING: No results found, but query executed successfully")

except Exception as e:
    print(f"❌ SQL execution failed: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

print("\n" + "=" * 80)
print("TEST COMPLETE")
print("=" * 80)
