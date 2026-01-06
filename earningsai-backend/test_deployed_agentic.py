#!/usr/bin/env python3
"""
Test script to compare traditional vs agentic endpoints on deployed CF instance.
"""

import requests
import json
import time
from datetime import datetime

# Configuration
BACKEND_URL = "https://s4hanad-s-development-40qq74qu-dev-earningsai-backend.cfapps.us10.hana.ondemand.com"
APPROUTER_URL = "https://s4hanad-s-development-40qq74qu-dev-earningsai-approuter.cfapps.us10.hana.ondemand.com"

# Test query
TEST_QUERY = "How did Salesforce perform in Q1 2025?"

print("=" * 100)
print("TESTING AGENTIC SYSTEM - DEPLOYED ON CLOUD FOUNDRY")
print("=" * 100)
print(f"\nTest Query: '{TEST_QUERY}'")
print(f"Timestamp: {datetime.now().isoformat()}")
print()

def test_endpoint(endpoint_name, url, payload):
    """Test an endpoint and return results"""
    print(f"\n{'=' * 100}")
    print(f"TESTING: {endpoint_name}")
    print(f"URL: {url}")
    print(f"{'=' * 100}\n")

    headers = {
        "Content-Type": "application/json"
    }

    start_time = time.time()

    try:
        response = requests.post(url, json=payload, headers=headers, timeout=180)
        elapsed_time = (time.time() - start_time) * 1000  # Convert to ms

        print(f"Status Code: {response.status_code}")
        print(f"Response Time: {elapsed_time:.0f}ms")
        print()

        if response.status_code == 200:
            result = response.json()

            # Display result
            print("RESPONSE:")
            print("-" * 100)
            if isinstance(result, dict):
                if 'result' in result:
                    print(result['result'][:500])  # First 500 chars
                    if len(result['result']) > 500:
                        print(f"\n... (truncated, total length: {len(result['result'])} chars)")

                # Display metadata if available
                if 'metadata' in result:
                    print("\n" + "=" * 100)
                    print("METADATA:")
                    print("-" * 100)
                    metadata = result['metadata']

                    if 'agents_used' in metadata:
                        print(f"Agents Used: {' → '.join(metadata['agents_used'])}")
                    if 'processing_time_ms' in metadata:
                        print(f"Agent Processing Time: {metadata['processing_time_ms']:.0f}ms")
                    if 'confidence_score' in metadata:
                        print(f"Confidence Score: {metadata['confidence_score']}")
                    if 'sources' in metadata:
                        print(f"Sources Consulted: {len(metadata['sources'])}")
                        for i, source in enumerate(metadata['sources'], 1):
                            print(f"  Source {i}: {source.get('store_type', 'N/A')} (results: {source.get('results_count', 'N/A')})")
                    if 'analysis_types' in metadata:
                        print(f"Analysis Types: {metadata['analysis_types']}")
                    if 'error' in metadata and metadata['error']:
                        print(f"⚠️  Error: {metadata['error']}")
            else:
                print(json.dumps(result, indent=2)[:500])

            print()
            return True

        else:
            print(f"❌ Error: {response.status_code}")
            print(f"Response: {response.text[:500]}")
            print()
            return False

    except requests.exceptions.Timeout:
        print(f"❌ Timeout after 180 seconds")
        return False
    except Exception as e:
        print(f"❌ Exception: {str(e)}")
        return False

# Test payload
payload = {"message": TEST_QUERY}

# Test 1: Traditional endpoint
print("\n" + "🔵" * 50)
print("TEST 1: TRADITIONAL AI ENDPOINT")
print("🔵" * 50)
traditional_success = test_endpoint(
    "Traditional Endpoint (/api/chat)",
    f"{BACKEND_URL}/api/chat",
    payload
)

# Test 2: Agentic endpoint
print("\n" + "🟢" * 50)
print("TEST 2: AGENTIC MULTI-AGENT ENDPOINT")
print("🟢" * 50)
agentic_success = test_endpoint(
    "Agentic Endpoint (/api/chat/agentic)",
    f"{BACKEND_URL}/api/chat/agentic",
    payload
)

# Summary
print("\n" + "=" * 100)
print("TEST SUMMARY")
print("=" * 100)
print(f"Traditional Endpoint: {'✅ SUCCESS' if traditional_success else '❌ FAILED'}")
print(f"Agentic Endpoint: {'✅ SUCCESS' if agentic_success else '❌ FAILED'}")
print()

if agentic_success:
    print("🎉 AGENTIC SYSTEM IS LIVE!")
    print()
    print("Key Differences:")
    print("  • Traditional: Simple RAG pipeline with parallel processing")
    print("  • Agentic: Multi-agent system with autonomous decision-making")
    print()
    print("The agentic endpoint provides:")
    print("  ✓ Agent collaboration (Orchestrator → Research → Financial Expert → Report Writer → Critic)")
    print("  ✓ Quality validation and confidence scoring")
    print("  ✓ Detailed metadata about agent activities")
    print("  ✓ Dublin Core document validation")
    print("  ✓ Financial metrics extraction and validation")
    print()

print("=" * 100)
print("TESTING COMPLETE")
print("=" * 100)
