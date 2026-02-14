"""
Joule Gateway - Main coordinator for SAP Joule A2A integration.

This module provides the main entry point for Joule's JSON-RPC requests,
coordinating between protocol handling, context management, and the existing
LangGraph agent system.

Key responsibilities:
- Receive JSON-RPC requests from Joule
- Validate and parse requests using JSONRPCHandler
- Manage multi-turn conversations using JouleContextManager
- Route to existing LangGraph agents (process_query_with_agents)
- Format responses back to JSON-RPC format
- Handle errors and timeouts

Architecture:
    Joule → JSON-RPC → JouleGateway → LangGraph Agents → JSON-RPC → Joule
"""

from typing import Dict, Any, Optional, List
import asyncio
import time
from datetime import datetime
from logger_setup import get_logger

from .joule_models import (
    JouleRequest,
    JouleResponse,
    ContentItem,
    ContextData
)
from .joule_protocol import JSONRPCHandler
from .joule_context_manager import get_context_manager

logger = get_logger()


class JouleGateway:
    """
    Main coordinator for Joule A2A integration.

    This class handles the complete lifecycle of a Joule request:
    1. Receive and validate JSON-RPC request
    2. Extract context and conversation history
    3. Route to existing LangGraph agents
    4. Format response back to JSON-RPC
    5. Store conversation turn for future reference
    """

    def __init__(
        self,
        timeout_seconds: int = 55,  # Leave 5s buffer for Joule's 60s timeout
        enable_context: bool = True
    ):
        """
        Initialize the Joule Gateway.

        Args:
            timeout_seconds: Maximum time to process a request (default 55s)
            enable_context: Enable context management for multi-turn conversations
        """
        self.protocol_handler = JSONRPCHandler()
        self.context_manager = get_context_manager() if enable_context else None
        self.timeout_seconds = timeout_seconds

        logger.info(
            f"🌉 Joule Gateway initialized "
            f"(timeout={timeout_seconds}s, context={'enabled' if enable_context else 'disabled'})"
        )

    async def process_request(self, raw_request: Dict[str, Any]) -> Dict[str, Any]:
        """
        Process a Joule JSON-RPC request.

        This is the main entry point for all Joule requests.

        Args:
            raw_request: Raw JSON-RPC request from Joule

        Returns:
            JSON-RPC response (success or error)
        """
        request_id = raw_request.get("id")
        start_time = time.time()

        logger.info("=" * 80)
        logger.info(f"🎯 JOULE REQUEST RECEIVED (id={request_id})")
        logger.info("=" * 80)

        try:
            # Step 1: Validate and parse JSON-RPC request
            logger.info("📋 Step 1: Validating JSON-RPC request...")

            is_valid, error_message, joule_request = self.protocol_handler.validate_request(
                raw_request)

            if not is_valid:
                error_response = self.protocol_handler.format_error_response(
                    code=-32600,  # Invalid Request
                    message=error_message or "Invalid request",
                    request_id=request_id
                )
                logger.warning(f"❌ Validation failed: {error_message}")
                return error_response

            # Parse request
            params = self.protocol_handler.parse_message_send(joule_request)

            user_message = params["message"]
            context_id = params["context_id"]
            task_id = params["task_id"]

            logger.info(f"✅ Request validated successfully")
            logger.info(f"   - contextId: {context_id}")
            logger.info(f"   - taskId: {task_id}")
            logger.info(f"   - message: {user_message[:100]}...")

            # Step 2: Get or create session and load conversation history
            logger.info("📂 Step 2: Managing conversation context...")

            session_id = None
            conversation_history = []

            if self.context_manager:
                session_id = self.context_manager.get_or_create_session(
                    context_id, task_id)
                conversation_history = self.context_manager.get_conversation_history(
                    context_id)

                logger.info(f"✅ Session ready: {session_id}")
                logger.info(f"   - History: {len(conversation_history)} turns")
            else:
                logger.info("⚠️  Context management disabled")

            # Step 3: Route to existing LangGraph agents
            logger.info("🤖 Step 3: Routing to LangGraph agents...")

            # Import here to avoid circular dependencies
            from agent_system import process_query_with_agents, AgentTools

            # Set up context for agents
            query = self._build_contextual_query(
                user_message, conversation_history)

            logger.info(f"   - Query: {query[:150]}...")
            logger.info(f"   - Session ID: {session_id}")

            # Call existing LangGraph system with timeout
            try:
                agent_response = await asyncio.wait_for(
                    asyncio.to_thread(
                        process_query_with_agents,
                        query=query,
                        transcript_store=AgentTools.transcript_store,
                        non_transcript_store=AgentTools.non_transcript_store,
                        excel_non_transcript_store=AgentTools.excel_non_transcript_store,
                        session_id=session_id or "joule_default"
                    ),
                    timeout=self.timeout_seconds
                )

                logger.info("✅ Agent processing complete")
                logger.info(
                    f"   - Processing time: {agent_response['metadata'].get('processing_time_ms', 0):.0f}ms")
                logger.info(
                    f"   - Agents used: {agent_response['metadata'].get('agents_used', [])}")

            except asyncio.TimeoutError:
                logger.error(
                    f"❌ Agent processing timeout ({self.timeout_seconds}s)")
                error_response = self.protocol_handler.create_timeout_error(
                    request_id)
                return error_response

            # Step 4: Format response back to JSON-RPC
            logger.info("📝 Step 4: Formatting JSON-RPC response...")

            agent_result = agent_response.get("result", "")
            agent_metadata = agent_response.get("metadata", {})

            # Create content items from response
            content_items = self._format_content_items(
                agent_result,
                agent_metadata
            )

            # Create context data for response
            # Use actual context_id and task_id from request, or defaults
            from .joule_models import ContextData as JouleContextData
            from datetime import datetime

            context_data = JouleContextData(
                contextId=context_id or "default",
                taskId=task_id or "default",
                session_id=session_id or "joule_default",
                created_at=datetime.utcnow(),
                last_accessed=datetime.utcnow(),
                conversation_history=[],
                metadata={}
            )

            # Build success response
            success_response = self.protocol_handler.format_success_response(
                content_items=content_items,
                context_data=context_data,
                request_id=request_id
            )

            logger.info("✅ Response formatted successfully")

            # Step 5: Store conversation turn for future reference
            if self.context_manager and context_id:
                logger.info("💾 Step 5: Storing conversation turn...")

                self.context_manager.store_conversation_turn(
                    context_id=context_id,
                    task_id=task_id,
                    user_message=user_message,
                    agent_response=agent_result,
                    metadata=agent_metadata
                )

                logger.info("✅ Conversation turn stored")

            # Log completion
            elapsed_time = time.time() - start_time
            logger.info("=" * 80)
            logger.info(f"✅ JOULE REQUEST COMPLETE (id={request_id})")
            logger.info(f"   - Total time: {elapsed_time:.2f}s")
            logger.info(f"   - Status: SUCCESS")
            logger.info("=" * 80)

            return success_response

        except Exception as e:
            # Handle unexpected errors
            elapsed_time = time.time() - start_time
            logger.error(f"❌ Unexpected error: {str(e)}")
            logger.exception(e)

            error_response = self.protocol_handler.format_error_response(
                code=-32603,  # Internal error
                message=f"Internal server error: {str(e)}",
                request_id=request_id
            )

            logger.info("=" * 80)
            logger.info(f"❌ JOULE REQUEST FAILED (id={request_id})")
            logger.info(f"   - Total time: {elapsed_time:.2f}s")
            logger.info(f"   - Error: {str(e)}")
            logger.info("=" * 80)

            return error_response

    def _build_contextual_query(
        self,
        user_message: str,
        conversation_history: List[Dict[str, Any]]
    ) -> str:
        """
        Build a contextual query from user message and conversation history.

        For multi-turn conversations, we prepend relevant context from history
        to help agents understand the conversation flow.

        Args:
            user_message: Current user message
            conversation_history: Previous conversation turns

        Returns:
            Contextual query string
        """
        if not conversation_history:
            # First turn - just use the message
            return user_message

        # For subsequent turns, add recent context
        # Keep last 2-3 turns to maintain context without overwhelming
        recent_turns = conversation_history[-3:] if len(
            conversation_history) > 3 else conversation_history

        context_parts = []
        for turn in recent_turns:
            user_msg = turn.get("user_message", "")
            agent_resp = turn.get("agent_response", "")

            if user_msg:
                # Truncate long messages
                context_parts.append(f"User: {user_msg[:200]}...")
            if agent_resp:
                context_parts.append(f"Assistant: {agent_resp[:200]}...")

        # Build final query with context
        if context_parts:
            context_str = "\n".join(context_parts)
            query = f"Previous conversation:\n{context_str}\n\nCurrent question: {user_message}"
        else:
            query = user_message

        return query

    def _format_content_items(
        self,
        agent_result: str,
        agent_metadata: Dict[str, Any]
    ) -> List[ContentItem]:
        """
        Format agent response into Joule content items.

        Args:
            agent_result: Response from LangGraph agents
            agent_metadata: Metadata from agent processing

        Returns:
            List of ContentItem objects
        """
        content_items = []

        # Main response as text content
        if agent_result:
            content_items.append(
                ContentItem(
                    type="text",
                    text=agent_result
                )
            )

        # Add metadata as structured content if available
        if agent_metadata:
            # Extract key metadata
            agents_used = agent_metadata.get("agents_used", [])
            confidence = agent_metadata.get("confidence_score")
            processing_time = agent_metadata.get("processing_time_ms", 0)

            metadata_parts = []

            if agents_used:
                metadata_parts.append(f"Agents: {', '.join(agents_used)}")

            if confidence is not None:
                metadata_parts.append(f"Confidence: {confidence:.2%}")

            if processing_time:
                metadata_parts.append(f"Processing: {processing_time:.0f}ms")

            if metadata_parts:
                metadata_text = " | ".join(metadata_parts)
                content_items.append(
                    ContentItem(
                        type="text",
                        text=f"\n\n_[{metadata_text}]_"
                    )
                )

        return content_items


# ============================================================================
# SINGLETON GATEWAY INSTANCE
# ============================================================================

_gateway_instance: Optional[JouleGateway] = None


def get_joule_gateway(
    timeout_seconds: int = 55,
    enable_context: bool = True
) -> JouleGateway:
    """
    Get or create the Joule Gateway singleton instance.

    Args:
        timeout_seconds: Maximum time to process a request
        enable_context: Enable context management

    Returns:
        JouleGateway instance
    """
    global _gateway_instance

    if _gateway_instance is None:
        _gateway_instance = JouleGateway(
            timeout_seconds=timeout_seconds,
            enable_context=enable_context
        )
        logger.info("✨ Joule Gateway singleton initialized")

    return _gateway_instance


# ============================================================================
# CONVENIENCE FUNCTIONS
# ============================================================================

async def handle_joule_request(raw_request: Dict[str, Any]) -> Dict[str, Any]:
    """
    Convenience function to handle a Joule request.

    This is the main entry point that should be called from server.py.

    Args:
        raw_request: Raw JSON-RPC request from Joule

    Returns:
        JSON-RPC response (success or error)
    """
    gateway = get_joule_gateway()
    return await gateway.process_request(raw_request)
