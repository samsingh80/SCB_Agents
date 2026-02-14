import os
import json
from dotenv import load_dotenv


# Schema name for HANA DB
SCHEMA_NAME = "EARNINGSAI_ECOSYSTEM"  # DBADMIN-managed schema for BLOB storage

# Table names for HANA DB (table names only - HanaDB doesn't support schema prefix in table_name)
TABLE_NAMES = {
    "transcript": "GENAI_EARNINGS_Q125_EMBEDDED_TRANSCRIPTS",
    "non_transcript": "GENAI_EARNINGS_Q125_EMBEDDED_NON_TRANSCRIPTS",
    "excel_non_transcript": "GENAI_EARNINGS_Q125_EMBEDDED_EXCEL_NON_TRANSCRIPTS"
}

# Ollama-specific table names (768-dimension embeddings from nomic-embed-text)
OLLAMA_TABLE_NAMES = {
    "transcript": "GENAI_EARNINGS_OLLAMA_EMBEDDED_TRANSCRIPTS",
    "non_transcript": "GENAI_EARNINGS_OLLAMA_EMBEDDED_NON_TRANSCRIPTS",
    "excel_non_transcript": "GENAI_EARNINGS_OLLAMA_EMBEDDED_EXCEL_NON_TRANSCRIPTS"
}

DUBLIN_CORE_METADATA = "EARNINGS_DUBLIN_CORE_METADATA_UI5"

# Embedding model configuration - AI Core text-embedding-3-large
EMBEDDING_MODEL = "text-embedding-3-large"
# v1.0.153: Reduce dimensions to 768 to match Ollama embeddings (nomic-embed-text)
EMBEDDING_DIMENSIONS = 768
# AI Core deployment ID for text-embedding-3-large
EMBEDDING_DEPLOYMENT_ID = "d1bb463143d833e2"
# AI Core configuration ID
EMBEDDING_CONFIG_ID = "c00d79ee-b0fd-4fa3-be9f-ce6ff8cb959b"
# HANA_DB_API ="3cb8ff87-b67f-4b68-8106-e297566641ef.hana.prod-ap11.hanacloud.ondemand.com"

# Ollama configuration (AI Core-hosted Ollama with nomic-embed-text and llama3.1)
# These will be set via environment variables in mta.yaml
OLLAMA_DEPLOYMENT_URL = os.getenv('OLLAMA_DEPLOYMENT_URL', '')
OLLAMA_AUTH_URL = os.getenv('OLLAMA_AUTH_URL', '')
OLLAMA_CLIENT_ID = os.getenv('OLLAMA_CLIENT_ID', '')
OLLAMA_CLIENT_SECRET = os.getenv('OLLAMA_CLIENT_SECRET', '')
OLLAMA_RESOURCE_GROUP = os.getenv('OLLAMA_RESOURCE_GROUP', 'default')

# Embedding router configuration
PREFERRED_EMBEDDING_PROVIDER = os.getenv(
    'PREFERRED_EMBEDDING_PROVIDER', 'AI_CORE_LARGE')  # Options: AI_CORE_LARGE, OLLAMA
# Enable fallback to alternative provider
ENABLE_EMBEDDING_FALLBACK = os.getenv('ENABLE_EMBEDDING_FALLBACK', 'true')

# Bedrock model configuration
MODEL_ID = "anthropic--claude-3.5-sonnet"

# Known banks as JSON string with code-name pairs
# KNOWN_BANKS = fetch_bank_details_from_odata()

# KNOWN_BANKS_JSON = '''
# {
#     "JPMC": "JP Morgan",
#     "MS": "Morgan Stanley",
#     "GS": "Goldman Sachs",
#     "C": "Citi",
#     "BAC": "Bank of America",
#     "BNP": "BNP Paribas",
#     "DBK": "Deutsche Bank",
#     "HSBC": "HSBC",
#     "BBVA": "Banco Bilbao Vizcaya Argentaria",
#     "BCS": "Barclays",
#     "SAN": "Banco Santander",
#     "UBSG": "UBS Group",
#     "ING": "ING Bank",
#     "SCB": "Standard Chartered",
#     "DBS": "DBS",
#     "SOC_GEN": "Societe Generale",
#     "OCBC": "OCBC",
#     "HASE": "Hang Sang",
#     "UOB": "UOB",
#     "BOCHK": "BOC HK",
#     "LLOY": "Lloyds",
#     "NWG": "NatWest",
#     "BOC": "Bank of China",
#     "BEA": "Bank of East Asia"
# }
# '''

# Supported image extensions
IMAGE_EXTENSIONS = ["jpeg", "png"]

# def get_known_banks() -> dict:
#     """
#     Load and parse the KNOWN_BANKS_JSON into a dictionary.

#     Returns:
#         dict: Dictionary with bank codes as keys and names as values.
#     """
#     try:
#         return json.loads(KNOWN_BANKS)
#     except json.JSONDecodeError as e:
#         raise ValueError(f"Failed to parse KNOWN_BANKS: {str(e)}")


def load_config():
    """Load environment variables from .env file."""
    load_dotenv()


def get_documents_dir_path():
    """Get default documents directory path."""
    return os.path.join(load_config()['local_path'], "Documents")


def get_default_schema():
    return os.getenv('DEF_SCHEMA', 'EARNINGSAI_ECOSYSTEM')


DEF_SCHEMA = get_default_schema()
