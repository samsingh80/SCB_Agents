"""
Agentic System for Financial Analysis using LangGraph

This module implements a multi-agent system where specialized agents collaborate
to answer financial analysis queries autonomously.

Agent Roles:
- Orchestrator: Coordinates workflow and decides which agents to activate
- Research Agent: Searches and retrieves relevant documents
- Financial Expert: Validates financial metrics and data quality
- Report Writer: Formats final analysis with proper structure
- Critic: Reviews output for quality, accuracy, and completeness
"""

from typing import TypedDict, List, Dict, Any, Optional, Literal, Annotated
from typing_extensions import TypedDict
from langgraph.graph import StateGraph, END
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, SystemMessage
from langchain.schema import Document
import operator
from logger_setup import get_logger
import json
from datetime import datetime
from agents.supervisor_agent import SupervisorAgent

logger = get_logger()

# ============================================================================
# AGENT STATE DEFINITION
# ============================================================================


class AgentState(TypedDict):
    """
    State that flows between agents in the workflow.

    This represents the shared context that all agents can read and update.
    Using Annotated with operator.add allows agents to append to lists.
    """
    # Input
    user_query: str
    original_query: str  # Preserved original for reference

    # Processing flags
    analysis_types: List[str]  # e.g., ["financial", "trends", "topics"]
    suspicious_years: List[int]  # Years flagged as potentially invalid

    # Retrieved data
    documents: Annotated[List[Document], operator.add]  # Retrieved docs
    transcript_context: Optional[str]  # Transcript-specific data
    excel_context: Optional[str]  # Excel-specific data
    sources_metadata: Annotated[List[Dict[str, Any]],
                                operator.add]  # Source tracking

    # Session documents (NEW - for Phase 1 & 2)
    uploaded_document: Optional[Dict[str, Any]]  # Document being uploaded
    session_documents: Annotated[List[Document],
                                 operator.add]  # Session-only docs
    user_preference: Optional[str]  # "embeddings" or "session_only"
    session_id: Optional[str]  # Session identifier

    # Agent outputs
    research_findings: Optional[str]
    financial_validation: Optional[Dict[str, Any]]
    report_draft: Optional[str]
    critique_feedback: Optional[str]

    # Final output
    final_response: Optional[str]
    confidence_score: Optional[float]

    # Agent communication
    messages: Annotated[List[BaseMessage], operator.add]
    next_agent: Optional[str]  # Which agent to call next

    # A2A Integration (NEW - Phase 1)
    # Agents discovered via A2A
    discovered_agents: Optional[List[Dict[str, Any]]]
    # Capability to request from external agent
    external_capability: Optional[str]
    # Result from external agent
    external_agent_result: Optional[Dict[str, Any]]

    # Metadata
    processing_time_ms: float
    agents_used: Annotated[List[str], operator.add]
    error: Optional[str]


# ============================================================================
# AGENT TOOLS
# ============================================================================

class AgentTools:
    """
    Tools that agents can use to accomplish tasks.
    Each tool is a discrete function with clear input/output.
    """

    # Class variables to store vector stores
    transcript_store = None
    non_transcript_store = None
    excel_non_transcript_store = None

    # Session storage for session-only documents (NEW - Phase 1)
    # Format: {session_id: [Document1, Document2, ...]}
    session_storage = {}

    @staticmethod
    def vector_search(query: str, store_type: str = "non_transcript", k: int = 5) -> Dict[str, Any]:
        """
        Search vector database for relevant documents.

        Args:
            query: Search query
            store_type: "transcript", "non_transcript", or "excel"
            k: Number of results to return

        Returns:
            Dict with documents and metadata
        """
        from query_processor import fetch_context

        try:
            # Select appropriate store
            store_map = {
                "transcript": AgentTools.transcript_store,
                "non_transcript": AgentTools.non_transcript_store,
                "excel": AgentTools.excel_non_transcript_store
            }
            store = store_map.get(store_type, AgentTools.non_transcript_store)

            if not store:
                logger.warning(f"Store {store_type} not available")
                return {"documents": [], "error": f"Store {store_type} not initialized"}

            # Create retriever
            retriever = store.as_retriever(
                search_kwargs={"k": k}, search_type="similarity")

            # Fetch context
            context = fetch_context(retriever, query, k=k)

            logger.info(
                f"🔍 Vector search completed: {store_type}, query='{query[:50]}...', results={len(context)}")

            return {
                "context": context,
                "store_type": store_type,
                "query": query,
                "k": k
            }

        except Exception as e:
            logger.error(f"❌ Vector search failed: {str(e)}")
            return {"documents": [], "error": str(e)}

    @staticmethod
    def validate_document_metadata(filename: str) -> Dict[str, Any]:
        """
        Validate document using Dublin Core metadata standards.

        Args:
            filename: Document filename to validate

        Returns:
            Dict with validation results
        """
        from Dublin_Core.metadata_fetch import DublinCoreMetadataReader

        try:
            metadata = DublinCoreMetadataReader.get_metadata_by_filename(
                filename)

            if not metadata:
                return {
                    "valid": False,
                    "reason": "No metadata found",
                    "filename": filename
                }

            # Check required fields
            required_fields = ["TITLE", "CREATOR", "SUBJECT", "DOCUMENT_DATE"]
            missing_fields = [
                f for f in required_fields if not metadata.get(f)]

            validation_result = {
                "valid": len(missing_fields) == 0,
                "filename": filename,
                "metadata": metadata,
                "missing_fields": missing_fields,
                "quality_score": 1.0 - (len(missing_fields) / len(required_fields))
            }

            logger.info(
                f"✅ Document validated: {filename}, quality={validation_result['quality_score']:.2f}")
            return validation_result

        except Exception as e:
            logger.error(
                f"❌ Metadata validation failed for {filename}: {str(e)}")
            return {
                "valid": False,
                "reason": str(e),
                "filename": filename
            }

    @staticmethod
    def extract_financial_metrics(text: str) -> Dict[str, Any]:
        """
        Extract structured financial metrics from text.

        Args:
            text: Text containing financial information

        Returns:
            Dict with extracted metrics
        """
        import re

        metrics = {}

        # Extract revenue patterns
        revenue_pattern = r"revenue.*?(\$?[\d,\.]+\s*(?:billion|million|B|M))"
        revenue_matches = re.findall(revenue_pattern, text, re.IGNORECASE)
        if revenue_matches:
            metrics["revenue"] = revenue_matches[0]

        # Extract growth rates
        growth_pattern = r"(grew|increased|growth).*?([\d\.]+)%"
        growth_matches = re.findall(growth_pattern, text, re.IGNORECASE)
        if growth_matches:
            metrics["growth_rate"] = growth_matches[0][1] + "%"

        # Extract earnings per share
        eps_pattern = r"EPS.*?(\$?[\d\.]+)"
        eps_matches = re.findall(eps_pattern, text, re.IGNORECASE)
        if eps_matches:
            metrics["eps"] = eps_matches[0]

        logger.info(f"📊 Extracted metrics: {metrics}")
        return metrics

    @staticmethod
    def check_data_quality(data: Any, checks: List[str]) -> Dict[str, Any]:
        """
        Perform quality checks on data.

        Args:
            data: Data to check
            checks: List of check types to perform

        Returns:
            Dict with quality assessment
        """
        results = {
            "passed": True,
            "checks": {},
            "issues": []
        }

        if "completeness" in checks:
            # Check if data is not empty
            is_complete = bool(data)
            results["checks"]["completeness"] = is_complete
            if not is_complete:
                results["passed"] = False
                results["issues"].append("Data is empty")

        if "freshness" in checks:
            # Check if data mentions recent quarters
            current_year = datetime.now().year
            is_fresh = str(current_year) in str(
                data) or str(current_year - 1) in str(data)
            results["checks"]["freshness"] = is_fresh
            if not is_fresh:
                results["issues"].append("Data may be outdated")

        logger.info(
            f"✓ Quality check: {results['passed']}, issues={len(results['issues'])}")
        return results

    @staticmethod
    def search_session_documents(query: str, session_id: str, k: int = 5) -> Dict[str, Any]:
        """
        Search session-only documents (not embedded in vector DB).

        Args:
            query: Search query
            session_id: Session identifier
            k: Number of results to return

        Returns:
            Dict with documents and metadata
        """
        try:
            # DEBUG: Log session_storage state
            logger.info(
                f"🔍 DEBUG: session_storage keys: {list(AgentTools.session_storage.keys())}")
            logger.info(
                f"🔍 DEBUG: session_storage id: {id(AgentTools.session_storage)}")
            logger.info(f"🔍 DEBUG: Looking for session_id: {session_id}")

            session_docs = AgentTools.session_storage.get(session_id, [])

            # CRITICAL FIX: If not in memory, load from disk
            if not session_docs:
                logger.info(
                    f"📂 No session documents in memory for session {session_id}")
                logger.info(
                    f"📂 Attempting to load from disk: /tmp/session_files/")

                # Load from disk
                import os
                import glob
                from langchain.schema import Document

                temp_dir = "/tmp/session_files"
                pattern = os.path.join(temp_dir, f"session_{session_id}_*")
                session_files = glob.glob(pattern)

                logger.info(
                    f"📂 Found {len(session_files)} files on disk for session {session_id}")

                if session_files:
                    # Load files into memory
                    for file_path in session_files:
                        try:
                            filename = os.path.basename(file_path).replace(
                                f"session_{session_id}_", "")

                            # Read file content
                            with open(file_path, 'rb') as f:
                                file_content = f.read()

                            # Extract text based on file type
                            file_ext = os.path.splitext(filename)[1].lower()
                            text_content = ""

                            if file_ext == '.pdf':
                                import io
                                from PyPDF2 import PdfReader
                                pdf_reader = PdfReader(
                                    io.BytesIO(file_content))
                                text_content = "\n\n".join(
                                    [page.extract_text() for page in pdf_reader.pages])
                            elif file_ext == '.txt':
                                text_content = file_content.decode('utf-8')
                            elif file_ext in ['.doc', '.docx']:
                                import io
                                import docx
                                doc = docx.Document(io.BytesIO(file_content))
                                text_content = "\n\n".join(
                                    [paragraph.text for paragraph in doc.paragraphs])
                            else:
                                text_content = f"File: {filename} (content extraction not supported for {file_ext})"

                            # Create Document object with original file bytes for promotion
                            doc = Document(
                                page_content=text_content,
                                metadata={
                                    "filename": filename,
                                    "file_type": file_ext.lstrip('.'),
                                    "file_size": len(file_content),
                                    "session_id": session_id,
                                    "storage_type": "session_only",
                                    "file_path": file_path,
                                    "file_content_bytes": file_content  # CRITICAL: Store original bytes for promotion
                                }
                            )

                            session_docs.append(doc)
                            logger.info(
                                f"✅ Loaded from disk: {filename} ({len(text_content)} chars)")

                        except Exception as e:
                            logger.error(
                                f"❌ Failed to load file {file_path}: {str(e)}")
                            continue

                    # Store in memory for future requests
                    if session_docs:
                        AgentTools.session_storage[session_id] = session_docs
                        logger.info(
                            f"💾 Cached {len(session_docs)} documents in memory for session {session_id}")
                else:
                    logger.info(
                        f"📂 No files found on disk for session {session_id}")
                    return {
                        "documents": [],
                        "session_id": session_id,
                        "query": query,
                        "results_count": 0
                    }

            if not session_docs:
                logger.info(
                    f"📂 No session documents found (memory or disk) for session {session_id}")
                return {
                    "documents": [],
                    "session_id": session_id,
                    "query": query,
                    "results_count": 0
                }

            # Simple keyword-based search (can be enhanced with embeddings later)
            query_lower = query.lower()
            results = []

            for doc in session_docs:
                content = doc.page_content.lower()
                # Simple scoring: count keyword matches
                score = sum(1 for word in query_lower.split()
                            if word in content)
                if score > 0:
                    results.append((doc, score))

            # Sort by score and take top k
            results.sort(key=lambda x: x[1], reverse=True)
            top_docs = [doc for doc, _ in results[:k]]

            logger.info(
                f"🔍 Session search: session={session_id}, query='{query[:50]}...', results={len(top_docs)}")

            return {
                "documents": top_docs,
                "session_id": session_id,
                "query": query,
                "results_count": len(top_docs)
            }

        except Exception as e:
            logger.error(f"❌ Session document search failed: {str(e)}")
            return {"documents": [], "error": str(e)}

    @staticmethod
    def store_session_document(session_id: str, document: Document) -> bool:
        """
        Store a document in session (not in vector DB).

        Args:
            session_id: Session identifier
            document: Document to store

        Returns:
            True if stored successfully
        """
        try:
            # DEBUG: Log storage state BEFORE
            logger.info(
                f"💾 DEBUG BEFORE STORE: session_storage id: {id(AgentTools.session_storage)}")
            logger.info(
                f"💾 DEBUG BEFORE STORE: Existing keys: {list(AgentTools.session_storage.keys())}")

            if session_id not in AgentTools.session_storage:
                AgentTools.session_storage[session_id] = []

            AgentTools.session_storage[session_id].append(document)

            # DEBUG: Log storage state AFTER
            logger.info(
                f"💾 DEBUG AFTER STORE: session_storage id: {id(AgentTools.session_storage)}")
            logger.info(
                f"💾 DEBUG AFTER STORE: Keys: {list(AgentTools.session_storage.keys())}")
            logger.info(
                f"📂 Stored session document: session={session_id}, total={len(AgentTools.session_storage[session_id])}")
            return True

        except Exception as e:
            logger.error(f"❌ Failed to store session document: {str(e)}")
            return False

    @staticmethod
    def get_session_documents(session_id: str) -> List[Document]:
        """
        Get all documents for a session.

        Args:
            session_id: Session identifier

        Returns:
            List of documents
        """
        # DEBUG: Log retrieval
        logger.info(
            f"🔍 GET_SESSION_DOCS: session_storage id: {id(AgentTools.session_storage)}")
        logger.info(
            f"🔍 GET_SESSION_DOCS: Available keys: {list(AgentTools.session_storage.keys())}")
        logger.info(f"🔍 GET_SESSION_DOCS: Looking for: {session_id}")

        docs = AgentTools.session_storage.get(session_id, [])
        logger.info(f"🔍 GET_SESSION_DOCS: Found {len(docs)} documents")

        return docs


# ============================================================================
# INTENT DETECTION HELPERS
# ============================================================================

def detect_save_intent(query: str) -> Dict[str, Any]:
    """
    Detect if user wants to save/promote a session document to permanent storage.

    Args:
        query: User's query text

    Returns:
        Dict with intent detection results
    """
    query_lower = query.lower()

    # Keywords for save intent
    save_keywords = [
        "save", "store", "keep", "persist", "permanent",
        "save it", "keep it", "store it", "save the file",
        "save this", "keep this", "store this"
    ]

    # Keywords for embedding creation
    embedding_keywords = [
        "embedding", "embeddings", "index", "search",
        "searchable", "make searchable", "create embedding",
        "create embeddings", "add to index"
    ]

    has_save = any(kw in query_lower for kw in save_keywords)
    has_embed = any(kw in query_lower for kw in embedding_keywords)

    return {
        "has_intent": has_save,
        "wants_embeddings": has_embed,
        "confidence": 0.9 if has_save else 0.0,
        "detected_keywords": {
            "save": [kw for kw in save_keywords if kw in query_lower],
            "embedding": [kw for kw in embedding_keywords if kw in query_lower]
        }
    }


# ============================================================================
# SUPERVISOR SINGLETON
# ============================================================================

_supervisor_instance = None


def get_supervisor() -> SupervisorAgent:
    """Get or create the supervisor agent singleton."""
    global _supervisor_instance
    if _supervisor_instance is None:
        _supervisor_instance = SupervisorAgent(enable_a2a=True)
        logger.info("✨ Supervisor Agent initialized for agent discovery")
    return _supervisor_instance


# ============================================================================
# AGENT NODES
# ============================================================================

def orchestrator_agent(state: AgentState) -> AgentState:
    """
    Orchestrator Agent: Coordinates the workflow and decides which agents to activate.

    This agent:
    - Analyzes the user query
    - Detects save/promotion intents for session documents
    - Determines required analysis types
    - Decides which specialized agents to invoke
    - Routes the workflow
    """
    logger.info("🎯 ORCHESTRATOR AGENT: Analyzing query and planning workflow")

    query = state["user_query"]

    # Only append if not already the last agent (prevent duplicates from LangGraph retries)
    if not state["agents_used"] or state["agents_used"][-1] != "orchestrator":
        state["agents_used"].append("orchestrator")

    # PHASE 1: Agent Discovery via A2A (NEW)
    try:
        supervisor = get_supervisor()
        if supervisor.enable_a2a:
            # Discover available agents
            from a2a.registry import _registry
            discovered = _registry.list_agents()
            state["discovered_agents"] = discovered
            logger.info(f"🔍 Discovered {len(discovered)} agents via A2A")

            # Log discovered capabilities
            for agent_data in discovered:
                agent_card = agent_data.get('agentCard', {})
                agent_id = agent_card.get('id', 'unknown')
                capabilities = [cap.get('name')
                                for cap in agent_card.get('capabilities', [])]
                logger.info(
                    f"   - Agent: {agent_id}, Capabilities: {capabilities}")
    except Exception as e:
        logger.warning(f"Agent discovery failed: {e}")
        state["discovered_agents"] = []

    # PHASE 2: Check for document save/promotion intent
    save_intent = detect_save_intent(query)
    if save_intent["has_intent"]:
        logger.info(f"💾 Save intent detected: {save_intent}")
        state["next_agent"] = "document_promoter"
        state["messages"].append(AIMessage(
            content=f"Orchestrator: Detected document save request. "
            f"{'With embeddings' if save_intent['wants_embeddings'] else 'Without embeddings'}."
        ))
        logger.info("→ Routing to Document Promoter Agent")
        return state

    # Parse query to determine analysis types
    from text_processor import parse_query
    clean_query, analysis_types, suspicious_years = parse_query(query)

    # Update state
    state["analysis_types"] = analysis_types
    state["suspicious_years"] = suspicious_years

    # Add orchestrator's reasoning to messages
    reasoning = f"Analyzed query: '{query}'. Detected analysis types: {analysis_types}."
    if suspicious_years:
        reasoning += f" Warning: Suspicious years detected: {suspicious_years}"
        state["next_agent"] = "end"  # Stop if suspicious years found
        state["error"] = f"No data available for year {suspicious_years[0]}"
        state["messages"].append(AIMessage(content=reasoning))
        return state

    state["messages"].append(AIMessage(content=reasoning))

    # Decide next agent based on analysis type
    if "quotes" in analysis_types or "topics" in analysis_types:
        # Need transcript data
        state["next_agent"] = "research"
        logger.info("→ Routing to Research Agent (transcript needed)")
    elif any(t in analysis_types for t in ["financial", "trends", "general"]):
        # Need financial data
        state["next_agent"] = "research"
        logger.info("→ Routing to Research Agent (financial data needed)")
    else:
        # Default to research
        state["next_agent"] = "research"
        logger.info("→ Routing to Research Agent (default)")

    return state


def document_manager_agent(state: AgentState) -> AgentState:
    """
    Document Manager Agent: Handles document uploads and user preferences (NEW - Phase 2).

    This agent makes the system proactively agentic by asking users how they want
    to use uploaded documents.

    This agent:
    - Detects when a document has been uploaded
    - Asks user: "Create embeddings or session-only analysis?"
    - Routes workflow based on user choice
    - Stores session documents appropriately
    """
    logger.info("📄 DOCUMENT MANAGER AGENT: Handling uploaded document")

    # Only append if not already the last agent
    if not state["agents_used"] or state["agents_used"][-1] != "document_manager":
        state["agents_used"].append("document_manager")

    uploaded_doc = state.get("uploaded_document")
    user_preference = state.get("user_preference")

    if not uploaded_doc:
        # No document uploaded, proceed to normal query processing
        logger.info("→ No document uploaded, routing to orchestrator")
        state["next_agent"] = "orchestrator"
        return state

    # Document has been uploaded
    filename = uploaded_doc.get("filename", "Unknown")
    session_id = state.get("session_id", "default")

    if not user_preference:
        # User preference not set yet - this should be handled by frontend
        # For now, we'll default to session_only
        logger.warning(
            "⚠️  No user preference set, defaulting to session_only")
        user_preference = "session_only"

    logger.info(
        f"📄 Processing document: {filename}, preference: {user_preference}")

    if user_preference == "session_only":
        # Store in session (not in vector DB)
        from langchain.schema import Document

        # Convert uploaded_doc to Document format
        doc = Document(
            page_content=uploaded_doc.get("content", ""),
            metadata={
                "filename": filename,
                "upload_date": uploaded_doc.get("upload_date", datetime.now().isoformat()),
                "session_id": session_id,
                "storage_type": "session_only"
            }
        )

        # Store in session
        success = AgentTools.store_session_document(session_id, doc)

        if success:
            logger.info(f"✅ Document stored in session: {filename}")
            state["messages"].append(AIMessage(
                content=f"Document '{filename}' has been stored in your session. "
                f"I can answer questions about it now, but it won't be permanently saved."
            ))
            # Route to orchestrator to process any query with this document
            state["next_agent"] = "orchestrator"
        else:
            logger.error(f"❌ Failed to store document in session: {filename}")
            state["error"] = f"Failed to store document {filename} in session"
            state["next_agent"] = "end"

    elif user_preference == "create_embeddings":
        # User wants to create embeddings - this will be handled by the upload endpoint
        # This agent just acknowledges and proceeds
        logger.info(f"✅ User chose to create embeddings for: {filename}")
        state["messages"].append(AIMessage(
            content=f"Document '{filename}' will be processed and stored permanently. "
            f"This may take a few moments..."
        ))
        # In this case, the document is being processed by the upload endpoint
        # We can proceed to answer any query about it
        state["next_agent"] = "orchestrator"

    else:
        # Unknown preference
        logger.warning(f"⚠️  Unknown user preference: {user_preference}")
        state["next_agent"] = "orchestrator"

    return state


def research_agent(state: AgentState) -> AgentState:
    """
    Research Agent: Searches and retrieves relevant documents.

    This agent:
    - Searches session documents FIRST (higher priority)
    - Decides which data sources to search (transcript, non-transcript, excel)
    - Performs vector similarity search
    - Validates document quality using Dublin Core metadata
    - Compiles research findings
    """
    logger.info("🔍 RESEARCH AGENT: Searching for relevant documents")

    query = state["user_query"]
    analysis_types = state.get("analysis_types", ["general"])
    session_id = state.get("session_id", "default")

    # Only append if not already the last agent
    if not state["agents_used"] or state["agents_used"][-1] != "research":
        state["agents_used"].append("research")

    # PHASE 1: Search session documents FIRST (NEW)
    all_contexts = []
    sources_used = []

    session_result = AgentTools.search_session_documents(
        query, session_id, k=5)
    if session_result.get("documents"):
        session_docs = session_result["documents"]
        session_context = "\n\n".join(
            [doc.page_content for doc in session_docs])
        all_contexts.append(session_context)
        sources_used.append({
            "store_type": "session_only",
            "query": query,
            "results_count": len(session_docs)
        })
        logger.info(
            f"✅ Found {len(session_docs)} session documents - SESSION-ONLY MODE (not searching vector stores)")

        # CRITICAL FIX: If session documents exist, ONLY use them - do NOT search vector stores
        # This ensures session-only documents remain isolated
        state["research_findings"] = session_context
        state["sources_metadata"].extend(sources_used)

        assessment = f"Retrieved {len(session_docs)} session-only documents with {len(session_context)} characters."
        state["messages"].append(
            AIMessage(content=f"Research Agent: {assessment}"))

        # Route to financial expert for validation
        state["next_agent"] = "financial_expert"
        logger.info("→ Routing to Financial Expert (session-only mode)")
        return state
    else:
        logger.info("📂 No session documents found, searching vector stores")

    # PHASE 2: Search vector stores (ONLY if no session documents)
    # Agent decides which sources to search based on analysis type
    search_plan = []

    if "quotes" in analysis_types or "topics" in analysis_types:
        search_plan.append(("transcript", 5))

    if any(t in analysis_types for t in ["financial", "trends", "general", "callouts", "consensus"]):
        search_plan.append(("non_transcript", 5))

    if "excel" in query.lower() or "spreadsheet" in query.lower():
        search_plan.append(("excel", 5))

    # Default search if no specific plan
    if not search_plan:
        search_plan.append(("non_transcript", 5))

    logger.info(f"📋 Research plan: {search_plan}")

    # Execute searches (all_contexts and sources_used already initialized above)
    for store_type, k in search_plan:
        result = AgentTools.vector_search(query, store_type, k)

        if result.get("context"):
            all_contexts.append(result["context"])
            sources_used.append({
                "store_type": store_type,
                "query": query,
                "results_count": k
            })

            # Store in appropriate state field
            if store_type == "transcript":
                state["transcript_context"] = result["context"]
            elif store_type == "excel":
                state["excel_context"] = result["context"]

    # Compile findings
    if all_contexts:
        research_findings = "\n\n".join(all_contexts)
        state["research_findings"] = research_findings
        state["sources_metadata"].extend(sources_used)

        # Agent's assessment
        assessment = f"Retrieved {len(sources_used)} data sources with {len(research_findings)} characters of context."
        state["messages"].append(
            AIMessage(content=f"Research Agent: {assessment}"))

        # Decide next step - ALWAYS route through financial expert for quality validation and confidence scoring
        # This ensures all responses have confidence scores and data quality metrics
        state["next_agent"] = "financial_expert"
        logger.info(
            "→ Routing to Financial Expert (for data validation and confidence scoring)")
    else:
        # No data found
        state["messages"].append(
            AIMessage(content="Research Agent: No relevant documents found."))
        state["error"] = "No documents found for the query"
        state["next_agent"] = "end"

    return state


def financial_expert_agent(state: AgentState) -> AgentState:
    """
    Financial Expert Agent: Validates financial metrics and data quality.

    This agent:
    - Extracts structured financial metrics
    - Validates data consistency
    - Checks for anomalies
    - Provides confidence scores
    """
    logger.info("💰 FINANCIAL EXPERT AGENT: Validating financial data")

    # Only append if not already the last agent
    if not state["agents_used"] or state["agents_used"][-1] != "financial_expert":
        state["agents_used"].append("financial_expert")

    research_findings = state.get("research_findings", "")

    if not research_findings:
        state["messages"].append(
            AIMessage(content="Financial Expert: No data to validate."))
        state["next_agent"] = "report_writer"
        return state

    # Extract metrics
    metrics = AgentTools.extract_financial_metrics(research_findings)

    # Perform quality checks
    quality = AgentTools.check_data_quality(
        metrics, ["completeness", "freshness"])

    # Validation result
    validation_result = {
        "metrics": metrics,
        "quality": quality,
        "confidence_score": 0.8 if quality["passed"] else 0.5,
        "validated_at": datetime.now().isoformat()
    }

    state["financial_validation"] = validation_result
    state["confidence_score"] = validation_result["confidence_score"]

    # Agent's assessment
    assessment = f"Extracted {len(metrics)} metrics. Quality checks: {'✓ PASSED' if quality['passed'] else '✗ FAILED'}."
    if quality["issues"]:
        assessment += f" Issues: {', '.join(quality['issues'])}"

    state["messages"].append(
        AIMessage(content=f"Financial Expert: {assessment}"))

    # Next step: always go to report writer after validation
    state["next_agent"] = "report_writer"
    logger.info("→ Routing to Report Writer")

    return state


def report_writer_agent(state: AgentState) -> AgentState:
    """
    Report Writer Agent: Formats final analysis with proper structure.

    This agent:
    - Synthesizes research findings and validations
    - Generates structured response
    - Includes sources and metadata
    - Formats for readability
    """
    logger.info("📝 REPORT WRITER AGENT: Generating final report")

    # Only append if not already the last agent
    if not state["agents_used"] or state["agents_used"][-1] != "report_writer":
        state["agents_used"].append("report_writer")

    # Gather all information
    query = state["user_query"]
    research_findings = state.get("research_findings", "No data available")
    financial_validation = state.get("financial_validation", {})
    sources = state.get("sources_metadata", [])

    # Use existing LLM analysis
    from llm_client import execute_final_analysis, data_formatter

    # Create integrated prompt
    integrated_prompt = f"""
    User Query: {query}

    Research Findings:
    {research_findings}

    Financial Validation:
    {json.dumps(financial_validation, indent=2) if financial_validation else 'Not performed'}

    Sources Used: {len(sources)} data sources

    Instructions:
    - Provide a comprehensive analysis
    - Include executive summary
    - Cite sources where appropriate
    - Note data quality issues if any
    - If insufficient data, clearly state limitations
    """

    # Generate report
    try:
        report = execute_final_analysis(integrated_prompt)
        formatted_report = data_formatter(
            report, "", None)  # No excel or images for now

        state["report_draft"] = formatted_report
        state["messages"].append(
            AIMessage(content="Report Writer: Draft report completed."))

        # Decide if critique is needed
        confidence = state.get("confidence_score") or 0.7
        if confidence < 0.6:
            state["next_agent"] = "critic"
            logger.info("→ Routing to Critic (low confidence)")
        else:
            state["next_agent"] = "end"
            state["final_response"] = formatted_report
            logger.info("→ Ending workflow (sufficient confidence)")

    except Exception as e:
        logger.error(f"❌ Report generation failed: {str(e)}")
        state["error"] = f"Report generation failed: {str(e)}"
        state["next_agent"] = "end"

    return state


def critic_agent(state: AgentState) -> AgentState:
    """
    Critic Agent: Reviews output for quality, accuracy, and completeness.

    This agent:
    - Evaluates report quality
    - Checks for logical consistency
    - Identifies missing information
    - Decides if iteration is needed
    """
    logger.info("🎓 CRITIC AGENT: Reviewing report quality")

    # Only append if not already the last agent
    if not state["agents_used"] or state["agents_used"][-1] != "critic":
        state["agents_used"].append("critic")

    report_draft = state.get("report_draft", "")

    # Perform critique (simplified for now)
    issues = []

    # Check length
    if len(report_draft) < 200:
        issues.append("Report is too short")

    # Check for key phrases
    if "Data not available" in report_draft or "insufficient data" in report_draft.lower():
        issues.append("Insufficient data disclaimer present")

    # Check for sources
    if not state.get("sources_metadata"):
        issues.append("No sources cited")

    critique = {
        "issues": issues,
        "approved": len(issues) == 0,
        "reviewed_at": datetime.now().isoformat()
    }

    state["critique_feedback"] = json.dumps(critique)

    if critique["approved"]:
        state["messages"].append(
            AIMessage(content="Critic: Report approved for delivery."))
        state["final_response"] = report_draft
        state["next_agent"] = "end"
    else:
        # In a full implementation, would route back to report_writer for revision
        # For now, we'll approve with warnings
        state["messages"].append(AIMessage(
            content=f"Critic: Report has issues but proceeding: {', '.join(issues)}"))
        state["final_response"] = report_draft
        state["next_agent"] = "end"

    logger.info("→ Ending workflow")
    return state


def external_agent_node(state: AgentState) -> AgentState:
    """
    External Agent Node: Calls external agents via A2A protocol.

    This node:
    - Gets the capability needed from state
    - Calls SupervisorAgent to execute A2A call
    - Stores result in state
    - Routes to next agent
    """
    logger.info("🌐 EXTERNAL AGENT NODE: Calling external agent via A2A")

    # Only append if not already the last agent
    if not state["agents_used"] or state["agents_used"][-1] != "external_agent":
        state["agents_used"].append("external_agent")

    capability = state.get("external_capability")
    if not capability:
        logger.error("No external capability specified")
        state["next_agent"] = "report_writer"
        return state

    try:
        supervisor = get_supervisor()

        # Prepare state-like object for supervisor (it expects ConversationState format)
        temp_state = {
            "user_query": state["user_query"],
            "uploaded_documents": [],
            "intermediate_results": {
                "research_findings": state.get("research_findings"),
                "financial_validation": state.get("financial_validation")
            },
            "external_capability": capability
        }

        # Call external agent via supervisor
        result_state = supervisor.call_external_agent(temp_state)

        # Extract result
        external_result = result_state.get(
            "intermediate_results", {}).get("external_agent")
        if external_result:
            state["external_agent_result"] = external_result
            logger.info(f"✅ External agent call successful: {capability}")
            state["messages"].append(AIMessage(
                content=f"External Agent: Received response for {capability}"
            ))
        else:
            logger.warning(
                f"External agent call returned no result for {capability}")

    except Exception as e:
        logger.error(f"❌ External agent call failed: {str(e)}")
        state["messages"].append(AIMessage(
            content=f"External Agent: Call failed - {str(e)}"
        ))

    # Always route to report_writer after external agent
    state["next_agent"] = "report_writer"
    logger.info("→ Routing to Report Writer")
    return state


def document_promoter_agent(state: AgentState) -> AgentState:
    """
    Document Promoter Agent: Handles promotion of session documents to permanent storage.

    This agent:
    - Gets list of session documents
    - Handles multiple documents (asks user to select)
    - Checks for duplicates before saving
    - Promotes to DB with or without embeddings
    - Provides conversational feedback
    """
    logger.info(
        "💾 DOCUMENT PROMOTER AGENT: Promoting session document to permanent storage")

    # Only append if not already the last agent
    if not state["agents_used"] or state["agents_used"][-1] != "document_promoter":
        state["agents_used"].append("document_promoter")

    query = state["user_query"]
    session_id = state.get("session_id", "default")

    # Detect save intent details
    save_intent = detect_save_intent(query)
    wants_embeddings = save_intent["wants_embeddings"]

    logger.info(
        f"📋 Save intent: embeddings={wants_embeddings}, keywords={save_intent['detected_keywords']}")

    # Get session documents
    session_docs = AgentTools.get_session_documents(session_id)

    if not session_docs:
        # No session documents to save
        logger.warning("⚠️  No session documents found to save")
        state["messages"].append(AIMessage(
            content="I don't see any session documents to save. Please upload a document first."
        ))
        state["final_response"] = "No session documents available to save."
        state["next_agent"] = "end"
        return state

    # Handle multiple documents - ask user to select
    if len(session_docs) > 1:
        # Check if user specified a filename in their query
        selected_doc = None
        for doc in session_docs:
            filename = doc.metadata.get("filename", "")
            if filename.lower() in query.lower():
                selected_doc = doc
                logger.info(f"✓ Matched document by filename: {filename}")
                break

        if not selected_doc:
            # User didn't specify which file - ask them to select
            file_list = "\n".join([
                f"• {doc.metadata.get('filename', 'Unknown')}"
                for doc in session_docs
            ])

            # Build HTML list separately (cannot use nested f-strings with backslashes)
            html_items = ''.join([
                f"<li>{doc.metadata.get('filename', 'Unknown')}</li>"
                for doc in session_docs
            ])

            state["messages"].append(AIMessage(
                content=f"I found {len(session_docs)} session documents:\n\n{file_list}\n\n"
                f"Please specify which file you'd like to save by including its name in your message."
            ))
            state["final_response"] = (
                f"<p>I found <strong>{len(session_docs)}</strong> session documents:</p>"
                f"<ul>{html_items}</ul>"
                f"<p>Please specify which file you'd like to save.</p>"
            )
            state["next_agent"] = "end"
            return state

        # Use selected document
        doc_to_save = selected_doc
    else:
        # Only one document
        doc_to_save = session_docs[0]

    filename = doc_to_save.metadata.get("filename", "Unknown")
    logger.info(
        f"📄 Preparing to save: {filename}, wants_embeddings={wants_embeddings}")

    # Store promotion request in state for backend to handle
    # We'll signal the backend via a special response format
    state["messages"].append(AIMessage(
        content=f"Document Promoter: Preparing to save '{filename}' "
        f"{'with embeddings' if wants_embeddings else 'without embeddings'}."
    ))

    # Create response that includes promotion metadata
    action = "save_with_embeddings" if wants_embeddings else "save_only"
    state["final_response"] = json.dumps({
        "type": "document_promotion",
        "action": action,
        "filename": filename,
        "session_id": session_id,
        "message": (
            f"✓ I'll save '{filename}' permanently "
            f"{'and create embeddings for searchability' if wants_embeddings else '(without creating embeddings)'}."
        )
    })

    state["next_agent"] = "end"
    logger.info(f"→ Ending workflow with promotion request: {action}")
    return state


# ============================================================================
# ROUTING LOGIC
# ============================================================================

def route_next_agent(state: AgentState) -> str:
    """
    Determine which agent to call next based on current state.

    This is the conditional routing logic for the StateGraph.
    """
    next_agent = state.get("next_agent", "end")

    logger.info(f"🔀 Routing decision: {next_agent}")

    # Map to actual node names
    if next_agent == "end":
        return END

    return next_agent


# ============================================================================
# BUILD THE AGENT GRAPH
# ============================================================================

def build_agent_workflow() -> StateGraph:
    """
    Build the LangGraph workflow connecting all agents.

    Returns:
        Compiled StateGraph ready for execution
    """
    logger.info("🏗️  Building agent workflow graph")

    # Create the graph
    workflow = StateGraph(AgentState)

    # Add agent nodes
    workflow.add_node("orchestrator", orchestrator_agent)
    workflow.add_node("research", research_agent)
    workflow.add_node("financial_expert", financial_expert_agent)
    workflow.add_node("report_writer", report_writer_agent)
    workflow.add_node("critic", critic_agent)
    workflow.add_node("document_promoter", document_promoter_agent)
    workflow.add_node("external_agent", external_agent_node)  # NEW - Phase 1

    # Set entry point
    workflow.set_entry_point("orchestrator")

    # Add conditional edges (agents decide routing)
    workflow.add_conditional_edges(
        "orchestrator",
        route_next_agent,
        {
            "research": "research",
            "document_promoter": "document_promoter",
            "external_agent": "external_agent",  # NEW - Phase 1 routing
            END: END
        }
    )

    workflow.add_conditional_edges(
        "research",
        route_next_agent,
        {
            "financial_expert": "financial_expert",
            "report_writer": "report_writer",
            END: END
        }
    )

    workflow.add_conditional_edges(
        "financial_expert",
        route_next_agent,
        {
            "report_writer": "report_writer",
            "external_agent": "external_agent",  # NEW - Can route to external agent
            END: END
        }
    )

    workflow.add_conditional_edges(
        "report_writer",
        route_next_agent,
        {
            "critic": "critic",
            END: END
        }
    )

    # NEW: External agent routing (Phase 1)
    workflow.add_conditional_edges(
        "external_agent",
        route_next_agent,
        {
            "report_writer": "report_writer",
            END: END
        }
    )

    workflow.add_conditional_edges(
        "critic",
        route_next_agent,
        {
            END: END
        }
    )

    # NEW: Document promoter routing
    workflow.add_conditional_edges(
        "document_promoter",
        route_next_agent,
        {
            END: END
        }
    )

    # Compile the graph
    app = workflow.compile()

    logger.info("✅ Agent workflow compiled successfully")
    return app


# ============================================================================
# MAIN ENTRY POINT
# ============================================================================

def process_query_with_agents(
    query: str,
    transcript_store=None,
    non_transcript_store=None,
    excel_non_transcript_store=None,
    session_id: str = "default"
) -> Dict[str, Any]:
    """
    Process a user query using the multi-agent system.

    This replaces the traditional process_query() function with an agentic approach.

    Args:
        query: User's question
        transcript_store: HanaDB vector store for transcripts
        non_transcript_store: HanaDB vector store for financial documents
        excel_non_transcript_store: HanaDB vector store for Excel data
        session_id: Session identifier for session-only documents

    Returns:
        Dict containing the response and metadata
    """
    import time
    start_time = time.time()

    logger.info("=" * 80)
    logger.info(f"🤖 AGENTIC PROCESSING: {query}")
    logger.info(f"📂 Session ID: {session_id}")
    logger.info("=" * 80)

    # Set vector stores for AgentTools
    AgentTools.transcript_store = transcript_store
    AgentTools.non_transcript_store = non_transcript_store
    AgentTools.excel_non_transcript_store = excel_non_transcript_store

    # Initialize state
    initial_state = AgentState(
        user_query=query,
        original_query=query,
        analysis_types=[],
        suspicious_years=[],
        documents=[],
        transcript_context=None,
        excel_context=None,
        sources_metadata=[],
        # Session documents
        uploaded_document=None,
        session_documents=[],
        user_preference=None,
        session_id=session_id,
        # A2A Integration (NEW - Phase 1)
        discovered_agents=None,
        external_capability=None,
        external_agent_result=None,
        # Agent outputs
        research_findings=None,
        financial_validation=None,
        report_draft=None,
        critique_feedback=None,
        final_response=None,
        confidence_score=None,
        messages=[HumanMessage(content=query)],
        next_agent=None,
        processing_time_ms=0.0,
        agents_used=[],
        error=None
    )

    # Build and run the workflow
    try:
        workflow = build_agent_workflow()

        # Execute the agent workflow
        final_state = workflow.invoke(initial_state)

        # Calculate processing time
        end_time = time.time()
        processing_time_ms = (end_time - start_time) * 1000
        final_state["processing_time_ms"] = processing_time_ms

        logger.info("=" * 80)
        logger.info(f"✅ WORKFLOW COMPLETE")
        logger.info(f"   Agents used: {final_state['agents_used']}")
        logger.info(f"   Processing time: {processing_time_ms:.0f}ms")
        logger.info(
            f"   Confidence: {final_state.get('confidence_score', 'N/A')}")
        logger.info("=" * 80)

        # Deduplicate agents_used list (keep only unique agents in order of first appearance)
        # This fixes LangGraph state merging duplicates caused by operator.add
        agents_used_raw = final_state["agents_used"]
        agents_used_clean = []
        seen = set()
        for agent in agents_used_raw:
            if agent not in seen:
                agents_used_clean.append(agent)
                seen.add(agent)

        logger.info(f"📋 Agents (cleaned): {' → '.join(agents_used_clean)}")

        # Deduplicate sources_metadata (same issue as agents_used)
        sources_raw = final_state.get("sources_metadata", [])
        sources_clean = []
        seen_sources = set()
        for source in sources_raw:
            # Create a unique key from store_type and query
            source_key = (source.get("store_type"), source.get("query"))
            if source_key not in seen_sources:
                sources_clean.append(source)
                seen_sources.add(source_key)

        logger.info(
            f"📚 Sources (cleaned): {len(sources_clean)} unique sources")

        # Return response
        return {
            "result": final_state.get("final_response", "No response generated"),
            "metadata": {
                "agents_used": agents_used_clean,  # Use cleaned list
                "processing_time_ms": processing_time_ms,
                "confidence_score": final_state.get("confidence_score"),
                "sources": sources_clean,  # Use cleaned sources
                "analysis_types": final_state.get("analysis_types", []),
                "error": final_state.get("error")
            }
        }

    except Exception as e:
        logger.error(f"❌ Agent workflow failed: {str(e)}")
        import traceback
        traceback.print_exc()

        return {
            "result": f"Error: Agent workflow failed - {str(e)}",
            "metadata": {
                "error": str(e),
                "processing_time_ms": (time.time() - start_time) * 1000
            }
        }
