"""
API Proxy - Routes external API calls and provides unified endpoints
"""

import os
import tempfile
import shutil
import threading
from flask import Blueprint, request, jsonify, Response, stream_with_context
import time
from logger_setup import get_logger
from progress_streamer import ProgressStreamer
from a2a.registry import _registry  # Import global registry instance

logger = get_logger()

# Create Blueprint
api_proxy_bp = Blueprint('api_proxy', __name__)

# Consent manager will be initialized during blueprint registration
consent_manager = None


@api_proxy_bp.route('/csrf-token', methods=['GET'])
def get_csrf_token():
    """Get CSRF token for protected requests"""
    return jsonify({
        'status': 'success',
        'token': 'dummy-token-for-development'
    }), 200


@api_proxy_bp.route('/upload', methods=['POST'])
def upload_progress_generator():
    """
    File upload endpoint with HTTP chunked transfer encoding for progress streaming.
    Returns NDJSON stream of progress events.
    Uses proper agent flow: Orchestrator → GateKeeper → Local AI (if needed)
    """
    try:
        logger.info("📥 Upload request received")

        # Get file and parameters
        if 'file' not in request.files:
            return jsonify({'error': 'No file provided'}), 400

        file = request.files['file']
        storage_type = request.form.get('storage_type', 'session_only')
        session_id = request.form.get('session_id')
        stream_id = request.form.get('stream_id', f'stream-{int(time.time())}')

        # READ FILE CONTENT HERE - BEFORE generator definition
        # Request context is still active here!
        file_content = file.read()
        filename = file.filename

        logger.info(
            f"Processing upload: {filename}, storage={storage_type}, session={session_id}, stream={stream_id}")

        # Create progress stream with extended timeout for consent workflows
        # Use 600s (10 min) timeout to allow for user consent responses
        ProgressStreamer.create_stream(stream_id, timeout=600)

        def generate():
            """Generator function for streaming progress events"""
            try:
                # Import required modules
                from agents.gatekeeper.gatekeeper_agent import GateKeeperAgent
                from agents.local_ai.local_ai_agent import LocalAIAgent
                from db_connection import get_db_connection

                def process_file():
                    # v1.0.150: CRITICAL FIX - Guarantee connection cleanup in finally block
                    db_connection = None
                    temp_file_path = None

                    try:
                        # Save uploaded file to temp location
                        temp_dir = tempfile.gettempdir()
                        temp_file_path = os.path.join(temp_dir, filename)

                        # Write the file content we read earlier
                        with open(temp_file_path, 'wb') as f:
                            f.write(file_content)

                        # SEQUENTIAL DELIVERY: Add delays between events
                        # Emit orchestrator start
                        ProgressStreamer.emit_event(stream_id, {
                            'type': 'agent_activity',
                            'agent': 'Document Orchestrator',
                            'message': f'Received document: {filename}',
                            'status': 'started',
                            'timestamp': time.time()
                        })
                        time.sleep(0.5)  # Delay for sequential delivery

                        ProgressStreamer.emit_event(stream_id, {
                            'type': 'agent_activity',
                            'agent': 'Document Orchestrator',
                            'message': 'Routing to GateKeeper Agent for validation...',
                            'status': 'progress',
                            'timestamp': time.time()
                        })
                        time.sleep(0.5)  # Delay for sequential delivery

                        # PROPER AGENT FLOW: Call GateKeeper Agent (not SimpleDocumentProcessor)
                        ProgressStreamer.emit_event(stream_id, {
                            'type': 'agent_activity',
                            'agent': 'GateKeeper Agent',
                            'message': 'Analyzing document for compliance and security...',
                            'status': 'progress',
                            'timestamp': time.time()
                        })
                        time.sleep(0.5)  # Delay for sequential delivery

                        # Determine file type
                        file_type = filename.lower().split(
                            '.')[-1] if '.' in filename else 'unknown'

                        # Get database connection
                        try:
                            db_connection = get_db_connection()
                            logger.info(
                                "✓ Database connection acquired for upload processing")
                        except Exception as e:
                            logger.warning(f"Could not get DB connection: {e}")

                        # Initialize GateKeeper agent
                        gatekeeper = GateKeeperAgent()

                        # Define progress callback for GateKeeper
                        def gatekeeper_progress(event):
                            """Callback to emit GateKeeper events to stream"""
                            ProgressStreamer.emit_event(stream_id, event)
                            # Add delay after each event for sequential delivery
                            time.sleep(0.3)

                        # v1.0.119: NON-BLOCKING consent workflow
                        # Pass skip_consent_wait flag so GateKeeper doesn't block
                        validation_result = gatekeeper.validate_document(
                            file_path=temp_file_path,
                            filename=filename,
                            file_type=file_type,
                            perform_copyright_scan=True,
                            session_id=session_id,
                            user_id="current_user",
                            task_id=stream_id,
                            progress_callback=gatekeeper_progress,
                            db_connection=db_connection,
                            # v1.0.119: Skip GateKeeper's blocking wait
                            user_override={'skip_consent_wait': True}
                        )

                        decision = validation_result.get(
                            'validation_result', 'UNKNOWN')
                        reasoning = validation_result.get('reasoning', '')
                        consent_id = validation_result.get('consent_id')

                        # v1.0.119: If consent required, GateKeeper already emitted the prompt
                        # Now we just wait for the consent event to arrive via ProgressStreamer
                        # This is NON-BLOCKING - we're not polling, just continuing to process events

                        # The consent response will come through as a 'user_consent_received' event
                        # which the generator will yield naturally as part of the stream

                        # For now, continue with decision as-is
                        # When user responds, the consent endpoint will emit event and update DB
                        # The next upload will see the updated consent status

                        # Emit GateKeeper decision
                        time.sleep(0.5)  # Delay before decision
                        if decision == 'APPROVED':
                            ProgressStreamer.emit_event(stream_id, {
                                'type': 'agent_activity',
                                'agent': 'GateKeeper Agent',
                                'message': f'✅ Decision: Document APPROVED',
                                'status': 'complete',
                                'timestamp': time.time()
                            })
                            time.sleep(0.5)

                            # ALWAYS store document in DOCUMENTS table (for both session_only and embeddings)
                            ProgressStreamer.emit_event(stream_id, {
                                'type': 'agent_activity',
                                'agent': 'Storage Manager',
                                'message': 'Saving document to database...',
                                'status': 'progress',
                                'timestamp': time.time()
                            })
                            time.sleep(0.3)

                            try:
                                from hana_blob_manager import blob_manager

                                doc_id = blob_manager.save_file_to_hana(
                                    file_content=file_content,
                                    filename=filename,
                                    file_type=file_type,
                                    user_id="current_user"
                                )

                                ProgressStreamer.emit_event(stream_id, {
                                    'type': 'agent_activity',
                                    'agent': 'Storage Manager',
                                    'message': f'✅ Document saved: {doc_id}',
                                    'status': 'complete',
                                    'timestamp': time.time()
                                })
                                time.sleep(0.3)

                                logger.info(
                                    f"✓ Document stored in DOCUMENTS table: {doc_id}")
                            except Exception as e:
                                logger.error(
                                    f"Failed to store document: {e}", exc_info=True)
                                ProgressStreamer.emit_event(stream_id, {
                                    'type': 'agent_activity',
                                    'agent': 'Storage Manager',
                                    'message': f'⚠️ Could not save document: {str(e)}',
                                    'status': 'warning',
                                    'timestamp': time.time()
                                })
                                time.sleep(0.3)

                            # Check if user chose local AI processing
                            user_override = validation_result.get(
                                'user_override', {})
                            use_local_ai = user_override.get(
                                'choice') == 'local_ai'

                            if use_local_ai:
                                # Route to Local AI Agent
                                ProgressStreamer.emit_event(stream_id, {
                                    'type': 'agent_activity',
                                    'agent': 'Document Orchestrator',
                                    'message': 'Routing to Local AI Agent for processing...',
                                    'status': 'progress',
                                    'timestamp': time.time()
                                })
                                time.sleep(0.5)

                                ProgressStreamer.emit_event(stream_id, {
                                    'type': 'agent_activity',
                                    'agent': 'Local AI Agent',
                                    'message': 'Processing document with on-premise Ollama models...',
                                    'status': 'progress',
                                    'timestamp': time.time()
                                })
                                time.sleep(0.5)

                                # Initialize Local AI agent
                                local_ai_agent = LocalAIAgent()

                                # Process with Local AI
                                local_ai_result = local_ai_agent.process_document(
                                    file_path=temp_file_path,
                                    filename=filename,
                                    file_type=file_type,
                                    consent_id=user_override.get(
                                        'consent_id', 'unknown'),
                                    user_id="current_user",
                                    document_metadata=validation_result,
                                    progress_callback=gatekeeper_progress
                                )

                                if local_ai_result.get('success'):
                                    ProgressStreamer.emit_event(stream_id, {
                                        'type': 'agent_activity',
                                        'agent': 'Local AI Agent',
                                        'message': f"✅ Processed {local_ai_result.get('chunks_processed', 0)} chunks with Ollama",
                                        'status': 'complete',
                                        'timestamp': time.time()
                                    })
                                    time.sleep(0.5)

                                    # Emit terminal event for Local AI flow
                                    ProgressStreamer.emit_event(stream_id, {
                                        'type': 'stage_progress',
                                        'stage': 'final',
                                        'message': '✅ Document processed with Local AI and ready for questions',
                                        'progress': 100,
                                        'status': 'complete',
                                        'timestamp': time.time()
                                    })
                                else:
                                    ProgressStreamer.emit_event(stream_id, {
                                        'type': 'agent_activity',
                                        'agent': 'Local AI Agent',
                                        'message': f"❌ Error: {local_ai_result.get('error', 'Unknown error')}",
                                        'status': 'error',
                                        'timestamp': time.time()
                                    })
                                    time.sleep(0.5)

                                    # Emit terminal error event
                                    ProgressStreamer.emit_event(stream_id, {
                                        'type': 'stage_progress',
                                        'stage': 'error',
                                        'message': f"❌ Local AI processing failed: {local_ai_result.get('error', 'Unknown error')}",
                                        'progress': 100,
                                        'status': 'error',
                                        'timestamp': time.time()
                                    })

                            elif storage_type in ['embeddings', 'create_embeddings']:
                                # Standard AI Core processing with detailed progress (v1.0.155)
                                ProgressStreamer.emit_event(stream_id, {
                                    'type': 'agent_activity',
                                    'agent': 'Document Processor',
                                    'message': '📄 Extracting text from document...',
                                    'status': 'progress',
                                    'timestamp': time.time()
                                })
                                time.sleep(0.5)

                                ProgressStreamer.emit_event(stream_id, {
                                    'type': 'agent_activity',
                                    'agent': 'Document Processor',
                                    'message': '🤖 Chunking document into segments...',
                                    'status': 'progress',
                                    'timestamp': time.time()
                                })
                                time.sleep(0.5)

                                ProgressStreamer.emit_event(stream_id, {
                                    'type': 'agent_activity',
                                    'agent': 'Embedding Service',
                                    'message': '🤖 Generating embeddings with AI Core...',
                                    'status': 'progress',
                                    'timestamp': time.time()
                                })
                                time.sleep(0.5)

                                # Import embedding service function
                                from embedding_storer import process_and_store_embeddings

                                try:
                                    # Create temp directory for processing
                                    temp_embedding_dir = tempfile.mkdtemp()
                                    temp_embedding_file = os.path.join(
                                        temp_embedding_dir, filename)

                                    # Copy file to temp directory for processing
                                    shutil.copy(temp_file_path,
                                                temp_embedding_file)

                                    # Process embeddings
                                    process_and_store_embeddings(
                                        directory_path=temp_embedding_dir,
                                        doc_id=doc_id if 'doc_id' in locals() else None
                                    )

                                    ProgressStreamer.emit_event(stream_id, {
                                        'type': 'agent_activity',
                                        'agent': 'Storage Manager',
                                        'message': '💾 Storing embeddings in vector database...',
                                        'status': 'progress',
                                        'timestamp': time.time()
                                    })
                                    time.sleep(0.5)

                                    ProgressStreamer.emit_event(stream_id, {
                                        'type': 'agent_activity',
                                        'agent': 'Storage Manager',
                                        'message': f"✅ Embeddings stored successfully",
                                        'status': 'complete',
                                        'timestamp': time.time()
                                    })
                                    time.sleep(0.5)

                                    # v1.0.154: CRITICAL FIX - Emit terminal event to close stream
                                    # Without this, the stream generator waits forever for a terminal event
                                    ProgressStreamer.emit_event(stream_id, {
                                        'type': 'stage_progress',
                                        'stage': 'final',
                                        'message': '✅ Document processed and ready for questions',
                                        'progress': 100,
                                        'status': 'complete',
                                        'timestamp': time.time()
                                    })

                                    # Clean up temp embedding directory
                                    try:
                                        shutil.rmtree(temp_embedding_dir)
                                    except:
                                        pass

                                except Exception as e:
                                    logger.error(
                                        f"Embedding storage error: {e}", exc_info=True)
                                    ProgressStreamer.emit_event(stream_id, {
                                        'type': 'agent_activity',
                                        'agent': 'System',
                                        'message': f"❌ Processing failed",
                                        'status': 'error',
                                        'timestamp': time.time()
                                    })
                                    time.sleep(0.5)

                                    # Emit terminal error event
                                    ProgressStreamer.emit_event(stream_id, {
                                        'type': 'stage_progress',
                                        'stage': 'error',
                                        'message': f'❌ Error: {str(e)}',
                                        'progress': 100,
                                        'status': 'error',
                                        'timestamp': time.time()
                                    })
                            else:
                                # Session-only storage (no embeddings)
                                # Emit final completion event
                                ProgressStreamer.emit_event(stream_id, {
                                    'type': 'stage_progress',
                                    'stage': 'final',
                                    'message': '✅ Document saved for this session only',
                                    'progress': 100,
                                    'status': 'complete',
                                    'timestamp': time.time()
                                })

                        elif decision == 'REJECTED':
                            # Document was rejected (user chose reject or timeout)
                            ProgressStreamer.emit_event(stream_id, {
                                'type': 'agent_activity',
                                'agent': 'GateKeeper Agent',
                                'message': f'🚫 Decision: Document REJECTED',
                                'status': 'complete',
                                'timestamp': time.time()
                            })
                            time.sleep(0.5)

                            # Emit terminal rejected event
                            ProgressStreamer.emit_event(stream_id, {
                                'type': 'stage_progress',
                                'stage': 'rejected',
                                'message': f'❌ Processing cancelled: {reasoning}',
                                'progress': 100,
                                'status': 'rejected',
                                'timestamp': time.time()
                            })

                        else:
                            # Unknown or error status
                            ProgressStreamer.emit_event(stream_id, {
                                'type': 'agent_activity',
                                'agent': 'GateKeeper Agent',
                                'message': f'⚠️ Decision: {decision}',
                                'status': 'complete',
                                'timestamp': time.time()
                            })
                            time.sleep(0.5)

                            # Emit terminal event with final stage
                            ProgressStreamer.emit_event(stream_id, {
                                'type': 'stage_progress',
                                'stage': 'final',
                                'message': f'⚠️ Processing completed with status: {decision}',
                                'progress': 100,
                                'status': 'complete',
                                'timestamp': time.time()
                            })

                    except Exception as e:
                        logger.error(
                            f"Error processing file: {e}", exc_info=True)
                        # Emit terminal error event
                        ProgressStreamer.emit_event(stream_id, {
                            'type': 'stage_progress',
                            'stage': 'error',
                            'message': f'❌ Error: {str(e)}',
                            'progress': 100,
                            'status': 'error',
                            'timestamp': time.time()
                        })

                    finally:
                        # v1.0.150: CRITICAL - Always release resources in finally block
                        # Clean up temp file
                        if temp_file_path:
                            try:
                                os.remove(temp_file_path)
                                logger.info("✓ Temporary file cleaned up")
                            except Exception as e:
                                logger.warning(
                                    f"Could not remove temp file: {e}")

                        # CRITICAL: Release database connection
                        if db_connection:
                            try:
                                from db_connection import release_db_connection
                                release_db_connection(db_connection)
                                logger.info(
                                    "✓ Database connection released in upload finally block")
                            except Exception as e:
                                logger.error(
                                    f"ERROR releasing connection: {e}", exc_info=True)

                        logger.info(
                            "✓ Upload processing thread cleanup complete")

                # Start processing thread
                thread = threading.Thread(target=process_file, daemon=True)
                thread.start()

                # Use the ProgressStreamer's generator
                for event_line in ProgressStreamer.get_stream_generator(stream_id):
                    yield event_line

                logger.info("✓ Stream complete")

            except Exception as e:
                logger.error(f"Stream error: {e}", exc_info=True)
                import json
                error_event = {
                    'type': 'agent_message',
                    'agent': 'System',
                    'message': f'❌ Stream error: {str(e)}',
                    'stage': 'error',
                    'timestamp': time.time()
                }
                yield f"data: {json.dumps(error_event)}\n\n"
            finally:
                # Clean up stream
                ProgressStreamer.close_stream(stream_id)

        # Return streaming response with Server-Sent Events format
        return Response(
            stream_with_context(generate()),
            mimetype='text/event-stream',
            headers={
                'Cache-Control': 'no-cache, no-transform',
                'X-Accel-Buffering': 'no',
                'Connection': 'keep-alive',
                'Content-Encoding': 'identity'
            }
        )

    except Exception as e:
        logger.error(f"Upload endpoint error: {e}", exc_info=True)
        return jsonify({'error': str(e)}), 500


@api_proxy_bp.route('/consent/respond', methods=['POST', 'OPTIONS'])
def consent_respond():
    """
    Handle user consent responses - non-blocking with stream notification.
    v1.0.116: Receives stream_id and queues event to notify waiting upload stream.
    v1.0.119: Updates database immediately so next validation sees the consent.
    v1.0.123: Added OPTIONS method to handle CORS preflight requests.
    """
    # Handle CORS preflight
    if request.method == 'OPTIONS':
        response = jsonify({'status': 'ok'})
        response.headers['Access-Control-Allow-Origin'] = '*'
        response.headers['Access-Control-Allow-Methods'] = 'POST, OPTIONS'
        response.headers['Access-Control-Allow-Headers'] = 'Content-Type, Authorization'
        return response, 200

    try:
        data = request.get_json()
        consent_id = data.get('consent_id')
        user_choice = data.get('user_choice')
        user_reason = data.get('user_reason', '')
        stream_id = data.get('stream_id')

        if not consent_id or not user_choice:
            return jsonify({'error': 'Missing consent_id or user_choice'}), 400

        logger.info(
            f"📝 Consent response received: {consent_id} -> {user_choice}, stream={stream_id}")

        # v1.0.119: Update consent in database immediately
        from db_connection import get_db_connection
        from agents.consent_manager import ConsentManager

        try:
            db_connection = get_db_connection()
            consent_mgr = ConsentManager(db_connection)

            # Record user's response in database
            consent_mgr.record_user_response(
                consent_id=consent_id,
                user_choice=user_choice,
                user_reason=user_reason
            )

            db_connection.close()
            logger.info(f"✓ Consent recorded in database: {consent_id}")

        except Exception as db_error:
            logger.error(f"Failed to record consent in DB: {db_error}")
            # Continue - don't block the response

        # v1.0.116: If stream_id provided, notify the waiting stream immediately
        if stream_id:
            try:
                ProgressStreamer.emit_event(stream_id, {
                    'type': 'user_consent_received',
                    'consent_id': consent_id,
                    'user_choice': user_choice,
                    'timestamp': time.time()
                })
                logger.info(f"✓ Consent event queued for stream: {stream_id}")
            except Exception as stream_error:
                logger.error(f"Failed to queue consent event: {stream_error}")
                # Don't fail the request if stream notification fails
        else:
            logger.warning(
                "⚠️ No stream_id provided - consent won't be immediately detected")

        # Return immediately
        return jsonify({
            'status': 'accepted',
            'message': 'Consent recorded'
        }), 202

    except Exception as e:
        logger.error(f"Consent response error: {e}", exc_info=True)
        return jsonify({'error': str(e)}), 500


@api_proxy_bp.route('/agents/list', methods=['GET'])
def list_agents_proxy():
    """
    Proxy endpoint for agent directory.
    Routes to internal registry.
    """
    try:
        capability = request.args.get('capability')
        agents = _registry.list_agents(capability=capability)
        registry_info = _registry.get_registry_info()

        return jsonify({
            'status': 'success',
            'agents': agents,
            'registry_info': registry_info
        }), 200

    except Exception as e:
        logger.error(f"Error listing agents: {e}", exc_info=True)
        return jsonify({
            'status': 'error',
            'error': str(e),
            'agents': [],
            'registry_info': {
                'total_agents': 0,
                'active_agents': 0,
                'total_capabilities': 0
            }
        }), 500


@api_proxy_bp.route('/agents/health', methods=['GET'])
def get_agents_health_proxy():
    """
    Proxy endpoint for agent health metrics.
    Routes to internal registry.
    """
    try:
        registry_info = _registry.get_registry_info()
        agents = _registry.list_agents()

        # Build health metrics
        health_data = {
            'total_agents': registry_info['total_agents'],
            'active_agents': registry_info['active_agents'],
            'unhealthy_agents': registry_info.get('unhealthy_agents', 0),
            'total_capabilities': registry_info['total_capabilities'],
            'agents': []
        }

        # Add individual agent health
        for agent_data in agents:
            agent_card = agent_data.get('agentCard', {})
            health_data['agents'].append({
                'id': agent_card.get('id', 'unknown'),
                'name': agent_card.get('name', 'Unknown'),
                'status': 'active',  # Default to active
                'capabilities': len(agent_card.get('capabilities', []))
            })

        return jsonify(health_data), 200

    except Exception as e:
        logger.error(f"Error getting agent health: {e}", exc_info=True)
        return jsonify({
            'status': 'error',
            'error': str(e),
            'total_agents': 0,
            'active_agents': 0,
            'unhealthy_agents': 0,
            'total_capabilities': 0,
            'agents': []
        }), 500


def register_api_proxy_routes(app):
    """Register API proxy routes with Flask app"""
    global consent_manager

    try:
        # Initialize consent manager from app context
        if hasattr(app, 'consent_manager'):
            consent_manager = app.consent_manager
            logger.info("✓ Consent manager initialized from app context")
        else:
            logger.warning("⚠ App does not have consent_manager attribute")
    except Exception as e:
        logger.error(f"Failed to initialize consent manager: {e}")

    # Register blueprint
    app.register_blueprint(api_proxy_bp, url_prefix='/api')
    logger.info("API proxy routes registered successfully")
