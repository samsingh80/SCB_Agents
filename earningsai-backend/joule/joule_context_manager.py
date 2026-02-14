"""
Joule Context Manager

Manages context and task IDs for multi-turn conversations with Joule.
Maps Joule's contextId to internal session_id and handles context persistence.
"""

from typing import Dict, Any, Optional, Tuple
from datetime import datetime, timedelta
import uuid
from logger_setup import get_logger
from .joule_models import ContextData

logger = get_logger()


class JouleContextManager:
    """
    Manages context for multi-turn Joule conversations.

    Responsibilities:
    - Map Joule contextId to internal session_id
    - Track taskId for agent execution continuity
    - Store conversation history
    - Handle context expiry
    - Generate new IDs when needed
    """

    def __init__(self, context_expiry_hours: int = 24):
        """
        Initialize context manager.

        Args:
            context_expiry_hours: Hours before context expires (default: 24)
        """
        self.context_storage: Dict[str, ContextData] = {}
        self.context_expiry_hours = context_expiry_hours
        logger.info(
            f"JouleContextManager initialized (expiry: {context_expiry_hours}h)")

    def get_or_create_session(
        self,
        context_id: Optional[str] = None,
        task_id: Optional[str] = None
    ) -> Tuple[str, str, str]:
        """
        Get existing session or create new one.

        Args:
            context_id: Joule context ID (optional)
            task_id: Joule task ID (optional)

        Returns:
            Tuple of (session_id, context_id, task_id)
        """
        try:
            # Case 1: Existing context provided
            if context_id and context_id in self.context_storage:
                context_data = self.context_storage[context_id]

                # Check if expired
                if self._is_expired(context_data):
                    logger.warning(
                        f"Context {context_id} expired, creating new session")
                    return self._create_new_session()

                # Update last accessed time
                context_data.last_accessed = datetime.utcnow()

                # Use existing task_id if not provided
                if not task_id:
                    task_id = context_data.taskId

                logger.info(
                    f"♻️  Reusing context: contextId={context_id}, "
                    f"session_id={context_data.session_id}, taskId={task_id}"
                )

                return context_data.session_id, context_id, task_id

            # Case 2: Context ID provided but not found
            elif context_id:
                logger.warning(
                    f"Context {context_id} not found, creating new session")
                return self._create_new_session()

            # Case 3: No context provided - create new
            else:
                return self._create_new_session()

        except Exception as e:
            logger.error(f"Error in get_or_create_session: {str(e)}")
            # Fallback: create new session
            return self._create_new_session()

    def _create_new_session(self) -> Tuple[str, str, str]:
        """
        Create a new session with fresh IDs.

        Returns:
            Tuple of (session_id, context_id, task_id)
        """
        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        session_id = f"joule_session_{timestamp}_{uuid.uuid4().hex[:8]}"
        context_id = f"ctx_{uuid.uuid4().hex[:16]}"
        task_id = f"task_{uuid.uuid4().hex[:16]}"

        # Create context data
        context_data = ContextData(
            contextId=context_id,
            taskId=task_id,
            session_id=session_id,
            created_at=datetime.utcnow(),
            last_accessed=datetime.utcnow(),
            conversation_history=[],
            metadata={}
        )

        # Store context
        self.context_storage[context_id] = context_data

        logger.info(
            f"🆕 New session created: contextId={context_id}, "
            f"session_id={session_id}, taskId={task_id}"
        )

        return session_id, context_id, task_id

    def store_conversation_turn(
        self,
        context_id: str,
        user_message: str,
        assistant_message: str
    ):
        """
        Store a conversation turn in context history.

        Args:
            context_id: Context ID
            user_message: User's message text
            assistant_message: Assistant's response text
        """
        try:
            if context_id not in self.context_storage:
                logger.warning(
                    f"Cannot store turn: context {context_id} not found")
                return

            context_data = self.context_storage[context_id]

            # Add to conversation history
            context_data.conversation_history.append({
                "role": "user",
                "content": user_message,
                "timestamp": datetime.utcnow().isoformat()
            })

            context_data.conversation_history.append({
                "role": "assistant",
                "content": assistant_message,
                "timestamp": datetime.utcnow().isoformat()
            })

            # Update last accessed
            context_data.last_accessed = datetime.utcnow()

            logger.info(
                f"💬 Stored conversation turn: contextId={context_id}, "
                f"history_len={len(context_data.conversation_history)}"
            )

        except Exception as e:
            logger.error(f"Error storing conversation turn: {str(e)}")

    def get_conversation_history(self, context_id: str) -> list[Dict[str, Any]]:
        """
        Get conversation history for a context.

        Args:
            context_id: Context ID

        Returns:
            List of conversation turns
        """
        try:
            if context_id not in self.context_storage:
                logger.warning(f"No history found for context {context_id}")
                return []

            context_data = self.context_storage[context_id]
            history = context_data.conversation_history

            logger.info(
                f"📚 Retrieved conversation history: contextId={context_id}, "
                f"turns={len(history)}"
            )

            return history

        except Exception as e:
            logger.error(f"Error getting conversation history: {str(e)}")
            return []

    def get_context_summary(self, context_id: str) -> Optional[str]:
        """
        Get a summary of the conversation context for enriching queries.

        Args:
            context_id: Context ID

        Returns:
            Summary string or None
        """
        try:
            history = self.get_conversation_history(context_id)

            if not history:
                return None

            # Create summary from last N turns
            recent_turns = history[-4:]  # Last 2 user-assistant pairs

            summary_parts = ["Previous conversation:"]
            for turn in recent_turns:
                role = turn.get("role", "unknown")
                # Truncate long messages
                content = turn.get("content", "")[:100]
                summary_parts.append(f"{role.capitalize()}: {content}")

            summary = "\n".join(summary_parts)

            logger.info(f"📝 Generated context summary for {context_id}")
            return summary

        except Exception as e:
            logger.error(f"Error generating context summary: {str(e)}")
            return None

    def cleanup_expired_contexts(self):
        """
        Remove expired contexts from storage.
        Should be called periodically to prevent memory leaks.
        """
        try:
            now = datetime.utcnow()
            expired_contexts = []

            for context_id, context_data in self.context_storage.items():
                if self._is_expired(context_data):
                    expired_contexts.append(context_id)

            # Remove expired contexts
            for context_id in expired_contexts:
                del self.context_storage[context_id]
                logger.info(f"🗑️  Removed expired context: {context_id}")

            if expired_contexts:
                logger.info(
                    f"Cleanup completed: {len(expired_contexts)} contexts removed")
            else:
                logger.debug("Cleanup completed: no expired contexts")

        except Exception as e:
            logger.error(f"Error during context cleanup: {str(e)}")

    def _is_expired(self, context_data: ContextData) -> bool:
        """
        Check if a context has expired.

        Args:
            context_data: Context data object

        Returns:
            True if expired
        """
        expiry_time = context_data.last_accessed + \
            timedelta(hours=self.context_expiry_hours)
        return datetime.utcnow() > expiry_time

    def get_context_metadata(self, context_id: str) -> Optional[Dict[str, Any]]:
        """
        Get metadata for a context.

        Args:
            context_id: Context ID

        Returns:
            Metadata dictionary or None
        """
        try:
            if context_id not in self.context_storage:
                return None

            context_data = self.context_storage[context_id]

            return {
                "contextId": context_data.contextId,
                "taskId": context_data.taskId,
                "session_id": context_data.session_id,
                "created_at": context_data.created_at.isoformat(),
                "last_accessed": context_data.last_accessed.isoformat(),
                "conversation_turns": len(context_data.conversation_history),
                "age_hours": (datetime.utcnow() - context_data.created_at).total_seconds() / 3600
            }

        except Exception as e:
            logger.error(f"Error getting context metadata: {str(e)}")
            return None

    def update_metadata(self, context_id: str, metadata: Dict[str, Any]):
        """
        Update metadata for a context.

        Args:
            context_id: Context ID
            metadata: Metadata to merge
        """
        try:
            if context_id not in self.context_storage:
                logger.warning(
                    f"Cannot update metadata: context {context_id} not found")
                return

            context_data = self.context_storage[context_id]
            context_data.metadata.update(metadata)

            logger.debug(f"Updated metadata for context {context_id}")

        except Exception as e:
            logger.error(f"Error updating metadata: {str(e)}")

    def get_stats(self) -> Dict[str, Any]:
        """
        Get statistics about context storage.

        Returns:
            Statistics dictionary
        """
        try:
            total_contexts = len(self.context_storage)
            expired_count = sum(
                1 for ctx in self.context_storage.values()
                if self._is_expired(ctx)
            )

            total_turns = sum(
                len(ctx.conversation_history)
                for ctx in self.context_storage.values()
            )

            return {
                "total_contexts": total_contexts,
                "active_contexts": total_contexts - expired_count,
                "expired_contexts": expired_count,
                "total_conversation_turns": total_turns,
                "expiry_hours": self.context_expiry_hours
            }

        except Exception as e:
            logger.error(f"Error getting stats: {str(e)}")
            return {}

    def clear_all_contexts(self):
        """
        Clear all contexts (use with caution - mainly for testing).
        """
        count = len(self.context_storage)
        self.context_storage.clear()
        logger.warning(f"⚠️  Cleared all contexts ({count} contexts removed)")


# Global context manager instance
_context_manager = None


def get_context_manager(context_expiry_hours: int = 24) -> JouleContextManager:
    """
    Get or create the global context manager instance.

    Args:
        context_expiry_hours: Hours before context expires

    Returns:
        JouleContextManager instance
    """
    global _context_manager
    if _context_manager is None:
        _context_manager = JouleContextManager(context_expiry_hours)
        logger.info("Global JouleContextManager created")
    return _context_manager
