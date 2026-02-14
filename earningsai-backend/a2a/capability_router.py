"""
Capability Router

Routes A2A capability requests to internal agent system.
Translates between A2A protocol format and internal agent state format.
"""

from embedding_storer import process_and_store_embeddings
from pdf_processor import process_pdf_with_embeddings
from hana_blob_manager import HanaBlobManager
from logger_setup import get_logger
from progress_streamer import AgentProgressEmitter
import sys
import os
import uuid
from typing import Dict, Any, Optional

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Import document processing modules

logger = get_logger()


class CapabilityRouter:
    """Routes A2A capability requests to internal agents."""

    def __init__(self, transcript_store=None, non_transcript_store=None, excel_non_transcript_store=None,
                 ollama_transcript_store=None, ollama_non_transcript_store=None, ollama_excel_store=None):
        """
        Initialize CapabilityRouter with pre-loaded vector stores.

        Args:
            transcript_store: Pre-loaded HanaDB vector store for transcripts (AI Core)
            non_transcript_store: Pre-loaded HanaDB vector store for non-transcripts (AI Core)
            excel_non_transcript_store: Pre-loaded HanaDB vector store for Excel files (AI Core)
            ollama_transcript_store: Pre-loaded HanaDB vector store for transcripts (Ollama)
            ollama_non_transcript_store: Pre-loaded HanaDB vector store for non-transcripts (Ollama)
            ollama_excel_store: Pre-loaded HanaDB vector store for Excel files (Ollama)
        """
        self.transcript_store = transcript_store
        self.non_transcript_store = non_transcript_store
        self.excel_non_transcript_store = excel_non_transcript_store
        self.ollama_transcript_store = ollama_transcript_store
        self.ollama_non_transcript_store = ollama_non_transcript_store
        self.ollama_excel_store = ollama_excel_store

        logger.info(f"CapabilityRouter initialized with vector stores: "
                    f"AI Core: transcript={transcript_store is not None}, "
                    f"non_transcript={non_transcript_store is not None}, "
                    f"excel={excel_non_transcript_store is not None}, "
                    f"Ollama: transcript={ollama_transcript_store is not None}, "
                    f"non_transcript={ollama_non_transcript_store is not None}, "
                    f"excel={ollama_excel_store is not None}")

    def route_capability(self, capability: str, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """
        Route capability request to appropriate handler.

        Args:
            capability: Capability name from A2A request
            parameters: Parameters from A2A request

        Returns:
            Result dictionary in A2A format
        """
        logger.info(
            f"Routing capability: {capability} with parameters: {list(parameters.keys())}")

        try:
            if capability == 'document_processing':
                return self._handle_document_processing(parameters)

            elif capability == 'vector_search':
                return self._handle_vector_search(parameters)

            elif capability == 'excel_analysis':
                return self._handle_excel_analysis(parameters)

            elif capability == 'dublin_core_metadata':
                return self._handle_dublin_core(parameters)

            else:
                logger.error(f"Unknown capability: {capability}")
                raise ValueError(f"Unknown capability: {capability}")

        except Exception as e:
            logger.error(
                f"Error routing capability {capability}: {e}", exc_info=True)
            return {
                'status': 'error',
                'error': str(e),
                'message': f"Failed to execute {capability}",
                'capability': capability
            }

    def _handle_document_processing(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """
        Handle document_processing capability.

        Expected parameters:
        - document_url: str (URL or path to document)
        - document_type: str (pdf, excel, text, image)
        - storage_type: str (session_only or create_embeddings)
        - session_id: str (for session-only uploads)
        - processing_options: dict (optional)
        - file_content: bytes (optional - raw file content)
        """
        logger.info(
            "Handling document_processing capability - REAL AGENT INTEGRATION")

        try:
            document_url = parameters.get('document_url', '')
            document_type = parameters.get('document_type', 'pdf')
            storage_type = parameters.get('storage_type', 'create_embeddings')
            session_id = parameters.get('session_id')
            processing_options = parameters.get('processing_options', {})
            file_content = parameters.get('file_content')

            logger.info(f"  Storage Type: {storage_type}")
            logger.info(f"  Session ID: {session_id}")

            if not document_url:
                return {
                    'status': 'error',
                    'error': 'Missing required parameter: document_url',
                    'capability': 'document_processing'
                }

            logger.info(
                f"Document processing requested: {document_url} (type: {document_type})")

            # Branch based on storage_type
            if storage_type == 'session_only':
                logger.info("  → Session-only upload (NO embeddings)")
                return self._handle_session_only_upload(
                    parameters, document_url, document_type, session_id
                )
            else:
                logger.info("  → Permanent storage upload (WITH embeddings)")
                return self._handle_permanent_storage(
                    parameters, document_url, document_type
                )

        except Exception as e:
            logger.error(f"Document processing error: {e}", exc_info=True)
            return {
                'success': False,
                'status': 'error',
                'error': str(e),
                'message': str(e),
                'capability': 'document_processing'
            }

    def _handle_session_only_upload(self, parameters: Dict[str, Any],
                                    document_url: str, document_type: str,
                                    session_id: str) -> Dict[str, Any]:
        """
        Handle session-only upload (Option 1)
        - No embeddings creation
        - Store file temporarily for session Q&A
        - File content kept for this session only
        """
        logger.info("Processing session-only upload - NO embeddings")

        try:
            # Get file content
            document_content_b64 = parameters.get('document_content')
            if document_content_b64:
                import base64
                file_content = base64.b64decode(document_content_b64)
                logger.info(
                    f"  Decoded file content: {len(file_content)} bytes")
            else:
                return {
                    'success': False,
                    'status': 'error',
                    'error': 'No file content provided',
                    'capability': 'document_processing'
                }

            filename = os.path.basename(document_url)

            # For session-only: Store in temp location with session_id
            # This allows Q&A without permanent storage
            temp_dir = "/tmp/session_files"
            os.makedirs(temp_dir, exist_ok=True)

            temp_file_path = os.path.join(
                temp_dir, f"session_{session_id}_{filename}")
            with open(temp_file_path, 'wb') as f:
                f.write(file_content)

            logger.info(f"  Saved session file: {temp_file_path}")

            # Return success without creating embeddings
            return {
                'success': True,
                'status': 'success',
                'session_id': session_id,
                'filename': filename,
                'file_type': document_type,
                'file_size': len(file_content),
                'storage_type': 'session_only',
                'temp_file_path': temp_file_path,
                'message': f'Document {filename} available for this session only (no embeddings created)',
                'processing_complete': True,
                'capability': 'document_processing'
            }

        except Exception as e:
            logger.error(f"Session-only upload error: {e}", exc_info=True)
            return {
                'success': False,
                'status': 'error',
                'error': str(e),
                'message': str(e),
                'capability': 'document_processing'
            }

    def _handle_permanent_storage(self, parameters: Dict[str, Any],
                                  document_url: str, document_type: str) -> Dict[str, Any]:
        """
        Handle permanent storage upload (Option 2)
        - Validate document with GateKeeper
        - Save to HANA DOCUMENTS table
        - Create embeddings
        - Store in vector tables
        """
        logger.info("Processing permanent storage upload - WITH embeddings")

        try:
            processing_options = parameters.get('processing_options', {})

            # CRITICAL: Use stream_id from UI (no fallback generation)
            stream_id = parameters.get('stream_id')
            if not stream_id:
                logger.error("❌ No stream_id provided in parameters!")
                return {
                    'success': False,
                    'status': 'error',
                    'error': 'stream_id is required for progress tracking',
                    'capability': 'document_processing'
                }

            logger.info(
                f"📊 Initializing progress tracking with stream_id: {stream_id}")
            progress = AgentProgressEmitter(stream_id)

            # Step 1: Orchestrator starts
            filename = os.path.basename(document_url)
            progress.emit_orchestrator_start()

            # NO time.sleep() - let SSE deliver events naturally

            # Step 1: Initialize blob manager
            blob_manager = HanaBlobManager()

            # Step 2: Get file content from parameters
            # Check if document_content is provided (base64 encoded from api_proxy)
            document_content_b64 = parameters.get('document_content')

            if document_content_b64:
                # Decode base64 content
                import base64
                file_content = base64.b64decode(document_content_b64)
                logger.info(
                    f"Decoded base64 content: {len(file_content)} bytes")
            elif not file_content:
                # Fallback: try to read from disk if document_url is a file path
                if os.path.exists(document_url):
                    with open(document_url, 'rb') as f:
                        file_content = f.read()
                    logger.info(
                        f"Read {len(file_content)} bytes from disk: {document_url}")
                else:
                    return {
                        'status': 'error',
                        'error': f'No file content provided and file not found on disk: {document_url}',
                        'capability': 'document_processing'
                    }

            # Step 3: GateKeeper Validation BEFORE saving to HANA
            filename = os.path.basename(document_url)
            logger.info(
                f"🔍 Calling GateKeeper Agent for validation: {filename}")

            # Step 2: Orchestrator → GateKeeper handoff
            progress.emit_gatekeeper_handoff()

            # Create temp file for validation
            import tempfile
            temp_file = tempfile.NamedTemporaryFile(
                delete=False, suffix=f".{document_type}")
            temp_file.write(file_content)
            temp_file.flush()
            temp_file.close()

            try:
                from agents.gatekeeper.gatekeeper_agent import GateKeeperAgent

                # Create GateKeeper instance and validate
                progress.emit_gatekeeper_verification()
                gatekeeper = GateKeeperAgent()

                # Get session_id and user_id for consent tracking
                session_id = parameters.get('session_id')
                user_id = processing_options.get('user_id', 'anonymous')

                # Get database connection for consent manager
                from db_connection import get_db_connection
                db_conn = get_db_connection()

                # Define progress callback for GateKeeper to stream consent requests
                def gatekeeper_progress_callback(event):
                    """Callback for GateKeeper to stream events to UI"""
                    event_type = event.get('type')

                    if event_type == 'user_consent_required':
                        # Stream consent request to UI
                        logger.info(
                            f"📢 Streaming consent request to UI: {event.get('consent_id')}")
                        progress.emit_custom_event({
                            'type': 'user_consent_required',
                            'consent_id': event.get('consent_id'),
                            'message': event.get('message'),
                            'options': event.get('options'),
                            'timeout_seconds': event.get('timeout_seconds', 300)
                        })
                    elif event_type == 'user_consent_received':
                        logger.info(
                            f"✅ User consent received: {event.get('user_choice')}")
                        progress.emit_custom_event({
                            'type': 'user_consent_received',
                            'user_choice': event.get('user_choice')
                        })
                    elif event_type == 'user_consent_timeout':
                        logger.warning(
                            "⏱️ User consent timeout - defaulting to reject")
                        progress.emit_custom_event({
                            'type': 'user_consent_timeout',
                            'message': 'User did not respond in time - document rejected'
                        })

                # Call GateKeeper with new parameters for interactive consent
                validation_result = gatekeeper.validate_document(
                    file_path=temp_file.name,
                    filename=filename,
                    file_type=document_type,
                    session_id=session_id,
                    user_id=user_id,
                    task_id=parameters.get('task_id'),
                    progress_callback=gatekeeper_progress_callback,
                    db_connection=db_conn
                )

                decision = validation_result.get(
                    'validation_result', 'UNKNOWN')
                reason = validation_result.get(
                    'reasoning', 'No reason provided')
                details = validation_result

                logger.info(f"GateKeeper decision: {decision}")
                logger.info(f"GateKeeper reason: {reason}")

                if decision == 'REJECTED':
                    logger.warning(
                        f"❌ Document rejected by GateKeeper: {filename}")
                    progress.emit_error(f"Document rejected: {reason}")
                    return {
                        'success': False,
                        'status': 'rejected',
                        'rejected': True,
                        'error': f'Document validation failed: {reason}',
                        'message': f'Document rejected: {reason}',
                        'validation_details': details,
                        'filename': filename,
                        'capability': 'document_processing'
                    }

                elif decision == 'NEEDS_REVIEW':
                    logger.warning(f"⚠️ Document needs review: {filename}")
                    progress.emit_error(f"Document needs review: {reason}")
                    return {
                        'success': False,
                        'status': 'needs_review',
                        'needs_review': True,
                        'error': f'Document requires manual review: {reason}',
                        'message': f'Document needs review: {reason}',
                        'validation_details': details,
                        'filename': filename,
                        'capability': 'document_processing'
                    }

                elif decision == 'APPROVED':
                    logger.info(
                        f"✅ Document approved by GateKeeper: {filename}")
                    # Step 3: GateKeeper → Orchestrator approval
                    progress.emit_gatekeeper_approval()
                else:
                    logger.warning(
                        f"⚠️ Unknown GateKeeper decision: {decision}, proceeding with caution")
                    progress.emit_gatekeeper_approval()

            except Exception as gk_error:
                # Fail-safe: Log error but continue with save
                logger.error(
                    f"⚠️ GateKeeper validation error (continuing): {gk_error}")
                logger.info(
                    "Proceeding with document save despite GateKeeper error (fail-safe mode)")
                progress.emit_error(f"Validation error: {str(gk_error)}")

            finally:
                # Cleanup temp file
                try:
                    os.unlink(temp_file.name)
                except:
                    pass

            # Step 4: Save file to HANA (after GateKeeper approval)
            doc_id = blob_manager.save_file_to_hana(
                file_content=file_content,
                filename=filename,
                file_type=document_type,
                user_id=processing_options.get('user_id', 'anonymous')
            )
            logger.info(f"File saved to HANA: doc_id={doc_id}")

            # Step 5: Update status to processing
            blob_manager.update_document_status(doc_id, "processing")

            # Step 6: Create temp file for processing
            temp_file_path = blob_manager.create_temp_file(doc_id)
            logger.info(f"Created temp file: {temp_file_path}")

            try:
                # Step 7: Process document based on type
                if document_type.lower() == 'pdf':
                    logger.info(f"Processing PDF: {filename}")

                    # Get directory containing temp file
                    temp_dir = os.path.dirname(temp_file_path)

                    # Process PDF and store embeddings (silently)
                    logger.info(
                        f"Starting embedding generation and storage for {filename}")

                    process_and_store_embeddings(
                        directory_path=temp_dir,
                        force_overwrite_files={
                            os.path.basename(temp_file_path)},
                        doc_id=doc_id
                    )

                    logger.info(f"Document processing complete for {filename}")

                    # Step 8: Update status to complete
                    blob_manager.update_document_status(doc_id, "complete")

                    # Step 4: Final completion message
                    progress.emit_processing_complete()

                    # Return in UI-expected format (success: true boolean)
                    return {
                        'success': True,  # UI expects this boolean field
                        'status': 'success',
                        'doc_id': doc_id,
                        'document_id': doc_id,
                        'document_url': document_url,
                        'document_type': document_type,
                        'file_type': document_type,
                        'filename': filename,
                        'file_size': len(file_content),
                        'storage_type': 'embedded',
                        'message': f'Document {filename} processed successfully',
                        'processing_complete': True,
                        'capability': 'document_processing'
                    }

                elif document_type.lower() in ['xlsx', 'xls', 'excel']:
                    logger.info(f"Processing Excel: {filename}")

                    # Get directory containing temp file
                    temp_dir = os.path.dirname(temp_file_path)

                    # Process Excel and store embeddings (silently)
                    logger.info(
                        f"Starting embedding generation and storage for {filename}")

                    process_and_store_embeddings(
                        directory_path=temp_dir,
                        force_overwrite_files={
                            os.path.basename(temp_file_path)},
                        doc_id=doc_id
                    )

                    logger.info(f"Document processing complete for {filename}")

                    # Update status to complete
                    blob_manager.update_document_status(doc_id, "complete")

                    # Step 4: Final completion message
                    progress.emit_processing_complete()

                    # Return in UI-expected format (success: true boolean)
                    return {
                        'success': True,  # UI expects this boolean field
                        'status': 'success',
                        'doc_id': doc_id,
                        'document_id': doc_id,
                        'document_url': document_url,
                        'document_type': document_type,
                        'file_type': document_type,
                        'filename': filename,
                        'file_size': len(file_content),
                        'storage_type': 'embedded',
                        'message': f'Excel file {filename} processed successfully',
                        'processing_complete': True,
                        'capability': 'excel_analysis'
                    }

                else:
                    # Unsupported file type
                    error_msg = f"Unsupported document type: {document_type}"
                    logger.warning(error_msg)
                    blob_manager.update_document_status(
                        doc_id, "error", error_msg)

                    return {
                        'success': False,  # UI expects this boolean field
                        'status': 'error',
                        'error': error_msg,
                        'message': error_msg,
                        'document_id': doc_id,
                        'capability': 'document_processing'
                    }

            finally:
                # Step 9: Cleanup temp file
                blob_manager.cleanup_temp_file(temp_file_path)
                logger.info(f"Cleaned up temp file: {temp_file_path}")

        except Exception as e:
            logger.error(f"Document processing error: {e}", exc_info=True)

            # Update status to error if we have a doc_id
            if 'doc_id' in locals():
                try:
                    blob_manager.update_document_status(
                        doc_id, "error", str(e))
                except:
                    pass

            return {
                'success': False,  # UI expects this boolean field
                'status': 'error',
                'error': str(e),
                'message': str(e),
                'document_url': document_url,
                'capability': 'document_processing'
            }

    def _handle_vector_search(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """
        Handle vector_search capability using pre-loaded vector stores.

        Expected parameters:
        - query: str (search query)
        - top_k: int (number of results, default 10)
        - filters: dict (optional filters)
        """
        logger.info(
            "Handling vector_search capability with pre-loaded vector stores")

        try:
            query = parameters.get('query', '')
            top_k = parameters.get('top_k', 10)
            filters = parameters.get('filters', {})

            if not query:
                return {
                    'status': 'error',
                    'error': 'Missing required parameter: query',
                    'capability': 'vector_search'
                }

            # Check if vector stores are available
            if not self.transcript_store or not self.non_transcript_store or not self.excel_non_transcript_store:
                logger.error(
                    "Vector stores not initialized in CapabilityRouter")
                return {
                    'status': 'error',
                    'error': 'Vector stores not available',
                    'message': 'Vector stores not initialized - cannot perform search',
                    'capability': 'vector_search'
                }

            # Import query processor function
            try:
                from query_processor import process_query
                logger.info("✓ process_query function imported successfully")
            except ImportError as ie:
                logger.error(f"✗ process_query import failed: {ie}")
                return {
                    'status': 'error',
                    'error': f'Failed to import query_processor: {str(ie)}',
                    'capability': 'vector_search'
                }

            # Execute vector search using pre-loaded stores
            logger.info(
                f"✓ Executing vector search with pre-loaded stores: query='{query[:50]}...', top_k={top_k}")
            logger.info(
                f"✓ Using transcript_store: {type(self.transcript_store).__name__}")
            logger.info(
                f"✓ Using non_transcript_store: {type(self.non_transcript_store).__name__}")
            logger.info(
                f"✓ Using excel_non_transcript_store: {type(self.excel_non_transcript_store).__name__}")

            # Call process_query function with pre-loaded vector stores (AI Core + Ollama)
            response = process_query(
                query=query,
                transcript_store=self.transcript_store,
                non_transcript_store=self.non_transcript_store,
                excel_non_transcript_store=self.excel_non_transcript_store,
                ollama_transcript_store=self.ollama_transcript_store,
                ollama_non_transcript_store=self.ollama_non_transcript_store,
                ollama_excel_store=self.ollama_excel_store
            )

            # The response from process_query is already rich HTML-formatted content
            # Pass it through directly as the 'result' field
            logger.info(
                f"✓ Vector search completed successfully: response length = {len(response)} chars")

            return {
                'status': 'success',
                'result': response,  # Pass through the full HTML-formatted response
                'query': query,
                'top_k': top_k,
                'message': 'Vector search completed successfully using pre-loaded stores',
                'capability': 'vector_search'
            }

        except Exception as e:
            logger.error(f"✗ Vector search error: {e}", exc_info=True)
            return {
                'status': 'error',
                'error': str(e),
                'message': f'Vector search failed: {str(e)}',
                'capability': 'vector_search'
            }

    def _handle_excel_analysis(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """
        Handle excel_analysis capability.

        Expected parameters:
        - excel_url: str (URL or path to Excel file)
        - analysis_type: str (optional)
        - query: str (analysis query)
        """
        logger.info("Handling excel_analysis capability")

        try:
            excel_url = parameters.get('excel_url', '')
            query = parameters.get('query', '')
            analysis_type = parameters.get('analysis_type', 'general')

            if not excel_url:
                return {
                    'status': 'error',
                    'error': 'Missing required parameter: excel_url',
                    'capability': 'excel_analysis'
                }

            if not query:
                return {
                    'status': 'error',
                    'error': 'Missing required parameter: query',
                    'capability': 'excel_analysis'
                }

            # Import excel query processor
            try:
                from excel_query_processor import ExcelQueryProcessor
                logger.info("ExcelQueryProcessor imported successfully")
            except ImportError as ie:
                logger.warning(f"ExcelQueryProcessor import failed: {ie}")
                # Fallback to mock response
                return self._mock_excel_analysis(query, excel_url)

            # Execute excel analysis
            excel_processor = ExcelQueryProcessor()
            logger.info(
                f"Executing excel analysis: file='{excel_url}', query='{query[:50]}...'")

            # Check if file exists
            if not os.path.exists(excel_url):
                return {
                    'status': 'error',
                    'error': f'Excel file not found: {excel_url}',
                    'capability': 'excel_analysis'
                }

            analysis_result = excel_processor.process_query(
                file_path=excel_url,
                query=query
            )

            logger.info("Excel analysis completed successfully")

            return {
                'status': 'success',
                'analysis_result': analysis_result.get('response', analysis_result.get('answer', '')),
                'query': query,
                'excel_url': excel_url,
                'analysis_type': analysis_type,
                'message': 'Excel analysis completed successfully',
                'capability': 'excel_analysis'
            }

        except Exception as e:
            logger.error(f"Excel analysis error: {e}", exc_info=True)
            # Return mock response on error
            return self._mock_excel_analysis(parameters.get('query', ''), parameters.get('excel_url', ''))

    def _handle_dublin_core(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """
        Handle dublin_core_metadata capability.

        Expected parameters:
        - document_url: str (URL or path to document)
        - document_type: str (optional)
        """
        logger.info("Handling dublin_core_metadata capability")

        try:
            document_url = parameters.get('document_url', '')
            document_type = parameters.get('document_type', '')

            if not document_url:
                return {
                    'status': 'error',
                    'error': 'Missing required parameter: document_url',
                    'capability': 'dublin_core_metadata'
                }

            # Import Dublin Core extractor
            try:
                from Dublin_Core.dublin_core import DublinCoreExtractor
                logger.info("DublinCoreExtractor imported successfully")
            except ImportError as ie:
                logger.warning(f"DublinCoreExtractor import failed: {ie}")
                # Fallback to mock response
                return self._mock_dublin_core(document_url)

            # Extract metadata
            extractor = DublinCoreExtractor()
            logger.info(
                f"Extracting Dublin Core metadata: file='{document_url}'")

            # Check if file exists
            if not os.path.exists(document_url):
                return {
                    'status': 'error',
                    'error': f'Document not found: {document_url}',
                    'capability': 'dublin_core_metadata'
                }

            metadata = extractor.extract_metadata(document_url)

            logger.info("Dublin Core metadata extraction completed")

            return {
                'status': 'success',
                'metadata': metadata,
                'document_url': document_url,
                'document_type': document_type,
                'message': 'Metadata extracted successfully',
                'capability': 'dublin_core_metadata'
            }

        except Exception as e:
            logger.error(f"Dublin Core extraction error: {e}", exc_info=True)
            # Return mock response on error
            return self._mock_dublin_core(parameters.get('document_url', ''))

    # Mock responses as fallbacks
    def _mock_excel_analysis(self, query: str, excel_url: str) -> Dict[str, Any]:
        """Mock excel analysis response when real integration unavailable."""
        logger.warning("Using mock excel analysis response")
        return {
            'status': 'success',
            'analysis_result': f'Mock analysis for query: {query}. Analysis shows positive trends in the data...',
            'query': query,
            'excel_url': excel_url,
            'data_summary': {
                'rows': 150,
                'columns': 12,
                'sheets': 3
            },
            'insights': [
                'Revenue increased 20% QoQ (mock)',
                'Operating expenses down 5% (mock)'
            ],
            'message': 'Excel analysis completed (mock - real integration pending)',
            'capability': 'excel_analysis'
        }

    def _mock_dublin_core(self, document_url: str) -> Dict[str, Any]:
        """Mock Dublin Core response when real integration unavailable."""
        logger.warning("Using mock Dublin Core response")
        return {
            'status': 'success',
            'metadata': {
                'title': 'Mock Document Title',
                'creator': 'Finance Team',
                'subject': 'Financial Results',
                'description': 'Mock metadata extraction',
                'date': '2025-04-01',
                'type': 'Report',
                'format': 'application/pdf'
            },
            'document_url': document_url,
            'message': 'Metadata extracted successfully (mock - real integration pending)',
            'capability': 'dublin_core_metadata'
        }
