from db_connection import load_ollama_vector_stores
from destination_srv import get_destination_service_credentials, generate_token, fetch_destination_details, extract_hana_credentials, extract_aicore_credentials
from a2a.registry import register_registry_routes, register_self_in_registry
from a2a.a2a_server import register_a2a_routes
from a2a.card_server import register_card_routes
# Import at module level to preserve session_storage
from agent_system import AgentTools, process_query_with_agents
from gen_ai_hub.proxy import GenAIHubProxyClient
from gen_ai_hub.proxy.langchain.init_models import init_embedding_model
from agents.table_initializer import initialize_agent_tables, initialize_vector_tables, initialize_a2a_tables
from agents.document_orchestrator import DocumentProcessingOrchestrator
from hana_blob_manager import blob_manager
from Dublin_Core.metadata_fetch import get_metadata_by_filename
from content_scanner_orchestrator import SimpleDocumentProcessor, cleanup_processing_files
from llm_client import enable_excel_prompt_mode, reset_excel_prompt_mode
from datetime import datetime, timezone
from urllib.parse import urljoin, quote
import pandas as pd
from math import ceil
import threading
import atexit
import shutil
# Ensure HTTPException is imported for error handling
from fastapi import HTTPException
from xsuaa_srv import get_xsuaa_credentials, verify_jwt_token, require_auth
from api_client import download_embedding_files, update_completed_files, get_file_mappings, update_file_status, extract_period, extract_bank_code
from embedding_storer import process_and_store_embeddings
from query_processor import process_query
from db_connection import get_db_connection, release_db_connection, load_vector_stores
from env_config import DEF_SCHEMA
from hdbcli import dbapi  # SAP HANA client library
from progress_streamer import ProgressStreamer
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


# Agent system imports

# A2A Protocol imports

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

# CORS(app)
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
handler = RotatingFileHandler(
    log_file_path, maxBytes=50 * 1024 * 1024, backupCount=5)
formatter = logging.Formatter(
    '%(asctime)s - %(name)s - %(levelname)s - %(message)s')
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

# ----------------------------LOAD CF VCAP_SERVICES Variables -----------------------------
# Log start of credential retrieval
logger.info(
    "***server.py -> GET HANA AND AIC CREDENTIALS FROM DESTINATION SERVICES***")
# # Load VCAP_SERVICES from environment
# vcap_services = os.environ.get("VCAP_SERVICES")
# Extract destination service credentials
destination_service_credentials = get_destination_service_credentials(
    vcap_services)
logger.info(
    f"Destination Service Credentials: {destination_service_credentials}")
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
        raise Exception(
            "HTTP 500: Check if the client secret is correct.") from e
    else:
        raise
# -------------------------------- READ HANA DB Configuration -------------------------------------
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

        logger.info(
            f"HANA Credentials loaded from service binding: host={GV_HANA_CREDENTIALS.get('address')}")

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
            logger.warning(
                "HANA connection not initialized, skipping metadata storage")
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

# -------------------------------- READ AIC Configuration -------------------------------------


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
        destination_service_credentials = get_destination_service_credentials(
            vcap_services)

        if not destination_service_credentials:
            logger.error("Failed to get destination service credentials")
            return False

        # Generate OAuth token for destination service
        try:
            oauth_token = generate_token(
                uri=destination_service_credentials['dest_auth_url'] +
                "/oauth/token",
                client_id=destination_service_credentials['clientid'],
                client_secret=destination_service_credentials['clientsecret']
            )
        except requests.exceptions.HTTPError as e:
            if e.response is not None and e.response.status_code == 500:
                raise Exception(
                    "HTTP 500: Check if the client secret is correct.") from e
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
            logger.error(
                "Failed to extract AI Core credentials from destination EARNINGS_AIC")
            return False

        logger.info(
            f"AI Core Credentials loaded from Destination Service: base_url={GV_AIC_CREDENTIALS.get('aic_base_url')}")
        logger.info(f"Global AIC Credentials: {GV_AIC_CREDENTIALS}")

        return True

    except Exception as e:
        logger.error(
            f"Error initializing AIC credentials from Destination Service: {str(e)}")
        return False


# Initialize the AIC Credentials
initialize_aic_credentials()

# ### EOC: SRIRAM ROKKAM 23.05.2025###

# Load vector stores - AI Core tables (3072-dim embeddings)
logger.info("Loading AI Core vector stores")
transcript_store, non_transcript_store, excel_non_transcript_store = load_vector_stores(
    AIC_CREDENTIALS=GV_AIC_CREDENTIALS)
if transcript_store is None or non_transcript_store is None:
    logger.info(
        "Failed to load required AI Core vector stores (transcript or non-transcript)")
    transcript_store = non_transcript_store = None
if excel_non_transcript_store is None:
    logger.warning(
        "Failed to load AI Core excel_non_transcript_store; proceeding without Excel support")
else:
    logger.info("AI Core vector stores loaded successfully")

# Load Ollama vector stores - Ollama tables (768-dim embeddings)
logger.info("Loading Ollama vector stores")
ollama_transcript_store, ollama_non_transcript_store, ollama_excel_store = load_ollama_vector_stores()
if ollama_transcript_store is None or ollama_non_transcript_store is None:
    logger.warning(
        "Failed to load Ollama vector stores; proceeding with AI Core stores only")
    ollama_transcript_store = ollama_non_transcript_store = ollama_excel_store = None
else:
    logger.info("Ollama vector stores loaded successfully")

# Log total vector store availability
total_stores = 0
if transcript_store:
    total_stores += 1
if non_transcript_store:
    total_stores += 1
if excel_non_transcript_store:
    total_stores += 1
if ollama_transcript_store:
    total_stores += 1
if ollama_non_transcript_store:
    total_stores += 1
if ollama_excel_store:
    total_stores += 1
logger.info(f"✅ Total vector stores available: {total_stores}/6")

# Initialize Agent System
logger.info("=" * 60)
logger.info("Initializing Agent System")
logger.info("=" * 60)

# Initialize ConsentManager (for Local AI Agent)
consent_manager = None
if HANA_CONN:
    try:
        from agents.consent_manager import ConsentManager
        consent_manager = ConsentManager(HANA_CONN)
        logger.info("✓ ConsentManager initialized")
        # Store in app context for access in endpoints
        app.consent_manager = consent_manager
    except Exception as e:
        logger.error(f"Failed to initialize ConsentManager: {str(e)}")
        logger.warning("Consent workflow will be disabled")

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

    # Initialize A2A protocol tables
    logger.info("Creating A2A protocol tables if they don't exist...")
    try:
        initialize_a2a_tables(HANA_CONN)
        logger.info("✓ A2A protocol tables initialized")
    except Exception as e:
        logger.error(f"Failed to initialize A2A tables: {str(e)}")
else:
    logger.warning("No HANA connection - agent tables not initialized")

# Initialize embedding model for agents
document_orchestrator = None
try:
    if not GV_AIC_CREDENTIALS:
        raise ValueError("AI Core credentials not available")

    logger.info("Initializing embedding model for agent system...")
    logger.info(
        f"Using AI Core base URL: {GV_AIC_CREDENTIALS.get('aic_base_url')}")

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
    embedding_model = init_embedding_model(
        model_name=EMBEDDING_MODEL, proxy_client=proxy_client)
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
ALLOWED_EXTENSIONS = {'.pdf', '.txt', '.docx',
                      '.doc', '.xlsx', '.jpg', '.png', '.jpeg'}
IMAGE_EXTENSIONS = {'.jpg', '.png', '.jpeg'}
MAX_FILE_SIZE = 20 * 1024 * 1024  # 20MB
UPLOAD_LIMIT = 30
upload_counts = {}


def allowed_file(filename):
    """Check if a file has an allowed extension"""
    return os.path.splitext(filename)[1].lower() in ALLOWED_EXTENSIONS


# Register A2A Protocol Routes
logger.info("=" * 60)
logger.info("Registering A2A Protocol Routes")
logger.info("=" * 60)
try:
    # Register card server routes (agent discovery)
    register_card_routes(app)
    logger.info("✓ A2A card server registered at /a2a/card")

    # Store HANA connection in app for A2A persistence
    app.HANA_CONN = HANA_CONN

    # Register A2A execution server routes
    register_a2a_routes(app)
    logger.info("✓ A2A execution server registered at /a2a/execute")

    # Register registry routes
    register_registry_routes(app)
    logger.info("✓ A2A registry registered at /registry")

    # Auto-register with remote registry if configured
    registry_url = os.getenv('A2A_REGISTRY_URL')
    if registry_url:
        agent_card_path = os.path.join(
            os.path.dirname(__file__),
            'a2a',
            'agent_card.json'
        )
        register_self_in_registry(agent_card_path, registry_url)
        logger.info(f"✓ Self-registered with remote registry: {registry_url}")
    else:
        logger.info("ℹ No remote registry URL configured (A2A_REGISTRY_URL)")

    logger.info("=" * 60)
    logger.info("✅ A2A Protocol Integration Complete")
    logger.info("=" * 60)

except Exception as e:
    logger.error(f"Failed to register A2A routes: {e}")
    logger.warning("A2A protocol features will be disabled")

# Register API Proxy Routes (Sprint 7: Unified A2A Interface)
logger.info("=" * 60)
logger.info("Registering API Proxy Routes (Legacy → A2A)")
logger.info("=" * 60)
try:
    from api_proxy import register_api_proxy_routes
    # Use the registration function with /api prefix
    register_api_proxy_routes(app)
    logger.info("✓ API Proxy routes registered at /api prefix")
    logger.info("  POST /api/upload → document processing with streaming")
    logger.info("  POST /api/consent/respond → consent handling")
    logger.info("  GET  /api/agents/list → agent directory")
    logger.info("  GET  /api/agents/health → agent health metrics")
    logger.info("=" * 60)
    logger.info("✅ API Proxy Routes Active!")
    logger.info("=" * 60)
except Exception as e:
    logger.error(f"Failed to register API proxy: {e}")
    logger.warning("API proxy features will be disabled")

# Register Consent Proxy Routes (v1.0.126: Separate route to avoid HTTP/2 queueing)
logger.info("=" * 60)
logger.info("Registering Consent Proxy Routes (Separate from /api)")
logger.info("=" * 60)
try:
    from consent_proxy import register_consent_routes
    # Register at ROOT level (not under /api) to avoid HTTP/2 connection sharing
    register_consent_routes(app)
    logger.info("✓ Consent routes registered at /consent prefix")
    logger.info(
        "  POST /consent/respond → consent handling (separate HTTP path)")
    logger.info("=" * 60)
    logger.info("✅ Consent Proxy Routes Active!")
    logger.info("=" * 60)
except Exception as e:
    logger.error(f"Failed to register consent proxy: {e}")
    logger.warning("Consent proxy features will be disabled")

# Register GateKeeper Agent Routes
logger.info("=" * 60)
logger.info("Registering GateKeeper Agent Routes")
logger.info("=" * 60)
try:
    from agents.gatekeeper.server import register_gatekeeper_routes
    register_gatekeeper_routes(app)
    logger.info("✓ GateKeeper Agent routes registered")
    logger.info("  POST /agents/gatekeeper/a2a/validate_document")
    logger.info("  POST /agents/gatekeeper/a2a/check_copyright")
    logger.info("  POST /agents/gatekeeper/a2a/extract_metadata")
    logger.info("  POST /agents/gatekeeper/a2a/apply_override")
    logger.info("  GET  /agents/gatekeeper/health")
    logger.info("  GET  /agents/gatekeeper/card")
    logger.info("  GET  /agents/gatekeeper/info")

    # NOTE: Agent registry registration moved to register_all_agents_in_registry()

    logger.info("=" * 60)
    logger.info("✅ GateKeeper Agent Integration Complete")
    logger.info("=" * 60)
except Exception as e:
    logger.error(f"Failed to register GateKeeper Agent: {e}")
    import traceback
    traceback.print_exc()
    logger.warning("GateKeeper Agent features will be disabled")

# Register Local AI Agent Routes
logger.info("=" * 60)
logger.info("Registering Local AI Agent Routes")
logger.info("=" * 60)
try:
    from agents.local_ai.server import register_local_ai_routes
    register_local_ai_routes(app)
    logger.info("✓ Local AI Agent routes registered")
    logger.info("  POST /agents/local_ai/a2a/invoke")
    logger.info("  GET  /agents/local_ai/health")
    logger.info("  GET  /agents/local_ai/info")
    logger.info("  GET  /agents/local_ai/capabilities")

    # NOTE: Agent registry registration moved to register_all_agents_in_registry()

    logger.info("=" * 60)
    logger.info("✅ Local AI Agent Integration Complete")
    logger.info("=" * 60)
except Exception as e:
    logger.error(f"Failed to register Local AI Agent: {e}")
    import traceback
    traceback.print_exc()
    logger.warning("Local AI Agent features will be disabled")


def register_all_agents_in_registry():
    """
    Register all 3 agents in A2A registry.

    This function MUST be called AFTER:
    - Registry is initialized
    - All agent routes are registered

    Ensures all agents are visible in Agent Directory on every startup.
    """
    logger.info("=" * 60)
    logger.info("Registering All Agents in A2A Registry")
    logger.info("=" * 60)

    from a2a.registry import _registry
    import json
    import os

    agents_registered = 0

    # 1. Register Main EarningsAI Ecosystem Agent
    try:
        main_agent_card_path = os.path.join(
            os.path.dirname(__file__),
            'a2a',
            'agent_card.json'
        )
        if os.path.exists(main_agent_card_path):
            with open(main_agent_card_path, 'r') as f:
                main_agent_card = json.load(f)

            _registry.register_agent(main_agent_card)
            agent_id = main_agent_card.get('agentCard', {}).get('id')
            logger.info(f"✓ Registered: {agent_id} (Main Ecosystem Agent)")
            agents_registered += 1
        else:
            logger.warning(
                f"⚠ Main agent card not found: {main_agent_card_path}")
    except Exception as e:
        logger.error(f"Failed to register main agent: {e}")

    # 2. Register GateKeeper Agent
    try:
        gatekeeper_card_path = os.path.join(
            os.path.dirname(__file__),
            'agents/gatekeeper',
            'agent_card.json'
        )
        if os.path.exists(gatekeeper_card_path):
            with open(gatekeeper_card_path, 'r') as f:
                gatekeeper_card = json.load(f)

            _registry.register_agent(gatekeeper_card)
            agent_id = gatekeeper_card.get('agentCard', {}).get('id')
            logger.info(f"✓ Registered: {agent_id} (GateKeeper Agent)")
            agents_registered += 1
        else:
            logger.warning(
                f"⚠ GateKeeper card not found: {gatekeeper_card_path}")
    except Exception as e:
        logger.error(f"Failed to register GateKeeper agent: {e}")

    # 3. Register Local AI Agent
    try:
        local_ai_card_path = os.path.join(
            os.path.dirname(__file__),
            'agents/local_ai',
            'agent_card.json'
        )
        if os.path.exists(local_ai_card_path):
            with open(local_ai_card_path, 'r') as f:
                local_ai_card = json.load(f)

            _registry.register_agent(local_ai_card)
            agent_id = local_ai_card.get('agentCard', {}).get('id')
            logger.info(f"✓ Registered: {agent_id} (Local AI Agent)")
            agents_registered += 1
        else:
            logger.warning(f"⚠ Local AI card not found: {local_ai_card_path}")
    except Exception as e:
        logger.error(f"Failed to register Local AI agent: {e}")

    # Verify registration
    registry_info = _registry.get_registry_info()
    logger.info("=" * 60)
    logger.info(f"✅ Agent Registration Complete!")
    logger.info(f"   Registered: {agents_registered}/3 agents")
    logger.info(
        f"   Active in registry: {registry_info.get('active_agents', 0)}")
    logger.info("=" * 60)


# Register all agents in registry (MUST be last, after all routes registered)
register_all_agents_in_registry()

# Log all incoming requests


@app.before_request
def log_request_info():
    logger.info(
        f"Incoming request: {request.method} {request.url} from {request.remote_addr}")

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


@app.route('/api/progress/<stream_id>', methods=['GET'])
def get_progress_stream(stream_id):
    """
    Server-Sent Events (SSE) endpoint for real-time progress updates.

    This endpoint streams agent activity and A2A communication events
    to the frontend as they occur during document processing.

    Args:
        stream_id: Unique identifier for this progress stream

    Returns:
        SSE stream with events like:
        - agent_activity: Agent starts/completes/errors
        - a2a_communication: Agent-to-agent messages
        - stage_progress: Overall progress stages
    """
    logger.info(f"SSE progress stream requested: {stream_id}")

    def generate():
        """Generate SSE events for this stream"""
        try:
            # Get the stream generator from ProgressStreamer
            for event_data in ProgressStreamer.get_stream_generator(stream_id):
                yield event_data

        except Exception as e:
            logger.error(f"Error in progress stream {stream_id}: {e}")
            # Send error event to client
            import json
            error_event = f"data: {json.dumps({'type': 'error', 'message': str(e)})}\n\n"
            yield error_event

    # Return SSE response with appropriate headers
    return Response(
        generate(),
        mimetype='text/event-stream',
        headers={
            'Cache-Control': 'no-cache',
            'X-Accel-Buffering': 'no',  # Disable nginx buffering
            'Connection': 'keep-alive'
        }
    )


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


# ==================== JOULE ASYNC CALLBACK SUPPORT (v1.0.162) ====================

def get_fresh_oauth_token():
    """
    Request fresh OAuth token from XSUAA for Joule callback.

    Joule's OAuth tokens may have short TTL (5-10 seconds).
    This ensures we have a valid token when making the callback.

    Returns:
        Fresh Bearer token string
    """
    try:
        from xsuaa_srv import get_xsuaa_credentials
        import os

        vcap_services = os.environ.get("VCAP_SERVICES")
        uaa_credentials = get_xsuaa_credentials(vcap_services)

        if not uaa_credentials:
            raise Exception("XSUAA credentials not available")

        token_url = f"{uaa_credentials['url']}/oauth/token"

        response = requests.post(
            token_url,
            data={
                'grant_type': 'client_credentials',
                'client_id': uaa_credentials['clientid'],
                'client_secret': uaa_credentials['clientsecret']
            },
            headers={'Content-Type': 'application/x-www-form-urlencoded'},
            timeout=10
        )

        if response.status_code == 200:
            access_token = response.json().get('access_token')
            logger.info("✅ Fresh OAuth token obtained for callback")
            return access_token
        else:
            raise Exception(
                f"Token request failed: {response.status_code} - {response.text}")

    except Exception as e:
        logger.error(f"Failed to get fresh OAuth token: {str(e)}")
        raise


def process_query_async(request_id, user_input, callback_url, auth_header):
    """
    Process query in background thread and POST result to callback URL.

    This function is used for Joule async callback pattern.

    Args:
        request_id: Unique identifier for this request
        user_input: User's query text
        callback_url: URL to POST result to when complete
        auth_header: Authorization header from original request
    """
    try:
        logger.info(f"[{request_id}] Starting async query processing")
        logger.info(f"[{request_id}] Query: {user_input[:100]}...")
        logger.info(f"[{request_id}] Callback URL: {callback_url}")
        start_time = time.time()

        # Process query (optimized in v1.0.160 to 15-20s)
        result = process_query(
            user_input,
            transcript_store=transcript_store,
            non_transcript_store=non_transcript_store,
            excel_non_transcript_store=excel_non_transcript_store,
            ollama_transcript_store=ollama_transcript_store,
            ollama_non_transcript_store=ollama_non_transcript_store,
            ollama_excel_store=ollama_excel_store
        )

        duration = time.time() - start_time
        logger.info(
            f"[{request_id}] Query processing complete ({duration:.2f}s)")

        # POST result to callback URL
        post_to_callback(request_id, callback_url,
                         result, auth_header, duration)

    except Exception as e:
        logger.error(f"[{request_id}] Async processing failed: {str(e)}")
        import traceback
        traceback.print_exc()

        # Try to notify callback URL of error
        try:
            post_error_to_callback(
                request_id, callback_url, str(e), auth_header)
        except Exception as callback_error:
            logger.error(
                f"[{request_id}] Failed to post error to callback: {callback_error}")


def post_to_callback(request_id, callback_url, result, auth_header, duration):
    """
    POST successful result to Joule callback URL.

    Args:
        request_id: Request identifier
        callback_url: Callback URL to POST to
        result: Query result text
        auth_header: Authorization header (original, may be expired)
        duration: Processing duration in seconds
    """
    try:
        # Get fresh OAuth token for callback (Joule tokens have short TTL)
        try:
            fresh_token = get_fresh_oauth_token()
            auth_header = f"Bearer {fresh_token}"
            logger.info(
                f"[{request_id}] ✅ Using fresh OAuth token for callback")
        except Exception as e:
            logger.warning(
                f"[{request_id}] ⚠️ Failed to get fresh token, using original: {str(e)}")
            # Continue with original auth_header as fallback

        # Prepare callback payload (MATCH JOULE'S EXPECTED STRUCTURE)
        # Joule expects: body.output.result.result
        payload = {
            "output": {
                "result": {
                    "result": result
                }
            },
            "metadata": {
                "request_id": request_id,
                "status": "completed",
                "processing_time_seconds": round(duration, 2),
                "timestamp": datetime.now(timezone.utc).isoformat()
            }
        }

        logger.info(
            f"[{request_id}] POSTing result to callback URL: {callback_url}")
        logger.info(f"[{request_id}] Payload structure: output.result.result")

        # POST to callback URL with fresh OAuth token
        response = requests.post(
            callback_url,
            json=payload,
            headers={
                'Authorization': auth_header,
                'Content-Type': 'application/json',
                'User-Agent': 'EarningsAI-Backend/1.0.162'
            },
            timeout=30
        )

        if response.status_code == 200:
            logger.info(f"[{request_id}] ✅ Callback successful (200 OK)")
        elif response.status_code == 202:
            logger.info(f"[{request_id}] ✅ Callback accepted (202 ACCEPTED)")
        else:
            logger.warning(
                f"[{request_id}] ⚠️ Callback returned {response.status_code}: {response.text[:200]}")

    except requests.exceptions.Timeout:
        logger.error(f"[{request_id}] ❌ Callback timeout after 30s")
    except requests.exceptions.RequestException as e:
        logger.error(f"[{request_id}] ❌ Callback request failed: {str(e)}")
    except Exception as e:
        logger.error(f"[{request_id}] ❌ Callback POST failed: {str(e)}")
        import traceback
        traceback.print_exc()


def post_error_to_callback(request_id, callback_url, error_message, auth_header):
    """
    POST error notification to Joule callback URL.

    Args:
        request_id: Request identifier
        callback_url: Callback URL to POST to
        error_message: Error message text
        auth_header: Authorization header (original, may be expired)
    """
    try:
        # Get fresh OAuth token for error callback too
        try:
            fresh_token = get_fresh_oauth_token()
            auth_header = f"Bearer {fresh_token}"
            logger.info(
                f"[{request_id}] ✅ Using fresh OAuth token for error callback")
        except Exception as e:
            logger.warning(
                f"[{request_id}] ⚠️ Failed to get fresh token for error callback, using original: {str(e)}")

        # Match Joule's expected structure for errors too
        payload = {
            "output": {
                "result": {
                    "error": error_message,
                    "status": "failed"
                }
            },
            "metadata": {
                "request_id": request_id,
                "status": "failed",
                "timestamp": datetime.now(timezone.utc).isoformat()
            }
        }

        logger.info(f"[{request_id}] POSTing error to callback URL")

        response = requests.post(
            callback_url,
            json=payload,
            headers={
                'Authorization': auth_header,
                'Content-Type': 'application/json',
                'User-Agent': 'EarningsAI-Backend/1.0.162'
            },
            timeout=30
        )

        logger.info(
            f"[{request_id}] Error callback completed: {response.status_code}")

    except Exception as e:
        logger.error(f"[{request_id}] Failed to post error callback: {str(e)}")

# ==================== END JOULE ASYNC CALLBACK SUPPORT ====================


@app.route('/api/chat', methods=['POST', 'GET', 'HEAD'])
@require_auth
def chat():
    """
    Process chat queries synchronously (SIMPLIFIED - NO ASYNC CALLBACK)

    v1.0.163-test: Removed async callback logic to test if synchronous mode
    works better with Joule. All requests now processed synchronously.
    """
    logger.info("Chat endpoint accessed")
    try:
        data = request.get_json()
        logger.info(f"Received data: {data}")

        if not data or 'message' not in data:
            logger.warning("Missing 'message' in request")
            return jsonify({"error": "Missing 'message' in request body"}), 400

        user_input = data.get('message', '')

        logger.info("🔄 SYNC MODE: Processing query synchronously")

        # Process query directly - no async, no callbacks
        result = process_query(
            user_input,
            transcript_store=transcript_store,
            non_transcript_store=non_transcript_store,
            excel_non_transcript_store=excel_non_transcript_store if excel_non_transcript_store is not None else None,
            ollama_transcript_store=ollama_transcript_store,
            ollama_non_transcript_store=ollama_non_transcript_store,
            ollama_excel_store=ollama_excel_store
        )

        # CRITICAL FIX (v1.0.164): Strip HTML tags for Joule's LLM
        # Joule's generative AI layer can't handle HTML - it results in empty data
        import re
        clean_result = re.sub(r'<[^>]+>', '', result)  # Remove HTML tags
        clean_result = clean_result.replace('&nbsp;', ' ')
        clean_result = clean_result.replace('&lt;', '<')
        clean_result = clean_result.replace('&gt;', '>')
        clean_result = clean_result.replace('&amp;', '&')
        clean_result = '\n'.join(line.strip() for line in clean_result.split(
            '\n') if line.strip())  # Remove empty lines

        logger.info(
            "✅ Sync processing complete, returning plain text (HTML stripped)")
        return jsonify({"result": clean_result}), 200

    except Exception as e:
        logger.error(f"Error in chat endpoint: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({"error": f"Error processing query: {str(e)}"}), 500


@app.route('/api/chat/agentic', methods=['POST'])
@require_auth
def chat_agentic():
    """
    Process chat queries using the A2A protocol.

    This endpoint routes all chat queries through the A2A system for unified
    task tracking and database persistence.

    SPECIAL HANDLING: Save commands are handled directly (pre-A2A routing)
    to preserve backward compatibility with session document promotion.
    """
    logger.info("=" * 80)
    logger.info("Agentic chat endpoint accessed (A2A MIGRATION)")
    logger.info("=" * 80)

    try:
        data = request.get_json()
        logger.info(f"Received data: {data}")
        if not data or 'message' not in data:
            logger.warning("Missing 'message' in request")
            return jsonify({"error": "Missing 'message' in request body"}), 400

        user_input = data.get('message', '')
        session_id = data.get('session_id', 'default')

        logger.info(f"Processing query with session_id: {session_id}")
        logger.info(f"Query: {user_input[:100]}...")

        # === SPECIAL HANDLING: Document Save Commands ===
        # Check if this is a save command BEFORE routing to A2A
        if is_save_command(user_input):
            logger.info(
                "🔍 Detected save command - handling directly (not via A2A)")

            # Get user ID from auth token
            user_id = request.environ.get(
                'security_context', {}).get('user_id', 'anonymous')

            # Extract filename from session
            filename = extract_filename_from_session(session_id, user_input)

            if not filename:
                error_response = {
                    "result": (
                        "<div style='background: #f44336; padding: 20px; border-radius: 10px; color: white; margin: 10px 0;'>"
                        "<p style='margin: 0;'><strong>✗ No document found in session</strong></p>"
                        "<p style='margin: 5px 0;'>Please upload a document first before trying to save it.</p>"
                        "</div>"
                    ),
                    "metadata": {
                        "agent": "Document Save Handler",
                        "operation": "document_save",
                        "status": "no_document",
                        "error": "No document in session",
                        "protocol": "Direct (Pre-A2A)"
                    }
                }
                return jsonify(error_response), 400

            # Determine action from query
            action = "save_with_embeddings" if any(kw in user_input.lower() for kw in [
                                                   'embedding', 'embeddings']) else "save_only"
            logger.info(f"  Action: {action}")
            logger.info(f"  Filename: {filename}")

            # Promote document using internal helper
            result = promote_session_document_internal(
                session_id=session_id,
                filename=filename,
                action=action,
                user_id=user_id
            )

            # Format and return response
            return format_save_response(result, user_input)

        # === NORMAL A2A ROUTING (for non-save queries) ===
        # Import A2A components
        from a2a.a2a_server import create_task, update_task_status, persist_message_to_db
        from a2a.capability_router import CapabilityRouter
        import time

        # Determine capability from query (simple classification)
        capability = determine_capability_from_query(user_input)
        logger.info(f"🎯 Classified as capability: {capability}")

        # Create A2A task
        start_time = time.time()
        task = create_task(
            capability=capability,
            parameters={'query': user_input, 'session_id': session_id},
            session_id=session_id
        )
        logger.info(f"✅ A2A task created: {task['task_id']}")

        # Persist user message to database (A2A protocol requirement)
        user_msg_id = persist_message_to_db(
            session_id=session_id,
            task_id=task['task_id'],
            role='user',
            content=user_input,
            metadata={'capability': capability}
        )
        if user_msg_id:
            logger.info(f"✅ User message persisted: {user_msg_id}")
        else:
            logger.warning("⚠️  Failed to persist user message")

        # Update task to in_progress
        update_task_status(task['task_id'], 'in_progress')

        # Execute via A2A capability router with pre-loaded vector stores
        try:
            logger.info(
                "✓ Initializing CapabilityRouter with pre-loaded vector stores")
            router = CapabilityRouter(
                transcript_store=transcript_store,
                non_transcript_store=non_transcript_store,
                excel_non_transcript_store=excel_non_transcript_store,
                ollama_transcript_store=ollama_transcript_store,
                ollama_non_transcript_store=ollama_non_transcript_store,
                ollama_excel_store=ollama_excel_store
            )
            result = router.route_capability(
                capability=capability,
                parameters={'query': user_input, 'session_id': session_id}
            )

            # Calculate duration
            duration_ms = int((time.time() - start_time) * 1000)

            # Update task status to completed
            update_task_status(
                task['task_id'],
                'completed',
                result=result.get('result', ''),
                duration_ms=duration_ms
            )

            # Persist assistant response message to database (A2A protocol requirement)
            assistant_msg_id = persist_message_to_db(
                session_id=session_id,
                task_id=task['task_id'],
                role='assistant',
                content=result.get('result', ''),
                metadata={'duration_ms': duration_ms, 'capability': capability}
            )
            if assistant_msg_id:
                logger.info(
                    f"✅ Assistant message persisted: {assistant_msg_id}")
            else:
                logger.warning("⚠️  Failed to persist assistant message")

            logger.info(
                f"✅ A2A task completed: {task['task_id']} ({duration_ms}ms)")

            # Format response to match expected Chat format
            response = {
                "result": result.get('result', ''),
                "metadata": {
                    "agent": "Document Processing Agent",
                    "capability": capability,
                    "task_id": task['task_id'],
                    "processing_time_ms": duration_ms,
                    "agents_used": ["Document Processing Agent"],
                    "protocol": "A2A"
                }
            }

            return jsonify(response), 200

        except Exception as e:
            # Task execution failed
            duration_ms = int((time.time() - start_time) * 1000)
            error_msg = str(e)

            update_task_status(
                task['task_id'],
                'failed',
                error=error_msg,
                duration_ms=duration_ms
            )

            logger.error(f"❌ A2A task failed: {task['task_id']} - {error_msg}")

            return jsonify({
                "error": f"Task execution failed: {error_msg}",
                "metadata": {
                    "task_id": task['task_id'],
                    "capability": capability,
                    "error": error_msg
                }
            }), 500

    except Exception as e:
        logger.error(f"Error in agentic chat endpoint: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({
            "error": f"Error processing query: {str(e)}",
            "metadata": {"error": str(e)}
        }), 500


def is_save_command(query: str) -> bool:
    """
    Detect if query is a document save command.

    Args:
        query: User's query text

    Returns:
        True if query is a save command, False otherwise
    """
    query_lower = query.lower()

    save_keywords = [
        'save the file',
        'save this file',
        'save the document',
        'save this document',
        'save it',
        'save with embedding',
        'save with embeddings',
        'create embedding',
        'create embeddings',
        'store the file',
        'store the document',
        'save permanently',
        'make it permanent'
    ]

    return any(keyword in query_lower for keyword in save_keywords)


def extract_filename_from_session(session_id: str, query: str = None) -> str:
    """
    Extract filename from session documents.

    Args:
        session_id: Session identifier
        query: Optional query text that might contain filename

    Returns:
        Filename if found, None otherwise
    """
    try:
        import os
        import glob

        # Check /tmp/session_files/ directory for session files
        session_files_dir = '/tmp/session_files'

        if os.path.exists(session_files_dir):
            # Look for files matching the session pattern
            pattern = os.path.join(
                session_files_dir, f"session_{session_id}_*")
            matching_files = glob.glob(pattern)

            if matching_files:
                # Extract the original filename from the session file
                # Format: session_{session_id}_{original_filename}
                # Get the first (should be only one for session-only docs)
                session_file = matching_files[0]
                filename = os.path.basename(session_file)

                # Remove the session prefix to get original filename
                prefix = f"session_{session_id}_"
                if filename.startswith(prefix):
                    original_filename = filename[len(prefix):]
                    logger.info(f"Found session file: {original_filename}")
                    return original_filename

        # Fallback: Try AgentTools.get_session_documents (for documents loaded from HANA)
        session_docs = AgentTools.get_session_documents(session_id)

        if not session_docs:
            logger.warning(
                f"No session documents found for session {session_id}")
            return None

        # If only one document, return its filename
        if len(session_docs) == 1:
            return session_docs[0].metadata.get('filename')

        # If multiple documents, try to extract from query
        if query:
            query_lower = query.lower()
            for doc in session_docs:
                filename = doc.metadata.get('filename', '')
                # Check if filename or part of it is mentioned in query
                if filename.lower() in query_lower:
                    return filename

        # Default to most recent document (last in list)
        return session_docs[-1].metadata.get('filename')

    except Exception as e:
        logger.error(f"Error extracting filename from session: {str(e)}")
        import traceback
        traceback.print_exc()
        return None


def format_save_response(result: dict, query: str) -> tuple:
    """
    Format save operation result as JSON response.
    Now includes GateKeeper validation results.

    Args:
        result: Result dictionary from promote_session_document_internal()
        query: Original user query

    Returns:
        Tuple of (response_dict, status_code)
    """
    # Handle GateKeeper rejection
    if result.get('rejected'):
        html_message = (
            f"<div style='background: #f44336; padding: 20px; border-radius: 10px; color: white; margin: 10px 0;'>"
            f"<p style='margin: 0 0 10px 0;'><strong>🚫 Document Rejected by GateKeeper</strong></p>"
            f"<p style='margin: 5px 0;'>{result.get('reason', 'Document rejected due to validation failure')}</p>"
            f"<p style='margin: 5px 0;'>File: <strong>{result.get('filename', 'Unknown')}</strong></p>"
            f"</div>"
        )

        response = {
            "result": html_message,
            "metadata": {
                "agent": "GateKeeper Agent",
                "operation": "document_validation",
                "status": "rejected",
                "filename": result.get('filename'),
                "validation_result": result.get('validation_result'),
                "protocol": "A2A"
            }
        }
        return jsonify(response), 403

    # Handle GateKeeper needs review
    elif result.get('needs_review'):
        options_html = "<ul style='margin: 10px 0;'>"
        for option in result.get('options', []):
            options_html += f"<li style='margin: 5px 0;'>{option}</li>"
        options_html += "</ul>"

        html_message = (
            f"<div style='background: #FF9800; padding: 20px; border-radius: 10px; color: white; margin: 10px 0;'>"
            f"<p style='margin: 0 0 10px 0;'><strong>⚠️ Manual Review Required</strong></p>"
            f"<p style='margin: 5px 0;'>{result.get('reason', 'Document requires manual review')}</p>"
            f"<p style='margin: 5px 0;'>File: <strong>{result.get('filename', 'Unknown')}</strong></p>"
            f"<p style='margin: 10px 0 5px 0;'><strong>Available Options:</strong></p>"
            f"{options_html}"
            f"</div>"
        )

        response = {
            "result": html_message,
            "metadata": {
                "agent": "GateKeeper Agent",
                "operation": "document_validation",
                "status": "needs_review",
                "filename": result.get('filename'),
                "options": result.get('options', []),
                "validation_result": result.get('validation_result'),
                "protocol": "A2A"
            }
        }
        return jsonify(response), 200

    # Handle successful save (GateKeeper approved)
    elif result.get('success'):
        # Determine if embeddings were created
        embeddings_created = result.get('embeddings_created', False)
        action = result.get('action_performed', 'save_only')

        # Format success message with HTML styling
        html_message = (
            f"<div style='background: linear-gradient(135deg, #4CAF50 0%, #45a049 100%); "
            f"padding: 20px; border-radius: 10px; color: white; margin: 10px 0;'>"
            f"<p style='margin: 0 0 10px 0;'><strong>✓ Document Saved Successfully</strong></p>"
            f"<p style='margin: 5px 0;'>File: <strong>{result['filename']}</strong></p>"
            f"<p style='margin: 5px 0;'>Storage: <strong>{'Permanent with embeddings' if embeddings_created else 'Permanent (no embeddings)'}</strong></p>"
            f"<p style='margin: 5px 0;'>Document ID: <strong>{result['doc_id']}</strong></p>"
            f"</div>"
        )

        response = {
            "result": html_message,
            "metadata": {
                "agent": "Document Save Handler",
                "operation": "document_save",
                "doc_id": result['doc_id'],
                "filename": result['filename'],
                "storage_type": result.get('storage_type', 'permanent'),
                "embeddings_created": embeddings_created,
                "action": action,
                "protocol": "Direct (Pre-A2A)"
            }
        }

        return jsonify(response), 200

    elif result.get('exists'):
        # Document already exists
        html_message = (
            f"<div style='background: #FF9800; padding: 20px; border-radius: 10px; color: white; margin: 10px 0;'>"
            f"<p style='margin: 0 0 10px 0;'><strong>⚠ Document Already Exists</strong></p>"
            f"<p style='margin: 5px 0;'>{result.get('message', 'This document has already been saved to permanent storage.')}</p>"
            f"<p style='margin: 5px 0;'>Document ID: <strong>{result.get('doc_id', 'N/A')}</strong></p>"
            f"</div>"
        )

        response = {
            "result": html_message,
            "metadata": {
                "agent": "Document Save Handler",
                "operation": "document_save",
                "status": "already_exists",
                "doc_id": result.get('doc_id'),
                "protocol": "Direct (Pre-A2A)"
            }
        }

        return jsonify(response), 200

    else:
        # Save failed
        error_msg = result.get('error', 'Unknown error occurred')
        html_message = (
            f"<div style='background: #f44336; padding: 20px; border-radius: 10px; color: white; margin: 10px 0;'>"
            f"<p style='margin: 0;'><strong>✗ Failed to save document:</strong> {error_msg}</p>"
            f"</div>"
        )

        response = {
            "result": html_message,
            "error": error_msg,
            "metadata": {
                "agent": "Document Save Handler",
                "operation": "document_save",
                "status": "failed",
                "error": error_msg,
                "protocol": "Direct (Pre-A2A)"
            }
        }

        return jsonify(response), 500


def determine_capability_from_query(query: str) -> str:
    """
    Determine which A2A capability to route the query to.

    Args:
        query: User's query text

    Returns:
        Capability name (vector_search, document_processing, excel_analysis, dublin_core_metadata)
    """
    query_lower = query.lower()

    # Excel-related queries
    if any(kw in query_lower for kw in ['excel', 'spreadsheet', 'xlsx', 'csv', 'table']):
        return 'excel_analysis'

    # Metadata-related queries
    if any(kw in query_lower for kw in ['metadata', 'dublin core', 'document info', 'document details']):
        return 'dublin_core_metadata'

    # Document upload/processing (detected from context, not common in chat)
    if any(kw in query_lower for kw in ['upload', 'process document', 'analyze document']):
        return 'document_processing'

    # Default: vector search (most chat queries are searches)
    return 'vector_search'


# OLD LANGGRAPH ENDPOINT - DEPRECATED in v1.0.35
# Kept for reference, to be removed in future version
@app.route('/api/chat/agentic_old', methods=['POST'])
@require_auth
def chat_agentic_old():
    """
    DEPRECATED: Old LangGraph-based chat endpoint.
    Use /api/chat/agentic (A2A-based) instead.

    This endpoint will be removed in a future version.
    """
    logger.warning(
        "⚠️  DEPRECATED: /api/chat/agentic_old called - use /api/chat/agentic instead")

    try:
        data = request.get_json()
        if not data or 'message' not in data:
            return jsonify({"error": "Missing 'message' in request body"}), 400

        user_input = data.get('message', '')
        session_id = data.get('session_id', 'default')

        # Use the OLD agent system (imported at top of file)
        result = process_query_with_agents(
            user_input,
            transcript_store=transcript_store,
            non_transcript_store=non_transcript_store,
            excel_non_transcript_store=excel_non_transcript_store if excel_non_transcript_store is not None else None,
            session_id=session_id
        )

        # Check if result contains a document promotion request (NEW - Phase 3 & 4)
        try:
            result_text = result.get("result", "")
            # Try to parse as JSON to detect promotion requests
            if result_text.startswith("{") and "document_promotion" in result_text:
                promotion_data = json.loads(result_text)
                if promotion_data.get("type") == "document_promotion":
                    # Execute the promotion
                    logger.info(
                        f"Detected document promotion request: {promotion_data}")

                    promotion_result = promote_session_document_internal(
                        session_id=promotion_data["session_id"],
                        filename=promotion_data["filename"],
                        action=promotion_data["action"],
                        user_id=request.environ.get(
                            'security_context', {}).get('user_id', 'anonymous')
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
                        result["metadata"]["error"] = promotion_result.get(
                            "error")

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

    This function now includes GateKeeper validation before saving to HANA.

    Args:
        session_id: Session identifier
        filename: Filename to promote
        action: "save_only" or "save_with_embeddings"
        user_id: User identifier

    Returns:
        Dict with success status and metadata
    """
    try:
        import os
        import glob

        # First, try to find the document in /tmp/session_files/
        session_files_dir = '/tmp/session_files'
        session_file_path = os.path.join(
            session_files_dir, f"session_{session_id}_{filename}")

        file_content_bytes = None
        file_type = None
        file_size = None

        if os.path.exists(session_file_path):
            # Read the file from disk
            logger.info(f"Found session file on disk: {session_file_path}")
            with open(session_file_path, 'rb') as f:
                file_content_bytes = f.read()

            file_size = os.path.getsize(session_file_path)
            file_type = os.path.splitext(filename)[1].lstrip('.').lower()

            logger.info(
                f"Read session file: {filename} ({file_size} bytes, type: {file_type})")
        else:
            # Fallback: Try AgentTools.get_session_documents (for documents loaded from HANA)
            logger.info(
                f"Session file not found on disk, checking AgentTools session storage")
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

            logger.info(
                f"Found document in AgentTools session storage: {filename}")

            # Get original file bytes from metadata
            file_content_bytes = doc_to_promote.metadata.get(
                'file_content_bytes')
            file_type = doc_to_promote.metadata.get('file_type', 'txt')
            file_size = doc_to_promote.metadata.get('file_size', 0)

            if not file_content_bytes:
                return {
                    "success": False,
                    "error": "Original file content not available in session. Please re-upload the document."
                }

        logger.info(f"Promoting document: {filename}, action: {action}")

        # === GATEKEEPER VALIDATION ===
        # Call GateKeeper agent to validate document before saving to HANA
        logger.info(f"🔍 Calling GateKeeper Agent for validation: {filename}")
        try:
            from agents.gatekeeper.gatekeeper_agent import GateKeeperAgent
            import tempfile

            # Create temporary file for GateKeeper validation
            temp_file = tempfile.NamedTemporaryFile(
                delete=False, suffix=f'.{file_type}')
            temp_file.write(file_content_bytes)
            temp_file.close()

            # Call GateKeeper's validate_document method
            gatekeeper = GateKeeperAgent()
            validation_result = gatekeeper.validate_document(
                file_path=temp_file.name,
                filename=filename,
                file_type=file_type
            )

            # Clean up temp file
            try:
                os.unlink(temp_file.name)
            except:
                pass

            logger.info(
                f"✅ GateKeeper validation result: {validation_result.get('validation_result')}")

            # Handle validation decision
            decision = validation_result.get('validation_result')

            if decision == 'REJECTED':
                logger.warning(
                    f"❌ Document rejected by GateKeeper: {filename}")
                return {
                    "success": False,
                    "rejected": True,
                    "reason": validation_result.get('reason', 'Document rejected by GateKeeper'),
                    "validation_result": validation_result,
                    "filename": filename
                }

            elif decision == 'NEEDS_REVIEW':
                logger.info(f"⚠️ Document needs manual review: {filename}")
                return {
                    "success": False,
                    "needs_review": True,
                    "reason": validation_result.get('reason', 'Document requires manual review'),
                    "options": validation_result.get('options', []),
                    "validation_result": validation_result,
                    "filename": filename
                }

            elif decision == 'APPROVED':
                logger.info(
                    f"✅ Document approved by GateKeeper: {filename} (confidence: {validation_result.get('confidence', 0)}%)")
                # Continue with normal save flow

            else:
                logger.warning(
                    f"⚠️ Unknown validation decision: {decision}, proceeding with save")

        except Exception as e:
            logger.error(f"⚠️ GateKeeper validation failed: {str(e)}")
            logger.error(
                f"Proceeding with document save anyway (fail-safe mode)")
            import traceback
            traceback.print_exc()
            # Continue with save despite validation failure (fail-safe)

        # Check for duplicates
        import hashlib
        content_hash = hashlib.md5(file_content_bytes).hexdigest()
        duplicate_doc_id = blob_manager.check_duplicate(content_hash, user_id)

        if duplicate_doc_id:
            logger.info(
                f"Document '{filename}' already exists in HANA with doc_id={duplicate_doc_id}")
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
        logger.info(
            f"✓ Document saved to HANA BLOB: doc_id={doc_id} (promoted from session {session_id})")

        # Handle embedding creation if requested
        embeddings_created = False
        if action == 'save_with_embeddings':
            logger.info(
                f"Creating embeddings for document: {filename} (doc_id={doc_id})")

            try:
                # Create embeddings for the saved document WITHOUT calling process_uploaded_document
                # to avoid creating a duplicate entry
                if document_orchestrator:
                    # Retrieve file as temp file
                    temp_file_path = blob_manager.create_temp_file(doc_id)

                    if temp_file_path:
                        logger.info(
                            f"Retrieved document as temp file: {temp_file_path}")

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
                            logger.info(
                                f"Calling process_and_store_embeddings for {filename} (promotion)")
                            logger.info(f"  temp_dir: {temp_dir}")
                            logger.info(
                                f"  Files in temp_dir: {os.listdir(temp_dir)}")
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
                                logger.info(
                                    f"✓ Embeddings creation confirmed for {filename}")

                                # Update document status in database
                                blob_manager.update_document_status(
                                    doc_id, "complete")
                                logger.info(
                                    f"✓ Document status updated to 'complete'")

                                # Reload vector stores to include new embeddings
                                global transcript_store, non_transcript_store, excel_non_transcript_store
                                logger.info(
                                    "Reloading vector stores to include new embeddings...")
                                transcript_store, non_transcript_store, excel_non_transcript_store = load_vector_stores(
                                    AIC_CREDENTIALS=GV_AIC_CREDENTIALS)
                                logger.info("✓ Vector stores reloaded")
                            else:
                                logger.warning(
                                    f"⚠ Embeddings not found in database after processing for {filename}")
                                # embeddings_created stays False

                        finally:
                            # Cleanup temp directory
                            shutil.rmtree(temp_dir, ignore_errors=True)
                            logger.info(
                                f"Cleaned up temp directory: {temp_dir}")

                    else:
                        logger.error(
                            f"Failed to retrieve document from BLOB storage")
                else:
                    logger.warning(
                        "Document orchestrator not available, skipping embeddings")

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


@app.route('/api/load-document-to-session', methods=['POST'])
@require_auth
def load_document_to_session():
    """
    Load a document from HANA into session storage for querying.

    This endpoint is called when user clicks "Chat" button on a document
    in the Document Library. It fetches the document from HANA and loads
    it into session storage so the user can query it.

    Request body:
        {
            "doc_id": "document-uuid",
            "session_id": "session-uuid"
        }

    Returns:
        Success/error response with document metadata
    """
    logger.info("Load document to session endpoint accessed")
    try:
        data = request.get_json()
        logger.info(f"Received load-to-session request: {data}")

        if not data:
            return jsonify({"error": "Missing request body"}), 400

        doc_id = data.get('doc_id')
        session_id = data.get('session_id')

        if not doc_id or not session_id:
            return jsonify({
                "error": "Missing required fields: doc_id and session_id"
            }), 400

        # Fetch document from HANA
        try:
            file_content, metadata = blob_manager.get_file_from_hana(doc_id)
        except FileNotFoundError:
            return jsonify({
                "error": f"Document not found: {doc_id}"
            }), 404
        except Exception as e:
            logger.error(f"Error fetching document from HANA: {str(e)}")
            return jsonify({
                "error": f"Failed to fetch document: {str(e)}"
            }), 500

        filename = metadata["filename"]
        file_type = metadata["file_type"]
        file_size = metadata["file_size"]

        logger.info(
            f"Fetched document from HANA: {filename} ({file_size} bytes)")

        # Extract text content based on file type
        text_content = ""
        try:
            if file_type.lower() == 'pdf':
                import io
                from PyPDF2 import PdfReader
                pdf_reader = PdfReader(io.BytesIO(file_content))
                text_content = "\n\n".join(
                    [page.extract_text() for page in pdf_reader.pages])
            elif file_type.lower() == 'txt':
                text_content = file_content.decode('utf-8')
            elif file_type.lower() in ['doc', 'docx']:
                import io
                import docx
                doc = docx.Document(io.BytesIO(file_content))
                text_content = "\n\n".join(
                    [paragraph.text for paragraph in doc.paragraphs])
            else:
                text_content = f"File: {filename} (content extraction not supported for {file_type})"
                logger.warning(
                    f"Content extraction not supported for {file_type}")

            logger.info(
                f"Extracted {len(text_content)} characters from {filename}")

        except Exception as e:
            logger.error(f"Error extracting text from {filename}: {str(e)}")
            text_content = f"Error extracting content: {str(e)}"

        # Create Document object and store in session
        from langchain.schema import Document

        doc = Document(
            page_content=text_content,
            metadata={
                "filename": filename,
                "file_type": file_type,
                "file_size": file_size,
                "doc_id": doc_id,
                "session_id": session_id,
                "storage_type": "permanent",  # Mark as permanent since it's from HANA
                "file_content_bytes": file_content,  # Store for potential promotion
                "upload_date": metadata.get("upload_date"),
                "status": metadata.get("status")
            }
        )

        # Store in session using AgentTools
        success = AgentTools.store_session_document(session_id, doc)

        if success:
            logger.info(
                f"✅ Document loaded to session: {filename} (session={session_id})")
            return jsonify({
                "success": True,
                "message": f"Document '{filename}' loaded into session",
                "doc_id": doc_id,
                "filename": filename,
                "file_type": file_type,
                "file_size": file_size,
                "session_id": session_id,
                "storage_type": "permanent",
                "text_length": len(text_content)
            }), 200
        else:
            logger.error(f"Failed to store document in session: {filename}")
            return jsonify({
                "error": "Failed to store document in session"
            }), 500

    except Exception as e:
        logger.error(f"Error loading document to session: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({
            "error": f"Failed to load document: {str(e)}",
            "details": str(e)
        }), 500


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
        user_id = request.environ.get(
            'security_context', {}).get('user_id', 'anonymous')

        # Use internal helper to perform the promotion
        result = promote_session_document_internal(
            session_id, filename, action, user_id)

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
        user_id = request.environ.get(
            'security_context', {}).get('user_id', None)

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

        logger.info(
            f"Document viewed inline: {doc_id} ({metadata['filename']})")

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


# DEPRECATED: This route has been replaced by api_proxy.upload_document
# The new route in api_proxy.py includes A2A task tracking
# Keeping this commented out to avoid routing conflicts
# @app.route('/api/upload', methods=['POST'])
# @require_auth
def upload_file_deprecated():
    client_ip = request.remote_addr
    logger.info(f"Received upload request from {client_ip}")
    current_time = int(time.time())
    hour_ago = current_time - 3600

    try:
        # Clean up old upload counts
        upload_counts[client_ip] = [
            t for t in upload_counts.get(client_ip, []) if t > hour_ago]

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
                details={"filename": file.filename, "extension": file_ext,
                         "allowed": list(ALLOWED_EXTENSIONS)}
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
                details={"filename": filename,
                         "size": file_size, "max_size": MAX_FILE_SIZE}
            )

        # Read file content
        file_content = file.read()

        # Get user ID from auth token (if available)
        user_id = request.environ.get(
            'security_context', {}).get('user_id', 'anonymous')

        # NEW: Check storage preference (Phase 1 & 2)
        # Default to embeddings for backwards compatibility
        storage_type = request.form.get('storage_type', 'create_embeddings')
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
                    text_content = "\n\n".join(
                        [page.extract_text() for page in pdf_reader.pages])
                elif file_ext in ['.txt']:
                    text_content = file_content.decode('utf-8')
                elif file_ext in ['.doc', '.docx']:
                    # Extract text from Word document
                    import io
                    import docx
                    doc = docx.Document(io.BytesIO(file_content))
                    text_content = "\n\n".join(
                        [paragraph.text for paragraph in doc.paragraphs])
                else:
                    text_content = f"File: {filename} (content extraction not supported for {file_ext})"
                    logger.warning(
                        f"Content extraction not supported for {file_ext}")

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
            overwrite = request.form.get(
                'overwrite', 'false').lower() == 'true'
            logger.info(
                f"File {filename} already exists (doc_id={duplicate_doc_id}), overwrite={overwrite}")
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
                logger.info(
                    f"🤖 Starting embedding creation for {filename} (doc_id={doc_id})")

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
                        logger.info(
                            f"Calling process_and_store_embeddings for {filename}")
                        logger.info(f"  temp_dir: {temp_dir}")
                        logger.info(
                            f"  Files in temp_dir: {os.listdir(temp_dir)}")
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
                            logger.info(
                                f"✓ Embedding creation confirmed for {filename}")
                        else:
                            processing_result = {
                                "status": "error",
                                "doc_id": doc_id,
                                "error": "Embeddings not found in database after processing"
                            }
                            logger.warning(
                                f"⚠ Embedding creation called but embeddings not found in DB for {filename}")

                    finally:
                        # Cleanup temp directory
                        shutil.rmtree(temp_dir, ignore_errors=True)
                        logger.info(f"Cleaned up temp directory: {temp_dir}")
                else:
                    logger.error(
                        f"Failed to retrieve document from BLOB for embedding processing")
                    processing_result = {
                        "status": "error",
                        "error": "Failed to retrieve document from BLOB storage"
                    }

            except Exception as e:
                logger.error(
                    f"❌ Agent processing failed for {filename}: {str(e)}")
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
                embeddings_info = processing_result.get(
                    "stages", {}).get("embeddings", {})
                chunks_stored = embeddings_info.get("embeddings_stored", 0)
                response_data["message"] = (
                    f"File '{filename}' uploaded and processed successfully. "
                    f"{chunks_stored} embeddings generated and stored."
                )

                # Update document status in database
                try:
                    blob_manager.update_document_status(doc_id, "complete")
                    logger.info(
                        f"✓ Document status updated to 'complete' in database")
                except Exception as e:
                    logger.error(f"Failed to update document status: {str(e)}")

                # CRITICAL: Reload vector stores to include new embeddings
                logger.info(
                    "🔄 Reloading vector stores to include new embeddings...")
                global transcript_store, non_transcript_store, excel_non_transcript_store
                try:
                    transcript_store, non_transcript_store, excel_non_transcript_store = load_vector_stores(
                        AIC_CREDENTIALS=GV_AIC_CREDENTIALS)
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
                    blob_manager.update_document_status(
                        doc_id, "error", error_message=error_msg)
                    logger.info(
                        f"✓ Document status updated to 'error' in database")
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

        logger.info(
            f"Upload successful: {filename} (doc_id={doc_id}, status={response_data['status']})")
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
            overwrite = request.form.get(
                'overwrite', 'false').lower() == 'true'
            logger.info(
                f"File {filename} exists in {target_dir}, overwrite={overwrite}")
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
    cleanup_directories()  # Cleanup the Directories at the Start and the End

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
        logger.info(
            "Step 5: Invalid data type for downloaded files. Exiting process.")
        return jsonify({"error": "Failed to download files or invalid data type returned."}), 500

    logger.info(
        f"Step 6: Downloaded {len(downloaded_files)} files: {downloaded_files}")

    all_successful_files = True  # Track overall success
    successful_files = []
    failed_files = []  # Track failed files

    # Step 2: Categorize files
    logger.info("Step 7: Categorizing files")
    transcripts = [f for f in downloaded_files if f.endswith(
        ('.txt', '.docx', '.doc'))]
    non_transcripts = [
        f for f in downloaded_files if f.endswith(('.pdf', '.xlsx'))]
    images = [f for f in downloaded_files if f.endswith(
        tuple(IMAGE_EXTENSIONS))]

    logger.info(
        f"Step 8: Categorized files - Transcripts: {len(transcripts)}, Non-Transcripts: {len(non_transcripts)}, Images: {len(images)}")

    # Step 8.1: Skip embedding generation for image files only
    if images:
        logger.info(
            f"Step 8.1: {len(images)} image file(s) detected. Skipping embedding generation for them.")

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
                    logger.warning(
                        f"Failed to update status for image {short_name}")
            else:
                logger.warning(
                    f"No mapping found for image file: {short_name}")

    # Filter out image files before embedding loop
    files_to_process = [f for f in downloaded_files if f not in images]

    # Step 3: Process and store embeddings for each category
    for file_path in files_to_process:
        try:
            logger.info(f"Step 9: Processing file: {file_path}")
            process_and_store_embeddings(
                directory_path=os.path.dirname(file_path))
            logger.info(
                f"Step 10: Successfully processed and stored embeddings for file: {file_path}")
            successful_files.append(file_path)
        except Exception as e:
            logger.info(
                f"Step 11: Error processing file {file_path}: {e}", exc_info=True)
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
    file_mappings = get_file_mappings()

    # Update successful files to Completed
    for filename in successful_files:
        short_name = os.path.basename(filename)
        if short_name in file_mappings:
            file_id = file_mappings[short_name]
            if update_file_status(file_id, "Completed"):
                logger.info(f"Updated status to Completed for {short_name}")
            else:
                logger.warning(
                    f"Failed to update status to Completed for {short_name}")
        else:
            logger.warning(
                f"No mapping found for successful file: {short_name}")

    # Update failed files to Failed
    for filename in failed_files:
        short_name = os.path.basename(filename)
        if short_name in file_mappings:
            file_id = file_mappings[short_name]
            if update_file_status(file_id, "Failed"):
                logger.info(f"Updated status to Failed for {short_name}")
            else:
                logger.warning(
                    f"Failed to update status to Failed for {short_name}")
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


# v1.0.118: REMOVED duplicate /api/consent/respond endpoint
# This endpoint was shadowing the api_proxy.py implementation (lines 464-507)
# which contains the correct ProgressStreamer logic for consent workflow.
# Consent responses now handled exclusively by api_proxy Blueprint.
@app.route('/api/agent-capabilities', methods=['GET'])
def get_agent_capabilities():
    """
    Get list of agent capabilities from agent_card.json

    Returns:
        List of capabilities with descriptions and schemas
    """
    try:
        import os
        agent_card_path = os.path.join(
            os.path.dirname(__file__), 'a2a', 'agent_card.json')

        with open(agent_card_path, 'r') as f:
            agent_card = json.load(f)

        capabilities = agent_card.get('agentCard', {}).get('capabilities', [])

        # Format capabilities for UI
        formatted_capabilities = []
        for cap in capabilities:
            formatted_capabilities.append({
                'name': cap.get('name'),
                'display_name': cap.get('name', '').replace('_', ' ').title(),
                'description': cap.get('description'),
                'input_schema': cap.get('input_schema'),
                'output_schema': cap.get('output_schema')
            })

        return jsonify({
            'success': True,
            'count': len(formatted_capabilities),
            'capabilities': formatted_capabilities
        }), 200

    except Exception as e:
        logger.error(f"Error getting agent capabilities: {str(e)}")
        return jsonify({
            'error': 'Failed to retrieve agent capabilities',
            'message': str(e)
        }), 500


@app.route('/api/agent-health/metrics', methods=['GET'])
@require_auth
def get_agent_health_metrics():
    """
    Get agent health metrics from A2A_TASKS table

    Returns:
        Real metrics: total tasks, success rate, avg execution time, per-capability stats
    """
    conn = None
    cursor = None
    try:
        # Use get_db_connection() from db_connection.py (same as blob_manager)
        # This uses EARNINGS_HDB destination with DBADMIN credentials
        conn = get_db_connection()
        if not conn:
            return jsonify({
                'error': 'Database not available',
                'message': 'HANA connection not initialized'
            }), 503

        cursor = conn.cursor()
        cursor.execute("SET SCHEMA EARNINGSAI_ECOSYSTEM")

        # Get overall metrics
        cursor.execute("""
            SELECT
                COUNT(*) as total_tasks,
                SUM(CASE WHEN STATUS = 'completed' THEN 1 ELSE 0 END) as completed_tasks,
                SUM(CASE WHEN STATUS = 'failed' THEN 1 ELSE 0 END) as failed_tasks,
                AVG(CASE WHEN DURATION_MS IS NOT NULL THEN DURATION_MS ELSE 0 END) as avg_duration_ms
            FROM A2A_TASKS
        """)
        overall = cursor.fetchone()

        total_tasks = overall[0] if overall[0] else 0
        completed = overall[1] if overall[1] else 0
        failed = overall[2] if overall[2] else 0
        avg_duration = int(overall[3]) if overall[3] else 0

        # Get per-capability metrics
        cursor.execute("""
            SELECT
                CAPABILITY,
                COUNT(*) as task_count,
                SUM(CASE WHEN STATUS = 'completed' THEN 1 ELSE 0 END) as completed,
                SUM(CASE WHEN STATUS = 'failed' THEN 1 ELSE 0 END) as failed,
                AVG(CASE WHEN DURATION_MS IS NOT NULL THEN DURATION_MS ELSE 0 END) as avg_duration
            FROM A2A_TASKS
            GROUP BY CAPABILITY
        """)
        capability_rows = cursor.fetchall()

        capabilities_metrics = []
        for row in capability_rows:
            cap_total = row[1] if row[1] else 0
            cap_completed = row[2] if row[2] else 0
            success_rate = (cap_completed / cap_total *
                            100) if cap_total > 0 else 0

            capabilities_metrics.append({
                'name': row[0],
                'total_executions': cap_total,
                'successful': cap_completed,
                'failed': row[3] if row[3] else 0,
                'success_rate': round(success_rate, 1),
                'avg_execution_time_ms': int(row[4]) if row[4] else 0
            })

        # Get recent tasks (last 10)
        cursor.execute("""
            SELECT
                TASK_ID,
                CAPABILITY,
                STATUS,
                CREATED_AT,
                COMPLETED_AT,
                DURATION_MS
            FROM A2A_TASKS
            ORDER BY CREATED_AT DESC
            LIMIT 10
        """)
        recent_rows = cursor.fetchall()

        recent_tasks = []
        for row in recent_rows:
            recent_tasks.append({
                'task_id': row[0],
                'capability': row[1],
                'status': row[2],
                'created_at': row[3].isoformat() if row[3] else None,
                'completed_at': row[4].isoformat() if row[4] else None,
                'duration_ms': row[5] if row[5] else 0
            })

        # Calculate overall success rate
        success_rate = (completed / total_tasks *
                        100) if total_tasks > 0 else 0

        return jsonify({
            'success': True,
            'metrics': {
                'total_tasks': total_tasks,
                'completed_tasks': completed,
                'failed_tasks': failed,
                'success_rate': round(success_rate, 1),
                'avg_execution_time_ms': avg_duration
            },
            'capabilities': capabilities_metrics,
            'recent_tasks': recent_tasks
        }), 200

    except Exception as e:
        logger.error(f"Error getting agent health metrics: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'error': 'Failed to retrieve agent health metrics',
            'message': str(e)
        }), 500
    finally:
        if cursor:
            cursor.close()
        if conn:
            release_db_connection(conn)


@app.route('/api/dashboard/stats', methods=['GET'])
@require_auth
def get_dashboard_stats():
    """
    Get dashboard statistics from A2A_TASKS, registry, and other tables

    Returns:
        Real dashboard stats: active sessions, documents processed, agent utilization
    """
    conn = None
    cursor = None
    try:
        # Use get_db_connection() from db_connection.py (same as blob_manager)
        # This uses EARNINGS_HDB destination with DBADMIN credentials
        conn = get_db_connection()
        if not conn:
            return jsonify({
                'error': 'Database not available',
                'message': 'HANA connection not initialized'
            }), 503

        cursor = conn.cursor()
        cursor.execute("SET SCHEMA EARNINGSAI_ECOSYSTEM")

        # Get total tasks
        cursor.execute("SELECT COUNT(*) FROM A2A_TASKS")
        result = cursor.fetchone()
        total_tasks = result[0] if result else 0

        # Get tasks created today
        cursor.execute("""
            SELECT COUNT(*) FROM A2A_TASKS 
            WHERE CAST(CREATED_AT AS DATE) = CURRENT_DATE
        """)
        result = cursor.fetchone()
        tasks_today = result[0] if result else 0

        # Get unique sessions
        cursor.execute("SELECT COUNT(DISTINCT SESSION_ID) FROM A2A_TASKS")
        result = cursor.fetchone()
        active_sessions = result[0] if result else 0

        # Get total documents from HANA blob storage
        try:
            cursor.execute(
                "SELECT COUNT(*) FROM EARNINGSAI_ECOSYSTEM.DOCUMENTS")
            result = cursor.fetchone()
            total_documents = result[0] if result else 0
        except:
            total_documents = 0

        # Get active agents from REGISTRY (Phase 1)
        try:
            from a2a.registry import _registry
            registry_info = _registry.get_registry_info()
            active_agents = registry_info.get('active_agents', 0)
            logger.info(f"Active agents from registry: {active_agents}")
        except Exception as e:
            logger.warning(f"Failed to get registry info: {e}")
            active_agents = 1  # Fallback to 1

        # Get tasks by status
        cursor.execute("""
            SELECT STATUS, COUNT(*) as count
            FROM A2A_TASKS
            GROUP BY STATUS
        """)
        status_rows = cursor.fetchall()

        tasks_by_status = {}
        for row in status_rows:
            tasks_by_status[row[0]] = row[1]

        return jsonify({
            'success': True,
            'stats': {
                'total_tasks': total_tasks,
                'tasks_today': tasks_today,  # NEW: Tasks created today
                'active_sessions': active_sessions,
                'total_documents': total_documents,
                'active_agents': active_agents,  # Now from registry!
                'tasks_by_status': tasks_by_status
            }
        }), 200

    except Exception as e:
        logger.error(f"Error getting dashboard stats: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'error': 'Failed to retrieve dashboard stats',
            'message': str(e)
        }), 500
    finally:
        if cursor:
            cursor.close()
        if conn:
            release_db_connection(conn)


@app.route('/api/agents/list', methods=['GET'])
@require_auth
def list_agents():
    """
    Get list of all registered agents from A2A registry (Phase 2)

    Query parameters:
    - capability: Filter by capability (optional)

    Returns:
        List of registered agents with their capabilities and status
    """
    try:
        from a2a.registry import _registry

        # Get capability filter if provided
        capability = request.args.get('capability')

        # Get agents from registry - returns list of agent cards directly
        agents = _registry.list_agents(capability=capability)

        # Get registry info
        registry_info = _registry.get_registry_info()

        # Log raw agent data for debugging
        logger.info(f"Raw agents from registry: {len(agents)} agents")
        if agents:
            logger.info(f"First agent structure: {agents[0]}")

        # Format agents for UI
        # Note: list_agents() returns agent cards directly, not wrapped in agent_data
        formatted_agents = []
        for agent_card_wrapper in agents:
            # Extract the actual agent card from the wrapper
            agent_card = agent_card_wrapper.get('agentCard', {})

            formatted_agents.append({
                'agentCard': agent_card,  # Keep agentCard wrapper for UI compatibility
                'id': agent_card.get('id'),
                'name': agent_card.get('name'),
                'description': agent_card.get('description'),
                'version': agent_card.get('version'),
                'capabilities': agent_card.get('capabilities', []),
                'capability_count': len(agent_card.get('capabilities', [])),
                'status': 'active'  # From registry
            })

        logger.info(f"Formatted {len(formatted_agents)} agents for UI")

        return jsonify({
            'success': True,
            'agents': formatted_agents,
            'total': len(formatted_agents),
            'registry_info': registry_info
        }), 200

    except Exception as e:
        logger.error(f"Error listing agents: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'error': 'Failed to retrieve agents from registry',
            'message': str(e)
        }), 500


@app.route('/api/conversation/history/<session_id>', methods=['GET'])
@require_auth
def get_conversation_history_api(session_id):
    """
    Get conversation history for a session.

    This endpoint retrieves all messages (user queries and assistant responses)
    for a given session from the A2A_MESSAGES table.

    Query parameters:
    - limit: Maximum number of messages to return (default: 50)
    - format: 'full' or 'compact' (default: 'compact')

    Returns:
        JSON response with conversation history
    """
    try:
        from a2a.a2a_server import get_conversation_history

        # Get query parameters
        limit = int(request.args.get('limit', 50))
        format_type = request.args.get('format', 'compact')

        # Retrieve conversation history
        messages = get_conversation_history(session_id, limit=limit)

        # Format messages based on requested format
        if format_type == 'compact':
            # Compact format: only role, content, and timestamp
            formatted_messages = [
                {
                    'role': msg['role'],
                    'content': msg['content'],
                    'timestamp': msg['timestamp']
                }
                for msg in messages
            ]
        else:
            # Full format: all fields including metadata
            formatted_messages = messages

        logger.info(
            f"Retrieved {len(formatted_messages)} messages for session {session_id}")

        return jsonify({
            'success': True,
            'session_id': session_id,
            'message_count': len(formatted_messages),
            'messages': formatted_messages
        }), 200

    except Exception as e:
        logger.error(f"Error retrieving conversation history: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'error': 'Failed to retrieve conversation history',
            'message': str(e)
        }), 500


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


# ==================== JOULE A2A INTEGRATION (v1.0.169) ====================

@app.route('/joule/message/send', methods=['POST'])
def joule_message_send():
    """
    SAP Joule A2A Integration - JSON-RPC 2.0 Endpoint

    This endpoint receives JSON-RPC 2.0 requests from SAP Joule and routes
    them to the existing LangGraph agent system, returning responses in
    JSON-RPC format with contextId/taskId for multi-turn conversations.

    Request format (JSON-RPC 2.0):
    {
        "jsonrpc": "2.0",
        "id": "request-uuid",
        "method": "message/send",
        "params": {
            "message": [{"type": "text", "text": "user query"}],
            "contextId": "conversation-uuid",
            "taskId": "task-uuid"
        }
    }

    Response format (JSON-RPC 2.0):
    {
        "jsonrpc": "2.0",
        "id": "request-uuid",
        "result": {
            "message": [{"type": "text", "text": "agent response"}],
            "context": {...}
        }
    }
    """
    logger.info("=" * 80)
    logger.info("🌉 JOULE A2A ENDPOINT CALLED: /joule/message/send")
    logger.info("=" * 80)

    try:
        # Get JSON-RPC request
        raw_request = request.get_json()

        if not raw_request:
            logger.error("No JSON body in request")
            return jsonify({
                "jsonrpc": "2.0",
                "id": None,
                "error": {
                    "code": -32700,
                    "message": "Parse error: Invalid JSON"
                }
            }), 400

        logger.info(f"Received Joule request: id={raw_request.get('id')}")

        # Import Joule gateway
        from joule.joule_gateway import handle_joule_request
        import asyncio

        # Process request through Joule gateway (run async in sync context)
        response = asyncio.run(handle_joule_request(raw_request))

        # Return JSON-RPC response
        status_code = 200 if "result" in response else 500
        logger.info(f"Returning Joule response: status={status_code}")

        return jsonify(response), status_code

    except Exception as e:
        logger.error(f"❌ Joule endpoint error: {str(e)}")
        import traceback
        traceback.print_exc()

        # Return JSON-RPC error
        return jsonify({
            "jsonrpc": "2.0",
            "id": raw_request.get('id') if raw_request else None,
            "error": {
                "code": -32603,
                "message": f"Internal server error: {str(e)}"
            }
        }), 500

# ==================== END JOULE A2A INTEGRATION ====================


if __name__ == '__main__':
    port = int(os.environ.get('PORT', 8080))
    logger.info(f"Starting Flask app on port {port}")
    for rule in app.url_map.iter_rules():
        logger.info(f"Registered rule: {rule}")
    app.run(host='0.0.0.0', port=port, debug=False)
