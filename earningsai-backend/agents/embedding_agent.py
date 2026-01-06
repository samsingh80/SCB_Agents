"""
Embedding Generation Agent - Handles document chunking and embedding generation

This agent:
1. Chunks documents based on agent-decided strategy
2. Generates embeddings using OpenAI API
3. Stores embeddings in HANA vector stores
4. Handles different document types (PDF, Excel, DOCX)
"""

import logging
import json
import uuid
from typing import List, Dict, Optional, Tuple
from datetime import datetime
import time
from gen_ai_hub.proxy.langchain.init_models import init_embedding_model

logger = logging.getLogger('EarningsAnalysis')


class EmbeddingAgent:
    """
    Agent for generating and storing document embeddings

    Responsibilities:
    - Document chunking (text extraction + splitting)
    - Embedding generation via gen_ai_hub
    - Storage in appropriate HANA vector tables
    """

    def __init__(self, db_connection=None, embedding_model=None):
        """
        Initialize embedding agent

        Args:
            db_connection: HANA database connection
            embedding_model: Initialized gen_ai_hub embedding model (or will create one)
        """
        self.db = db_connection

        # Initialize embedding model
        if embedding_model:
            self.embedding_model = embedding_model
        else:
            try:
                from env_config import EMBEDDING_MODEL
                self.embedding_model = init_embedding_model(model_name=EMBEDDING_MODEL)
                logger.info("Embedding model initialized from gen_ai_hub")
            except Exception as e:
                logger.error(f"Failed to initialize embedding model: {str(e)}")
                self.embedding_model = None

        self.embedding_model_name = "text-embedding-3-large"
        self.embedding_dimension = 3072
        logger.info("EmbeddingAgent initialized")

    def chunk_document(
        self,
        document_content: str,
        chunk_strategy: Dict,
        document_metadata: Dict
    ) -> List[Dict]:
        """
        Chunk document based on agent-decided strategy

        Args:
            document_content: Extracted text content
            chunk_strategy: Strategy dict from DocumentProcessingAgent
                            {"strategy": "medium_chunks", "chunk_size": 1000}
            document_metadata: Metadata about document (file_type, pages, etc.)

        Returns:
            List of chunk dictionaries with text and metadata
        """
        chunk_size = chunk_strategy.get("chunk_size", 1000)
        strategy = chunk_strategy.get("strategy", "medium_chunks")

        logger.info(f"Chunking document with strategy: {strategy} (chunk_size: {chunk_size} tokens)")

        chunks = []

        if strategy == "adaptive_chunks":
            # Adaptive chunking - split by sections/paragraphs first, then by size
            chunks = self._adaptive_chunk(document_content, chunk_size, document_metadata)
        else:
            # Simple token-based chunking with overlap
            chunks = self._simple_chunk(document_content, chunk_size)

        logger.info(f"Generated {len(chunks)} chunks")
        return chunks

    def _simple_chunk(self, text: str, chunk_size: int, overlap: int = 200) -> List[Dict]:
        """
        Simple token-based chunking with overlap

        Args:
            text: Document text
            chunk_size: Target chunk size in tokens (approximate)
            overlap: Overlap between chunks in tokens

        Returns:
            List of chunk dictionaries
        """
        # Approximate tokens (4 chars ≈ 1 token for English)
        chars_per_token = 4
        chunk_size_chars = chunk_size * chars_per_token
        overlap_chars = overlap * chars_per_token

        chunks = []
        start = 0
        chunk_id = 0

        while start < len(text):
            end = start + chunk_size_chars

            # Try to break at sentence boundary
            if end < len(text):
                # Look for period, newline, or other natural break
                break_point = text.rfind('.', start, end)
                if break_point == -1:
                    break_point = text.rfind('\n', start, end)
                if break_point != -1 and break_point > start:
                    end = break_point + 1

            chunk_text = text[start:end].strip()

            if chunk_text:
                chunks.append({
                    "chunk_id": f"chunk_{chunk_id}",
                    "chunk_text": chunk_text,
                    "chunk_index": chunk_id,
                    "start_char": start,
                    "end_char": end,
                    "estimated_tokens": len(chunk_text) // chars_per_token
                })
                chunk_id += 1

            # Move start position with overlap
            start = end - overlap_chars if end < len(text) else end

        return chunks

    def _adaptive_chunk(
        self,
        text: str,
        base_chunk_size: int,
        document_metadata: Dict
    ) -> List[Dict]:
        """
        Adaptive chunking that adjusts based on content structure

        Args:
            text: Document text
            base_chunk_size: Base chunk size in tokens
            document_metadata: Document metadata

        Returns:
            List of chunk dictionaries
        """
        # For now, use simple chunking
        # TODO: Implement section-aware chunking for complex documents
        return self._simple_chunk(text, base_chunk_size)

    def generate_embeddings(self, chunks: List[Dict]) -> List[Dict]:
        """
        Generate embeddings for document chunks using gen_ai_hub

        Args:
            chunks: List of chunk dictionaries

        Returns:
            List of chunks with embeddings added
        """
        if not self.embedding_model:
            logger.error("No embedding model available")
            raise ValueError("Embedding model not configured")

        logger.info(f"Generating embeddings for {len(chunks)} chunks...")

        # Process chunks one at a time (gen_ai_hub embed_documents handles batching internally)
        texts = [chunk["chunk_text"] for chunk in chunks]

        try:
            # Generate embeddings using gen_ai_hub
            # The embed_documents method returns a list of embeddings
            embeddings = self.embedding_model.embed_documents(texts)

            # Add embeddings to chunks
            for i, embedding in enumerate(embeddings):
                chunks[i]["embedding"] = embedding

            logger.info(f"Successfully generated {len(embeddings)} embeddings")

        except Exception as e:
            logger.error(f"Error generating embeddings: {str(e)}")
            raise

        return chunks

    def store_embeddings(
        self,
        chunks: List[Dict],
        doc_id: str,
        document_category: str
    ) -> int:
        """
        Store embeddings in HANA vector tables

        Args:
            chunks: List of chunks with embeddings
            doc_id: Document identifier
            document_category: Category (transcript, non_transcript, excel_non_transcript)

        Returns:
            Number of embeddings stored
        """
        if not self.db:
            logger.error("No database connection available")
            raise ValueError("Database connection not configured")

        # Determine target table
        table_map = {
            "transcript": "GENAI_EARNINGS_Q125_EMBEDDED_TRANSCRIPTS",
            "non_transcript": "GENAI_EARNINGS_Q125_EMBEDDED_NON_TRANSCRIPTS",
            "excel_non_transcript": "GENAI_EARNINGS_Q125_EMBEDDED_EXCEL_NON_TRANSCRIPTS"
        }

        table_name = table_map.get(document_category)
        if not table_name:
            raise ValueError(f"Invalid document category: {document_category}")

        logger.info(f"Storing {len(chunks)} embeddings in {table_name}")

        stored_count = 0
        cursor = None

        try:
            # Create cursor from connection
            cursor = self.db.cursor()

            for chunk in chunks:
                try:
                    chunk_id = f"{doc_id}_{chunk['chunk_id']}"
                    chunk_text = chunk["chunk_text"]
                    embedding = chunk.get("embedding")

                    if not embedding:
                        logger.warning(f"Chunk {chunk_id} has no embedding - skipping")
                        continue

                    # Prepare metadata
                    chunk_metadata = {
                        "chunk_index": chunk.get("chunk_index", 0),
                        "start_char": chunk.get("start_char", 0),
                        "end_char": chunk.get("end_char", 0),
                        "estimated_tokens": chunk.get("estimated_tokens", 0)
                    }

                    # Convert embedding list to proper format for HANA REAL_VECTOR
                    embedding_str = "[" + ",".join(map(str, embedding)) + "]"

                    # Insert into HANA
                    query = f"""
                        INSERT INTO EARNINGSAI_ECOSYSTEM.{table_name}
                        (DOC_ID, CHUNK_ID, CHUNK_TEXT, CHUNK_METADATA, EMBEDDING)
                        VALUES (?, ?, ?, ?, TO_REAL_VECTOR(?))
                    """

                    cursor.execute(query, (
                        doc_id,
                        chunk_id,
                        chunk_text,
                        json.dumps(chunk_metadata),
                        embedding_str
                    ))

                    stored_count += 1

                except Exception as e:
                    logger.error(f"Error storing chunk {chunk.get('chunk_id', 'unknown')}: {str(e)}")
                    # Continue with next chunk instead of failing entire batch
                    continue

            # Commit all insertions
            self.db.commit()
            logger.info(f"Successfully stored {stored_count}/{len(chunks)} embeddings")

        except Exception as e:
            logger.error(f"Database error while storing embeddings: {str(e)}")
            if self.db:
                self.db.rollback()
            raise

        finally:
            if cursor:
                cursor.close()

        return stored_count

    def process_document_embeddings(
        self,
        doc_id: str,
        document_content: str,
        chunk_strategy: Dict,
        document_metadata: Dict,
        document_category: str
    ) -> Dict:
        """
        Complete embedding pipeline for a document

        Args:
            doc_id: Document identifier
            document_content: Extracted text content
            chunk_strategy: Chunking strategy from DocumentProcessingAgent
            document_metadata: Document metadata
            document_category: Document category for storage

        Returns:
            Processing results dictionary
        """
        start_time = time.time()

        try:
            # Step 1: Chunk document
            logger.info(f"Processing embeddings for document {doc_id}")
            chunks = self.chunk_document(document_content, chunk_strategy, document_metadata)

            if not chunks:
                return {
                    "success": False,
                    "error": "No chunks generated from document",
                    "chunks_generated": 0,
                    "embeddings_stored": 0
                }

            # Step 2: Generate embeddings
            chunks_with_embeddings = self.generate_embeddings(chunks)

            # Step 3: Store in HANA
            stored_count = self.store_embeddings(
                chunks_with_embeddings,
                doc_id,
                document_category
            )

            execution_time = round((time.time() - start_time) * 1000)  # ms

            return {
                "success": True,
                "chunks_generated": len(chunks),
                "embeddings_stored": stored_count,
                "document_category": document_category,
                "execution_time_ms": execution_time
            }

        except Exception as e:
            logger.error(f"Error processing embeddings for {doc_id}: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "chunks_generated": 0,
                "embeddings_stored": 0
            }
