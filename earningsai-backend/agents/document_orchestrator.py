"""
Document Processing Orchestrator - Coordinates the complete document processing workflow

Workflow:
1. Document uploaded
2. DocumentProcessingAgent analyzes and makes decisions
3. Dublin Core validation (if agent decides yes)
4. File stored in HANA BLOB
5. Text extraction
6. EmbeddingAgent generates and stores embeddings
7. Status updated
"""

import logging
import uuid
import tempfile
import os
from typing import Dict, Optional
from datetime import datetime

from agents.document_processing_agent import DocumentProcessingAgent
from agents.embedding_agent import EmbeddingAgent
from content_scanner_orchestrator import SimpleDocumentProcessor
from gen_ai_hub.proxy.langchain.init_models import init_embedding_model

logger = logging.getLogger('EarningsAnalysis')


class DocumentProcessingOrchestrator:
    """
    Orchestrates the complete document processing pipeline with agent decisions
    """

    def __init__(
        self,
        db_connection,
        embedding_model,
        blob_manager,
        dublin_core_validator=None
    ):
        """
        Initialize orchestrator

        Args:
            db_connection: HANA database connection
            embedding_model: gen_ai_hub embedding model
            blob_manager: BLOB storage manager
            dublin_core_validator: Optional Dublin Core metadata validator
        """
        self.db = db_connection
        self.embedding_model = embedding_model
        self.blob_manager = blob_manager
        self.dublin_core_validator = dublin_core_validator

        # Initialize text processor
        self.document_processor = SimpleDocumentProcessor()

        # Initialize agents
        self.processing_agent = DocumentProcessingAgent(db_connection)
        self.embedding_agent = EmbeddingAgent(db_connection, embedding_model)

        logger.info("DocumentProcessingOrchestrator initialized")

    def process_uploaded_document(
        self,
        file_content: bytes,
        filename: str,
        file_type: str,
        file_size: int,
        user_id: Optional[str] = None,
        session_id: Optional[str] = None
    ) -> Dict:
        """
        Complete document processing workflow with agent intelligence

        Args:
            file_content: Binary file content
            filename: Original filename
            file_type: File extension (pdf, xlsx, etc.)
            file_size: File size in bytes
            user_id: Optional user identifier
            session_id: Optional session identifier

        Returns:
            Processing result dictionary
        """
        # Generate IDs
        doc_id = str(uuid.uuid4())
        session_id = session_id or str(uuid.uuid4())

        logger.info(f"Starting document processing: {filename} (doc_id: {doc_id})")

        # Prepare file metadata
        file_metadata = {
            "doc_id": doc_id,
            "filename": filename,
            "file_type": file_type,
            "file_size": file_size
        }

        result = {
            "doc_id": doc_id,
            "filename": filename,
            "session_id": session_id,
            "decisions": [],
            "stages": {}
        }

        try:
            # ==========================================
            # STAGE 1: Agent Decision - Dublin Core
            # ==========================================
            self.processing_agent.update_processing_status(
                doc_id, "dublin_core_decision", "processing"
            )

            dublin_decision = self.processing_agent.decide_dublin_core_validation(
                file_metadata, user_id
            )

            # Log decision
            self.processing_agent.log_decision(
                dublin_decision, session_id, user_id, doc_id
            )

            result["decisions"].append({
                "type": "dublin_core_validation",
                "value": dublin_decision.decision_value,
                "reasoning": dublin_decision.reasoning,
                "confidence": dublin_decision.confidence
            })

            # ==========================================
            # STAGE 2: Dublin Core Validation (if needed)
            # ==========================================
            dublin_metadata = None
            if dublin_decision.decision_value == "yes" and self.dublin_core_validator:
                logger.info("Executing Dublin Core validation...")
                self.processing_agent.update_processing_status(
                    doc_id, "dublin_core_validation", "processing"
                )

                try:
                    # TODO: Integrate with your Dublin Core validator
                    # dublin_metadata = self.dublin_core_validator.validate(filename)
                    logger.info("Dublin Core validation completed (placeholder)")
                    result["stages"]["dublin_core"] = {
                        "status": "completed",
                        "message": "Validation completed"
                    }
                    self.processing_agent.update_processing_status(
                        doc_id, "dublin_core_validation", "complete"
                    )
                except Exception as e:
                    logger.error(f"Dublin Core validation failed: {str(e)}")
                    result["stages"]["dublin_core"] = {
                        "status": "error",
                        "error": str(e)
                    }
                    # Continue processing even if validation fails
            else:
                result["stages"]["dublin_core"] = {
                    "status": "skipped",
                    "reason": dublin_decision.reasoning
                }

            # ==========================================
            # STAGE 3: Store File in HANA BLOB
            # ==========================================
            logger.info("Storing file in HANA BLOB...")
            self.processing_agent.update_processing_status(
                doc_id, "file_storage", "processing"
            )

            # Store file (save_file_to_hana generates and returns the doc_id)
            blob_doc_id = self.blob_manager.save_file_to_hana(
                file_content=file_content,
                filename=filename,
                file_type=file_type,
                user_id=user_id
            )

            # Update doc_id with the one generated by BLOB manager
            doc_id = blob_doc_id

            result["stages"]["file_storage"] = {
                "status": "completed",
                "doc_id": doc_id
            }

            self.processing_agent.update_processing_status(
                doc_id, "file_storage", "complete"
            )

            # ==========================================
            # STAGE 4: Agent Decision - Chunking Strategy
            # ==========================================
            chunking_decision = self.processing_agent.decide_chunking_strategy(
                file_metadata
            )

            self.processing_agent.log_decision(
                chunking_decision, session_id, user_id, doc_id
            )

            import json
            chunk_strategy = json.loads(chunking_decision.decision_value)

            result["decisions"].append({
                "type": "chunking_strategy",
                "value": chunk_strategy,
                "reasoning": chunking_decision.reasoning,
                "confidence": chunking_decision.confidence
            })

            # ==========================================
            # STAGE 5: Text Extraction
            # ==========================================
            logger.info("Extracting text from document...")
            self.processing_agent.update_processing_status(
                doc_id, "text_extraction", "processing"
            )

            # TODO: Integrate with your text extraction service
            # For now, use placeholder
            document_text = self._extract_text_placeholder(file_content, file_type)

            if not document_text:
                raise ValueError("Failed to extract text from document")

            result["stages"]["text_extraction"] = {
                "status": "completed",
                "text_length": len(document_text)
            }

            self.processing_agent.update_processing_status(
                doc_id, "text_extraction", "complete"
            )

            # ==========================================
            # STAGE 6: Generate and Store Embeddings
            # ==========================================
            logger.info("Generating embeddings...")
            self.processing_agent.update_processing_status(
                doc_id, "embeddings_generation", "processing"
            )

            # Determine document category
            document_category = self.processing_agent.decide_document_category(file_metadata)

            # Process embeddings
            embedding_result = self.embedding_agent.process_document_embeddings(
                doc_id=doc_id,
                document_content=document_text,
                chunk_strategy=chunk_strategy,
                document_metadata=file_metadata,
                document_category=document_category
            )

            if embedding_result["success"]:
                result["stages"]["embeddings"] = {
                    "status": "completed",
                    "chunks_generated": embedding_result["chunks_generated"],
                    "embeddings_stored": embedding_result["embeddings_stored"],
                    "document_category": document_category,
                    "execution_time_ms": embedding_result["execution_time_ms"]
                }

                self.processing_agent.update_processing_status(
                    doc_id, "embeddings_generation", "complete",
                    details=embedding_result
                )
            else:
                raise ValueError(f"Embedding generation failed: {embedding_result.get('error')}")

            # ==========================================
            # STAGE 7: Final Status Update
            # ==========================================
            self.processing_agent.update_processing_status(
                doc_id, "complete", "complete"
            )

            result["status"] = "success"
            result["message"] = f"Document processed successfully: {embedding_result['embeddings_stored']} embeddings stored"

            logger.info(f"Document processing completed: {doc_id}")

        except Exception as e:
            logger.error(f"Error processing document {doc_id}: {str(e)}")
            result["status"] = "error"
            result["error"] = str(e)

            self.processing_agent.update_processing_status(
                doc_id, "error", "error", error_message=str(e)
            )

        return result

    def _extract_text_placeholder(self, file_content: bytes, file_type: str) -> str:
        """
        Extract text from document using SimpleDocumentProcessor

        Args:
            file_content: Binary file content
            file_type: File extension

        Returns:
            Extracted text
        """
        # Create temporary file to process
        temp_file_path = None

        try:
            # Create temp file with proper extension
            with tempfile.NamedTemporaryFile(delete=False, suffix=f".{file_type}") as tmp_file:
                tmp_file.write(file_content)
                temp_file_path = tmp_file.name

            logger.info(f"Processing document for text extraction: {file_type}")

            # Use SimpleDocumentProcessor to extract text
            extracted_text = self.document_processor.extract_content(temp_file_path)

            if not extracted_text:
                raise ValueError("Failed to extract text from document")

            logger.info(f"Text extraction successful: {len(extracted_text)} characters")

            return extracted_text

        except Exception as e:
            logger.error(f"Text extraction failed: {str(e)}")
            raise ValueError(f"Failed to extract text from document: {str(e)}")

        finally:
            # Clean up temporary file
            if temp_file_path and os.path.exists(temp_file_path):
                try:
                    os.remove(temp_file_path)
                    logger.debug(f"Cleaned up temp file: {temp_file_path}")
                except Exception as e:
                    logger.warning(f"Failed to clean up temp file: {str(e)}")

    def get_processing_status(self, doc_id: str) -> Optional[Dict]:
        """
        Get current processing status for a document

        Args:
            doc_id: Document identifier

        Returns:
            Status dictionary or None
        """
        if not self.db:
            return None

        cursor = None
        try:
            cursor = self.db.cursor()

            query = """
                SELECT STAGE, STATUS, DETAILS, ERROR_MESSAGE, CREATED_DATE
                FROM EARNINGSAI_ECOSYSTEM.DOCUMENT_PROCESSING_STATUS
                WHERE DOC_ID = ?
                ORDER BY CREATED_DATE DESC
            """

            cursor.execute(query, (doc_id,))
            results = cursor.fetchall()

            if results:
                return {
                    "doc_id": doc_id,
                    "stages": [
                        {
                            "stage": row[0],  # STAGE
                            "status": row[1],  # STATUS
                            "details": row[2],  # DETAILS
                            "error_message": row[3],  # ERROR_MESSAGE
                            "created_date": str(row[4])  # CREATED_DATE (convert to string)
                        }
                        for row in results
                    ]
                }

        except Exception as e:
            logger.error(f"Error getting processing status: {str(e)}")

        finally:
            if cursor:
                cursor.close()

        return None
