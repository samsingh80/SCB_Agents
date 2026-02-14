#!/usr/bin/env python3
"""
Perplexity API POC Test Script
Tests basic connectivity and functionality with Perplexity Deep Research API

Prerequisites:
1. Get API key from https://www.perplexity.ai/
2. Set environment variable: export PERPLEXITY_API_KEY="your_key_here"
3. Install requests: pip install requests

Usage:
    python test_perplexity_poc.py
"""

import os
import sys
import json
import requests
from datetime import datetime


class PerplexityPOC:
    """POC client for testing Perplexity API"""

    def __init__(self, api_key: str):
        self.api_key = api_key
        self.base_url = "https://api.perplexity.ai/chat/completions"
        self.headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }

    def _make_request(self, model: str, messages: list, **kwargs) -> dict:
        """Make API request to Perplexity"""
        payload = {
            "model": model,
            "messages": messages,
            **kwargs
        }

        print(f"\n📤 Making request to Perplexity ({model})...")
        print(f"   Query: {messages[-1]['content'][:100]}...")

        try:
            response = requests.post(
                self.base_url,
                headers=self.headers,
                json=payload,
                timeout=60
            )
            response.raise_for_status()
            return response.json()

        except requests.exceptions.RequestException as e:
            print(f"❌ Request failed: {e}")
            if hasattr(e, 'response') and e.response is not None:
                print(f"   Status: {e.response.status_code}")
                print(f"   Response: {e.response.text}")
            raise

    def test_basic_search(self) -> dict:
        """Test 1: Basic web search with citations"""
        print("\n" + "="*70)
        print("TEST 1: BASIC WEB SEARCH WITH CITATIONS")
        print("="*70)

        messages = [
            {
                "role": "system",
                "content": "You are a helpful research assistant. Provide accurate, well-researched answers with citations."
            },
            {
                "role": "user",
                "content": "What are the latest developments in SAP AI Core and its integration with generative AI models?"
            }
        ]

        result = self._make_request(
            model="sonar-pro",
            messages=messages,
            return_citations=True,
            temperature=0.2
        )

        # Parse response
        content = result['choices'][0]['message']['content']
        citations = result.get('citations', [])

        print("\n✅ Response received successfully!")
        print(f"\n📝 Content (first 500 chars):")
        print(content[:500] + "..." if len(content) > 500 else content)

        print(f"\n🔗 Citations ({len(citations)}):")
        for i, citation in enumerate(citations[:5], 1):
            print(f"   {i}. {citation}")

        # Usage stats
        usage = result.get('usage', {})
        print(f"\n📊 Usage Stats:")
        print(f"   Prompt tokens: {usage.get('prompt_tokens', 'N/A')}")
        print(f"   Completion tokens: {usage.get('completion_tokens', 'N/A')}")
        print(f"   Total tokens: {usage.get('total_tokens', 'N/A')}")

        return result

    def test_financial_query(self) -> dict:
        """Test 2: Financial data query with recency filter"""
        print("\n" + "="*70)
        print("TEST 2: FINANCIAL QUERY WITH RECENCY FILTER")
        print("="*70)

        messages = [
            {
                "role": "system",
                "content": "You are a financial research assistant. Provide accurate financial data with sources."
            },
            {
                "role": "user",
                "content": "What is the latest quarterly revenue and profit for Microsoft? Include recent stock performance."
            }
        ]

        result = self._make_request(
            model="sonar-pro",
            messages=messages,
            return_citations=True,
            search_recency_filter="month",  # Focus on recent data
            temperature=0.1  # Lower for factual queries
        )

        content = result['choices'][0]['message']['content']
        citations = result.get('citations', [])

        print("\n✅ Response received successfully!")
        print(f"\n📝 Content (first 500 chars):")
        print(content[:500] + "..." if len(content) > 500 else content)

        print(f"\n🔗 Citations ({len(citations)}):")
        for i, citation in enumerate(citations[:5], 1):
            print(f"   {i}. {citation}")

        usage = result.get('usage', {})
        print(f"\n📊 Usage Stats:")
        print(f"   Total tokens: {usage.get('total_tokens', 'N/A')}")

        return result

    def test_domain_filtered_search(self) -> dict:
        """Test 3: Domain-filtered search (technical documentation)"""
        print("\n" + "="*70)
        print("TEST 3: DOMAIN-FILTERED SEARCH (TECHNICAL DOCS)")
        print("="*70)

        messages = [
            {
                "role": "system",
                "content": "You are a technical documentation researcher. Focus on official documentation and technical sources."
            },
            {
                "role": "user",
                "content": "How do I implement RAG (Retrieval Augmented Generation) with vector databases? Show code examples."
            }
        ]

        result = self._make_request(
            model="sonar-pro",
            messages=messages,
            return_citations=True,
            search_domain_filter=["github.com",
                                  "docs.python.org", "stackoverflow.com"],
            temperature=0.2
        )

        content = result['choices'][0]['message']['content']
        citations = result.get('citations', [])

        print("\n✅ Response received successfully!")
        print(f"\n📝 Content (first 500 chars):")
        print(content[:500] + "..." if len(content) > 500 else content)

        print(f"\n🔗 Citations ({len(citations)}):")
        for i, citation in enumerate(citations[:5], 1):
            print(f"   {i}. {citation}")

        usage = result.get('usage', {})
        print(f"\n📊 Usage Stats:")
        print(f"   Total tokens: {usage.get('total_tokens', 'N/A')}")

        return result

    def test_cost_estimation(self, results: list) -> None:
        """Calculate cost estimates from test results"""
        print("\n" + "="*70)
        print("COST ESTIMATION")
        print("="*70)

        total_tokens = 0
        for result in results:
            usage = result.get('usage', {})
            total_tokens += usage.get('total_tokens', 0)

        # Cost per model (per 1M tokens)
        costs = {
            'sonar': 5.00,
            'sonar-pro': 15.00,
            'sonar-reasoning': 20.00
        }

        model = results[0]['model'] if results else 'sonar-pro'
        cost_per_million = costs.get(model, 15.00)

        test_cost = (total_tokens / 1_000_000) * cost_per_million

        print(f"\n📊 Test Results:")
        print(f"   Total tokens used: {total_tokens:,}")
        print(f"   Model: {model}")
        print(f"   Cost per 1M tokens: ${cost_per_million}")
        print(f"   Total test cost: ${test_cost:.6f}")

        # Projections
        print(f"\n📈 Monthly Projections (based on test queries):")
        queries_per_day = [10, 50, 100, 500]
        avg_tokens_per_query = total_tokens / len(results)

        for queries in queries_per_day:
            monthly_tokens = avg_tokens_per_query * queries * 30
            monthly_cost = (monthly_tokens / 1_000_000) * cost_per_million
            print(
                f"   {queries} queries/day → {monthly_tokens/1000:.1f}K tokens/month → ${monthly_cost:.2f}/month")


def main():
    """Main test execution"""
    print("\n" + "="*70)
    print("PERPLEXITY API POC TEST")
    print("="*70)
    print(f"Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    # Check for API key
    api_key = os.environ.get('PERPLEXITY_API_KEY')
    if not api_key:
        print("\n❌ Error: PERPLEXITY_API_KEY environment variable not set")
        print("\nTo set it:")
        print("   export PERPLEXITY_API_KEY='your_key_here'")
        print("\nGet your API key from: https://www.perplexity.ai/")
        sys.exit(1)

    print(f"\n✅ API Key found: {api_key[:8]}...{api_key[-4:]}")

    # Initialize client
    client = PerplexityPOC(api_key)

    # Run tests
    results = []
    try:
        # Test 1: Basic search
        result1 = client.test_basic_search()
        results.append(result1)

        # Test 2: Financial query
        result2 = client.test_financial_query()
        results.append(result2)

        # Test 3: Domain-filtered search
        result3 = client.test_domain_filtered_search()
        results.append(result3)

        # Cost estimation
        client.test_cost_estimation(results)

        # Summary
        print("\n" + "="*70)
        print("TEST SUMMARY")
        print("="*70)
        print("\n✅ All tests passed successfully!")
        print(f"   Total tests: {len(results)}")
        print(f"   Model used: sonar-pro")
        print("\n🎉 Perplexity API integration is working correctly!")
        print("\n📋 Next Steps:")
        print("   1. Review the responses above to assess quality")
        print("   2. Check if citations are relevant and useful")
        print("   3. Review cost projections for your use case")
        print("   4. Proceed with Phase 1 implementation if satisfied")

        # Save results
        output_file = 'perplexity_poc_results.json'
        with open(output_file, 'w') as f:
            json.dump(results, f, indent=2)
        print(f"\n💾 Full results saved to: {output_file}")

    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        print("\n🔍 Troubleshooting:")
        print("   1. Verify your API key is correct")
        print("   2. Check if you have API credits/quota")
        print("   3. Ensure internet connectivity")
        print("   4. Review Perplexity API status: https://status.perplexity.ai/")
        sys.exit(1)


if __name__ == "__main__":
    main()
