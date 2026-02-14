"""
Local AI Agent - Ollama-based document processing for copyright-protected content

Handles documents rejected by GateKeeper due to copyright violations.
Requires explicit user consent before processing.
Uses on-premise Ollama models via AI Core.
"""

from agents.local_ai.local_ai_agent import LocalAIAgent

__all__ = ['LocalAIAgent']
