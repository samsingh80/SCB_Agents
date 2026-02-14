"""
Progress streaming for real-time agent activity updates via Server-Sent Events (SSE).
Simplified version that emits only key agent handoff messages for chat display.
"""

import json
import logging
import time
import uuid
from typing import Dict, Optional, List, Any
from collections import defaultdict
from threading import Lock

logger = logging.getLogger(__name__)


class ProgressStreamer:
    """
    Manages real-time progress updates via Server-Sent Events.
    Simplified to emit only key agent handoff messages for chat display.
    """

    _streams: Dict[str, List[Dict[str, Any]]] = {}
    _locks: Dict[str, Lock] = defaultdict(Lock)
    _timeouts: Dict[str, int] = {}  # Stream-specific timeouts

    @classmethod
    def create_stream(cls, stream_id: str, timeout: int = 60) -> None:
        """Create a new event stream with optional custom timeout"""
        with cls._locks[stream_id]:
            cls._streams[stream_id] = []
            cls._timeouts[stream_id] = timeout
            logger.info(
                f"📊 Created progress stream: {stream_id} (timeout: {timeout}s)")

    @classmethod
    def emit_event(cls, stream_id: str, event: Dict[str, Any]) -> None:
        """Add an event to the stream"""
        if not stream_id:
            return

        with cls._locks[stream_id]:
            if stream_id not in cls._streams:
                cls._streams[stream_id] = []

            cls._streams[stream_id].append(event)
            logger.info(
                f"📤 Event queued for stream {stream_id}: {event.get('type')} - {event.get('message', '')}")

    @classmethod
    def extend_timeout(cls, stream_id: str, timeout: int) -> None:
        """Extend timeout for a specific stream (for interactive workflows like consent)"""
        with cls._locks[stream_id]:
            if stream_id in cls._timeouts:
                cls._timeouts[stream_id] = timeout
                logger.info(
                    f"⏱️  Extended timeout for stream {stream_id} to {timeout}s")

    @classmethod
    def get_stream_generator(cls, stream_id: str):
        """
        Generator function for SSE streaming.
        Yields events from the stream.
        """
        if stream_id not in cls._streams:
            logger.warning(f"⚠️  Stream not found: {stream_id}")
            yield f"data: {json.dumps({'error': 'Stream not found'})}\n\n"
            return

        logger.info(f"🌐 SSE connection established for stream: {stream_id}")

        sent_count = 0
        # Get stream-specific timeout or use default
        max_wait = cls._timeouts.get(stream_id, 60)
        start_time = time.time()

        while True:
            # Check for timeout
            if time.time() - start_time > max_wait:
                logger.info(
                    f"⏱️  Stream {stream_id} timeout after {max_wait}s")
                break

            with cls._locks[stream_id]:
                events = cls._streams.get(stream_id, [])
                new_events = events[sent_count:]

                if new_events:
                    logger.info(
                        f"📨 Sending {len(new_events)} new event(s) to client")
                    for event in new_events:
                        event_data = json.dumps(event)
                        yield f"data: {event_data}\n\n"
                        sent_count += 1

                        # Check if this is a terminal event
                        if event.get('stage') in ['final', 'error', 'rejected']:
                            logger.info(
                                f"🏁 Terminal event sent for stream {stream_id}: {event.get('stage')}")
                            return
                else:
                    # Only sleep if no events were sent
                    # Short poll interval when waiting for events
                    time.sleep(0.1)

    @classmethod
    def close_stream(cls, stream_id: str) -> None:
        """Close and clean up a stream"""
        with cls._locks[stream_id]:
            if stream_id in cls._streams:
                del cls._streams[stream_id]
            if stream_id in cls._timeouts:
                del cls._timeouts[stream_id]
            logger.info(f"🔒 Closed stream: {stream_id}")


class AgentProgressEmitter:
    """
    Emits key agent handoff messages for display in chat.
    Simplified to show only 3-4 critical A2A communication steps.
    """

    def __init__(self, stream_id: Optional[str] = None):
        self.stream_id = stream_id
        if self.stream_id:
            logger.info(
                f"🎬 AgentProgressEmitter initialized with stream_id: {self.stream_id}")
            ProgressStreamer.create_stream(self.stream_id)
        else:
            logger.warning(
                f"⚠️  AgentProgressEmitter initialized WITHOUT stream_id - events will NOT be emitted!")

    def _emit_chat_message(self, message: str, agent: str = "System") -> None:
        """Emit a message for display in chat"""
        if not self.stream_id:
            return

        event = {
            'type': 'agent_message',
            'agent': agent,
            'message': message,
            'timestamp': time.time()
        }

        ProgressStreamer.emit_event(self.stream_id, event)
        logger.info(f"💬 Chat message emitted: [{agent}] {message}")

    def emit_orchestrator_start(self) -> None:
        """Orchestrator initiating document processing"""
        self._emit_chat_message(
            "📋 Contacting orchestrator to begin document processing...",
            "System"
        )

    def emit_gatekeeper_handoff(self) -> None:
        """Orchestrator handing off to Gatekeeper"""
        self._emit_chat_message(
            "🤝 Working with Gatekeeper agent to verify and approve the document...",
            "System"
        )

    def emit_gatekeeper_verification(self) -> None:
        """Gatekeeper performing verification"""
        self._emit_chat_message(
            "🔍 Gatekeeper is analyzing the document structure and content...",
            "System"
        )

    def emit_gatekeeper_approval(self) -> None:
        """Gatekeeper approving and handing back"""
        self._emit_chat_message(
            "✅ Document approved! Processing embeddings for future searches...",
            "System"
        )

    def emit_processing_complete(self) -> None:
        """Final completion message"""
        event = {
            'type': 'agent_message',
            'agent': 'System',
            'message': '✅ Document processing complete! Ready for questions.',
            'timestamp': time.time(),
            'stage': 'final'  # This signals completion
        }

        ProgressStreamer.emit_event(self.stream_id, event)
        logger.info(f"🏁 Processing complete message emitted")

    def emit_error(self, error_message: str) -> None:
        """Emit error message"""
        event = {
            'type': 'agent_message',
            'agent': 'System',
            'message': f'❌ Error: {error_message}',
            'timestamp': time.time(),
            'stage': 'error'
        }

        ProgressStreamer.emit_event(self.stream_id, event)
        logger.error(f"❌ Error message emitted: {error_message}")

    def emit_custom_event(self, event_data: Dict[str, Any]) -> None:
        """
        Emit a custom event with arbitrary data.
        Used for special events like user consent requests.

        Args:
            event_data: Dictionary containing event data to emit
        """
        if not self.stream_id:
            return

        # Add timestamp if not present
        if 'timestamp' not in event_data:
            event_data['timestamp'] = time.time()

        ProgressStreamer.emit_event(self.stream_id, event_data)
        logger.info(
            f"📤 Custom event emitted: {event_data.get('type', 'unknown')}")
