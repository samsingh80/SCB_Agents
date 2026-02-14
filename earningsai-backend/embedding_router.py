"""
Embedding Router for Multi-Provider Support

Intelligently routes embedding requests between:
1. AI Core text-embedding-3-large (3072 dimensions) - Primary
2. AI Core Ollama nomic-embed-text (768 dimensions) - Alternative

Provides fallback logic and provider selection based on:
- Configuration preferences
- Provider availability
- Performance requirements

Author: EarningsAI Team
Date: January 12, 2026
Version: 1.0.0
"""

import logging
from typing import List, Optional, Tuple
from enum import Enum
import os

logger = logging.getLogger(__name__)


class EmbeddingProvider(Enum):
    """Available embedding providers"""
    AI_CORE_LARGE = "text-embedding-3-large"  # 3072 dimensions
    OLLAMA = "nomic-embed-text"  # 768 dimensions


class EmbeddingRouter:
    """
    Routes embedding requests to appropriate provider.

    Strategy:
    1. Use AI_CORE_LARGE by default (higher quality, more dimensions)
    2. Fall back to OLLAMA if AI_CORE_LARGE fails
    3. Allow explicit provider selection via configuration
    """

    def __init__(
        self,
        preferred_provider: Optional[EmbeddingProvider] = None,
        enable_fallback: bool = True
    ):
        """
        Initialize embedding router.

        Args:
            preferred_provider: Preferred embedding provider
            enable_fallback: Enable automatic fallback to alternative provider
        """
        self.preferred_provider = preferred_provider or EmbeddingProvider.AI_CORE_LARGE
        self.enable_fallback = enable_fallback

        # Track provider health
        self.provider_failures = {
            EmbeddingProvider.AI_CORE_LARGE: 0,
            EmbeddingProvider.OLLAMA: 0
        }

        logger.info(
            f"EmbeddingRouter initialized - Preferred: {self.preferred_provider.value}, "
            f"Fallback: {self.enable_fallback}"
        )

    def get_provider_for_embedding(
        self,
        text_length: Optional[int] = None,
        force_provider: Optional[EmbeddingProvider] = None
    ) -> EmbeddingProvider:
        """
        Select appropriate provider for embedding request.

        Args:
            text_length: Length of text to embed (optional, for optimization)
            force_provider: Force use of specific provider

        Returns:
            Selected EmbeddingProvider
        """
        # If provider is forced, use it
        if force_provider:
            logger.debug(f"Using forced provider: {force_provider.value}")
            return force_provider

        # Check if preferred provider has too many failures
        if self.provider_failures[self.preferred_provider] >= 3:
            logger.warning(
                f"Preferred provider {self.preferred_provider.value} has {self.provider_failures[self.preferred_provider]} failures, "
                f"switching to alternative"
            )
            # Switch to alternative
            if self.preferred_provider == EmbeddingProvider.AI_CORE_LARGE:
                return EmbeddingProvider.OLLAMA
            else:
                return EmbeddingProvider.AI_CORE_LARGE

        # Use preferred provider
        return self.preferred_provider

    def record_success(self, provider: EmbeddingProvider):
        """Record successful embedding generation."""
        # Reset failure count on success
        self.provider_failures[provider] = 0
        logger.debug(f"✓ Provider {provider.value} succeeded")

    def record_failure(self, provider: EmbeddingProvider):
        """Record failed embedding generation."""
        self.provider_failures[provider] += 1
        logger.warning(
            f"✗ Provider {provider.value} failed (total failures: {self.provider_failures[provider]})"
        )

    def get_fallback_provider(self, failed_provider: EmbeddingProvider) -> Optional[EmbeddingProvider]:
        """
        Get fallback provider when primary fails.

        Args:
            failed_provider: The provider that failed

        Returns:
            Alternative provider or None if no fallback available
        """
        if not self.enable_fallback:
            logger.warning("Fallback disabled, no alternative provider")
            return None

        # Return alternative provider
        if failed_provider == EmbeddingProvider.AI_CORE_LARGE:
            alternative = EmbeddingProvider.OLLAMA
        else:
            alternative = EmbeddingProvider.AI_CORE_LARGE

        # Check if alternative has too many failures
        if self.provider_failures[alternative] >= 5:
            logger.error(
                f"Alternative provider {alternative.value} also has {self.provider_failures[alternative]} failures"
            )
            return None

        logger.info(f"Falling back to {alternative.value}")
        return alternative

    def get_provider_stats(self) -> dict:
        """Get statistics about provider usage."""
        return {
            "preferred_provider": self.preferred_provider.value,
            "fallback_enabled": self.enable_fallback,
            "failures": {
                provider.value: count
                for provider, count in self.provider_failures.items()
            }
        }

    def reset_failures(self):
        """Reset all failure counters (useful for testing/recovery)."""
        logger.info("Resetting all provider failure counters")
        for provider in EmbeddingProvider:
            self.provider_failures[provider] = 0


# Global router instance
_embedding_router = None


def get_embedding_router() -> EmbeddingRouter:
    """
    Get or create global embedding router instance.

    Configuration via environment variables:
    - PREFERRED_EMBEDDING_PROVIDER: "AI_CORE_LARGE" or "OLLAMA"
    - ENABLE_EMBEDDING_FALLBACK: "true" or "false"

    Returns:
        EmbeddingRouter instance
    """
    global _embedding_router

    if _embedding_router is not None:
        return _embedding_router

    # Read configuration from environment
    preferred_str = os.getenv('PREFERRED_EMBEDDING_PROVIDER', 'AI_CORE_LARGE')
    enable_fallback = os.getenv(
        'ENABLE_EMBEDDING_FALLBACK', 'true').lower() == 'true'

    # Map string to enum
    preferred_provider = None
    if preferred_str == 'AI_CORE_LARGE':
        preferred_provider = EmbeddingProvider.AI_CORE_LARGE
    elif preferred_str == 'OLLAMA':
        preferred_provider = EmbeddingProvider.OLLAMA

    _embedding_router = EmbeddingRouter(
        preferred_provider=preferred_provider,
        enable_fallback=enable_fallback
    )

    logger.info("✓ Global embedding router initialized")
    return _embedding_router


def generate_embedding_with_routing(
    text: str,
    ai_core_embedding_fn,
    ollama_embedding_fn,
    force_provider: Optional[str] = None
) -> Tuple[List[float], str]:
    """
    Generate embedding using routing logic.

    This is a convenience function that handles provider selection,
    fallback, and error handling.

    Args:
        text: Text to embed
        ai_core_embedding_fn: Function to call for AI Core embeddings
        ollama_embedding_fn: Function to call for Ollama embeddings
        force_provider: Force use of specific provider ("AI_CORE_LARGE" or "OLLAMA")

    Returns:
        Tuple of (embedding_vector, provider_used)

    Raises:
        Exception if all providers fail
    """
    router = get_embedding_router()

    # Map forced provider string to enum
    forced_enum = None
    if force_provider == 'AI_CORE_LARGE':
        forced_enum = EmbeddingProvider.AI_CORE_LARGE
    elif force_provider == 'OLLAMA':
        forced_enum = EmbeddingProvider.OLLAMA

    # Select provider
    provider = router.get_provider_for_embedding(
        text_length=len(text),
        force_provider=forced_enum
    )

    # Try primary provider
    try:
        if provider == EmbeddingProvider.AI_CORE_LARGE:
            logger.debug(f"Generating embedding with {provider.value}")
            embedding = ai_core_embedding_fn(text)
        else:  # OLLAMA
            logger.debug(f"Generating embedding with {provider.value}")
            embedding = ollama_embedding_fn(text)

        router.record_success(provider)
        logger.info(
            f"✓ Embedding generated with {provider.value}: {len(embedding)} dimensions")
        return embedding, provider.value

    except Exception as e:
        logger.error(
            f"Failed to generate embedding with {provider.value}: {e}")
        router.record_failure(provider)

        # Try fallback
        fallback_provider = router.get_fallback_provider(provider)
        if fallback_provider is None:
            raise Exception(f"All embedding providers failed. Last error: {e}")

        try:
            logger.info(f"Attempting fallback to {fallback_provider.value}")
            if fallback_provider == EmbeddingProvider.AI_CORE_LARGE:
                embedding = ai_core_embedding_fn(text)
            else:  # OLLAMA
                embedding = ollama_embedding_fn(text)

            router.record_success(fallback_provider)
            logger.info(
                f"✓ Fallback successful - Embedding generated with {fallback_provider.value}: "
                f"{len(embedding)} dimensions"
            )
            return embedding, fallback_provider.value

        except Exception as fallback_error:
            logger.error(
                f"Fallback to {fallback_provider.value} also failed: {fallback_error}")
            router.record_failure(fallback_provider)
            raise Exception(
                f"All embedding providers failed. Primary: {e}, Fallback: {fallback_error}"
            )
