#!/usr/bin/env python3
"""
Test script for the multi-agent system.

This script demonstrates the agentic workflow compared to the traditional approach.
"""

import sys
sys.path.insert(0, '/Users/i550094/agents/scb_pa_final/SCB_Agents/earningsai-backend')

from agent_system import process_query_with_agents
from db_connection import load_vector_stores
import json

print("=" * 80)
print("MULTI-AGENT SYSTEM TEST")
print("=" * 80)

# Load vector stores
print("\n1. Loading vector stores...")
try:
    transcript_store, non_transcript_store, excel_non_transcript_store = load_vector_stores()
    print(f"✅ Vector stores loaded")
    print(f"   - Transcript documents: {len(transcript_store.get() if hasattr(transcript_store, 'get') else 'N/A')}")
    print(f"   - Non-transcript documents: {len(non_transcript_store.get() if hasattr(non_transcript_store, 'get') else 'N/A')}")
except Exception as e:
    print(f"❌ Failed to load vector stores: {e}")
    sys.exit(1)

# Test query
test_query = "How did Salesforce perform in Q1 2025?"
print(f"\n2. Testing query: '{test_query}'")
print()

# Run agent system
print("3. Running multi-agent workflow...")
print("-" * 80)

result = process_query_with_agents(
    query=test_query,
    transcript_store=transcript_store,
    non_transcript_store=non_transcript_store,
    excel_non_transcript_store=excel_non_transcript_store
)

print("-" * 80)
print()

# Display results
print("4. RESULTS:")
print("=" * 80)
print()

print("📄 RESPONSE:")
print(result.get("result", "No response"))
print()

print("📊 METADATA:")
metadata = result.get("metadata", {})
print(json.dumps(metadata, indent=2))
print()

print("=" * 80)
print("TEST COMPLETE")
print("=" * 80)

# Summary
print("\n📈 SUMMARY:")
print(f"   Agents used: {', '.join(metadata.get('agents_used', []))}")
print(f"   Processing time: {metadata.get('processing_time_ms', 0):.0f}ms")
print(f"   Confidence: {metadata.get('confidence_score', 'N/A')}")
print(f"   Sources: {len(metadata.get('sources', []))}")
print(f"   Error: {metadata.get('error', 'None')}")
