#!/usr/bin/env python3
"""
MCP Server for Earnings Analysis Application

This MCP server exposes the earnings analysis functionality as tools and resources
that can be consumed by any MCP client. It wraps the existing Flask application
business logic and provides standardized MCP interfaces.
"""

import asyncio
import json
import logging
import os
import tempfile
import traceback
from typing import Any, Dict, List, Optional, Sequence
from pathlib import Path

import anyio
from mcp.server import Server
from mcp.server.models import InitializationOptions
from mcp.server.stdio import stdio_server
from mcp.types import (
    CallToolRequest,
    CallToolResult,
    GetPromptRequest,
    GetPromptResult,
    ListPromptsRequest,
    ListPromptsResult,
    ListResourcesRequest,
    ListResourcesResult,
    ListToolsRequest,
    ListToolsResult,
    Prompt,
    PromptArgument,
    PromptMessage,
    ReadResourceRequest,
    ReadResourceResult,
    Resource,
    TextContent,
    Tool,
    ToolInput,
)

# Import existing business logic modules
from dotenv import load_dotenv
load_dotenv()

# Import your existing modules
from env_config import DEF_SCHEMA
from db_connection import get_db_connection, load_vector_stores
from query_processor import process_query
from embedding_storer import process_and_store_embeddings
from api_client import download_embedding_files, update_completed_files, get_file_mappings, update_file_status
from destination_srv import get_destination_service_credentials, generate_token, fetch_destination_details, extract_hana_credentials, extract_aicore_credentials
from xsuaa_srv import get_xsuaa_credentials, verify_jwt_token
from content_scanner_orchestrator import SimpleDocumentProcessor, cleanup_processing_files
from Dublin_Core.metadata_fetch import get_metadata_by_filename

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("mcp_earnings_server")

class EarningsAnalysisMCPServer:
    """MCP Server for Earnings Analysis Application"""
    
    def __init__(self):
        self.server = Server("earnings-analysis")
        self.setup_directories()
        self.initialize_credentials()
        self.load_vector_stores()
        self.setup_handlers()
    
    def setup_directories(self):
        """Set up required directories"""
        self.LOCALPATH = os.getenv('LOCALPATH', os.getcwd())
        self.documents_dir = os.path.join(self.LOCALPATH, "Documents")
        self.images_dir = os.path.join(self.LOCALPATH, "Images")
        self.logs_dir = os.path.join(self.LOCALPATH, "logs")
        self.chat_document_dir = os.path.join(self.LOCALPATH, "ChatDocuments")
        
        # Create directories if they don't exist
        for dir_path in [self.documents_dir, self.images_dir, self.logs_dir, self.chat_document_dir]:
            os.makedirs(dir_path, exist_ok=True)
            
        logger.info(f"Directories set up: docs={self.documents_dir}, images={self.images_dir}")
    
    def initialize_credentials(self):
        """Initialize XSUAA, HANA, and AIC credentials"""
        try:
            # Load VCAP_SERVICES
            vcap_services = os.environ.get("VCAP_SERVICES")
            
            # Initialize XSUAA credentials
            self.uaa_xsuaa_credentials = get_xsuaa_credentials(vcap_services)
            logger.info("XSUAA credentials initialized")
            
            # Initialize destination service credentials
            destination_service_credentials = get_destination_service_credentials(vcap_services)
            oauth_token = generate_token(
                uri=destination_service_credentials['dest_auth_url'] + "/oauth/token",
                client_id=destination_service_credentials['clientid'],
                client_secret=destination_service_credentials['clientsecret']
            )
            
            # Initialize HANA credentials
            dest_HDB = 'EARNINGS_HDB'
            hana_dest_details = fetch_destination_details(
                destination_service_credentials['dest_base_url'],
                name=dest_HDB,
                token=oauth_token
            )
            self.hana_credentials = extract_hana_credentials(hana_dest_details)
            logger.info("HANA credentials initialized")
            
            # Initialize AIC credentials
            dest_AIC = "EARNINGS_AIC"
            aicore_details = fetch_destination_details(
                destination_service_credentials['dest_base_url'],
                dest_AIC,
                oauth_token
            )
            self.aic_credentials = extract_aicore_credentials(aicore_details)
            logger.info("AIC credentials initialized")
            
        except Exception as e:
            logger.error(f"Error initializing credentials: {str(e)}")
            self.hana_credentials = None
            self.aic_credentials = None
    
    def load_vector_stores(self):
        """Load vector stores for document processing"""
        try:
            logger.info("Loading vector stores")
            self.transcript_store, self.non_transcript_store, self.excel_non_transcript_store = load_vector_stores(
                AIC_CREDENTIALS=self.aic_credentials
            )
            
            if self.transcript_store is None or self.non_transcript_store is None:
                logger.warning("Failed to load required vector stores")
            else:
                logger.info("Vector stores loaded successfully")
                
        except Exception as e:
            logger.error(f"Error loading vector stores: {str(e)}")
            self.transcript_store = None
            self.non_transcript_store = None
            self.excel_non_transcript_store = None
    
    def setup_handlers(self):
        """Set up MCP request handlers"""
        
        @self.server.list_tools()
        async def handle_list_tools() -> list[Tool]:
            """List available tools"""
            return [
                Tool(
                    name="chat_query",
                    description="Process a chat query using the earnings analysis system",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "message": {
                                "type": "string",
                                "description": "The query message to process"
                            }
                        },
                        "required": ["message"]
                    }
                ),
                Tool(
                    name="upload_document",
                    description="Upload and process a document for analysis",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "filename": {
                                "type": "string",
                                "description": "Name of the file to upload"
                            },
                            "content": {
                                "type": "string",
                                "description": "Base64 encoded file content"
                            },
                            "file_type": {
                                "type": "string",
                                "description": "Type of file (pdf, txt, docx, xlsx, etc.)"
                            },
                            "overwrite": {
                                "type": "boolean",
                                "description": "Whether to overwrite existing file",
                                "default": False
                            }
                        },
                        "required": ["filename", "content", "file_type"]
                    }
                ),
                Tool(
                    name="generate_embeddings",
                    description="Generate embeddings for uploaded documents",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "force_regenerate": {
                                "type": "boolean",
                                "description": "Whether to force regeneration of existing embeddings",
                                "default": False
                            }
                        }
                    }
                ),
                Tool(
                    name="get_document_metadata",
                    description="Retrieve metadata for a specific document",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "filename": {
                                "type": "string",
                                "description": "Name of the file to get metadata for"
                            }
                        },
                        "required": ["filename"]
                    }
                ),
                Tool(
                    name="health_check",
                    description="Check the health status of the earnings analysis system",
                    inputSchema={
                        "type": "object",
                        "properties": {}
                    }
                ),
                Tool(
                    name="get_system_status",
                    description="Get detailed system status information",
                    inputSchema={
                        "type": "object",
                        "properties": {}
                    }
                )
            ]
        
        @self.server.call_tool()
        async def handle_call_tool(name: str, arguments: dict) -> list[TextContent]:
            """Handle tool calls"""
            try:
                if name == "chat_query":
                    return await self._handle_chat_query(arguments)
                elif name == "upload_document":
                    return await self._handle_upload_document(arguments)
                elif name == "generate_embeddings":
                    return await self._handle_generate_embeddings(arguments)
                elif name == "get_document_metadata":
                    return await self._handle_get_metadata(arguments)
                elif name == "health_check":
                    return await self._handle_health_check(arguments)
                elif name == "get_system_status":
                    return await self._handle_system_status(arguments)
                else:
                    raise ValueError(f"Unknown tool: {name}")
                    
            except Exception as e:
                logger.error(f"Error in tool {name}: {str(e)}")
                return [TextContent(type="text", text=f"Error: {str(e)}")]
        
        @self.server.list_resources()
        async def handle_list_resources() -> list[Resource]:
            """List available resources"""
            resources = []
            
            # List documents
            if os.path.exists(self.documents_dir):
                for filename in os.listdir(self.documents_dir):
                    if os.path.isfile(os.path.join(self.documents_dir, filename)):
                        resources.append(Resource(
                            uri=f"documents://{filename}",
                            name=f"Document: {filename}",
                            description=f"Access to document file {filename}",
                            mimeType="application/octet-stream"
                        ))
            
            # List images
            if os.path.exists(self.images_dir):
                for filename in os.listdir(self.images_dir):
                    if os.path.isfile(os.path.join(self.images_dir, filename)):
                        resources.append(Resource(
                            uri=f"images://{filename}",
                            name=f"Image: {filename}",
                            description=f"Access to image file {filename}",
                            mimeType="image/*"
                        ))
            
            # Add metadata resource
            resources.append(Resource(
                uri="metadata://all",
                name="All Document Metadata",
                description="Access to metadata for all documents",
                mimeType="application/json"
            ))
            
            return resources
        
        @self.server.read_resource()
        async def handle_read_resource(uri: str) -> str:
            """Read resource content"""
            try:
                if uri.startswith("documents://"):
                    filename = uri.replace("documents://", "")
                    file_path = os.path.join(self.documents_dir, filename)
                    if os.path.exists(file_path):
                        with open(file_path, 'rb') as f:
                            import base64
                            return base64.b64encode(f.read()).decode('utf-8')
                    else:
                        raise FileNotFoundError(f"Document {filename} not found")
                
                elif uri.startswith("images://"):
                    filename = uri.replace("images://", "")
                    file_path = os.path.join(self.images_dir, filename)
                    if os.path.exists(file_path):
                        with open(file_path, 'rb') as f:
                            import base64
                            return base64.b64encode(f.read()).decode('utf-8')
                    else:
                        raise FileNotFoundError(f"Image {filename} not found")
                
                elif uri == "metadata://all":
                    # Return metadata for all documents
                    metadata_list = []
                    for filename in os.listdir(self.documents_dir):
                        if os.path.isfile(os.path.join(self.documents_dir, filename)):
                            try:
                                metadata = get_metadata_by_filename(filename)
                                metadata_list.append({
                                    "filename": filename,
                                    "metadata": metadata
                                })
                            except Exception as e:
                                logger.warning(f"Failed to get metadata for {filename}: {e}")
                    
                    return json.dumps(metadata_list, indent=2)
                
                else:
                    raise ValueError(f"Unknown resource URI: {uri}")
                    
            except Exception as e:
                logger.error(f"Error reading resource {uri}: {str(e)}")
                raise
    
    async def _handle_chat_query(self, arguments: dict) -> list[TextContent]:
        """Handle chat query tool call"""
        message = arguments.get("message", "")
        if not message:
            return [TextContent(type="text", text="Error: No message provided")]
        
        try:
            result = process_query(
                message,
                transcript_store=self.transcript_store,
                non_transcript_store=self.non_transcript_store,
                excel_non_transcript_store=self.excel_non_transcript_store
            )
            return [TextContent(type="text", text=str(result))]
        except Exception as e:
            logger.error(f"Error processing chat query: {str(e)}")
            return [TextContent(type="text", text=f"Error processing query: {str(e)}")]
    
    async def _handle_upload_document(self, arguments: dict) -> list[TextContent]:
        """Handle document upload tool call"""
        filename = arguments.get("filename", "")
        content = arguments.get("content", "")
        file_type = arguments.get("file_type", "")
        overwrite = arguments.get("overwrite", False)
        
        if not all([filename, content, file_type]):
            return [TextContent(type="text", text="Error: Missing required parameters")]
        
        try:
            import base64
            
            # Decode base64 content
            file_data = base64.b64decode(content)
            
            # Determine target directory
            image_extensions = {'.jpg', '.png', '.jpeg'}
            file_ext = os.path.splitext(filename)[1].lower()
            target_dir = self.images_dir if file_ext in image_extensions else self.documents_dir
            file_path = os.path.join(target_dir, filename)
            
            # Check if file exists
            if os.path.exists(file_path) and not overwrite:
                return [TextContent(type="text", text=f"File '{filename}' already exists. Set overwrite=true to replace it.")]
            
            # Save file
            with open(file_path, 'wb') as f:
                f.write(file_data)
            
            logger.info(f"File {filename} saved to {file_path}")
            
            # Process document if not an image
            if file_ext not in image_extensions:
                try:
                    processor = SimpleDocumentProcessor()
                    result = processor.process_document(filename, store_in_database=True)
                    cleanup_processing_files(filename)
                    
                    if result["status"] == "SUCCESS":
                        decision = result.get('final_decision', 'Unknown')
                        reasoning = result.get('reasoning', '')
                        message = f"File '{filename}' uploaded and processed successfully. Decision: {decision}. Reasoning: {reasoning}"
                    else:
                        message = f"File '{filename}' uploaded but processing failed"
                        
                except Exception as e:
                    logger.error(f"Error processing document: {str(e)}")
                    message = f"File '{filename}' uploaded but processing encountered an error: {str(e)}"
            else:
                message = f"Image file '{filename}' uploaded successfully"
            
            return [TextContent(type="text", text=message)]
            
        except Exception as e:
            logger.error(f"Error uploading document: {str(e)}")
            return [TextContent(type="text", text=f"Error uploading document: {str(e)}")]
    
    async def _handle_generate_embeddings(self, arguments: dict) -> list[TextContent]:
        """Handle generate embeddings tool call"""
        try:
            # Download files for embedding generation
            downloaded_files = download_embedding_files(
                documents_dir=self.documents_dir,
                images_dir=self.images_dir,
                image_extensions={'.jpg', '.png', '.jpeg'}
            )
            
            if not downloaded_files:
                return [TextContent(type="text", text="No files were downloaded for embedding generation")]
            
            successful_files = []
            failed_files = []
            
            # Filter out image files
            image_extensions = {'.jpg', '.png', '.jpeg'}
            files_to_process = [f for f in downloaded_files if not any(f.endswith(ext) for ext in image_extensions)]
            
            # Process embeddings for each file
            for file_path in files_to_process:
                try:
                    process_and_store_embeddings(directory_path=os.path.dirname(file_path))
                    successful_files.append(file_path)
                    logger.info(f"Successfully processed embeddings for: {file_path}")
                except Exception as e:
                    failed_files.append(file_path)
                    logger.error(f"Failed to process embeddings for {file_path}: {str(e)}")
            
            # Update file statuses
            file_mappings = get_file_mappings()
            
            for filename in successful_files:
                short_name = os.path.basename(filename)
                if short_name in file_mappings:
                    file_id = file_mappings[short_name]
                    update_file_status(file_id, "Completed")
            
            for filename in failed_files:
                short_name = os.path.basename(filename)
                if short_name in file_mappings:
                    file_id = file_mappings[short_name]
                    update_file_status(file_id, "Failed")
            
            if failed_files:
                message = f"Embeddings generated with some failures. Successful: {len(successful_files)}, Failed: {len(failed_files)}"
            else:
                message = f"All embeddings generated successfully. Processed {len(successful_files)} files."
            
            return [TextContent(type="text", text=message)]
            
        except Exception as e:
            logger.error(f"Error generating embeddings: {str(e)}")
            return [TextContent(type="text", text=f"Error generating embeddings: {str(e)}")]
    
    async def _handle_get_metadata(self, arguments: dict) -> list[TextContent]:
        """Handle get metadata tool call"""
        filename = arguments.get("filename", "")
        if not filename:
            return [TextContent(type="text", text="Error: No filename provided")]
        
        try:
            metadata = get_metadata_by_filename(filename)
            if metadata:
                result = {
                    "status": "success",
                    "filename": filename,
                    "metadata": metadata
                }
            else:
                result = {
                    "status": "success",
                    "filename": filename,
                    "metadata": None,
                    "message": f"No metadata found for {filename}"
                }
            
            return [TextContent(type="text", text=json.dumps(result, indent=2))]
            
        except Exception as e:
            logger.error(f"Error retrieving metadata: {str(e)}")
            return [TextContent(type="text", text=f"Error retrieving metadata: {str(e)}")]
    
    async def _handle_health_check(self, arguments: dict) -> list[TextContent]:
        """Handle health check tool call"""
        try:
            status_info = {
                "status": "Server is running",
                "aic_credentials_loaded": self.aic_credentials is not None,
                "hana_credentials_loaded": self.hana_credentials is not None,
                "vector_stores_loaded": {
                    "transcript_store": self.transcript_store is not None,
                    "non_transcript_store": self.non_transcript_store is not None,
                    "excel_non_transcript_store": self.excel_non_transcript_store is not None
                }
            }
            
            return [TextContent(type="text", text=json.dumps(status_info, indent=2))]
            
        except Exception as e:
            logger.error(f"Error in health check: {str(e)}")
            return [TextContent(type="text", text=f"Error in health check: {str(e)}")]
    
    async def _handle_system_status(self, arguments: dict) -> list[TextContent]:
        """Handle system status tool call"""
        try:
            status = {
                "server_status": "running",
                "vector_stores": {
                    "transcript_store": self.transcript_store is not None,
                    "non_transcript_store": self.non_transcript_store is not None,
                    "excel_non_transcript_store": self.excel_non_transcript_store is not None
                },
                "aic_configuration": {
                    "credentials_loaded": self.aic_credentials is not None,
                    "base_url_configured": self.aic_credentials.get('aic_base_url') is not None if self.aic_credentials else False,
                    "auth_url_configured": self.aic_credentials.get('aic_auth_url') is not None if self.aic_credentials else False
                },
                "hana_configuration": {
                    "credentials_loaded": self.hana_credentials is not None,
                    "connection_available": self.hana_credentials is not None
                },
                "directories": {
                    "documents_dir": self.documents_dir,
                    "images_dir": self.images_dir,
                    "logs_dir": self.logs_dir
                }
            }
            
            return [TextContent(type="text", text=json.dumps(status, indent=2))]
            
        except Exception as e:
            logger.error(f"Error getting system status: {str(e)}")
            return [TextContent(type="text", text=f"Error getting system status: {str(e)}")]

async def main():
    """Main entry point for the MCP server"""
    try:
        # Create and initialize the server
        mcp_server = EarningsAnalysisMCPServer()
        
        # Run the server
        async with stdio_server() as (read_stream, write_stream):
            await mcp_server.server.run(
                read_stream,
                write_stream,
                InitializationOptions(
                    server_name="earnings-analysis",
                    server_version="1.0.0",
                    capabilities=mcp_server.server.get_capabilities(
                        notification_options=None,
                        experimental_capabilities=None,
                    ),
                ),
            )
    except Exception as e:
        logger.error(f"Error running MCP server: {str(e)}")
        raise

if __name__ == "__main__":
    asyncio.run(main())
