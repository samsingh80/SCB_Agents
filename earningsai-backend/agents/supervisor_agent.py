"""
Supervisor Agent - Query Classification and Workflow Orchestration

The Supervisor Agent is the central coordinator that:
1. Classifies user queries to determine intent
2. Creates dynamic workflow plans (which agents to call)
3. Routes to specialized agents based on query type
4. Generates final responses by integrating agent outputs
5. Checks user preferences for learned behavior

This agent acts as the "brain" of the multi-agent system.
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from typing import Dict, List, Literal
import json
from agents.state import ConversationState, create_agent_decision, add_decision_to_state
from logger_setup import get_logger

# Import existing LLM client for query classification
try:
    from llm_client import run_orchestration
except ImportError:
    # Fallback for testing
    def run_orchestration(prompt, error_context=""):
        return '{"intent": "financial_analysis", "confidence": 0.8}'

logger = get_logger()


class SupervisorAgent:
    """
    Supervisor Agent for query classification and workflow orchestration.

    The supervisor is responsible for:
    - Understanding user intent from their query
    - Deciding which specialized agents are needed
    - Creating the execution order for agents
    - Routing between agents based on state
    - Generating final integrated responses
    """

    def __init__(self):
        self.name = "supervisor"
        logger.info("Supervisor Agent initialized")

    def classify_and_route(self, state: ConversationState) -> ConversationState:
        """
        Main entry point: Classify query and create workflow plan.

        Args:
            state: Current conversation state

        Returns:
            Updated state with workflow plan and next agent
        """
        logger.info(f"Supervisor classifying query: {state['user_query'][:100]}...")

        # Classify the query to determine intent
        query_intent = self._classify_query(state["user_query"])
        logger.info(f"Query classified as: {query_intent}")

        # Create workflow plan based on intent
        workflow_plan = self._create_workflow_plan(query_intent, state)
        state["workflow_plan"] = workflow_plan
        logger.info(f"Workflow plan: {workflow_plan}")

        # Set next agent
        if workflow_plan:
            state["next_agent"] = workflow_plan[0]
        else:
            state["next_agent"] = "respond"

        state["current_agent"] = "supervisor"
        state["workflow_status"] = "processing"

        return state

    def _classify_query(self, query: str) -> str:
        """
        Classify the user query to determine intent.

        Uses LLM to analyze the query and determine what the user wants to do.

        Args:
            query: User's query text

        Returns:
            Query intent (e.g., "document_upload", "financial_analysis", "comparison")
        """
        classification_prompt = f"""
        Analyze the following user query and classify its intent into ONE of these categories:

        1. document_upload: User wants to upload and process a document
        2. financial_analysis: User wants financial metrics, KPIs, or analysis
        3. comparison: User wants to compare multiple entities (banks, quarters, etc.)
        4. trend_analysis: User wants trends over time or forecasting
        5. general_query: User wants general information from documents
        6. metadata_query: User wants document metadata or listings

        User Query: "{query}"

        Return ONLY a JSON object with this exact format:
        {{"intent": "category_name", "confidence": 0.95, "reasoning": "brief explanation"}}

        JSON:
        """

        try:
            result = run_orchestration(classification_prompt, error_context="query classification")
            parsed = json.loads(result)
            return parsed.get("intent", "general_query")
        except Exception as e:
            logger.error(f"Query classification failed: {str(e)}, defaulting to general_query")
            return "general_query"

    def _create_workflow_plan(self, query_intent: str, state: ConversationState) -> List[str]:
        """
        Create a workflow plan (ordered list of agents to execute).

        Based on the query intent and current state, decide which agents
        are needed and in what order.

        Args:
            query_intent: The classified intent of the query
            state: Current conversation state

        Returns:
            Ordered list of agent names to execute
        """
        # Check if documents are uploaded
        has_documents = len(state.get("uploaded_documents", [])) > 0

        # Define workflow plans for each intent
        workflow_plans = {
            "document_upload": ["document_agent", "respond"],
            "financial_analysis": ["rag_agent", "financial_agent", "respond"] if has_documents else ["ask_user", "respond"],
            "comparison": ["rag_agent", "financial_agent", "respond"] if has_documents else ["ask_user", "respond"],
            "trend_analysis": ["rag_agent", "financial_agent", "respond"] if has_documents else ["ask_user", "respond"],
            "general_query": ["rag_agent", "respond"] if has_documents else ["ask_user", "respond"],
            "metadata_query": ["respond"]  # Metadata can be retrieved directly
        }

        plan = workflow_plans.get(query_intent, ["rag_agent", "respond"])

        # If no documents and query needs documents, ask user first
        if not has_documents and query_intent != "document_upload" and query_intent != "metadata_query":
            plan = ["ask_user", "respond"]

        return plan

    def route_to_agent(self, state: ConversationState) -> str:
        """
        Conditional routing function for LangGraph.

        Determines which agent to route to next based on the workflow plan.

        Args:
            state: Current conversation state

        Returns:
            Name of the next agent to execute
        """
        next_agent = state.get("next_agent", "respond")
        logger.info(f"Routing to agent: {next_agent}")
        return next_agent

    def ask_user_for_clarification(self, state: ConversationState) -> ConversationState:
        """
        Ask user for clarification when query is ambiguous or missing info.

        Args:
            state: Current conversation state

        Returns:
            Updated state with clarification request in final_response
        """
        logger.info("Asking user for clarification")

        has_documents = len(state.get("uploaded_documents", [])) > 0

        if not has_documents:
            state["final_response"] = (
                "I don't have any documents to analyze yet. "
                "Please upload a document (earnings report, financial statement, etc.) "
                "and I'll help you analyze it."
            )
        else:
            state["final_response"] = (
                "I need more information to answer your question. "
                "Could you please provide more details about what you'd like to know?"
            )

        state["next_agent"] = "END"
        return state

    def generate_final_response(self, state: ConversationState) -> ConversationState:
        """
        Generate the final integrated response by combining agent outputs.

        Args:
            state: Current conversation state with intermediate results

        Returns:
            Updated state with final_response
        """
        logger.info("Generating final response")

        # If final_response is already set (e.g., from ask_user), return as-is
        if state.get("final_response"):
            logger.info("Final response already set, returning")
            state["workflow_status"] = "complete"
            return state

        # Integrate results from intermediate agents
        intermediate_results = state.get("intermediate_results", {})

        # Check if we have results to work with
        if not intermediate_results:
            state["final_response"] = (
                "I processed your request, but I don't have enough information to provide "
                "a detailed response. Please try uploading relevant documents first."
            )
            state["workflow_status"] = "complete"
            return state

        # Build integrated response
        response_parts = []

        # Add RAG context if available
        if "rag_agent" in intermediate_results:
            rag_result = intermediate_results["rag_agent"]
            if rag_result:
                response_parts.append(rag_result)

        # Add financial analysis if available
        if "financial_agent" in intermediate_results:
            financial_result = intermediate_results["financial_agent"]
            if financial_result:
                response_parts.append(financial_result)

        # Add document processing results if available
        if "document_agent" in intermediate_results:
            doc_result = intermediate_results["document_agent"]
            if doc_result:
                response_parts.append(doc_result)

        # Combine all parts
        if response_parts:
            state["final_response"] = "\n\n".join(response_parts)
        else:
            state["final_response"] = "I processed your request successfully, but I don't have detailed results to share at this time."

        # Add agent decisions summary if any decisions were made
        if state.get("agent_decisions"):
            decisions_summary = self._create_decisions_summary(state["agent_decisions"])
            state["final_response"] += f"\n\n{decisions_summary}"

        state["workflow_status"] = "complete"
        logger.info("Final response generated successfully")

        return state

    def _create_decisions_summary(self, decisions: List[Dict]) -> str:
        """
        Create a summary of agent decisions for transparency.

        Args:
            decisions: List of agent decisions

        Returns:
            Formatted summary string
        """
        if not decisions:
            return ""

        summary_parts = ["**Agent Decisions Made:**"]
        for decision in decisions:
            agent_name = decision.get("agent_name", "Unknown")
            decision_type = decision.get("decision_type", "Unknown")
            decision_value = decision.get("decision_value", "Unknown")
            confidence = decision.get("confidence", 0.0)
            reasoning = decision.get("reasoning", "No reasoning provided")

            summary_parts.append(
                f"- **{agent_name}** decided to **{decision_type}: {decision_value}** "
                f"(confidence: {confidence:.0%})\n  Reasoning: {reasoning}"
            )

        return "\n".join(summary_parts)

    def check_user_preferences(self, user_id: str, decision_type: str) -> Dict:
        """
        Check if user has learned preferences for this decision type.

        This is a placeholder that will integrate with preference_learner.py
        once that module is implemented.

        Args:
            user_id: User identifier
            decision_type: Type of decision to check preferences for

        Returns:
            Dictionary with preference info or empty dict if none found
        """
        # TODO: Integrate with preference_learner.get_user_preference()
        # For now, return empty dict (no preferences)
        logger.debug(f"Checking preferences for user {user_id}, decision type: {decision_type}")
        return {}
