"""
Local AI Agent - Copyright-protected document processing with Ollama

Processes documents that require local/on-premise AI due to copyright restrictions.
Uses existing database tables with metadata differentiation.
"""

from env_config import (
    OLLAMA_DEPLOYMENT_URL,
    OLLAMA_AUTH_URL,
    OLLAMA_CLIENT_ID,
    OLLAMA_CLIENT_SECRET
)
from ollama_client import OllamaClient
import logging
import sys
from pathlib import Path
from typing import Dict, Optional, List
from datetime import datetime
import uuid

# Add parent directory to path for imports
sys.path.append(str(Path(__file__).parent.parent.parent))


logger = logging.getLogger('EarningsAnalysis')


class LocalAIAgent:
    """
    Local AI Agent - Processes copyright-protected documents with Ollama

    Capabilities:
    - process_document: Process copyright-protected document with user consent
    - search_local: Search only locally-processed documents
    - get_stats: Get statistics on locally-processed documents

    Storage Strategy:
    - Uses existing HANA tables (GENAI_EARNINGS_Q125_EMBEDDED_NON_TRANSCRIPTS, etc.)
    - Differentiates via CHUNK_METADATA JSON:
      {
        "embedding_provider": "ollama",
        "embedding_model": "nomic-embed-text",
        "embedding_dimensions": 768,
        "copyright_protected": true,
        "user_consent_id": "<consent_id>",
        "processed_timestamp": "2025-01-07T12:00:00Z"
      }
    """

    def __init__(self, config: Optional[Dict] = None):
        """
        Initialize Local AI Agent

        Args:
            config: Optional configuration dict
        """
        self.config = config or {}

        # Initialize Ollama client
        self.ollama_client = OllamaClient(
            deployment_url=OLLAMA_DEPLOYMENT_URL,
            auth_url=OLLAMA_AUTH_URL,
            client_id=OLLAMA_CLIENT_ID,
            client_secret=OLLAMA_CLIENT_SECRET
        )

        logger.info("Local AI Agent initialized with Ollama client")

    def process_document(
        self,
        file_path: str,
        filename: str,
        file_type: str,
        consent_id: str,
        user_id: str,
        document_metadata: Dict,
        progress_callback: Optional[callable] = None
    ) -> Dict:
        """
        Process copyright-protected document with user consent

        Args:
            file_path: Path to uploaded file
            filename: Original filename
            file_type: File format (pdf, docx, xlsx, etc.)
            consent_id: User consent tracking ID
            user_id: User identifier
            document_metadata: Document metadata (Dublin Core, copyright info)
            progress_callback: Optional callback for progress updates

        Returns:
            Processing result dict with success status and details
        """
        logger.info(
            f"Local AI Agent processing document: {filename} (consent: {consent_id})")

        try:
            # Explain privacy benefits
            if progress_callback:
                progress_callback({
                    "type": "agent_message",
                    "agent": "Local AI",
                    "message": "🏢 Processing with on-premise Ollama AI models"
                })

                progress_callback({
                    "type": "agent_message",
                    "agent": "Local AI",
                    "message": "✓ Your data stays within your infrastructure - no external cloud processing"
                })

                progress_callback({
                    "type": "agent_message",
                    "agent": "Local AI",
                    "message": "✓ Copyright compliance maintained - content not shared with third-party AI services"
                })

            # Import processors here to avoid circular dependencies
            from agents.local_ai.ollama_processor import OllamaDocumentProcessor

            # Initialize processor
            processor = OllamaDocumentProcessor(
                ollama_client=self.ollama_client,
                progress_callback=progress_callback
            )

            # Process document with Ollama embeddings
            result = processor.process_document(
                file_path=file_path,
                filename=filename,
                file_type=file_type,
                consent_id=consent_id,
                user_id=user_id,
                document_metadata=document_metadata
            )

            logger.info(
                f"Document processing complete: {filename} - {result.get('chunks_processed', 0)} chunks")

            return {
                'success': True,
                'document_id': result['document_id'],
                'chunks_processed': result['chunks_processed'],
                'embedding_provider': 'ollama',
                'embedding_model': 'nomic-embed-text',
                'embedding_dimensions': 768,
                'consent_id': consent_id,
                'processing_timestamp': datetime.now().isoformat() + 'Z',
                'message': f'Document processed successfully with local AI (Ollama). {result["chunks_processed"]} chunks embedded.'
            }

        except Exception as e:
            logger.error(
                f"Error processing document with Local AI: {str(e)}", exc_info=True)
            return {
                'success': False,
                'error': str(e),
                'message': f'Failed to process document with local AI: {str(e)}'
            }

    def search_local(
        self,
        query: str,
        top_k: int = 10,
        filters: Optional[Dict] = None
    ) -> Dict:
        """
        Search only locally-processed (Ollama) documents

        Args:
            query: Search query text
            top_k: Number of results to return
            filters: Optional additional filters (document_type, date_range, etc.)

        Returns:
            Search results dict with chunks and metadata
        """
        logger.info(f"Local AI Agent searching: '{query}' (top_k={top_k})")

        try:
            # Import query processor
            from query_processor import query_vector_store
            from env_config import TABLE_NAMES

            # Generate query embedding with Ollama
            query_embedding = self.ollama_client.embed_text(query)

            if not query_embedding or len(query_embedding) != 768:
                raise ValueError(
                    f"Invalid query embedding: expected 768 dimensions, got {len(query_embedding) if query_embedding else 0}")

            # Search across all tables with Ollama filter
            all_results = []

            for table_type, table_name in TABLE_NAMES.items():
                try:
                    # Query with metadata filter for Ollama embeddings
                    results = query_vector_store(
                        query_embedding=query_embedding,
                        top_k=top_k,
                        table_name=table_name,
                        embedding_provider='ollama'  # Filter by provider
                    )

                    if results:
                        all_results.extend(results)
                        logger.info(
                            f"Found {len(results)} results in {table_name}")

                except Exception as e:
                    logger.warning(f"Error searching {table_name}: {str(e)}")
                    continue

            # Sort by relevance score and limit to top_k
            all_results.sort(key=lambda x: x.get('score', 0), reverse=True)
            top_results = all_results[:top_k]

            logger.info(
                f"Local AI search complete: {len(top_results)} results")

            return {
                'success': True,
                'query': query,
                'total_results': len(top_results),
                'results': top_results,
                'embedding_provider': 'ollama',
                'search_timestamp': datetime.now().isoformat() + 'Z'
            }

        except Exception as e:
            logger.error(f"Error in local AI search: {str(e)}", exc_info=True)
            return {
                'success': False,
                'error': str(e),
                'results': []
            }

    def get_stats(self) -> Dict:
        """
        Get statistics on locally-processed documents

        Returns:
            Statistics dict with counts and metadata
        """
        logger.info("Getting Local AI Agent statistics")

        try:
            from db_connection import get_db_connection
            from env_config import TABLE_NAMES

            stats = {
                'total_documents': 0,
                'total_chunks': 0,
                'by_table': {},
                'by_document_type': {},
                'timestamp': datetime.now().isoformat() + 'Z'
            }

            connection = get_db_connection()
            cursor = connection.cursor()

            # Query each table for Ollama-processed content
            for table_type, table_name in TABLE_NAMES.items():
                try:
                    # Count chunks with embedding_provider = 'ollama'
                    query = f"""
                        SELECT 
                            COUNT(*) as chunk_count,
                            COUNT(DISTINCT FILENAME) as document_count
                        FROM "{table_name}"
                        WHERE JSON_VALUE(CHUNK_METADATA, '$.embedding_provider') = 'ollama'
                    """

                    cursor.execute(query)
                    result = cursor.fetchone()

                    if result:
                        chunk_count = result[0]
                        doc_count = result[1]

                        stats['total_chunks'] += chunk_count
                        stats['total_documents'] += doc_count
                        stats['by_table'][table_type] = {
                            'chunks': chunk_count,
                            'documents': doc_count
                        }

                        logger.info(
                            f"Stats for {table_name}: {doc_count} docs, {chunk_count} chunks")

                except Exception as e:
                    logger.warning(
                        f"Error getting stats for {table_name}: {str(e)}")
                    stats['by_table'][table_type] = {'error': str(e)}

            cursor.close()
            connection.close()

            return {
                'success': True,
                'stats': stats
            }

        except Exception as e:
            logger.error(
                f"Error getting Local AI stats: {str(e)}", exc_info=True)
            return {
                'success': False,
                'error': str(e)
            }

    def get_agent_info(self) -> Dict:
        """
        Get agent information

        Returns:
            Agent info dict
        """
        return {
            'agent_id': 'local-ai-agent',
            'agent_name': 'Local AI Agent',
            'version': '1.0.0',
            'description': 'Processes copyright-protected documents with on-premise Ollama models',
            'capabilities': [
                'process_document',
                'search_local',
                'get_stats'
            ],
            'embedding_provider': 'ollama',
            'embedding_model': 'nomic-embed-text',
            'embedding_dimensions': 768,
            'requires_user_consent': True,
            'ollama_endpoint': OLLAMA_DEPLOYMENT_URL,
            'status': 'active'
        }
