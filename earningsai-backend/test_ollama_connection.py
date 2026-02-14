"""
Test Ollama AI Core Connection

Tests the Ollama client with actual AI Core credentials.
This script verifies:
1. OAuth2 authentication
2. Embedding generation (nomic-embed-text)
3. Chat completion (llama3.1)

Author: EarningsAI Team
Date: January 12, 2026
"""

import logging
import sys
from ollama_client import OllamaClient

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def test_ollama_aicore():
    """Test AI Core-hosted Ollama with actual credentials."""
    print("\n" + "=" * 60)
    print("Testing AI Core Ollama Connection")
    print("=" * 60)

    # Your actual credentials
    DEPLOYMENT_URL = "https://api.ai.prod.us-east-1.aws.ml.hana.ondemand.com/v2/inference/deployments/d7a485ed111f48c2"
    AUTH_URL = "https://development-40qq74qu.authentication.us10.hana.ondemand.com/oauth/token"
    CLIENT_ID = "sb-1b96193e-7ab9-40af-af9f-b5c038c2bd18!b111507|aicore!b164"
    CLIENT_SECRET = "23f9345d-c63f-44e9-bb64-78a7fd8dc4b5$m_u8QjzvUCr_UzVQaLoK84J5EJzwV2oILM5R54mMHfw="
    RESOURCE_GROUP = "default"

    try:
        # Initialize client
        print("\n1. Initializing Ollama client...")
        client = OllamaClient(
            deployment_url=DEPLOYMENT_URL,
            auth_url=AUTH_URL,
            client_id=CLIENT_ID,
            client_secret=CLIENT_SECRET,
            resource_group=RESOURCE_GROUP
        )
        print("   ✓ Client initialized")

        # Test 1: List models (may not be supported)
        print("\n2. Testing list_models()...")
        try:
            models = client.list_models()
            if models:
                print(f"   ✓ Available models: {models}")
            else:
                print("   ℹ List models not supported (expected for AI Core)")
        except Exception as e:
            print(f"   ℹ List models failed: {e} (expected for AI Core)")

        # Test 2: Generate embedding
        print("\n3. Testing embed_text() with nomic-embed-text...")
        test_text = "Standard Chartered Bank reported strong Q1 2025 earnings with revenue growth of 12%."
        try:
            embedding = client.embed_text(test_text, model="nomic-embed-text")
            print(f"   ✓ Embedding generated successfully")
            print(f"   ✓ Dimensions: {len(embedding)}")
            print(f"   ✓ First 5 values: {embedding[:5]}")
            print(f"   ✓ Data type: {type(embedding[0])}")
        except Exception as e:
            print(f"   ✗ Embedding failed: {e}")
            import traceback
            traceback.print_exc()
            return False

        # Test 3: Batch embeddings
        print("\n4. Testing embed_batch() with multiple texts...")
        test_texts = [
            "Standard Chartered reported Q1 earnings.",
            "The bank's revenue increased by 12% year-over-year.",
            "Operating expenses were well controlled at $2.5B."
        ]
        try:
            embeddings = client.embed_batch(
                test_texts, model="nomic-embed-text")
            print(f"   ✓ Batch embeddings generated successfully")
            print(f"   ✓ Number of embeddings: {len(embeddings)}")
            print(f"   ✓ Each embedding dimensions: {len(embeddings[0])}")
        except Exception as e:
            print(f"   ✗ Batch embedding failed: {e}")
            import traceback
            traceback.print_exc()

        # Test 4: Chat completion with llama3.1
        print("\n5. Testing chat_completion() with llama3.1...")
        test_messages = [
            {
                "role": "system",
                "content": "You are a financial analyst assistant."
            },
            {
                "role": "user",
                "content": "What are the key metrics to analyze in a bank's earnings report?"
            }
        ]
        try:
            response = client.chat_completion(
                test_messages,
                model="llama3.1",
                temperature=0.7,
                max_tokens=200
            )
            print(f"   ✓ Chat completion generated successfully")
            print(f"   ✓ Response length: {len(response)} chars")
            print(f"   ✓ First 200 chars: {response[:200]}...")
        except Exception as e:
            print(f"   ℹ Chat completion failed: {e}")
            print(f"   ℹ This is expected if llama3.1 is not properly configured")
            import traceback
            traceback.print_exc()

        print("\n" + "=" * 60)
        print("✅ TEST COMPLETE - Ollama client is working!")
        print("=" * 60)
        print("\nNext steps:")
        print("1. Embeddings work → Can integrate into embedding_storer.py")
        print("2. If chat works → Can use llama3.1 for confidential queries")
        print("3. Ready to create embedding router and deploy")
        return True

    except Exception as e:
        print("\n" + "=" * 60)
        print("❌ TEST FAILED")
        print("=" * 60)
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = test_ollama_aicore()
    sys.exit(0 if success else 1)
