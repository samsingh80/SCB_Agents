import os
# pickle import removed - not needed
import time
import logging
from logging.handlers import RotatingFileHandler
import uuid
import json
import requests
import traceback
from flask import Flask, request, jsonify, Response, url_for, send_from_directory
from flask_cors import CORS
from dotenv import load_dotenv
load_dotenv()

from hdbcli import dbapi  # SAP HANA client library
from env_config import DEF_SCHEMA
from db_connection import get_db_connection, load_vector_stores
from query_processor import process_query
from embedding_storer import process_and_store_embeddings
from api_client import download_embedding_files, update_completed_files, get_file_mappings, update_file_status, extract_period, extract_bank_code
from destination_srv import get_destination_service_credentials, generate_token, fetch_destination_details,extract_hana_credentials,extract_aicore_credentials
from xsuaa_srv import get_xsuaa_credentials, verify_jwt_token, require_auth
from fastapi import HTTPException  # Ensure HTTPException is imported for error handling
import shutil
import atexit
import threading
from math import ceil
import pandas as pd
from urllib.parse import urljoin, quote
from datetime import datetime, timezone
from llm_client import enable_excel_prompt_mode, reset_excel_prompt_mode

from content_scanner_orchestrator import SimpleDocumentProcessor, cleanup_processing_files
from Dublin_Core.metadata_fetch import get_metadata_by_filename
from hana_blob_manager import blob_manager

# Agent system imports
from agents.document_orchestrator import DocumentProcessingOrchestrator
from agents.table_initializer import initialize_agent_tables, initialize_vector_tables
from gen_ai_hub.proxy.langchain.init_models import init_embedding_model
from gen_ai_hub.proxy import GenAIHubProxyClient
from agent_system import AgentTools, process_query_with_agents  # Import at module level to preserve session_storage


# Initialize Flask app
app = Flask(__name__)


# Define improved error handling system
class ErrorCategory:
    """Enum-like class to categorize errors for frontend interpretation"""
    INPUT_VALIDATION = "input_validation"
    SECURITY = "security"
    FILE_NOT_FOUND = "file_not_found"
    FILE_ACCESS = "file_access"
    FILE_FORMAT = "file_format"
    RATE_LIMIT = "rate_limit"
    DATABASE = "database"
    PROCESSING = "processing"
    INTERNAL = "internal"
    METHOD_NOT_ALLOWED = "method_not_allowed"

class AppError(Exception):
    """Enhanced application error with standardized structure"""
    def __init__(self, error_type, message, user_friendly=True, status_code=400, details=None):
        super().__init__(message)
        self.error_type = error_type
        self.user_friendly = user_friendly
        self.status_code = status_code
        self.details = details or {}
    
    def to_dict(self):
        """Convert error to standardized dictionary format"""
        error_dict = {
            "error": True,
            "error_type": self.error_type,
            "message": str(self) if self.user_friendly else "An unexpected error occurred. Please try again later.",
            "status_code": self.status_code
        }
        if self.details and self.user_friendly:
            error_dict["details"] = self.details
        return error_dict

# Set up logger
logger = logging.getLogger('EarningsAnalysis')
logger.setLevel(logging.INFO)

#CORS(app)
logger.info('CORS Disabled')


# Set directories
LOCALPATH = os.getenv('LOCALPATH', os.getcwd())
documents_dir = os.path.join(LOCALPATH, "Documents")
logger.info(f"Document Directory: {documents_dir}")
images_dir = os.path.join(LOCALPATH, "Images")
logger.info(f"Image Library: {images_dir}")
logs_dir = os.path.join(LOCALPATH, "logs")
logger.info(f"Log Directory: {logs_dir}")
chat_document_dir = os.path.join(LOCALPATH, "ChatDocuments")
logger.info(f"Chat Documents Dir: {chat_document_dir}")
# output_dir = os.path.join(LOCALPATH, "outputs")
# logger.info(f"Output folder: {output_dir}")

os.makedirs(documents_dir, exist_ok=True)
os.makedirs(images_dir, exist_ok=True)
os.makedirs(logs_dir, exist_ok=True)
os.makedirs(chat_document_dir, exist_ok=True)
# os.makedirs(output_dir, exist_ok=True)


# Cleanup function to remove file after program exits
def cleanup_directories():
    for dir_path in [documents_dir, logs_dir]:
        if os.path.exists(dir_path):
            try:
                for filename in os.listdir(dir_path):
                    file_path = os.path.join(dir_path, filename)
                    if os.path.isfile(file_path):
                        os.remove(file_path)
                        logger.info(f"Deleted file: {file_path}")
            except Exception as e:
                logger.error(f"No File to clean up files in {dir_path}: {e}")


# Configure logging with rotation
log_file_path = os.path.join(logs_dir, "earnings_analysis.log")
handler = RotatingFileHandler(log_file_path, maxBytes=50 * 1024 * 1024, backupCount=5)
formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
handler.setFormatter(formatter)
logger.addHandler(handler)

# ---------------------------- XSUAA Authentication Setup ----------------------------
"""
XSUAA authentication is enforced on protected endpoints using the @require_auth decorator.
- The XSUAA credentials are loaded from VCAP_SERVICES and stored in the Flask app context as 'uaa_xsuaa_credentials'.
- The decorator (from xsuaa_srv.py) checks for a Bearer token in the Authorization header and validates it using the credentials.
- If the token is missing, invalid, or lacks the required scope, a 401/403 error is returned.
- Example usage:
    @app.route('/api/chat', methods=['POST'])
    @require_auth
    def chat():
        ...
"""

vcap_services = os.environ.get("VCAP_SERVICES")

uaa_xsuaa_credentials = get_xsuaa_credentials(vcap_services)
logger.info(f"XSUAA Credentials: {uaa_xsuaa_credentials}")
# Store credentials in Flask app context for decorator access
app.uaa_xsuaa_credentials = uaa_xsuaa_credentials

#----------------------------LOAD CF VCAP_SERVICES Variables -----------------------------
# Log start of credential retrieval
logger.info ("***server.py -> GET HANA AND AIC CREDENTIALS FROM DESTINATION SERVICES***")
# # Load VCAP_SERVICES from environment
# vcap_services = os.environ.get("VCAP_SERVICES")
# Extract destination service credentials
destination_service_credentials = get_destination_service_credentials(vcap_services)
logger.info(f"Destination Service Credentials: {destination_service_credentials}")
# Generate OAuth token for destination service
try:
    oauth_token = generate_token(
        uri=destination_service_credentials['dest_auth_url'] + "/oauth/token",
        client_id=destination_service_credentials['clientid'],
        client_secret=destination_service_credentials['clientsecret']
    )
except requests.exceptions.HTTPError as e:
    # Handle HTTP 500 error for invalid client secret
    if e.response is not None and e.response.status_code == 500:
        raise Exception("HTTP 500: Check if the client secret is correct.") from e
    else:
        raise
#-------------------------------- READ HANA DB Configuration -------------------------------------
# Use direct HANA service binding from VCAP_SERVICES (not destination service)
HANA_CONN = GV_HANA_CREDENTIALS = None

def initialize_hana_connection():
    """Initialize HANA DB connection using service binding from VCAP_SERVICES"""
    global HANA_CONN, GV_HANA_CREDENTIALS

    try:
        # Get HANA credentials directly from VCAP_SERVICES service binding
        from destination_srv import get_hana_service_credentials

        GV_HANA_CREDENTIALS = get_hana_service_credentials(vcap_services)

        if not GV_HANA_CREDENTIALS:
            logger.error("Failed to get HANA credentials from VCAP_SERVICES")
            return False

        logger.info(f"HANA Credentials loaded from service binding: host={GV_HANA_CREDENTIALS.get('address')}")

        # Connect to HANA
        HANA_CONN = dbapi.connect(
            address=GV_HANA_CREDENTIALS['address'],
            port=int(GV_HANA_CREDENTIALS['port']),
            user=GV_HANA_CREDENTIALS['user'],
            password=GV_HANA_CREDENTIALS['password'],
            encrypt=True,
            sslValidateCertificate=False
        )

        logger.info("✅ Successfully connected to HANA database")
        return True

    except Exception as e:
        logger.error(f"❌ Error initializing HANA connection: {str(e)}")
        return False

# Initialize the HANA connection
logger.info("Initializing HANA connection from service binding...")
hana_connected = initialize_hana_connection()


def store_metadata_in_hana(filename, file_path, file_type, upload_time):
    """Store file metadata in HANA database"""
    try:
        if not HANA_CONN:
            logger.warning("HANA connection not initialized, skipping metadata storage")
            return False

        cursor = HANA_CONN.cursor()
        cursor.execute(f"SET SCHEMA {DEF_SCHEMA}")
        logger.info("Schema set to {DEF_SCHEMA}")

        query = """
            INSERT INTO "FILE_METADATA" (filename, file_path, file_type, upload_time)
            VALUES (?, ?, ?, ?)
        """
        cursor.execute(query, (filename, file_path, file_type, upload_time))
        HANA_CONN.commit()
        logger.info(f"Stored metadata for {filename} in HANA database")
        cursor.close()
        return True
    except Exception as e:
        logger.info(f"Error storing metadata in HANA: {str(e)}")
        return False

#-------------------------------- READ AIC Configuration -------------------------------------

# # Global variables for AIC credentials
AIC_CREDENTIALS = None

def initialize_aic_credentials():
    """Initialize AIC credentials from Destination Service"""
    global GV_AIC_CREDENTIALS

    try:
        # Get AI Core credentials from Destination Service (same pattern as scripts/embedding_storer.py)
        from destination_srv import get_destination_service_credentials, generate_token, fetch_destination_details, extract_aicore_credentials
        import requests

        # Get destination service credentials
        destination_service_credentials = get_destination_service_credentials(vcap_services)

        if not destination_service_credentials:
            logger.error("Failed to get destination service credentials")
            return False

        # Generate OAuth token for destination service
        try:
            oauth_token = generate_token(
                uri=destination_service_credentials['dest_auth_url'] + "/oauth/token",
                client_id=destination_service_credentials['clientid'],
                client_secret=destination_service_credentials['clientsecret']
            )
        except requests.exceptions.HTTPError as e:
            if e.response is not None and e.response.status_code == 500:
                raise Exception("HTTP 500: Check if the client secret is correct.") from e
            else:
                raise

        # Fetch AI Core details from destination named "EARNINGS_AIC"
        dest_AIC = "EARNINGS_AIC"
        aicore_details = fetch_destination_details(
            destination_service_credentials['dest_base_url'],
            dest_AIC,
            oauth_token
        )

        # Extract AI Core credentials from destination
        GV_AIC_CREDENTIALS = extract_aicore_credentials(aicore_details)

        if not GV_AIC_CREDENTIALS:
            logger.error("Failed to extract AI Core credentials from destination EARNINGS_AIC")
            return False

        logger.info(f"AI Core Credentials loaded from Destination Service: base_url={GV_AIC_CREDENTIALS.get('aic_base_url')}")
        logger.info(f"Global AIC Credentials: {GV_AIC_CREDENTIALS}")

        return True

    except Exception as e:
        logger.error(f"Error initializing AIC credentials from Destination Service: {str(e)}")
        return False

# Initialize the AIC Credentials
initialize_aic_credentials()

# ### EOC: SRIRAM ROKKAM 23.05.2025###

# Load vector stores
logger.info("Loading vector stores")
transcript_store, non_transcript_store, excel_non_transcript_store = load_vector_stores(AIC_CREDENTIALS=GV_AIC_CREDENTIALS)
if transcript_store is None or non_transcript_store is None:
    logger.info("Failed to load required vector stores (transcript or non-transcript)")
    transcript_store = non_transcript_store = None
if excel_non_transcript_store is None:
    logger.warning("Failed to load excel_non_transcript_store; proceeding without Excel support")
else:
    logger.info("All vector stores loaded successfully")

# Initialize Agent System
logger.info("=" * 60)
logger.info("Initializing Agent System")
logger.info("=" * 60)

# Initialize agent tables in HANA
if HANA_CONN:
    logger.info("Creating agent tables if they don't exist...")
    try:
        initialize_agent_tables(HANA_CONN)
        logger.info("✓ Agent tables initialized")
    except Exception as e:
        logger.error(f"Failed to initialize agent tables: {str(e)}")

    # Initialize vector embedding tables
    logger.info("Creating vector embedding tables if they don't exist...")
    try:
        initialize_vector_tables(HANA_CONN)
        logger.info("✓ Vector embedding tables initialized")
    except Exception as e:
        logger.error(f"Failed to initialize vector tables: {str(e)}")
else:
    logger.warning("No HANA connection - agent tables not initialized")

# Initialize embedding model for agents
document_orchestrator = None
try:
    if not GV_AIC_CREDENTIALS:
        raise ValueError("AI Core credentials not available")

    logger.info("Initializing embedding model for agent system...")
    logger.info(f"Using AI Core base URL: {GV_AIC_CREDENTIALS.get('aic_base_url')}")

    # Create GenAIHubProxyClient with AI Core credentials
    proxy_client = GenAIHubProxyClient(
        base_url=GV_AIC_CREDENTIALS['aic_base_url'],
        auth_url=GV_AIC_CREDENTIALS['aic_auth_url'],
        client_id=GV_AIC_CREDENTIALS['clientid'],
        client_secret=GV_AIC_CREDENTIALS['clientsecret'],
        resource_group=GV_AIC_CREDENTIALS['resource_group']
    )

    # Initialize embedding model with proxy client
    from env_config import EMBEDDING_MODEL
    embedding_model = init_embedding_model(model_name=EMBEDDING_MODEL, proxy_client=proxy_client)
    logger.info("✓ Embedding model initialized")

    # Initialize document processing orchestrator
    logger.info("Initializing document processing orchestrator...")
    document_orchestrator = DocumentProcessingOrchestrator(
        db_connection=HANA_CONN,
        embedding_model=embedding_model,
        blob_manager=blob_manager,
        dublin_core_validator=None  # Can add Dublin Core validator later if needed
    )
    logger.info("✓ Document processing orchestrator initialized")
    logger.info("=" * 60)
    logger.info("✅ Agent System Ready!")
    logger.info("=" * 60)

except Exception as e:
    logger.error(f"Failed to initialize agent system: {str(e)}")
    logger.warning("Agent-based processing will be disabled")
    document_orchestrator = None

# Configuration
ALLOWED_EXTENSIONS = {'.pdf', '.txt', '.docx', '.doc', '.xlsx', '.jpg', '.png', '.jpeg'}
IMAGE_EXTENSIONS = {'.jpg', '.png', '.jpeg'}
MAX_FILE_SIZE = 20 * 1024 * 1024  # 20MB
UPLOAD_LIMIT = 30
upload_counts = {}

def allowed_file(filename):
    """Check if a file has an allowed extension"""
    return os.path.splitext(filename)[1].lower() in ALLOWED_EXTENSIONS

# Log all incoming requests
@app.before_request
def log_request_info():
    logger.info(f"Incoming request: {request.method} {request.url} from {request.remote_addr}")

# Enhanced error handlers
@app.errorhandler(AppError)
def handle_app_error(error):
    """Global error handler for AppError exceptions"""
    logger.info(f"Handling AppError: [{error.error_type}] {str(error)}")
    response = jsonify(error.to_dict())
    response.status_code = error.status_code
    return response

@app.errorhandler(404)
def not_found_error(error):
    logger.warning(f"Route not found: {request.path}")
    return jsonify({
        "error": True,
        "error_type": ErrorCategory.FILE_NOT_FOUND,
        "message": "The requested resource was not found.",
        "status_code": 404
    }), 404

@app.errorhandler(500)
def internal_server_error(error):
    logger.error(f"Internal server error: {str(error)}")
    return jsonify({
        "error": True,
        "error_type": ErrorCategory.INTERNAL,
        "message": "An internal server error occurred. Please try again later.",
        "status_code": 500
    }), 500

@app.errorhandler(429)
def rate_limit_error(error):
    logger.warning(f"Rate limit exceeded: {request.remote_addr}")
    return jsonify({
        "error": True,
        "error_type": ErrorCategory.RATE_LIMIT,
        "message": "Rate limit exceeded. Please slow down your requests.",
        "status_code": 429
    }), 429

@app.errorhandler(405)
def method_not_allowed_error(error):
    logger.warning(f"Method not allowed: {request.method} on {request.path}")
    endpoint = app.url_map._rules_by_endpoint.get(request.endpoint, [{}])[0]
    allowed_methods = endpoint.get('methods', [])
    return jsonify({
        "error": True,
        "error_type": ErrorCategory.METHOD_NOT_ALLOWED,
        "message": f"Method {request.method} not allowed for {request.path}.",
        "status_code": 405,
        "details": {"allowed_methods": allowed_methods}
    }), 405

@app.route('/api/health_check', methods=['GET'])
def health_check():
    """Simple health check endpoint"""
    logger.info("Health check accessed")
    status_info = {
        "status": "Server is running",
        "aic_credentials_loaded": GV_AIC_CREDENTIALS is not None,
        "hana_connected": HANA_CONN is not None
    }
    return jsonify(status_info), 200

@app.route('/api/status', methods=['GET'])
def get_status():
    """Get detailed status information"""
    status = {
        "server_status": "running",
        "vector_stores": {
            "transcript_store": transcript_store is not None,
            "non_transcript_store": non_transcript_store is not None,
            "excel_non_transcript_store": excel_non_transcript_store is not None
        },
        "aic_configuration": {
            "credentials_loaded": GV_AIC_CREDENTIALS is not None,
            "base_url_configured": GV_AIC_CREDENTIALS['aic_base_url'] is not None,
            "auth_url_configured": GV_AIC_CREDENTIALS['aic_auth_url'] is not None
        },
        "hana_configuration": {
            "connected": HANA_CONN is not None,
            "credentials_loaded": GV_HANA_CREDENTIALS is not None,
           # "schema_configured": GV_HANA_CREDENTIALS['schema'] is not None
        }
    }
    return jsonify(status), 200



@app.route('/api/chat', methods=['POST', 'GET', 'HEAD'])
@require_auth
def chat():
    """Process chat queries and return responses"""
    logger.info("Chat endpoint accessed")
    try:
        data = request.get_json()
        logger.info(f"Received data: {data}")
        if not data or 'message' not in data:
            logger.warning("Missing 'message' in request")
            return jsonify({"error": "Missing 'message' in request body"}), 400

        user_input = data.get('message', '')
        result = process_query(
            user_input,
            transcript_store=transcript_store,
            non_transcript_store=non_transcript_store,
            excel_non_transcript_store=excel_non_transcript_store if excel_non_transcript_store is not None else None
        )
        return jsonify({"result": result}), 200
    except Exception as e:
        logger.info(f"Error in chat endpoint: {str(e)}")
        return jsonify({"error": f"Error processing query: {str(e)}"}), 500

@app.route('/api/chat/agentic', methods=['POST'])
@require_auth
def chat_agentic():
    """
    Process chat queries using the multi-agent system.

    This is the NEW agentic endpoint that uses LangGraph-based agents
    for autonomous decision-making and collaboration.
    """
    logger.info("Agentic chat endpoint accessed")
    try:
        data = request.get_json()
        logger.info(f"Received data: {data}")
        if not data or 'message' not in data:
            logger.warning("Missing 'message' in request")
            return jsonify({"error": "Missing 'message' in request body"}), 400

        user_input = data.get('message', '')
        session_id = data.get('session_id', 'default')  # Get session ID from request

        logger.info(f"Processing query with session_id: {session_id}")

        # Use the agent system (imported at top of file)
        result = process_query_with_agents(
            user_input,
            transcript_store=transcript_store,
            non_transcript_store=non_transcript_store,
            excel_non_transcript_store=excel_non_transcript_store if excel_non_transcript_store is not None else None,
            session_id=session_id  # Pass session ID to agent system
        )

        # Check if result contains a document promotion request (NEW - Phase 3 & 4)
        try:
            result_text = result.get("result", "")
            # Try to parse as JSON to detect promotion requests
            if result_text.startswith("{") and "document_promotion" in result_text:
                promotion_data = json.loads(result_text)
                if promotion_data.get("type") == "document_promotion":
                    # Execute the promotion
                    logger.info(f"Detected document promotion request: {promotion_data}")

                    promotion_result = promote_session_document_internal(
                        session_id=promotion_data["session_id"],
                        filename=promotion_data["filename"],
                        action=promotion_data["action"],
                        user_id=request.environ.get('security_context', {}).get('user_id', 'anonymous')
                    )

                    if promotion_result["success"]:
                        # Return success message with metadata
                        result["result"] = (
                            f"<div style='background: linear-gradient(135deg, #4CAF50 0%, #45a049 100%); "
                            f"padding: 20px; border-radius: 10px; color: white; margin: 10px 0;'>"
                            f"<p style='margin: 0 0 10px 0;'><strong>✓ Document Saved Successfully</strong></p>"
                            f"<p style='margin: 5px 0;'>File: <strong>{promotion_data['filename']}</strong></p>"
                            f"<p style='margin: 5px 0;'>Storage: <strong>{'Permanent with embeddings' if promotion_data['action'] == 'save_with_embeddings' else 'Permanent (no embeddings)'}</strong></p>"
                            f"<p style='margin: 5px 0;'>Document ID: <strong>{promotion_result['doc_id']}</strong></p>"
                            f"</div>"
                        )
                        result["metadata"]["promotion_status"] = "success"
                        result["metadata"]["doc_id"] = promotion_result["doc_id"]
                    else:
                        # Return error message
                        result["result"] = (
                            f"<div style='background: #f44336; padding: 20px; border-radius: 10px; color: white; margin: 10px 0;'>"
                            f"<p style='margin: 0;'><strong>✗ Failed to save document:</strong> {promotion_result.get('error', 'Unknown error')}</p>"
                            f"</div>"
                        )
                        result["metadata"]["promotion_status"] = "failed"
                        result["metadata"]["error"] = promotion_result.get("error")

        except (json.JSONDecodeError, KeyError, TypeError):
            # Not a promotion request, continue normally
            pass

        # Return both result and metadata
        return jsonify(result), 200

    except Exception as e:
        logger.error(f"Error in agentic chat endpoint: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({
            "error": f"Error processing query: {str(e)}",
            "metadata": {"error": str(e)}
        }), 500


def promote_session_document_internal(session_id: str, filename: str, action: str, user_id: str = 'anonymous') -> dict:
    """
    Internal helper function to promote a session document to permanent storage.

    Args:
        session_id: Session identifier
        filename: Filename to promote
        action: "save_only" or "save_with_embeddings"
        user_id: User identifier

    Returns:
        Dict with success status and metadata
    """
    try:
        # Retrieve document from session storage (AgentTools imported at top of file)
        session_docs = AgentTools.get_session_documents(session_id)
        if not session_docs:
            return {
                "success": False,
                "error": f"No session documents found for session {session_id}"
            }

        # Find the document by filename
        doc_to_promote = None
        for doc in session_docs:
            if doc.metadata.get("filename") == filename:
                doc_to_promote = doc
                break

        if not doc_to_promote:
            return {
                "success": False,
                "error": f"Document '{filename}' not found in session {session_id}"
            }

        logger.info(f"Found document to promote: {filename}, action: {action}")

        # Get original file bytes from metadata
        file_content_bytes = doc_to_promote.metadata.get('file_content_bytes')
        file_type = doc_to_promote.metadata.get('file_type', 'txt')
        file_size = doc_to_promote.metadata.get('file_size', 0)

        if not file_content_bytes:
            return {
                "success": False,
                "error": "Original file content not available in session. Please re-upload the document."
            }

        # Check for duplicates
        import hashlib
        content_hash = hashlib.md5(file_content_bytes).hexdigest()
        duplicate_doc_id = blob_manager.check_duplicate(content_hash, user_id)

        if duplicate_doc_id:
            logger.info(f"Document '{filename}' already exists in HANA with doc_id={duplicate_doc_id}")
            return {
                "success": False,
                "exists": True,
                "message": f"Document '{filename}' has already been saved to permanent storage.",
                "doc_id": duplicate_doc_id
            }

        # Save file to HANA BLOB storage FIRST (single source of truth for doc_id)
        doc_id = blob_manager.save_file_to_hana(
            file_content=file_content_bytes,
            filename=filename,
            file_type=file_type,
            user_id=user_id
        )
        logger.info(f"✓ Document saved to HANA BLOB: doc_id={doc_id} (promoted from session {session_id})")

        # Handle embedding creation if requested
        embeddings_created = False
        if action == 'save_with_embeddings':
            logger.info(f"Creating embeddings for document: {filename} (doc_id={doc_id})")

            try:
                # Create embeddings for the saved document WITHOUT calling process_uploaded_document
                # to avoid creating a duplicate entry
                if document_orchestrator:
                    # Retrieve file as temp file
                    temp_file_path = blob_manager.create_temp_file(doc_id)

                    if temp_file_path:
                        logger.info(f"Retrieved document as temp file: {temp_file_path}")

                        # Call embedding creation using embedding_storer
                        from embedding_storer import process_and_store_embeddings
                        import tempfile
                        import os as os_module

                        # Create temp directory with the file
                        temp_dir = tempfile.mkdtemp()
                        temp_filename = os_module.path.join(temp_dir, filename)

                        # Copy temp file to new location with original filename
                        import shutil
                        shutil.copy(temp_file_path, temp_filename)

                        # Process embeddings
                        try:
                            logger.info(f"Calling process_and_store_embeddings for {filename} (promotion)")
                            logger.info(f"  temp_dir: {temp_dir}")
                            logger.info(f"  Files in temp_dir: {os.listdir(temp_dir)}")
                            logger.info(f"  force_overwrite_files: {filename}")
                            logger.info(f"  doc_id: {doc_id}")

                            process_and_store_embeddings(
                                directory_path=temp_dir,
                                force_overwrite_files={filename},
                                doc_id=doc_id
                            )

                            # Verify embeddings were actually created by checking the database
                            from embedding_storer import get_existing_file_info_from_db
                            existing_embeddings = get_existing_file_info_from_db()

                            if filename in existing_embeddings:
                                embeddings_created = True
                                logger.info(f"✓ Embeddings creation confirmed for {filename}")

                                # Update document status in database
                                blob_manager.update_document_status(doc_id, "complete")
                                logger.info(f"✓ Document status updated to 'complete'")

                                # Reload vector stores to include new embeddings
                                global transcript_store, non_transcript_store, excel_non_transcript_store
                                logger.info("Reloading vector stores to include new embeddings...")
                                transcript_store, non_transcript_store, excel_non_transcript_store = load_vector_stores(AIC_CREDENTIALS=GV_AIC_CREDENTIALS)
                                logger.info("✓ Vector stores reloaded")
                            else:
                                logger.warning(f"⚠ Embeddings not found in database after processing for {filename}")
                                # embeddings_created stays False

                        finally:
                            # Cleanup temp directory
                            shutil.rmtree(temp_dir, ignore_errors=True)
                            logger.info(f"Cleaned up temp directory: {temp_dir}")

                    else:
                        logger.error(f"Failed to retrieve document from BLOB storage")
                else:
                    logger.warning("Document orchestrator not available, skipping embeddings")

            except Exception as e:
                logger.error(f"Error creating embeddings: {str(e)}")
                import traceback
                traceback.print_exc()
                # Document is saved but embeddings failed - keep status as "uploaded"

        return {
            "success": True,
            "message": f"Document '{filename}' promoted to permanent storage" +
                      (" with embeddings" if embeddings_created else " (without embeddings)"),
            "doc_id": doc_id,
            "filename": filename,
            "storage_type": "permanent",
            "embeddings_created": embeddings_created,
            "action_performed": action
        }

    except Exception as e:
        logger.error(f"Error in promote_session_document_internal: {str(e)}")
        import traceback
        traceback.print_exc()
        return {
            "success": False,
            "error": str(e)
        }


@app.route('/api/promote-session-document', methods=['POST'])
@require_auth
def promote_session_document():
    """
    Promote a session-only document to permanent storage in HANA.

    This endpoint handles the document promotion workflow by calling the internal helper.

    Request body:
        {
            "session_id": "session-uuid",
            "filename": "document.pdf",
            "action": "save_only" | "save_with_embeddings"
        }

    Returns:
        Success/error response with document metadata
    """
    logger.info("Document promotion endpoint accessed")
    try:
        data = request.get_json()
        logger.info(f"Received promotion request: {data}")

        if not data:
            return jsonify({"error": "Missing request body"}), 400

        session_id = data.get('session_id')
        filename = data.get('filename')
        action = data.get('action', 'save_only')  # Default to save_only

        if not session_id or not filename:
            return jsonify({
                "error": "Missing required fields: session_id and filename"
            }), 400

        # Get user ID from auth token
        user_id = request.environ.get('security_context', {}).get('user_id', 'anonymous')

        # Use internal helper to perform the promotion
        result = promote_session_document_internal(session_id, filename, action, user_id)

        # Return appropriate response
        if result["success"]:
            return jsonify(result), 200
        elif result.get("exists"):
            return jsonify(result), 200  # Duplicate exists, but not an error
        else:
            return jsonify(result), 500

    except Exception as e:
        logger.error(f"Error promoting session document: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({
            "error": f"Failed to promote document: {str(e)}",
            "details": str(e)
        }), 500


@app.route('/api/metadata-retreival', methods=['POST'])
@require_auth
def get_metadata():
    """API endpoint to retrieve metadata for a given filename."""
    try:
        filename = request.args.get('filename')
        
        if not filename:
            return jsonify({'error': 'Missing required parameter: filename'}), 400
        
        # Use the same function as in upload API
        metadata = get_metadata_by_filename(filename)
        
        if metadata:
            return jsonify({
                'status': 'success',
                'filename': filename,
                'metadata': metadata
            }), 200
        else:
            return jsonify({
                'status': 'success',
                'filename': filename,
                'metadata': None,
                'message': f'No metadata found for {filename}'
            }), 200
        
    except Exception as e:
        logger.error(f"Error retrieving metadata for {filename}: {str(e)}")
        return jsonify({
            'error': str(e),
            'status': 'error'
        }), 500

@app.route('/api/documents', methods=['GET'])
@require_auth
def list_documents():
    """
    List uploaded documents from HANA.

    Query parameters:
    - status: Filter by status (uploaded, processing, complete, error)
    - limit: Maximum number of documents to return (default: 100)

    Returns:
        List of documents with metadata
    """
    try:
        # Get query parameters
        status = request.args.get('status', None)
        limit = int(request.args.get('limit', 100))

        # Get user ID from auth token
        user_id = request.environ.get('security_context', {}).get('user_id', None)

        # List documents from HANA
        documents = blob_manager.list_documents(
            user_id=user_id,
            status=status,
            limit=limit
        )

        logger.info(f"Listed {len(documents)} documents for user {user_id}")

        return jsonify({
            "success": True,
            "count": len(documents),
            "documents": documents
        }), 200

    except Exception as e:
        logger.error(f"Error listing documents: {str(e)}")
        raise AppError(
            ErrorCategory.INTERNAL,
            "Failed to retrieve document list",
            status_code=500
        )

@app.route('/api/documents/<doc_id>', methods=['GET'])
@require_auth
def get_document_info(doc_id):
    """
    Get information about a specific document.

    Args:
        doc_id: Document ID

    Returns:
        Document metadata (without BLOB content)
    """
    try:
        # Get document metadata from HANA (without BLOB)
        _, metadata = blob_manager.get_file_from_hana(doc_id)

        # Remove binary content from response
        response_data = {
            "success": True,
            "doc_id": metadata["doc_id"],
            "filename": metadata["filename"],
            "file_type": metadata["file_type"],
            "file_size": metadata["file_size"],
            "status": metadata["status"],
            "upload_date": metadata["upload_date"],
            "processed_date": metadata["processed_date"],
            "error_message": metadata["error_message"]
        }

        return jsonify(response_data), 200

    except FileNotFoundError:
        raise AppError(
            ErrorCategory.FILE_NOT_FOUND,
            f"Document not found: {doc_id}",
            status_code=404
        )
    except Exception as e:
        logger.error(f"Error retrieving document {doc_id}: {str(e)}")
        raise AppError(
            ErrorCategory.INTERNAL,
            "Failed to retrieve document information",
            status_code=500
        )

@app.route('/api/documents/<doc_id>/download', methods=['GET'])
@require_auth
def download_document(doc_id):
    """
    Download a document file from HANA.

    Args:
        doc_id: Document ID

    Returns:
        File content as attachment
    """
    try:
        from io import BytesIO
        from flask import send_file

        # Get document from HANA
        file_content, metadata = blob_manager.get_file_from_hana(doc_id)

        # Create BytesIO object from file content
        file_obj = BytesIO(file_content)

        logger.info(f"Document downloaded: {doc_id} ({metadata['filename']})")

        # Use send_file for proper binary file handling
        return send_file(
            file_obj,
            as_attachment=True,
            download_name=metadata["filename"],
            mimetype='application/octet-stream'
        )

    except FileNotFoundError:
        raise AppError(
            ErrorCategory.FILE_NOT_FOUND,
            f"Document not found: {doc_id}",
            status_code=404
        )
    except Exception as e:
        logger.error(f"Error downloading document {doc_id}: {str(e)}")
        raise AppError(
            ErrorCategory.INTERNAL,
            "Failed to download document",
            status_code=500
        )

@app.route('/api/documents/<doc_id>/view', methods=['GET'])
@require_auth
def view_document(doc_id):
    """
    View a document file inline (not as download).

    Args:
        doc_id: Document ID

    Returns:
        File content for inline viewing
    """
    try:
        from io import BytesIO
        from flask import send_file

        # Get document from HANA
        file_content, metadata = blob_manager.get_file_from_hana(doc_id)

        # Create BytesIO object from file content
        file_obj = BytesIO(file_content)

        # Determine MIME type based on file extension
        file_type = metadata["file_type"].lower()
        mime_types = {
            'pdf': 'application/pdf',
            'png': 'image/png',
            'jpg': 'image/jpeg',
            'jpeg': 'image/jpeg',
            'gif': 'image/gif',
            'txt': 'text/plain',
            'docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
            'xlsx': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            'pptx': 'application/vnd.openxmlformats-officedocument.presentationml.presentation'
        }
        mimetype = mime_types.get(file_type, 'application/octet-stream')

        logger.info(f"Document viewed inline: {doc_id} ({metadata['filename']})")

        # Use send_file for inline viewing (as_attachment=False)
        return send_file(
            file_obj,
            as_attachment=False,
            download_name=metadata["filename"],
            mimetype=mimetype
        )

    except FileNotFoundError:
        raise AppError(
            ErrorCategory.FILE_NOT_FOUND,
            f"Document not found: {doc_id}",
            status_code=404
        )
    except Exception as e:
        logger.error(f"Error viewing document {doc_id}: {str(e)}")
        raise AppError(
            ErrorCategory.INTERNAL,
            "Failed to view document",
            status_code=500
        )

@app.route('/api/documents/<doc_id>/processing-status', methods=['GET'])
@require_auth
def get_document_processing_status(doc_id):
    """
    Get agent processing status for a document

    Args:
        doc_id: Document ID

    Returns:
        Processing status information including agent decisions and stages
    """
    try:
        if not document_orchestrator:
            return jsonify({
                "error": True,
                "message": "Agent system not initialized"
            }), 503

        # Get processing status from orchestrator
        status = document_orchestrator.get_processing_status(doc_id)

        if not status:
            return jsonify({
                "error": True,
                "message": "No processing status found for this document",
                "doc_id": doc_id
            }), 404

        return jsonify({
            "success": True,
            "doc_id": doc_id,
            "processing_status": status
        }), 200

    except Exception as e:
        logger.error(f"Error getting processing status for {doc_id}: {str(e)}")
        raise AppError(
            ErrorCategory.INTERNAL,
            "Failed to retrieve processing status",
            status_code=500
        )

@app.route('/api/upload', methods=['POST'])
@require_auth
def upload_file():
    client_ip = request.remote_addr
    logger.info(f"Received upload request from {client_ip}")
    current_time = int(time.time())
    hour_ago = current_time - 3600

    try:
        # Clean up old upload counts
        upload_counts[client_ip] = [t for t in upload_counts.get(client_ip, []) if t > hour_ago]

        # Check upload limit
        if len(upload_counts.get(client_ip, [])) >= UPLOAD_LIMIT:
            logger.warning(f"Upload limit reached for {client_ip}")
            raise AppError(
                ErrorCategory.RATE_LIMIT,
                "Upload limit reached (500 files per hour). Please try again later.",
                status_code=429
            )

        if 'file' not in request.files:
            logger.error("No file part in request")
            raise AppError(
                ErrorCategory.INPUT_VALIDATION,
                "No file provided in the request",
                status_code=400
            )

        file = request.files['file']
        if file.filename == '':
            logger.error("No selected file")
            raise AppError(
                ErrorCategory.INPUT_VALIDATION,
                "No file selected",
                status_code=400
            )

        if not allowed_file(file.filename):
            logger.error(f"Unsupported file type: {file.filename}")
            file_ext = os.path.splitext(file.filename)[1].lower() or "unknown"
            raise AppError(
                ErrorCategory.FILE_FORMAT,
                "Unsupported file type. Only PDF, XLSX, .DOC,  .DOCX, TXT, JPG, PNG, and JPEG are allowed.",
                status_code=400,
                details={"filename": file.filename, "extension": file_ext, "allowed": list(ALLOWED_EXTENSIONS)}
            )

        filename = file.filename
        file_ext = os.path.splitext(filename)[1].lower()

        # Read file content into memory
        file.seek(0, os.SEEK_END)
        file_size = file.tell()
        file.seek(0)

        if file_size > MAX_FILE_SIZE:
            logger.error(f"File {filename} too large: {file_size} bytes")
            raise AppError(
                ErrorCategory.INPUT_VALIDATION,
                f"File too large. Maximum size is {MAX_FILE_SIZE//1024//1024}MB.",
                status_code=400,
                details={"filename": filename, "size": file_size, "max_size": MAX_FILE_SIZE}
            )

        # Read file content
        file_content = file.read()

        # Get user ID from auth token (if available)
        user_id = request.environ.get('security_context', {}).get('user_id', 'anonymous')

        # NEW: Check storage preference (Phase 1 & 2)
        storage_type = request.form.get('storage_type', 'create_embeddings')  # Default to embeddings for backwards compatibility
        logger.info(f"Storage type requested: {storage_type}")

        # Handle session-only storage (NEW)
        if storage_type == 'session_only':
            logger.info(f"📂 Processing {filename} as session-only document")

            # Generate session ID (use existing session if available)
            session_id = request.form.get('session_id') or str(uuid.uuid4())

            # Extract text content based on file type
            text_content = ""
            try:
                if file_ext == '.pdf':
                    # Extract text from PDF
                    import io
                    from PyPDF2 import PdfReader
                    pdf_reader = PdfReader(io.BytesIO(file_content))
                    text_content = "\n\n".join([page.extract_text() for page in pdf_reader.pages])
                elif file_ext in ['.txt']:
                    text_content = file_content.decode('utf-8')
                elif file_ext in ['.doc', '.docx']:
                    # Extract text from Word document
                    import io
                    import docx
                    doc = docx.Document(io.BytesIO(file_content))
                    text_content = "\n\n".join([paragraph.text for paragraph in doc.paragraphs])
                else:
                    text_content = f"File: {filename} (content extraction not supported for {file_ext})"
                    logger.warning(f"Content extraction not supported for {file_ext}")

                # Store in session using agent tools (AgentTools imported at top of file)
                from langchain.schema import Document

                doc = Document(
                    page_content=text_content,
                    metadata={
                        "filename": filename,
                        "file_type": file_ext.lstrip('.'),
                        "file_size": file_size,
                        "upload_date": datetime.now().isoformat(),
                        "session_id": session_id,
                        "storage_type": "session_only",
                        "file_content_bytes": file_content  # Store original bytes for later promotion
                    }
                )

                success = AgentTools.store_session_document(session_id, doc)

                if success:
                    return jsonify({
                        "success": True,
                        "message": f"Document '{filename}' stored in session. Available for queries in this session only.",
                        "filename": filename,
                        "file_type": file_ext.lstrip('.'),
                        "file_size": file_size,
                        "storage_type": "session_only",
                        "session_id": session_id,
                        "status": "session_ready"
                    }), 200
                else:
                    raise AppError(
                        ErrorCategory.GENERAL,
                        "Failed to store document in session",
                        status_code=500
                    )

            except Exception as e:
                logger.error(f"❌ Failed to process session document: {str(e)}")
                import traceback
                traceback.print_exc()
                return jsonify({
                    "success": False,
                    "error": f"Failed to process document for session storage: {str(e)}",
                    "details": str(e),
                    "filename": filename,
                    "storage_type": "session_only"
                }), 500

        # Continue with normal embedding creation flow for non-session documents
        # Check for duplicate files (based on content hash)
        import hashlib
        content_hash = hashlib.md5(file_content).hexdigest()
        duplicate_doc_id = blob_manager.check_duplicate(content_hash, user_id)

        if duplicate_doc_id:
            overwrite = request.form.get('overwrite', 'false').lower() == 'true'
            logger.info(f"File {filename} already exists (doc_id={duplicate_doc_id}), overwrite={overwrite}")
            if not overwrite:
                return jsonify({
                    "exists": True,
                    "message": f"File '{filename}' already exists. Overwrite?",
                    "filename": filename,
                    "doc_id": duplicate_doc_id
                }), 200
            # If overwrite, continue with new upload

        # Save file to HANA BLOB storage
        doc_id = blob_manager.save_file_to_hana(
            file_content=file_content,
            filename=filename,
            file_type=file_ext.lstrip('.'),
            user_id=user_id
        )
        logger.info(f"File {filename} saved to HANA with doc_id={doc_id}")

        # Record upload
        if client_ip not in upload_counts:
            upload_counts[client_ip] = []
        upload_counts[client_ip].append(current_time)

        # Determine file category
        file_category = 'image' if file_ext in IMAGE_EXTENSIONS else 'document'

        # === AGENT-BASED PROCESSING ===
        # Process document using intelligent agent system (embeddings only, file already saved)
        processing_result = None
        agent_processing_enabled = document_orchestrator is not None and file_category == 'document'

        if agent_processing_enabled:
            try:
                logger.info(f"🤖 Starting embedding creation for {filename} (doc_id={doc_id})")

                # Retrieve file as temp file for embedding processing
                temp_file_path = blob_manager.create_temp_file(doc_id)

                if temp_file_path:
                    # Call embedding creation using embedding_storer
                    from embedding_storer import process_and_store_embeddings
                    import tempfile
                    import os as os_module

                    # Create temp directory with the file
                    temp_dir = tempfile.mkdtemp()
                    temp_filename = os_module.path.join(temp_dir, filename)

                    # Copy temp file to new location with original filename
                    shutil.copy(temp_file_path, temp_filename)

                    # Process embeddings
                    try:
                        logger.info(f"Calling process_and_store_embeddings for {filename}")
                        logger.info(f"  temp_dir: {temp_dir}")
                        logger.info(f"  Files in temp_dir: {os.listdir(temp_dir)}")
                        logger.info(f"  force_overwrite_files: {filename}")
                        logger.info(f"  doc_id: {doc_id}")

                        process_and_store_embeddings(
                            directory_path=temp_dir,
                            force_overwrite_files={filename},
                            doc_id=doc_id
                        )

                        # Verify embeddings were actually created by checking the database
                        from embedding_storer import get_existing_file_info_from_db
                        existing_embeddings = get_existing_file_info_from_db()

                        if filename in existing_embeddings:
                            processing_result = {
                                "status": "success",
                                "doc_id": doc_id,
                                "stages": {
                                    "embeddings": {
                                        "embeddings_stored": "confirmed"
                                    }
                                }
                            }
                            logger.info(f"✓ Embedding creation confirmed for {filename}")
                        else:
                            processing_result = {
                                "status": "error",
                                "doc_id": doc_id,
                                "error": "Embeddings not found in database after processing"
                            }
                            logger.warning(f"⚠ Embedding creation called but embeddings not found in DB for {filename}")

                    finally:
                        # Cleanup temp directory
                        shutil.rmtree(temp_dir, ignore_errors=True)
                        logger.info(f"Cleaned up temp directory: {temp_dir}")
                else:
                    logger.error(f"Failed to retrieve document from BLOB for embedding processing")
                    processing_result = {
                        "status": "error",
                        "error": "Failed to retrieve document from BLOB storage"
                    }

            except Exception as e:
                logger.error(f"❌ Agent processing failed for {filename}: {str(e)}")
                import traceback
                logger.error(f"Traceback: {traceback.format_exc()}")
                # Don't fail the upload if agent processing fails
                processing_result = {
                    "status": "error",
                    "error": str(e),
                    "decisions": [],
                    "stages": {},
                    "traceback": traceback.format_exc()
                }

        # Prepare response
        response_data = {
            "success": True,
            "message": f"File '{filename}' uploaded successfully",
            "doc_id": doc_id,
            "filename": filename,
            "file_type": file_ext.lstrip('.'),
            "file_size": file_size,
            "file_category": file_category,
            "status": "uploaded"
        }

        # Add agent processing results if available
        if processing_result:
            response_data["agent_processing"] = {
                "enabled": True,
                "status": processing_result.get("status"),
                "decisions": processing_result.get("decisions", []),
                "stages": processing_result.get("stages", {}),
                "error": processing_result.get("error")
            }

            # Update status and message based on processing result
            if processing_result.get("status") == "success":
                response_data["status"] = "complete"
                embeddings_info = processing_result.get("stages", {}).get("embeddings", {})
                chunks_stored = embeddings_info.get("embeddings_stored", 0)
                response_data["message"] = (
                    f"File '{filename}' uploaded and processed successfully. "
                    f"{chunks_stored} embeddings generated and stored."
                )

                # Update document status in database
                try:
                    blob_manager.update_document_status(doc_id, "complete")
                    logger.info(f"✓ Document status updated to 'complete' in database")
                except Exception as e:
                    logger.error(f"Failed to update document status: {str(e)}")

                # CRITICAL: Reload vector stores to include new embeddings
                logger.info("🔄 Reloading vector stores to include new embeddings...")
                global transcript_store, non_transcript_store, excel_non_transcript_store
                try:
                    transcript_store, non_transcript_store, excel_non_transcript_store = load_vector_stores(AIC_CREDENTIALS=GV_AIC_CREDENTIALS)
                    logger.info("✅ Vector stores reloaded successfully")
                except Exception as e:
                    logger.error(f"❌ Failed to reload vector stores: {str(e)}")
            elif processing_result.get("status") == "error":
                response_data["status"] = "processing_error"
                response_data["message"] = (
                    f"File uploaded but processing failed: {processing_result.get('error')}"
                )

                # Update document status to error in database
                try:
                    error_msg = processing_result.get('error', 'Unknown error')
                    blob_manager.update_document_status(doc_id, "error", error_message=error_msg)
                    logger.info(f"✓ Document status updated to 'error' in database")
                except Exception as e:
                    logger.error(f"Failed to update document status: {str(e)}")
        else:
            # Agent processing not available
            response_data["agent_processing"] = {
                "enabled": False,
                "reason": "Agent system not initialized" if not document_orchestrator else "Image files are not processed"
            }
            response_data["status"] = "uploaded"
            if file_category == 'image':
                response_data["message"] = f"Image '{filename}' uploaded successfully"
            else:
                response_data["message"] = (
                    f"File '{filename}' uploaded. Agent processing is not available."
                )

        logger.info(f"Upload successful: {filename} (doc_id={doc_id}, status={response_data['status']})")
        return jsonify(response_data), 200
    
    except AppError:
        # Re-raise AppError to be caught by the global handler
        raise
    except Exception as e:
        logger.error(f"Upload error: {str(e)}\n{traceback.format_exc()}")
        raise AppError(
            ErrorCategory.INTERNAL,
            "An unexpected error occurred during file upload",
            status_code=500
        )

@app.route('/api/approved-file-upload', methods=['POST'])
@require_auth
def approved_upload_file():
    client_ip = request.remote_addr
    logger.info(f"Received upload request from {client_ip}")

    try:
        # Basic file existence check
        if 'file' not in request.files:
            return jsonify({"error": "No file provided in the request"}), 400

        file = request.files['file']
        if file.filename == '':
            return jsonify({"error": "No file selected"}), 400

        filename = file.filename
        file_ext = os.path.splitext(filename)[1].lower()
        
        # Determine the appropriate directory based on file extension
        target_dir = images_dir if file_ext in IMAGE_EXTENSIONS else documents_dir
        file_path = os.path.join(target_dir, filename)

        # Handle file overwrite
        if os.path.exists(file_path):
            overwrite = request.form.get('overwrite', 'false').lower() == 'true'
            logger.info(f"File {filename} exists in {target_dir}, overwrite={overwrite}")
            if not overwrite:
                return jsonify({
                    "exists": True, 
                    "message": f"File '{filename}' already exists. Overwrite?",
                    "filename": filename
                }), 200

        # Save the file
        file.save(file_path)
        logger.info(f"File {filename} saved to {file_path}")

        target_folder_name = 'Images' if file_ext in IMAGE_EXTENSIONS else 'Documents'
        
        # Prepare response
        response_data = {
            "success": True,
            "message": f"File '{filename}' uploaded successfully.",
            "filename": filename,
            "folder": target_folder_name
        }
        
        return jsonify(response_data), 200
    
    except Exception as e:
        logger.error(f"Upload error: {str(e)}")
        return jsonify({"error": "An unexpected error occurred during file upload"}), 500
    

@app.route('/api/generate-embeddings', methods=['POST'])
@require_auth
def generate_embeddings():
    """Endpoint to generate embeddings for uploaded files."""
    logger.info("Step 1: Starting embedding generation process")
    cleanup_directories() # Cleanup the Directories at the Start and the End

    # Step 1: Download files
    logger.info("Step 2: Downloading files for embedding generation")
    downloaded_files = download_embedding_files(
        documents_dir=documents_dir,
        images_dir=images_dir,
        image_extensions=IMAGE_EXTENSIONS
    )


    logger.info(f"Step 3: Downloaded files: {downloaded_files}")

    # Explicitly check if the list is empty
    if not downloaded_files:
        logger.info("Step 4: No files were downloaded. Exiting process.")
        return jsonify({"error": "No files were downloaded. Please check the source or file status."}), 500

    if not isinstance(downloaded_files, list):
        logger.info("Step 5: Invalid data type for downloaded files. Exiting process.")
        return jsonify({"error": "Failed to download files or invalid data type returned."}), 500

    logger.info(f"Step 6: Downloaded {len(downloaded_files)} files: {downloaded_files}")

    all_successful_files = True  # Track overall success
    successful_files=[]
    failed_files = []  # Track failed files

    # Step 2: Categorize files
    logger.info("Step 7: Categorizing files")
    transcripts = [f for f in downloaded_files if f.endswith(('.txt', '.docx', '.doc'))]
    non_transcripts = [f for f in downloaded_files if f.endswith(('.pdf', '.xlsx'))]
    images = [f for f in downloaded_files if f.endswith(tuple(IMAGE_EXTENSIONS))]

    logger.info(f"Step 8: Categorized files - Transcripts: {len(transcripts)}, Non-Transcripts: {len(non_transcripts)}, Images: {len(images)}")

    # Step 8.1: Skip embedding generation for image files only
    if images:
        logger.info(f"Step 8.1: {len(images)} image file(s) detected. Skipping embedding generation for them.")

        # Get file mappings
        file_mappings = get_file_mappings()

        # Update image files' status to 'Completed'
        for image_path in images:
            short_name = os.path.basename(image_path)
            if short_name in file_mappings:
                file_id = file_mappings[short_name]
                if update_file_status(file_id, "Completed"):
                    logger.info(f"Marked image {short_name} as Completed")
                else:
                    logger.warning(f"Failed to update status for image {short_name}")
            else:
                logger.warning(f"No mapping found for image file: {short_name}")

    # Filter out image files before embedding loop
    files_to_process = [f for f in downloaded_files if f not in images]

    # Step 3: Process and store embeddings for each category
    for file_path in files_to_process:
        try:
            logger.info(f"Step 9: Processing file: {file_path}")
            process_and_store_embeddings(directory_path=os.path.dirname(file_path))
            logger.info(f"Step 10: Successfully processed and stored embeddings for file: {file_path}")
            successful_files.append(file_path)
        except Exception as e:
            logger.info(f"Step 11: Error processing file {file_path}: {e}", exc_info=True)
            # all_successful_files = False  # Mark as failed if any file processing fails
            failed_files.append(file_path)
            continue  # Continue with the next file
    
    # for file_path in downloaded_files:
    #     try:
    #         logger.info(f"Step 9: Processing file: {file_path}")
    #         process_and_store_embeddings(directory_path=os.path.dirname(file_path))
    #         logger.info(f"Step 10: Successfully processed and stored embeddings for file: {file_path}")
    #     except Exception as e:
    #         logger.info(f"Step 11: Error processing file {file_path}: {e}", exc_info=True)
    #         all_successful_files = False  # Mark as failed if any file processing fails
    #         failed_files.append(file_path)
    #         continue  # Continue with the next file

    # Get file mappings (filename -> file_id)
    file_mappings=get_file_mappings()

    # Update successful files to Completed
    for filename in successful_files:
        short_name = os.path.basename(filename)
        if short_name in file_mappings:
            file_id = file_mappings[short_name]
            if update_file_status(file_id, "Completed"):
                logger.info(f"Updated status to Completed for {short_name}")
            else:
                logger.warning(f"Failed to update status to Completed for {short_name}")
        else:
            logger.warning(f"No mapping found for successful file: {short_name}")

    # Update failed files to Failed
    for filename in failed_files:
        short_name=os.path.basename(filename)
        if short_name in file_mappings:
            file_id=file_mappings[short_name]
            if update_file_status(file_id, "Failed"):
                logger.info(f"Updated status to Failed for {short_name}")
            else:
                logger.warning(f"Failed to update status to Failed for {short_name}")
        else:
            logger.warning(f"No mapping found for failed file: {short_name}")

    cleanup_directories()

    if failed_files:
        logger.warning("Some files failed during embedding generation.")
        return jsonify({
            "status": "partial",
            "successful_files": [os.path.basename(f) for f in successful_files],
            "failed_files": [os.path.basename(f) for f in failed_files]
        }), 206

    logger.info("All embeddings generated and statuses updated successfully.")
    return jsonify({"status": "success", "message": "All embeddings generated successfully"}), 200


@app.route('/api/debug/test-vector-search', methods=['GET'])
def test_vector_search():
    """Direct vector search test endpoint"""
    try:
        from gen_ai_hub.proxy.native.openai import OpenAI
        from gen_ai_hub.proxy.core.proxy_clients import get_proxy_client

        # Generate embedding for test query
        proxy_client = get_proxy_client("gen-ai-hub")
        openai_client = OpenAI(proxy_client=proxy_client)

        response = openai_client.embeddings.create(
            input="salesforce Q1 2025 earnings revenue",
            model="text-embedding-3-large"
        )
        query_embedding = response.data[0].embedding

        # Direct HANA search
        conn = get_hana_connection()
        cursor = conn.cursor()

        # Check embeddings exist
        cursor.execute(f"""
            SELECT
                COUNT(*) as total,
                COUNT(EMBEDDING) as non_null,
                MIN(VEC_LENGTH(EMBEDDING)) as min_dim,
                MAX(VEC_LENGTH(EMBEDDING)) as max_dim
            FROM {TABLE_NAMES['non_transcript']}
        """)
        stats = cursor.fetchone()

        # Try direct similarity search
        embedding_str = "[" + ",".join(map(str, query_embedding)) + "]"
        cursor.execute(f"""
            SELECT TOP 5
                CHUNK_ID,
                SUBSTRING(CHUNK_TEXT, 1, 200) as text_preview,
                COSINE_SIMILARITY(EMBEDDING, TO_REAL_VECTOR('{embedding_str}')) as similarity
            FROM {TABLE_NAMES['non_transcript']}
            WHERE EMBEDDING IS NOT NULL
            ORDER BY similarity DESC
        """)
        results = cursor.fetchall()

        cursor.close()

        return jsonify({
            "query_embedding_dim": len(query_embedding),
            "db_stats": {
                "total_rows": stats[0],
                "non_null_embeddings": stats[1],
                "min_dimension": stats[2],
                "max_dimension": stats[3]
            },
            "search_results": [
                {
                    "chunk_id": r[0],
                    "text_preview": r[1],
                    "similarity": float(r[2])
                }
                for r in results
            ]
        })
    except Exception as e:
        logger.error(f"Debug test failed: {str(e)}", exc_info=True)
        return jsonify({"error": str(e)}), 500


if __name__ == '__main__':
    port = int(os.environ.get('PORT', 8080))
    logger.info(f"Starting Flask app on port {port}")
    for rule in app.url_map.iter_rules():
        logger.info(f"Registered rule: {rule}")
    app.run(host='0.0.0.0', port=port, debug=False)