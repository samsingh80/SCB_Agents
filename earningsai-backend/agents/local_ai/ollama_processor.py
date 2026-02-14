"""
Ollama Document Processor - Document processing with Ollama embeddings

Handles chunking, embedding generation, and storage with copyright metadata.
"""

import logging
import time
from typing import Dict, Optional, List
from datetime import datetime
import json
import uuid

logger = logging.getLogger('EarningsAnalysis')


class OllamaDocumentProcessor:
    """
    Process documents with Ollama embeddings and store in existing HANA tables
    """

    def __init__(self, ollama_client, progress_callback: Optional[callable] = None):
        """
        Initialize processor

        Args:
            ollama_client: Initialized OllamaClient instance
            progress_callback: Optional callback for progress updates
        """
        self.ollama_client = ollama_client
        self.progress_callback = progress_callback

    def process_document(
        self,
        file_path: str,
        filename: str,
        file_type: str,
        consent_id: str,
        user_id: str,
        document_metadata: Dict
    ) -> Dict:
        """
        Process document with Ollama embeddings

        Args:
            file_path: Path to document file
            filename: Original filename
            file_type: File format (pdf, docx, xlsx, etc.)
            consent_id: User consent tracking ID
            user_id: User identifier
            document_metadata: Dublin Core and copyright metadata

        Returns:
            Processing result dict
        """
        logger.info(f"Processing document with Ollama: {filename}")

        try:
            # Step 1: Extract text based on file type
            self._report_progress("Extracting document content...")
            text_content = self._extract_text(file_path, file_type)

            if not text_content:
                raise ValueError("No text content extracted from document")

            # Step 2: Chunk the content
            self._report_progress("Chunking document content...")
            chunks = self._chunk_text(text_content, filename)
            logger.info(f"Generated {len(chunks)} chunks from {filename}")

            # Step 3: Generate embeddings for each chunk
            self._report_progress(
                f"Generating embeddings for {len(chunks)} chunks...")
            embedded_chunks = []

            for i, chunk in enumerate(chunks):
                try:
                    # Generate embedding with Ollama
                    embedding = self.ollama_client.embed_text(chunk['text'])

                    if not embedding or len(embedding) != 768:
                        logger.warning(
                            f"Invalid embedding for chunk {i}, skipping")
                        continue

                    # Add embedding to chunk
                    chunk['embedding'] = embedding
                    embedded_chunks.append(chunk)

                    # Progress update
                    if (i + 1) % 10 == 0 or (i + 1) == len(chunks):
                        self._report_progress(
                            f"Embedded {i + 1}/{len(chunks)} chunks...")

                except Exception as e:
                    logger.error(f"Error embedding chunk {i}: {str(e)}")
                    continue

            if not embedded_chunks:
                raise ValueError("No chunks were successfully embedded")

            # Step 4: Store in HANA with Ollama metadata
            self._report_progress("Storing embeddings in database...")
            document_id = self._store_embeddings(
                embedded_chunks=embedded_chunks,
                filename=filename,
                file_type=file_type,
                consent_id=consent_id,
                user_id=user_id,
                document_metadata=document_metadata
            )

            logger.info(
                f"Document processing complete: {filename} - {len(embedded_chunks)} chunks stored")

            return {
                'document_id': document_id,
                'chunks_processed': len(embedded_chunks),
                'embedding_provider': 'ollama',
                'embedding_dimensions': 768
            }

        except Exception as e:
            logger.error(
                f"Error processing document with Ollama: {str(e)}", exc_info=True)
            raise

    def _extract_text(self, file_path: str, file_type: str) -> str:
        """
        Extract text from document based on file type

        Args:
            file_path: Path to file
            file_type: File format

        Returns:
            Extracted text content
        """
        try:
            file_type_lower = file_type.lower()

            if file_type_lower == 'pdf':
                # Use process_pdf which returns Document chunks
                from pdf_processor import process_pdf
                chunks = process_pdf(file_path)
                if not chunks:
                    raise ValueError("No text extracted from PDF")
                # Combine all chunk texts
                return ' '.join([chunk.page_content for chunk in chunks])

            elif file_type_lower in ['docx', 'doc']:
                from text_processor import extract_text_from_word
                return extract_text_from_word(file_path)

            elif file_type_lower in ['xlsx', 'xls']:
                from excel_processor import extract_text_from_excel
                return extract_text_from_excel(file_path)

            elif file_type_lower == 'txt':
                with open(file_path, 'r', encoding='utf-8') as f:
                    return f.read()

            else:
                raise ValueError(f"Unsupported file type: {file_type}")

        except Exception as e:
            logger.error(f"Error extracting text from {file_type}: {str(e)}")
            raise

    def _chunk_text(self, text: str, filename: str, chunk_size: int = 500, overlap: int = 50) -> List[Dict]:
        """
        Split text into overlapping chunks

        Args:
            text: Full text content
            filename: Original filename
            chunk_size: Target chunk size in words
            overlap: Overlap size in words

        Returns:
            List of chunk dicts with text and metadata
        """
        words = text.split()
        chunks = []
        chunk_index = 0

        for i in range(0, len(words), chunk_size - overlap):
            chunk_words = words[i:i + chunk_size]
            chunk_text = ' '.join(chunk_words)

            if chunk_text.strip():
                chunks.append({
                    'text': chunk_text,
                    'chunk_index': chunk_index,
                    'word_count': len(chunk_words),
                    'char_count': len(chunk_text),
                    'filename': filename
                })
                chunk_index += 1

        return chunks

    def _store_embeddings(
        self,
        embedded_chunks: List[Dict],
        filename: str,
        file_type: str,
        consent_id: str,
        user_id: str,
        document_metadata: Dict
    ) -> str:
        """
        Store embeddings in HANA with Ollama metadata using direct SQL

        Args:
            embedded_chunks: List of chunks with embeddings
            filename: Original filename
            file_type: File format
            consent_id: User consent ID
            user_id: User identifier
            document_metadata: Document metadata

        Returns:
            Document ID
        """
        from env_config import OLLAMA_TABLE_NAMES, SCHEMA_NAME
        from db_connection import get_db_connection, release_db_connection

        # Generate document ID
        document_id = str(uuid.uuid4())

        # Determine Ollama table based on file type
        if file_type.lower() in ['xlsx', 'xls']:
            table_name = OLLAMA_TABLE_NAMES['excel_non_transcript']
        else:
            table_name = OLLAMA_TABLE_NAMES['non_transcript']

        full_table_name = f"{SCHEMA_NAME}.{table_name}"

        # Store in HANA using direct SQL
        conn = None
        cursor = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()

            # Prepare batch insert data
            insert_query = f"""
            INSERT INTO {full_table_name} 
            (CHUNK_ID, CHUNK_TEXT, EMBEDDING, CHUNK_METADATA)
            VALUES (?, ?, TO_REAL_VECTOR(?), ?)
            """

            batch_data = []
            for chunk in embedded_chunks:
                # Generate unique chunk ID
                chunk_id = str(uuid.uuid4())

                # Enhanced metadata with Ollama information
                chunk_metadata = {
                    'embedding_provider': 'ollama',
                    'embedding_model': 'nomic-embed-text',
                    'embedding_dimensions': 768,
                    'copyright_protected': True,
                    'user_consent_id': consent_id,
                    'user_id': user_id,
                    'processed_timestamp': datetime.now().isoformat() + 'Z',
                    'chunk_index': chunk['chunk_index'],
                    'word_count': chunk['word_count'],
                    'char_count': chunk['char_count'],
                    'document_id': document_id,
                    'source_file': filename,
                    'content_hash': 'ollama_' + document_id[:8],
                    'page': chunk['chunk_index']
                }

                # Add Dublin Core metadata if available
                if 'dublin_core_metadata' in document_metadata:
                    dc = document_metadata['dublin_core_metadata'].get('dublin_core', {})
                    chunk_metadata['dublin_core'] = {
                        'title': dc.get('title', filename),
                        'creator': dc.get('creator', 'Unknown'),
                        'date': dc.get('date', datetime.now().strftime('%Y-%m-%d'))
                    }

                # Add copyright info
                if 'copyright_info' in document_metadata:
                    ci = document_metadata['copyright_info']
                    chunk_metadata['copyright_info'] = {
                        'status': ci.get('copyright_status', 'Unknown'),
                        'holder': ci.get('copyright_holder', 'Unknown'),
                        'license': ci.get('license_type', 'Unknown')
                    }

                # Prepare row data
                chunk_text = chunk['text']
                embedding_vector = str(chunk['embedding'])
                metadata_json = json.dumps(chunk_metadata)

                batch_data.append((chunk_id, chunk_text, embedding_vector, metadata_json))

            # Execute batch insert
            cursor.executemany(insert_query, batch_data)
            conn.commit()

            logger.info(f"✅ Stored {len(embedded_chunks)} Ollama chunks in {full_table_name}")

        except Exception as e:
            logger.error(f"❌ Error storing Ollama embeddings: {str(e)}", exc_info=True)
            if conn:
                conn.rollback()
            raise

        finally:
            if cursor:
                cursor.close()
            if conn:
                release_db_connection(conn)

        return document_id

    def _report_progress(self, message: str):
        """
        Report progress via callback

        Args:
            message: Progress message
        """
        if self.progress_callback:
            try:
                # Create proper event dict for ProgressStreamer
                event = {
                    'type': 'agent_activity',
                    'agent': 'Local AI Agent',
                    'message': message,
                    'status': 'progress',
                    'timestamp': time.time()
                }
                self.progress_callback(event)
            except Exception as e:
                logger.warning(f"Error in progress callback: {str(e)}")
