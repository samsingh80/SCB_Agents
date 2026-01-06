"""
Agent State Schema for LangGraph Multi-Agent System

This module defines the state schema used across all agents in the EarningsAI platform.
The state is passed between agents in the LangGraph workflow and tracks:
- User context and query information
- Document processing status
- Agent decisions and reasoning
- Learned user preferences
- Workflow execution status
"""

from typing import TypedDict, List, Dict, Optional, Literal, Any
from datetime import datetime
import uuid


class AgentDecision(TypedDict, total=False):
    """
    Represents an autonomous decision made by an agent.

    Attributes:
        decision_id: Unique identifier for the decision
        agent_name: Name of the agent that made the decision
        decision_type: Type of decision (e.g., "dublin_core_validation", "chunking_strategy")
        decision_value: The chosen value for the decision
        reasoning: Natural language explanation of why this decision was made
        confidence: Confidence score from 0.0 to 1.0
        alternatives: List of alternative options that were considered
        user_feedback: User's feedback on the decision ("accepted", "rejected", "modified")
        timestamp: When the decision was made
    """
    decision_id: str
    agent_name: str
    decision_type: str
    decision_value: str
    reasoning: str
    confidence: float
    alternatives: List[Dict[str, str]]
    user_feedback: Optional[str]
    timestamp: str


class DocumentInfo(TypedDict, total=False):
    """
    Information about an uploaded document.

    Attributes:
        filename: Name of the uploaded file
        file_path: Path to the file on disk
        file_size: Size of the file in bytes
        file_type: MIME type or extension (e.g., "pdf", "xlsx")
        upload_timestamp: When the file was uploaded
        processing_status: Current processing status
        metadata: Extracted metadata (Dublin Core, custom fields)
    """
    filename: str
    file_path: str
    file_size: int
    file_type: str
    upload_timestamp: str
    processing_status: Literal["pending", "processing", "complete", "error"]
    metadata: Dict[str, Any]


class ConversationState(TypedDict, total=False):
    """
    State schema for the agent workflow.

    This state is passed between agents and updated as the workflow progresses.
    All agents read from and write to this state to coordinate their actions.

    Attributes:
        # User Context
        user_query: The user's original query or request
        session_id: Unique session identifier for WebSocket and state management
        user_id: Unique user identifier (from XSUAA authentication)

        # Conversation History
        conversation_history: List of previous messages in the conversation

        # Document Context
        uploaded_documents: List of documents uploaded by the user
        document_context: Retrieved context from vector stores (RAG)
        extracted_metrics: Financial metrics extracted from documents

        # Workflow Orchestration
        workflow_plan: Ordered list of agents to execute (e.g., ["rag_agent", "financial_agent"])
        current_agent: Name of the currently executing agent
        workflow_status: Overall status of the workflow
        next_agent: Name of the next agent to execute (for routing)

        # Agent Decisions
        agent_decisions: List of all autonomous decisions made by agents
        user_preferences: Dictionary of learned user preferences

        # Results
        final_response: The final response to send to the user
        error_message: Error message if workflow failed
        intermediate_results: Results from individual agents (for debugging/transparency)

        # Metadata
        start_time: When the workflow started
        end_time: When the workflow completed
    """
    # User context
    user_query: str
    session_id: str
    user_id: str

    # Conversation history
    conversation_history: List[Dict[str, str]]

    # Document context
    uploaded_documents: List[DocumentInfo]
    document_context: str
    extracted_metrics: Dict[str, Any]

    # Workflow orchestration
    workflow_plan: List[str]
    current_agent: str
    workflow_status: Literal["pending", "processing", "complete", "error"]
    next_agent: str

    # Agent decisions
    agent_decisions: List[AgentDecision]
    user_preferences: Dict[str, Any]

    # Results
    final_response: str
    error_message: Optional[str]
    intermediate_results: Dict[str, Any]

    # Metadata
    start_time: str
    end_time: Optional[str]


def create_initial_state(
    user_query: str,
    session_id: Optional[str] = None,
    user_id: str = "anonymous",
    uploaded_documents: Optional[List[DocumentInfo]] = None
) -> ConversationState:
    """
    Create an initial conversation state for a new workflow.

    Args:
        user_query: The user's query or request
        session_id: Optional session ID (generates UUID if not provided)
        user_id: User identifier (defaults to "anonymous")
        uploaded_documents: Optional list of uploaded documents

    Returns:
        ConversationState initialized with default values
    """
    return ConversationState(
        user_query=user_query,
        session_id=session_id or str(uuid.uuid4()),
        user_id=user_id,
        conversation_history=[],
        uploaded_documents=uploaded_documents or [],
        document_context="",
        extracted_metrics={},
        workflow_plan=[],
        current_agent="supervisor",
        workflow_status="pending",
        next_agent="",
        agent_decisions=[],
        user_preferences={},
        final_response="",
        error_message=None,
        intermediate_results={},
        start_time=datetime.utcnow().isoformat(),
        end_time=None
    )


def create_agent_decision(
    agent_name: str,
    decision_type: str,
    decision_value: str,
    reasoning: str,
    confidence: float,
    alternatives: Optional[List[Dict[str, str]]] = None
) -> AgentDecision:
    """
    Create an agent decision record.

    Args:
        agent_name: Name of the agent making the decision
        decision_type: Type of decision being made
        decision_value: The chosen value
        reasoning: Explanation for the decision
        confidence: Confidence score (0.0 to 1.0)
        alternatives: Optional list of alternative options

    Returns:
        AgentDecision record

    Raises:
        ValueError: If confidence is not between 0.0 and 1.0
    """
    if not (0.0 <= confidence <= 1.0):
        raise ValueError(f"Confidence must be between 0.0 and 1.0, got {confidence}")

    return AgentDecision(
        decision_id=str(uuid.uuid4()),
        agent_name=agent_name,
        decision_type=decision_type,
        decision_value=decision_value,
        reasoning=reasoning,
        confidence=confidence,
        alternatives=alternatives or [],
        user_feedback=None,
        timestamp=datetime.utcnow().isoformat()
    )


def add_decision_to_state(state: ConversationState, decision: AgentDecision) -> ConversationState:
    """
    Add an agent decision to the state.

    Args:
        state: Current conversation state
        decision: Agent decision to add

    Returns:
        Updated conversation state
    """
    state["agent_decisions"].append(decision)
    return state


def update_workflow_status(
    state: ConversationState,
    status: Literal["pending", "processing", "complete", "error"],
    error_message: Optional[str] = None
) -> ConversationState:
    """
    Update the workflow status in the state.

    Args:
        state: Current conversation state
        status: New workflow status
        error_message: Optional error message if status is "error"

    Returns:
        Updated conversation state
    """
    state["workflow_status"] = status
    if error_message:
        state["error_message"] = error_message
    if status == "complete" or status == "error":
        state["end_time"] = datetime.utcnow().isoformat()
    return state
