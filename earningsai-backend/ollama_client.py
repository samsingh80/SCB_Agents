"""
Ollama Client for SAP AI Core
Supports embeddings and LLM inference via AI Core-hosted Ollama

Based on: https://developers.sap.com/tutorials/ai-core-custom-llm.html

Author: EarningsAI Team
Date: January 12, 2026
Version: 1.0.0
"""

import requests
import os
import json
import logging
from typing import List, Dict, Any, Optional
import time

logger = logging.getLogger(__name__)


class OllamaClient:
    """
    Client for AI Core-hosted Ollama API.
    Supports both embeddings (nomic-embed-text) and chat (llama3.1).
    """

    def __init__(
        self,
        deployment_url: str,
        auth_url: str,
        client_id: str,
        client_secret: str,
        resource_group: str = "default",
        timeout: int = 60
    ):
        """
        Initialize Ollama client for AI Core.

        Args:
            deployment_url: AI Core deployment URL (ends with deployment ID)
            auth_url: OAuth2 auth URL
            client_id: OAuth2 client ID
            client_secret: OAuth2 client secret
            resource_group: AI Core resource group (default: "default")
            timeout: Request timeout in seconds
        """
        self.deployment_url = deployment_url.rstrip('/')
        self.auth_url = auth_url
        self.client_id = client_id
        self.client_secret = client_secret
        self.resource_group = resource_group
        self.timeout = timeout

        # Token management
        self.access_token = None
        self.token_expiry = 0

        logger.info(
            f"OllamaClient initialized for AI Core deployment: {self.deployment_url}")

    def _get_access_token(self) -> str:
        """
        Get OAuth2 access token from AI Core.
        Caches token and refreshes 5 minutes before expiry.
        """
        # Check if token is still valid (with 5 min buffer)
        if self.access_token and time.time() < (self.token_expiry - 300):
            logger.debug("Using cached OAuth2 token")
            return self.access_token

        # Request new token
        try:
            logger.info("Requesting new OAuth2 token from AI Core")
            response = requests.post(
                self.auth_url,
                data={
                    'grant_type': 'client_credentials',
                    'client_id': self.client_id,
                    'client_secret': self.client_secret
                },
                timeout=self.timeout
            )
            response.raise_for_status()

            token_data = response.json()
            self.access_token = token_data['access_token']
            self.token_expiry = time.time() + token_data.get('expires_in', 3600)

            logger.info(
                f"✓ OAuth2 token obtained (expires in {token_data.get('expires_in', 3600)}s)")
            return self.access_token

        except Exception as e:
            logger.error(f"Failed to get OAuth2 token: {e}")
            raise Exception(f"OAuth2 authentication failed: {e}")

    def _get_headers(self) -> Dict[str, str]:
        """Get request headers with OAuth2 token."""
        token = self._get_access_token()
        headers = {
            'Authorization': f'Bearer {token}',
            'Content-Type': 'application/json',
            'AI-Resource-Group': self.resource_group
        }
        return headers

    def embed_text(self, text: str, model: str = "nomic-embed-text") -> List[float]:
        """
        Generate embedding for a single text using AI Core Ollama.

        Uses Ollama native API: /v1/api/embeddings
        Tested endpoint format from user: /v1/api/generate

        Args:
            text: Text to embed
            model: Embedding model name (default: nomic-embed-text)

        Returns:
            List of floats representing the embedding vector (768 dimensions for nomic-embed-text)
        """
        try:
            # Use Ollama native API endpoint
            embeddings_url = f"{self.deployment_url}/v1/api/embeddings"

            logger.debug(
                f"Calling AI Core Ollama embeddings endpoint: {embeddings_url}")

            response = requests.post(
                embeddings_url,
                headers=self._get_headers(),
                json={
                    "model": model,
                    "prompt": text  # Ollama uses 'prompt' not 'input'
                },
                timeout=self.timeout
            )
            response.raise_for_status()

            data = response.json()

            # Ollama response format: {"embedding": [...]}
            if 'embedding' in data:
                embedding = data['embedding']
            else:
                raise ValueError(f"Unexpected response format: {data}")

            logger.info(f"✓ Generated embedding: {len(embedding)} dimensions")
            return embedding

        except requests.exceptions.HTTPError as e:
            logger.error(
                f"HTTP error generating embedding: {e.response.status_code} - {e.response.text}")
            raise
        except Exception as e:
            logger.error(f"Failed to generate embedding: {e}")
            raise

    def embed_batch(self, texts: List[str], model: str = "nomic-embed-text") -> List[List[float]]:
        """
        Generate embeddings for multiple texts.

        Ollama processes one at a time, so we do sequential calls.

        Args:
            texts: List of texts to embed
            model: Embedding model name

        Returns:
            List of embedding vectors
        """
        logger.info(
            f"Generating batch embeddings for {len(texts)} texts (sequential)")

        embeddings = []
        for i, text in enumerate(texts):
            try:
                emb = self.embed_text(text, model)
                embeddings.append(emb)
                if (i + 1) % 10 == 0:
                    logger.info(
                        f"  Progress: {i + 1}/{len(texts)} embeddings generated")
            except Exception as e:
                logger.error(f"Failed to generate embedding for text {i}: {e}")
                raise

        logger.info(f"✓ Generated {len(embeddings)} embeddings")
        return embeddings

    def chat_completion(
        self,
        messages: List[Dict[str, str]],
        model: str = "llama3.1",
        temperature: float = 0.7,
        max_tokens: int = 2000,
        stream: bool = False
    ) -> str:
        """
        Generate chat completion using AI Core Ollama.

        Uses Ollama native API: /v1/api/generate
        Tested and confirmed working by user.

        Args:
            messages: List of message dicts with 'role' and 'content'
            model: LLM model name (default: llama3.1)
            temperature: Sampling temperature
            max_tokens: Maximum tokens to generate
            stream: Enable streaming (default: False)

        Returns:
            Generated text response
        """
        try:
            # Use Ollama native API endpoint
            chat_url = f"{self.deployment_url}/v1/api/generate"

            logger.debug(f"Calling AI Core Ollama chat endpoint: {chat_url}")

            # Convert messages to single prompt for Ollama
            # Ollama expects single prompt, not message array
            if len(messages) == 1:
                prompt = messages[0]['content']
            else:
                # Combine messages into single prompt
                prompt = "\n\n".join([
                    f"{msg.get('role', 'user')}: {msg['content']}"
                    for msg in messages
                ])

            response = requests.post(
                chat_url,
                headers=self._get_headers(),
                json={
                    "model": model,
                    "prompt": prompt,
                    "format": "json",
                    "stream": stream,
                    "options": {
                        "temperature": temperature,
                        "num_predict": max_tokens
                    }
                },
                timeout=self.timeout * 3  # Longer timeout for generation
            )
            response.raise_for_status()

            data = response.json()

            # Ollama response format: {"response": "..."}
            if 'response' in data:
                content = data['response']
                logger.info(
                    f"✓ Generated chat completion: {len(content)} chars")
                return content
            else:
                raise ValueError(f"Unexpected chat response format: {data}")

        except Exception as e:
            logger.error(f"Failed to generate chat completion: {e}")
            raise

    def list_models(self) -> List[str]:
        """
        List available models in the deployment.

        Note: This may not be supported by all AI Core deployments.
        Returns empty list if not available.
        """
        try:
            # Try standard Ollama endpoint
            tags_url = f"{self.deployment_url}/api/tags"

            response = requests.get(
                tags_url,
                headers=self._get_headers(),
                timeout=self.timeout
            )

            if response.status_code == 200:
                data = response.json()
                models = [model['name'] for model in data.get('models', [])]
                logger.info(f"Available models: {models}")
                return models
            else:
                logger.warning(
                    f"List models not supported: {response.status_code}")
                return []

        except Exception as e:
            logger.warning(
                f"Failed to list models (may not be supported): {e}")
            return []


# Global instance (lazy initialization)
_ollama_client = None


def get_ollama_client() -> Optional[OllamaClient]:
    """
    Get or create global Ollama client instance.

    Returns:
        OllamaClient instance or None if not configured
    """
    global _ollama_client

    if _ollama_client is not None:
        return _ollama_client

    # Check if Ollama is configured
    deployment_url = os.getenv('OLLAMA_DEPLOYMENT_URL')
    if not deployment_url:
        logger.info("Ollama not configured (OLLAMA_DEPLOYMENT_URL not set)")
        return None

    try:
        _ollama_client = OllamaClient(
            deployment_url=deployment_url,
            auth_url=os.getenv('OLLAMA_AUTH_URL'),
            client_id=os.getenv('OLLAMA_CLIENT_ID'),
            client_secret=os.getenv('OLLAMA_CLIENT_SECRET'),
            resource_group=os.getenv('OLLAMA_RESOURCE_GROUP', 'default')
        )
        logger.info("✓ Global Ollama client initialized")
        return _ollama_client

    except Exception as e:
        logger.error(f"Failed to initialize Ollama client: {e}")
        return None


# Convenience functions
def embed_text_ollama(text: str, model: str = "nomic-embed-text") -> Optional[List[float]]:
    """Generate embedding using Ollama."""
    client = get_ollama_client()
    if client:
        return client.embed_text(text, model)
    return None


def chat_ollama(messages: List[Dict[str, str]], model: str = "llama3.1") -> Optional[str]:
    """Generate chat completion using Ollama."""
    client = get_ollama_client()
    if client:
        return client.chat_completion(messages, model)
    return None


# LangChain-compatible embedding model wrapper
class OllamaLangChainEmbeddings:
    """
    LangChain-compatible wrapper for Ollama embeddings.

    This class provides the interface expected by LangChain's HanaDB vector store.
    """

    def __init__(self, client: OllamaClient, model: str = "nomic-embed-text"):
        """
        Initialize LangChain embedding wrapper.

        Args:
            client: OllamaClient instance
            model: Embedding model name
        """
        self.client = client
        self.model = model
        logger.info(
            f"OllamaLangChainEmbeddings initialized with model: {model}")

    def embed_query(self, text: str) -> List[float]:
        """
        Embed a single query text (required by LangChain).

        Args:
            text: Text to embed

        Returns:
            List of floats representing the embedding vector
        """
        return self.client.embed_text(text, self.model)

    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        """
        Embed multiple documents (required by LangChain).

        Args:
            texts: List of texts to embed

        Returns:
            List of embedding vectors
        """
        return self.client.embed_batch(texts, self.model)


def get_ollama_embedding_model(model: str = "nomic-embed-text") -> Optional[OllamaLangChainEmbeddings]:
    """
    Get LangChain-compatible Ollama embedding model.

    This function returns an embedding model compatible with LangChain's HanaDB vector store.

    Args:
        model: Embedding model name (default: nomic-embed-text for 768-dim embeddings)

    Returns:
        OllamaLangChainEmbeddings instance or None if Ollama is not configured
    """
    client = get_ollama_client()
    if client:
        return OllamaLangChainEmbeddings(client, model)
    return None
