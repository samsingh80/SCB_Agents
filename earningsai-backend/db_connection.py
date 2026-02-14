import atexit
from destination_srv import get_destination_service_credentials, generate_token, fetch_destination_details, extract_hana_credentials, extract_aicore_credentials
import os
import json
import threading
import logging
from gen_ai_hub.proxy.core import proxy_clients
from hdbcli import dbapi
from langchain_community.vectorstores import HanaDB
from gen_ai_hub.proxy.langchain.init_models import init_embedding_model
from logger_setup import get_logger
from dotenv import load_dotenv
from env_config import TABLE_NAMES, EMBEDDING_MODEL, EMBEDDING_DEPLOYMENT_ID
# from server import GV_AIC_CREDENTIALS
import hashlib
from datetime import datetime, timezone
from typing import Optional, Dict, Any, List
# from server import GV_AIC_CREDENTIALS

# Load environment variables from .env file
# load_dotenv()
logger = get_logger()  # Initialize logger for this module

# Global variable for HANA DB configuration (dictionary)
HANA_CREDENTIALS = None  # Will hold the full credentials dict

# ORCHESTRATION_SERVICE_URL = os.environ.get('ORCHESTRATION_SERVICE_URL')

# --- HANA CREDENTIALS FROM DESTINATION SERVICES ---

# Load VCAP_SERVICES from environment (Cloud Foundry service bindings)
vcap_services = os.environ.get("VCAP_SERVICES")
logger.info(
    "===>DB_Connections => GET HANA CREDENTIALS FROM DESTINATION SERVICES<===")

# Extract destination service credentials from VCAP_SERVICES
# This will provide the auth URL, client ID/secret, and base URL for destination service

# Parse destination service credentials
destination_service_credentials = get_destination_service_credentials(
    vcap_services)
logger.info(
    f"Destination Service Credentials: {destination_service_credentials}")

# Generate OAuth token for destination service using client credentials
try:
    oauth_token = generate_token(
        uri=destination_service_credentials['dest_auth_url'] + "/oauth/token",
        client_id=destination_service_credentials['clientid'],
        client_secret=destination_service_credentials['clientsecret']
    )
    logger.info("OAuth token generated successfully for destination service.")
except Exception as e:
    logger.info(f"Error generating OAuth token: {str(e)}")
    oauth_token = None

# Get HANA credentials ONLY from EARNINGS_HDB destination
HANA_CREDENTIALS = None

if oauth_token:
    try:
        dest_HDB = 'EARNINGS_HDB'
        logger.info(
            f"Attempting to fetch HANA credentials from destination: {dest_HDB}")

        hana_dest_details = fetch_destination_details(
            uri=destination_service_credentials['dest_base_url'],
            name=dest_HDB,
            token=oauth_token
        )

        HANA_CREDENTIALS = extract_hana_credentials(hana_dest_details)

        if HANA_CREDENTIALS and HANA_CREDENTIALS.get('address'):
            logger.info(
                f"✅ HANA credentials loaded from DESTINATION '{dest_HDB}': host={HANA_CREDENTIALS.get('address')}, schema={HANA_CREDENTIALS.get('schema')}")
        else:
            logger.error(
                f"❌ Destination '{dest_HDB}' exists but credentials are incomplete")
            HANA_CREDENTIALS = None

    except Exception as e:
        logger.error(
            f"❌ Failed to fetch credentials from destination EARNINGS_HDB: {str(e)}")
        HANA_CREDENTIALS = None
else:
    logger.error("❌ No OAuth token available for destination service")

if not HANA_CREDENTIALS:
    logger.error(
        "❌ HANA credentials not available - database connection will fail")

# Get AI Core credentials from Destination Service (same pattern as scripts/embedding_storer.py)
AIC_CREDENTIALS_FROM_DEST = None
if oauth_token:
    try:
        dest_AIC = "EARNINGS_AIC"
        aicore_details = fetch_destination_details(
            destination_service_credentials['dest_base_url'],
            dest_AIC,
            oauth_token
        )
        AIC_CREDENTIALS_FROM_DEST = extract_aicore_credentials(aicore_details)
        logger.info(
            f"AI Core credentials loaded from Destination Service EARNINGS_AIC: base_url={AIC_CREDENTIALS_FROM_DEST.get('aic_base_url')}")
    except Exception as e:
        logger.error(
            f"Failed to load AI Core credentials from Destination Service: {str(e)}")
        AIC_CREDENTIALS_FROM_DEST = None

# Custom Connection Pool Implementation


class ConnectionPool:
    def __init__(self, max_connections=20):
        self.max_connections = max_connections
        self.pool = []
        self.lock = threading.Lock()

    def get_connection(self):
        """Fetch a connection from the pool or create a new one if necessary."""
        with self.lock:
            if self.pool:
                logger.debug("Reusing connection from pool")
                return self.pool.pop()
            else:
                logger.debug("Creating a new connection")
                return self._create_connection()

    def release_connection(self, conn):
        """Release a connection back to the pool."""
        with self.lock:
            if conn and len(self.pool) < self.max_connections:
                self.pool.append(conn)
                logger.debug("Connection released back to pool")
            else:
                if conn:
                    conn.close()
                    logger.debug(
                        "Connection closed as pool is full or conn is None")
                else:
                    logger.debug("No connection to release")

    def _create_connection(self):
        """Create a new database connection."""
        try:
            # Use HANA_CREDENTIALS dictionary directly
            if not HANA_CREDENTIALS or not all([HANA_CREDENTIALS.get(k) for k in ['address', 'user', 'password', 'port', 'schema']]) or HANA_CREDENTIALS['address'] == 'default-hana-host':
                logger.warning(
                    "HANA credentials not properly initialized; skipping connection creation")
                return None
            conn = dbapi.connect(
                address=HANA_CREDENTIALS['address'],
                port=int(HANA_CREDENTIALS['port']),
                user=HANA_CREDENTIALS['user'],
                password=HANA_CREDENTIALS['password']
            )
            # CRITICAL: Set the schema after connecting
            cursor = conn.cursor()
            cursor.execute("SET SCHEMA EARNINGSAI_ECOSYSTEM")
            cursor.close()
            logger.info(
                "Database connection established successfully with schema: EARNINGSAI_ECOSYSTEM")
            return conn
        except Exception as e:
            logger.info(f"Failed to establish database connection: {e}")
            return None

    def close_all_connections(self):
        """Close all connections in the pool."""
        with self.lock:
            for conn in self.pool:
                try:
                    conn.close()
                    logger.info("Closed connection from pool")
                except Exception as e:
                    logger.info(f"Error closing connection: {e}")
            self.pool.clear()


# Initialize the global connection pool
connection_pool = ConnectionPool(max_connections=20)


def get_db_connection():
    """Fetch a connection from the global connection pool."""
    logger.debug("Fetching connection from pool")
    return connection_pool.get_connection()


def release_db_connection(conn):
    """Release a connection back to the global connection pool."""
    if conn:
        logger.debug("Releasing connection back to pool")
        connection_pool.release_connection(conn)
    else:
        logger.debug("No connection to release")


def close_all_db_connections():
    """Close all connections in the global connection pool."""
    logger.info("Closing all database connections in the pool")
    connection_pool.close_all_connections()


def close_all_db_connections():
    """Close all connections in the global connection pool."""
    logger.info("Closing all database connections in the pool")
    connection_pool.close_all_connections()


# Function to create Dublin Core Metadata table if it doesn't exist
def create_dublin_core_metadata_table(conn):
    cursor = conn.cursor()
    cursor.execute("""
        SELECT COUNT(*) 
        FROM TABLES 
        WHERE TABLE_NAME = 'EARNINGS_DUBLIN_CORE_METADATA_UI5' AND SCHEMA_NAME = CURRENT_SCHEMA
    """)
    exists = cursor.fetchone()[0]

    if exists == 0:
        logger.info("Creating EARNINGS_DUBLIN_CORE_METADATA_UI5 table...")
        cursor.execute("""
            CREATE COLUMN TABLE EARNINGS_DUBLIN_CORE_METADATA_UI5(
                "DOCUMENT_ID" NVARCHAR(50) NOT NULL COMMENT 'Unique identifier for the document',
                "ORIGINAL_FILENAME" NVARCHAR(500) NOT NULL COMMENT 'Original filename of the uploaded document',
                "FILE_EXTENSION" NVARCHAR(20),
                "FILE_PATH" NVARCHAR(1000),
                "FILE_SIZE" BIGINT DEFAULT 0,
                "MIME_TYPE" NVARCHAR(100),
                "UPLOAD_TIMESTAMP" LONGDATE DEFAULT CURRENT_TIMESTAMP,
                "METADATA_JSON" NCLOB MEMORY THRESHOLD 1000 COMMENT 'Complete JSON metadata from Dublin Core extractor',
                "TITLE" NVARCHAR(500),
                "CREATOR" NVARCHAR(1000),
                "SUBJECT" NVARCHAR(1000),
                "DESCRIPTION" NCLOB MEMORY THRESHOLD 1000,
                "PUBLISHER" NVARCHAR(500),
                "CONTRIBUTOR" NVARCHAR(1000),
                "DOCUMENT_DATE" NVARCHAR(50),
                "DC_TYPE" NVARCHAR(100) COMMENT 'Dublin Core type field (renamed to avoid SQL keyword conflict)',
                "FILE_FORMAT" NVARCHAR(100),
                "LANGUAGE" NVARCHAR(20) DEFAULT 'en-US',
                "RIGHTS" NVARCHAR(1000),
                "MD5_HASH" NVARCHAR(32),
                "SHA256_HASH" NVARCHAR(64),
                "COPYRIGHT_STATUS" NVARCHAR(50) DEFAULT 'Unknown',
                "COPYRIGHT_YEAR" INTEGER,
                "COPYRIGHT_HOLDER" NVARCHAR(1000),
                "LICENSE_TYPE" NVARCHAR(100) DEFAULT 'Unknown',
                "ACCESS_LEVEL" NVARCHAR(50) DEFAULT 'Unknown',
                "EXTRACTION_METHOD" NVARCHAR(100),
                "EXTRACTION_DATE" NVARCHAR(50),
                "EXTRACTION_TOOL" NVARCHAR(200),
                "CONFIDENCE_SCORES" NCLOB MEMORY THRESHOLD 1000 COMMENT 'JSON object containing extraction confidence scores',
                "AUDIT_TRAIL" NCLOB MEMORY THRESHOLD 1000 COMMENT 'JSON array containing audit trail of document changes',
                "PROCESSING_DECISION" NVARCHAR(50) COMMENT 'Final processing decision: APPROVED/NEEDS_APPROVAL/REJECTED',
                "REASONING" NCLOB MEMORY THRESHOLD 1000,
                "SCB_DOCUMENT" BOOLEAN,
                "DC_CLASSIFICATION" NVARCHAR(200),
                "DC_PRIMARY_CLASSIFICATION" NVARCHAR(200),
                PRIMARY KEY(
                    "DOCUMENT_ID"
                )
            )
            UNLOAD PRIORITY 5 AUTO MERGE
            COMMENT 'Stores Dublin Core metadata extracted from uploaded documents with processing decisions and audit trail'
        """)
        conn.commit()
        logger.info(
            "EARNINGS_DUBLIN_CORE_METADATA_UI5 table created successfully.")
    else:
        logger.info("EARNINGS_DUBLIN_CORE_METADATA_UI5 table already exists.")
    cursor.close()


def load_vector_stores(bank_name: str = None, AIC_CREDENTIALS=None):
    """Initialize transcript and non-transcript vector stores, including Excel non-transcripts, optionally filtered by bank name."""
    logger.info(
        f"Loading vector stores with bank_name filter: {bank_name if bank_name else 'None'}")
    conn = None
    cursor = None
    try:
        # Use destination-fetched credentials if not provided
        if AIC_CREDENTIALS is None:
            AIC_CREDENTIALS = AIC_CREDENTIALS_FROM_DEST
            logger.info("Using AI Core credentials from Destination Service")

        # Initialize embedding model with ORCHESTRATION_SERVICE_URL
        try:
            logger.info(f"Embedding Model: {EMBEDDING_MODEL}")
            logger.info(f"AIC Credentials: {AIC_CREDENTIALS}")
            # SOC: SRIRAM 26.05.25
            from gen_ai_hub.proxy.langchain.init_models import init_embedding_model
            from gen_ai_hub.proxy import GenAIHubProxyClient

            proxy_client = GenAIHubProxyClient(
                base_url=AIC_CREDENTIALS['aic_base_url'],
                auth_url=AIC_CREDENTIALS['aic_auth_url'],
                client_id=AIC_CREDENTIALS['clientid'],
                client_secret=AIC_CREDENTIALS['clientsecret'],
                resource_group=AIC_CREDENTIALS['resource_group']
            )
            # Use model_name with proxy_client (proxy_client knows about deployments)
            embedding_model = init_embedding_model(
                model_name=EMBEDDING_MODEL,
                proxy_client=proxy_client
            )
            logger.info(proxy_client.deployments)
            # EOC: SRIRAM

            logger.info("Embedding model initialized successfully")
        except Exception as e:
            logger.info(f"Failed to initialize embedding model: {str(e)}")
            logger.warning(
                "Vector stores not initialized due to embedding model failure")
            return None, None, None

        conn = get_db_connection()
        if not conn:
            logger.warning(
                "No database connection available; vector stores not initialized")
            return None, None, None

        # ✅ Create image store table if not exists (non-blocking - may fail due to HDI privileges)
        try:
            create_dublin_core_metadata_table(conn)
        except Exception as e:
            logger.warning(
                f"Could not create EARNINGS_DUBLIN_CORE_METADATA_UI5 table (may already exist via HDI): {str(e)}")
            # This is non-critical - table may have been created via HDI deployment

        # Define table names from config
        transcript_table = TABLE_NAMES['transcript']
        non_transcript_table = TABLE_NAMES['non_transcript']
        excel_non_transcript_table = TABLE_NAMES['excel_non_transcript']

        # Initialize vector stores
        try:
            transcript_store = HanaDB(
                connection=conn,
                embedding=embedding_model,
                table_name=transcript_table,
                content_column="CHUNK_TEXT",
                metadata_column="CHUNK_METADATA",
                vector_column="EMBEDDING"
            )
            non_transcript_store = HanaDB(
                connection=conn,
                embedding=embedding_model,
                table_name=non_transcript_table,
                content_column="CHUNK_TEXT",
                metadata_column="CHUNK_METADATA",
                vector_column="EMBEDDING"
            )
            excel_non_transcript_store = HanaDB(
                connection=conn,
                embedding=embedding_model,
                table_name=excel_non_transcript_table,
                content_column="CHUNK_TEXT",
                metadata_column="CHUNK_METADATA",
                vector_column="EMBEDDING"
            )
            logger.info("Vector stores initialized successfully")
        except Exception as e:
            logger.info(f"Failed to initialize HanaDB vector stores: {str(e)}")
            return None, None, None

        cursor = conn.cursor()
        try:
            # Function to count documents (with optional bank name filter)
            def count_documents(table_name: str, bank_name: str = None) -> int:
                try:
                    if bank_name:
                        query = f"""
                            SELECT COUNT(*)
                            FROM {table_name}
                            WHERE JSON_VALUE(CHUNK_METADATA, '$.source_file' RETURNING NVARCHAR(5000)) LIKE ?
                        """
                        cursor.execute(query, (f'%{bank_name}%',))
                    else:
                        query = f"SELECT COUNT(*) FROM {table_name}"
                        cursor.execute(query)
                    return cursor.fetchone()[0]
                except Exception as e:
                    logger.info(
                        f"Error counting documents in {table_name}: {str(e)}")
                    return 0

            # Count for transcript store
            transcript_count = count_documents(transcript_table, bank_name)
            logger.info(
                f"Transcript vector store loaded with {transcript_count} documents")
            if transcript_count == 0:
                logger.warning(
                    "No documents found in the transcript vector store!")

            # Count for non-transcript store (PDFs)
            non_transcript_count = count_documents(
                non_transcript_table, bank_name)
            logger.info(
                f"Non-transcript vector store (PDFs) loaded with {non_transcript_count} documents")
            if non_transcript_count == 0:
                logger.warning(
                    "No documents found in the non-transcript vector store (PDFs)!")

            # Count for Excel non-transcript store
            excel_non_transcript_count = count_documents(
                excel_non_transcript_table, bank_name)
            logger.info(
                f"Excel non-transcript vector store loaded with {excel_non_transcript_count} documents")
            if excel_non_transcript_count == 0:
                logger.warning(
                    "No documents found in the Excel non-transcript vector store!")

            return transcript_store, non_transcript_store, excel_non_transcript_store
        finally:
            if cursor:
                cursor.close()
    except Exception as e:
        logger.info(f"Failed to initialize vector stores: {str(e)}")
        return None, None, None
    # finally:
    #     if conn:
    #         release_db_connection(conn)
    finally:
        if cursor:
            cursor.close()


def load_ollama_vector_stores(bank_name: str = None):
    """
    Initialize Ollama-based vector stores (768-dim embeddings from nomic-embed-text).

    These stores contain documents processed by the Local AI Agent using Ollama embeddings.

    Args:
        bank_name: Optional bank name filter

    Returns:
        Tuple of (transcript_store, non_transcript_store, excel_store) or (None, None, None) on failure
    """
    logger.info(
        f"Loading Ollama vector stores with bank_name filter: {bank_name if bank_name else 'None'}")
    conn = None
    cursor = None
    try:
        # Get Ollama embedding model from env_config
        from env_config import OLLAMA_TABLE_NAMES
        from ollama_client import get_ollama_embedding_model

        # Initialize Ollama embedding model
        try:
            ollama_embedding_model = get_ollama_embedding_model()
            logger.info("Ollama embedding model initialized successfully")
        except Exception as e:
            logger.warning(
                f"Failed to initialize Ollama embedding model: {str(e)}")
            logger.warning("Ollama vector stores not initialized")
            return None, None, None

        conn = get_db_connection()
        if not conn:
            logger.warning(
                "No database connection available; Ollama vector stores not initialized")
            return None, None, None

        # Define Ollama table names from config
        ollama_transcript_table = OLLAMA_TABLE_NAMES['transcript']
        ollama_non_transcript_table = OLLAMA_TABLE_NAMES['non_transcript']
        ollama_excel_table = OLLAMA_TABLE_NAMES['excel_non_transcript']

        # Initialize Ollama vector stores
        try:
            ollama_transcript_store = HanaDB(
                connection=conn,
                embedding=ollama_embedding_model,
                table_name=ollama_transcript_table,
                content_column="CHUNK_TEXT",
                metadata_column="CHUNK_METADATA",
                vector_column="EMBEDDING"
            )
            ollama_non_transcript_store = HanaDB(
                connection=conn,
                embedding=ollama_embedding_model,
                table_name=ollama_non_transcript_table,
                content_column="CHUNK_TEXT",
                metadata_column="CHUNK_METADATA",
                vector_column="EMBEDDING"
            )
            ollama_excel_store = HanaDB(
                connection=conn,
                embedding=ollama_embedding_model,
                table_name=ollama_excel_table,
                content_column="CHUNK_TEXT",
                metadata_column="CHUNK_METADATA",
                vector_column="EMBEDDING"
            )
            logger.info("Ollama vector stores initialized successfully")
        except Exception as e:
            logger.warning(
                f"Failed to initialize Ollama HanaDB vector stores: {str(e)}")
            return None, None, None

        cursor = conn.cursor()
        try:
            # Function to count documents (with optional bank name filter)
            def count_documents(table_name: str, bank_name: str = None) -> int:
                try:
                    if bank_name:
                        query = f"""
                            SELECT COUNT(*)
                            FROM {table_name}
                            WHERE JSON_VALUE(CHUNK_METADATA, '$.source_file' RETURNING NVARCHAR(5000)) LIKE ?
                        """
                        cursor.execute(query, (f'%{bank_name}%',))
                    else:
                        query = f"SELECT COUNT(*) FROM {table_name}"
                        cursor.execute(query)
                    return cursor.fetchone()[0]
                except Exception as e:
                    logger.info(
                        f"Error counting documents in {table_name}: {str(e)}")
                    return 0

            # Count documents in each Ollama store
            ollama_transcript_count = count_documents(
                ollama_transcript_table, bank_name)
            logger.info(
                f"Ollama transcript vector store loaded with {ollama_transcript_count} documents")

            ollama_non_transcript_count = count_documents(
                ollama_non_transcript_table, bank_name)
            logger.info(
                f"Ollama non-transcript vector store loaded with {ollama_non_transcript_count} documents")

            ollama_excel_count = count_documents(ollama_excel_table, bank_name)
            logger.info(
                f"Ollama Excel vector store loaded with {ollama_excel_count} documents")

            return ollama_transcript_store, ollama_non_transcript_store, ollama_excel_store
        finally:
            if cursor:
                cursor.close()
    except Exception as e:
        logger.warning(f"Failed to initialize Ollama vector stores: {str(e)}")
        return None, None, None
    finally:
        if cursor:
            cursor.close()


# Close all connections when the application exits
atexit.register(close_all_db_connections)
