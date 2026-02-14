#!/usr/bin/env python3
"""
Test script to verify AI Core dimension reduction support.
Tests if text-embedding-3-large can be reduced to 768 dimensions (matching Ollama).

Usage: python test_dimension_reduction.py
"""

import os
import sys
from gen_ai_hub.proxy.native.openai import OpenAI
from gen_ai_hub.proxy import GenAIHubProxyClient
from destination_srv import get_destination_service_credentials, generate_token, fetch_destination_details, extract_aicore_credentials
import requests


def test_dimension_reduction():
    """Test if AI Core supports dimension parameter for text-embedding-3-large"""

    print("=" * 80)
    print("AI CORE DIMENSION REDUCTION TEST")
    print("=" * 80)
    print()

    # Step 1: Get AI Core credentials
    print("Step 1: Initializing AI Core credentials...")
    try:
        vcap_services = os.environ.get("VCAP_SERVICES")
        destination_service_credentials = get_destination_service_credentials(
            vcap_services)

        oauth_token = generate_token(
            uri=destination_service_credentials['dest_auth_url'] +
            "/oauth/token",
            client_id=destination_service_credentials['clientid'],
            client_secret=destination_service_credentials['clientsecret']
        )

        dest_AIC = "EARNINGS_AIC"
        aicore_details = fetch_destination_details(
            destination_service_credentials['dest_base_url'],
            dest_AIC,
            oauth_token
        )
        AIC_CREDENTIALS = extract_aicore_credentials(aicore_details)
        print("✅ AI Core credentials loaded successfully")
        print()
    except Exception as e:
        print(f"❌ Failed to load AI Core credentials: {e}")
        return False

    # Step 2: Initialize OpenAI client
    print("Step 2: Initializing OpenAI client...")
    try:
        proxy_client = GenAIHubProxyClient(
            base_url=AIC_CREDENTIALS['aic_base_url'],
            auth_url=AIC_CREDENTIALS['aic_auth_url'],
            client_id=AIC_CREDENTIALS['clientid'],
            client_secret=AIC_CREDENTIALS['clientsecret'],
            resource_group=AIC_CREDENTIALS['resource_group']
        )

        openai_client = OpenAI(proxy_client=proxy_client)
        print("✅ OpenAI client initialized successfully")
        print()
    except Exception as e:
        print(f"❌ Failed to initialize OpenAI client: {e}")
        return False

    # Step 3: Test default embedding (3072 dimensions)
    print("Step 3: Testing default embedding (no dimension parameter)...")
    try:
        response = openai_client.embeddings.create(
            input="Test query for dimension verification",
            model="text-embedding-3-large"
        )
        default_dims = len(response.data[0].embedding)
        print(f"✅ Default embedding generated: {default_dims} dimensions")
        print()
    except Exception as e:
        print(f"❌ Failed to generate default embedding: {e}")
        return False

    # Step 4: Test dimension reduction to 768 (matching Ollama)
    print("Step 4: Testing dimension reduction to 768 dimensions...")
    try:
        response = openai_client.embeddings.create(
            input="Test query for dimension verification",
            model="text-embedding-3-large",
            dimensions=768  # ⭐ KEY TEST: Can we reduce to 768?
        )
        reduced_dims = len(response.data[0].embedding)
        print(f"✅ Reduced embedding generated: {reduced_dims} dimensions")
        print()
    except Exception as e:
        print(f"❌ Failed to generate reduced embedding: {e}")
        print(f"   Error details: {str(e)}")
        print()
        return False

    # Step 5: Analyze results
    print("=" * 80)
    print("TEST RESULTS")
    print("=" * 80)
    print()

    if reduced_dims == 768:
        print("🎉 SUCCESS! Dimension reduction is SUPPORTED!")
        print()
        print("Results:")
        print(f"  - Default dimensions: {default_dims}")
        print(f"  - Reduced dimensions: {reduced_dims}")
        print(f"  - Target (Ollama):    768")
        print()
        print("✅ AI Core CAN be reduced to match Ollama dimensions!")
        print()
        print("Next Steps:")
        print("  1. Update query_processor.py to add dimensions=768")
        print("  2. Update pdf_processor.py to add dimensions=768")
        print("  3. Update excel_processor.py to add dimensions=768")
        print("  4. Test query: 'what are Gajula core skills'")
        print("  5. Verify improved ranking accuracy")
        print()
        return True

    elif reduced_dims == default_dims:
        print("⚠️  DIMENSION PARAMETER IGNORED")
        print()
        print("Results:")
        print(f"  - Default dimensions: {default_dims}")
        print(f"  - With dimensions=768: {reduced_dims}")
        print(f"  - Target (Ollama):    768")
        print()
        print("The 'dimensions' parameter was ignored by the API.")
        print()
        print("Possible reasons:")
        print("  - gen-ai-hub SDK version doesn't support dimensions parameter")
        print("  - AI Core deployment doesn't support dimension reduction")
        print("  - OpenAI API version is too old")
        print()
        print("Alternative solutions:")
        print("  1. Update gen-ai-hub SDK to latest version")
        print("  2. Use normalization approach (see V1.0.153_FUNDAMENTAL_ARCHITECTURE_OPTIONS.md)")
        print("  3. Manually truncate embeddings to 768 dimensions")
        print()
        return False

    else:
        print(f"⚠️  UNEXPECTED RESULT")
        print()
        print("Results:")
        print(f"  - Default dimensions: {default_dims}")
        print(f"  - Reduced dimensions: {reduced_dims}")
        print(f"  - Target (Ollama):    768")
        print()
        print(f"Expected 768 dimensions, got {reduced_dims}")
        print("This may indicate partial support or an unexpected configuration.")
        print()
        return False


if __name__ == "__main__":
    print()
    success = test_dimension_reduction()
    print()

    if success:
        print("=" * 80)
        print("✅ TEST PASSED - Ready to implement dimension reduction!")
        print("=" * 80)
        sys.exit(0)
    else:
        print("=" * 80)
        print("❌ TEST FAILED - Dimension reduction not supported or needs workaround")
        print("=" * 80)
        sys.exit(1)
