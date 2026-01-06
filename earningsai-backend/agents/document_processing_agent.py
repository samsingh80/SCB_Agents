"""
Document Processing Agent - Makes intelligent decisions about document processing workflow

This agent:
1. Analyzes uploaded documents
2. Decides if Dublin Core validation is needed
3. Determines optimal chunking strategy for embeddings
4. Orchestrates the document processing pipeline
"""

import logging
import json
from typing import Dict, Optional, Tuple
from datetime import datetime

logger = logging.getLogger('EarningsAnalysis')


class AgentDecision:
    """Represents an autonomous agent decision"""

    def __init__(
        self,
        decision_type: str,
        decision_value: str,
        reasoning: str,
        confidence: float,
        alternatives: list = None
    ):
        self.decision_type = decision_type
        self.decision_value = decision_value
        self.reasoning = reasoning
        self.confidence = confidence  # 0.0 to 1.0
        self.alternatives = alternatives or []

    def to_dict(self) -> dict:
        """Convert decision to dictionary for storage"""
        return {
            "decision_type": self.decision_type,
            "decision_value": self.decision_value,
            "reasoning": self.reasoning,
            "confidence": self.confidence,
            "alternatives": self.alternatives
        }


class DocumentProcessingAgent:
    """
    Intelligent agent for document processing decisions

    Makes autonomous decisions about:
    - Dublin Core metadata validation
    - Chunking strategy for embeddings
    - Document categorization (transcript vs non-transcript)
    """

    def __init__(self, db_connection=None):
        self.db = db_connection
        logger.info("DocumentProcessingAgent initialized")

    def analyze_document(self, file_metadata: Dict) -> Dict:
        """
        Analyze document characteristics to inform decisions

        Args:
            file_metadata: Document metadata (filename, file_type, file_size, etc.)

        Returns:
            Analysis results dictionary
        """
        filename = file_metadata.get("filename", "")
        file_type = file_metadata.get("file_type", "").lower()
        file_size = file_metadata.get("file_size", 0)

        analysis = {
            "filename": filename,
            "file_type": file_type,
            "file_size_mb": round(file_size / (1024 * 1024), 2),
            "is_formal_report": False,
            "is_transcript": False,
            "is_excel": False,
            "estimated_pages": 0,
            "estimated_complexity": "low"
        }

        # Detect document type from filename patterns
        filename_lower = filename.lower()

        # Transcript detection
        if any(keyword in filename_lower for keyword in ["transcript", "earnings_call", "call_transcript"]):
            analysis["is_transcript"] = True
            analysis["estimated_complexity"] = "high"

        # Formal report detection (earnings reports, presentations)
        if any(keyword in filename_lower for keyword in ["earnings", "financial", "annual_report", "quarterly", "q1", "q2", "q3", "q4"]):
            analysis["is_formal_report"] = True
            analysis["estimated_complexity"] = "medium" if not analysis["is_transcript"] else "high"

        # Excel detection
        if file_type in ["xlsx", "xls", "csv"]:
            analysis["is_excel"] = True
            analysis["estimated_complexity"] = "medium"

        # Estimate page count from file size (rough heuristic)
        # PDF: ~50-100 KB per page, DOCX: ~20-50 KB per page
        if file_type == "pdf":
            analysis["estimated_pages"] = max(1, file_size // (75 * 1024))  # Assume 75KB/page
        elif file_type in ["docx", "doc"]:
            analysis["estimated_pages"] = max(1, file_size // (35 * 1024))  # Assume 35KB/page

        # Adjust complexity based on size
        if file_size > 5 * 1024 * 1024:  # > 5 MB
            analysis["estimated_complexity"] = "high"
        elif file_size > 1 * 1024 * 1024:  # > 1 MB
            if analysis["estimated_complexity"] == "low":
                analysis["estimated_complexity"] = "medium"

        logger.info(f"Document analysis: {analysis}")
        return analysis

    def decide_dublin_core_validation(
        self,
        file_metadata: Dict,
        user_id: Optional[str] = None
    ) -> AgentDecision:
        """
        Decide if Dublin Core metadata validation is needed

        Logic:
        - Formal reports (earnings, quarterly): YES (high confidence)
        - Large documents (> 20 pages): YES (medium confidence)
        - Transcripts: YES (high confidence)
        - Excel files: NO (medium confidence) - less benefit from metadata
        - Small casual documents: NO (high confidence)

        Args:
            file_metadata: Document metadata
            user_id: Optional user ID to check learned preferences

        Returns:
            AgentDecision object
        """
        # TODO: Check user preferences from AGENT_USER_PREFERENCES table
        # For now, use rule-based logic

        analysis = self.analyze_document(file_metadata)

        # Decision logic
        should_validate = False
        confidence = 0.5
        reasoning = ""
        alternatives = []

        if analysis["is_formal_report"] or analysis["is_transcript"]:
            should_validate = True
            confidence = 0.85
            reasoning = (
                f"Document appears to be a formal {('transcript' if analysis['is_transcript'] else 'earnings report')}. "
                f"Dublin Core metadata will improve searchability and organization. "
                f"Estimated complexity: {analysis['estimated_complexity']}."
            )
            alternatives = [
                {
                    "value": "no",
                    "reason": "Skip validation for faster processing",
                    "confidence": 0.15
                }
            ]

        elif analysis["is_excel"]:
            should_validate = False
            confidence = 0.70
            reasoning = (
                "Excel files have limited benefit from Dublin Core metadata. "
                "Direct processing will be more efficient."
            )
            alternatives = [
                {
                    "value": "yes",
                    "reason": "Validate if this is a critical financial spreadsheet",
                    "confidence": 0.30
                }
            ]

        elif analysis["estimated_pages"] > 20:
            should_validate = True
            confidence = 0.75
            reasoning = (
                f"Large document (~{analysis['estimated_pages']} pages). "
                "Metadata will help with document discovery and context."
            )
            alternatives = [
                {
                    "value": "no",
                    "reason": "Skip if quick processing is priority",
                    "confidence": 0.25
                }
            ]

        elif analysis["file_size_mb"] < 0.5:  # < 500 KB
            should_validate = False
            confidence = 0.80
            reasoning = (
                f"Small document ({analysis['file_size_mb']} MB). "
                "Dublin Core overhead may not be justified."
            )
            alternatives = [
                {
                    "value": "yes",
                    "reason": "Validate if part of formal document collection",
                    "confidence": 0.20
                }
            ]

        else:
            # Default case - medium-sized casual document
            should_validate = False
            confidence = 0.60
            reasoning = (
                "Standard document without clear indicators for metadata validation. "
                "Defaulting to direct processing."
            )
            alternatives = [
                {
                    "value": "yes",
                    "reason": "Validate if metadata is important for your workflow",
                    "confidence": 0.40
                }
            ]

        decision = AgentDecision(
            decision_type="dublin_core_validation",
            decision_value="yes" if should_validate else "no",
            reasoning=reasoning,
            confidence=confidence,
            alternatives=alternatives
        )

        logger.info(f"Dublin Core decision: {decision.decision_value} (confidence: {confidence})")
        return decision

    def decide_chunking_strategy(
        self,
        file_metadata: Dict,
        document_analysis: Optional[Dict] = None
    ) -> AgentDecision:
        """
        Decide optimal chunking strategy for embedding generation

        Strategies:
        - Small chunks (500 tokens): Table-heavy documents, Excel
        - Medium chunks (1000 tokens): Standard text documents
        - Large chunks (1500 tokens): Narrative-heavy transcripts
        - Adaptive: Mixed content (adjusts per section)

        Args:
            file_metadata: Document metadata
            document_analysis: Optional pre-computed analysis

        Returns:
            AgentDecision object
        """
        if not document_analysis:
            document_analysis = self.analyze_document(file_metadata)

        chunk_size = 1000  # Default
        strategy = "medium_chunks"
        confidence = 0.70
        reasoning = ""

        if document_analysis["is_excel"]:
            chunk_size = 500
            strategy = "small_chunks"
            confidence = 0.85
            reasoning = (
                "Excel file detected. Using small chunks (500 tokens) to preserve "
                "table structure and cell relationships."
            )

        elif document_analysis["is_transcript"]:
            chunk_size = 1500
            strategy = "large_chunks"
            confidence = 0.80
            reasoning = (
                "Transcript detected. Using large chunks (1500 tokens) to maintain "
                "conversational context and speaker continuity."
            )

        elif document_analysis["estimated_complexity"] == "high":
            chunk_size = 1000
            strategy = "adaptive_chunks"
            confidence = 0.75
            reasoning = (
                "Complex document detected. Using adaptive chunking (base 1000 tokens) "
                "that adjusts based on content structure (tables, sections, etc.)."
            )

        else:
            chunk_size = 1000
            strategy = "medium_chunks"
            confidence = 0.70
            reasoning = (
                "Standard document. Using medium chunks (1000 tokens) for balanced "
                "context preservation and search granularity."
            )

        decision = AgentDecision(
            decision_type="chunking_strategy",
            decision_value=json.dumps({
                "strategy": strategy,
                "chunk_size": chunk_size
            }),
            reasoning=reasoning,
            confidence=confidence,
            alternatives=[
                {
                    "strategy": "small_chunks",
                    "chunk_size": 500,
                    "reason": "Better for table-heavy content"
                },
                {
                    "strategy": "large_chunks",
                    "chunk_size": 1500,
                    "reason": "Better for narrative content"
                }
            ]
        )

        logger.info(f"Chunking strategy decision: {strategy} ({chunk_size} tokens, confidence: {confidence})")
        return decision

    def decide_document_category(self, file_metadata: Dict) -> str:
        """
        Categorize document for embedding storage

        Categories:
        - "transcript": Earnings call transcripts
        - "non_transcript": PDF reports, presentations
        - "excel_non_transcript": Excel/CSV files

        Args:
            file_metadata: Document metadata

        Returns:
            Category string
        """
        analysis = self.analyze_document(file_metadata)

        if analysis["is_transcript"]:
            return "transcript"
        elif analysis["is_excel"]:
            return "excel_non_transcript"
        else:
            return "non_transcript"

    def log_decision(
        self,
        decision: AgentDecision,
        session_id: str,
        user_id: Optional[str] = None,
        doc_id: Optional[str] = None
    ):
        """
        Log agent decision to database for learning

        Args:
            decision: AgentDecision object
            session_id: Session identifier
            user_id: Optional user identifier
            doc_id: Optional document identifier
        """
        if not self.db:
            logger.warning("No database connection - decision not logged")
            return

        cursor = None
        try:
            cursor = self.db.cursor()

            query = """
                INSERT INTO EARNINGSAI_ECOSYSTEM.AGENT_DECISIONS_LOG
                (SESSION_ID, USER_ID, AGENT_NAME, DECISION_TYPE, DECISION_VALUE,
                 REASONING, CONFIDENCE, ALTERNATIVES)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """

            cursor.execute(query, (
                session_id,
                user_id,
                "DocumentProcessingAgent",
                decision.decision_type,
                decision.decision_value,
                decision.reasoning,
                decision.confidence,
                json.dumps(decision.alternatives)
            ))

            self.db.commit()
            logger.info(f"Decision logged: {decision.decision_type} = {decision.decision_value}")

        except Exception as e:
            logger.error(f"Error logging decision: {str(e)}")
            if self.db:
                self.db.rollback()

        finally:
            if cursor:
                cursor.close()

    def update_processing_status(
        self,
        doc_id: str,
        stage: str,
        status: str,
        details: Optional[Dict] = None,
        error_message: Optional[str] = None
    ):
        """
        Update document processing status in database

        Args:
            doc_id: Document identifier
            stage: Processing stage (uploaded, dublin_core_validated, embeddings_generated, complete)
            status: Status (pending, processing, complete, error)
            details: Optional stage-specific details
            error_message: Optional error message
        """
        if not self.db:
            logger.warning("No database connection - status not updated")
            return

        cursor = None
        try:
            cursor = self.db.cursor()

            query = """
                INSERT INTO EARNINGSAI_ECOSYSTEM.DOCUMENT_PROCESSING_STATUS
                (DOC_ID, STAGE, STATUS, DETAILS, ERROR_MESSAGE, STARTED_AT)
                VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
            """

            cursor.execute(query, (
                doc_id,
                stage,
                status,
                json.dumps(details) if details else None,
                error_message
            ))

            self.db.commit()
            logger.info(f"Processing status updated: {doc_id} - {stage} ({status})")

        except Exception as e:
            logger.error(f"Error updating processing status: {str(e)}")
            if self.db:
                self.db.rollback()

        finally:
            if cursor:
                cursor.close()
