"""
Joule A2A Integration Module

This module provides SAP Joule integration via A2A protocol (JSON-RPC 0.3.0).
It translates Joule requests to internal format and routes them to existing
LangGraph agents without modifying any existing code.
"""

from .joule_gateway import JouleGateway
from .joule_context_manager import JouleContextManager
from .joule_protocol import JSONRPCHandler
from .joule_models import (
    JouleRequest,
    JouleResponse,
    MessageSendParams,
    Message,
    ContentItem
)

__all__ = [
    'JouleGateway',
    'JouleContextManager',
    'JSONRPCHandler',
    'JouleRequest',
    'JouleResponse',
    'MessageSendParams',
    'Message',
    'ContentItem'
]

__version__ = '1.0.0'
