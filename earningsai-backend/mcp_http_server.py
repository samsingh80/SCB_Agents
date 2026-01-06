#!/usr/bin/env python3
"""
HTTP-based MCP Server for Earnings Analysis Application

This MCP server exposes the earnings analysis functionality over HTTP
for consumption by Joule Studio and other HTTP-based MCP clients.
It's designed to be deployed on BTP Cloud Foundry.
"""

import asyncio
import json
import logging
import os
import tempfile
import traceback
import base64
from typing import Any, Dict, List, Optional
from pathlib import Path

from flask import Flask, request, jsonify, Response
from flask_cors import CORS
from dotenv import load_dotenv
load_dotenv()

# Import existing business logic modules
from env_config import DEF_SCHEMA
from db_connection import get_db_connection, load_vector_stores
from query_processor import process_query
from embedding_storer import process_and_store_embeddings
from api_client import download_embedding_files, update_completed_files, get_file_mappings, update_file_status
from destination_srv import get_destination_service_credentials, generate_token, fetch_destination_details, extract_hana_credentials, extract_aicore_credentials
from xsuaa_srv import get_xsuaa_credentials, verify_jwt_token, require_auth
from content_scanner_orchestrator import SimpleDocumentProcessor, cleanup_processing_files
from Dublin_Core.metadata_fetch import get_metadata_by_filename

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("mcp_http_server")

class EarningsAnalysisHTTPMCPServer:
    """HTTP-based MCP Server for Earnings Analysis Application"""
    
    def __init__(self):
        self.app = Flask(__name__)
        CORS(self.app)  # Enable CORS for Joule Studio access
        
        self.setup_directories()
        self.initialize_credentials()
        self.load_vector_stores()
        self.setup_routes()
    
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
            self.app.uaa_xsuaa_credentials = self.uaa_xsuaa_credentials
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
    
    def setup_routes(self):
        """Set up HTTP routes for MCP functionality"""
        
        @self.app.route('/mcp/info', methods=['GET'])
        def mcp_info():
            """MCP server information endpoint"""
            return jsonify({
                "name": "earnings-analysis",
                "version": "1.0.0",
                "description": "Earnings Analysis MCP Server for Joule Studio",
                "capabilities": {
                    "tools": True,
                    "resources": True,
                    "prompts": False
                }
            })
        
        @self.app.route('/mcp/tools', methods=['GET'])
        def list_tools():
            """List available MCP tools"""
            tools = [
                {
                    "name": "chat_query",
                    "description": "Process a chat query using the earnings analysis system",
                    "inputSchema": {
                        "type": "object",
                        "properties": {
                            "message": {
                                "type": "string",
                                "description": "The query message to process"
                            }
                        },
                        "required": ["message"]
                    }
                },
                {
                    "name": "upload_document",
                    "description": "Upload and process a document for analysis",
                    "inputSchema": {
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
                },
                {
                    "name": "generate_embeddings",
                    "description": "Generate embeddings for uploaded documents",
                    "inputSchema": {
                        "type": "object",
                        "properties": {
                            "force_regenerate": {
                                "type": "boolean",
                                "description": "Whether to force regeneration of existing embeddings",
                                "default": False
                            }
                        }
                    }
                },
                {
                    "name": "get_document_metadata",
                    "description": "Retrieve metadata for a specific document",
                    "inputSchema": {
                        "type": "object",
                        "properties": {
                            "filename": {
                                "type": "string",
                                "description": "Name of the file to get metadata for"
                            }
                        },
                        "required": ["filename"]
                    }
                },
                {
                    "name": "health_check",
                    "description": "Check the health status of the earnings analysis system",
                    "inputSchema": {
                        "type": "object",
                        "properties": {}
                    }
                },
                {
                    "name": "get_system_status",
                    "description": "Get detailed system status information",
                    "inputSchema": {
                        "type": "object",
                        "properties": {}
                    }
                }
            ]
            return jsonify({"tools": tools})
        
        @self.app.route('/mcp/tools/<tool_name>', methods=['POST'])
        @require_auth
        def call_tool(tool_name):
            """Execute an MCP tool"""
            try:
                data = request.get_json()
                arguments = data.get('arguments', {})
                
                if tool_name == "chat_query":
                    result = self._handle_chat_query(arguments)
                elif tool_name == "upload_document":
                    result = self._handle_upload_document(arguments)
                elif tool_name == "generate_embeddings":
                    result = self._handle_generate_embeddings(arguments)
                elif tool_name == "get_document_metadata":
                    result = self._handle_get_metadata(arguments)
                elif tool_name == "health_check":
                    result = self._handle_health_check(arguments)
                elif tool_name == "get_system_status":
                    result = self._handle_system_status(arguments)
                else:
                    return jsonify({"error": f"Unknown tool: {tool_name}"}), 400
                
                return jsonify({
                    "content": [{"type": "text", "text": result}]
                })
                
            except Exception as e:
                logger.error(f"Error in tool {tool_name}: {str(e)}")
                return jsonify({"error": str(e)}), 500
        
        @self.app.route('/mcp/resources', methods=['GET'])
        def list_resources():
            """List available MCP resources"""
            resources = []
            
            # List documents
            if os.path.exists(self.documents_dir):
                for filename in os.listdir(self.documents_dir):
                    if os.path.isfile(os.path.join(self.documents_dir, filename)):
                        resources.append({
                            "uri": f"documents://{filename}",
                            "name": f"Document: {filename}",
                            "description": f"Access to document file {filename}",
                            "mimeType": "application/octet-stream"
                        })
            
            # List images
            if os.path.exists(self.images_dir):
                for filename in os.listdir(self.images_dir):
                    if os.path.isfile(os.path.join(self.images_dir, filename)):
                        resources.append({
                            "uri": f"images://{filename}",
                            "name": f"Image: {filename}",
                            "description": f"Access to image file {filename}",
                            "mimeType": "image/*"
                        })
            
            # Add metadata resource
            resources.append({
                "uri": "metadata://all",
                "name": "All Document Metadata",
                "description": "Access to metadata for all documents",
                "mimeType": "application/json"
            })
            
            return jsonify({"resources": resources})
        
        @self.app.route('/mcp/resources/<path:resource_uri>', methods=['GET'])
        @require_auth
        def read_resource(resource_uri):
            """Read resource content"""
            try:
                if resource_uri.startswith("documents/"):
                    filename = resource_uri.replace("documents/", "")
                    file_path = os.path.join(self.documents_dir, filename)
                    if os.path.exists(file_path):
                        with open(file_path, 'rb') as f:
                            content = base64.b64encode(f.read()).decode('utf-8')
                        return jsonify({"content": content})
                    else:
                        return jsonify({"error": f"Document {filename} not found"}), 404
                
                elif resource_uri.startswith("images/"):
                    filename = resource_uri.replace("images/", "")
                    file_path = os.path.join(self.images_dir, filename)
                    if os.path.exists(file_path):
                        with open(file_path, 'rb') as f:
                            content = base64.b64encode(f.read()).decode('utf-8')
                        return jsonify({"content": content})
                    else:
                        return jsonify({"error": f"Image {filename} not found"}), 404
                
                elif resource_uri == "metadata/all":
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
                    
                    return jsonify({"content": metadata_list})
                
                else:
                    return jsonify({"error": f"Unknown resource URI: {resource_uri}"}), 400
                    
            except Exception as e:
                logger.error(f"Error reading resource {resource_uri}: {str(e)}")
                return jsonify({"error": str(e)}), 500
    
    def _handle_chat_query(self, arguments: dict) -> str:
        """Handle chat query tool call"""
        message = arguments.get("message", "")
        if not message:
            return "Error: No message provided"
        
        try:
            result = process_query(
                message,
                transcript_store=self.transcript_store,
                non_transcript_store=self.non_transcript_store,
                excel_non_transcript_store=self.excel_non_transcript_store
            )
            return str(result)
        except Exception as e:
            logger.error(f"Error processing chat query: {str(e)}")
            return f"Error processing query: {str(e)}"
    
    def _handle_upload_document(self, arguments: dict) -> str:
        """Handle document upload tool call"""
        filename = arguments.get("filename", "")
        content = arguments.get("content", "")
        file_type = arguments.get("file_type", "")
        overwrite = arguments.get("overwrite", False)
        
        if not all([filename, content, file_type]):
            return "Error: Missing required parameters"
        
        try:
            # Decode base64 content
            file_data = base64.b64decode(content)
            
            # Determine target directory
            image_extensions = {'.jpg', '.png', '.jpeg'}
            file_ext = os.path.splitext(filename)[1].lower()
            target_dir = self.images_dir if file_ext in image_extensions else self.documents_dir
            file_path = os.path.join(target_dir, filename)
            
            # Check if file exists
            if os.path.exists(file_path) and not overwrite:
                return f"File '{filename}' already exists. Set overwrite=true to replace it."
            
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
            
            return message
            
        except Exception as e:
            logger.error(f"Error uploading document: {str(e)}")
            return f"Error uploading document: {str(e)}"
    
    def _handle_generate_embeddings(self, arguments: dict) -> str:
        """Handle generate embeddings tool call"""
        try:
            # Download files for embedding generation
            downloaded_files = download_embedding_files(
                documents_dir=self.documents_dir,
                images_dir=self.images_dir,
                image_extensions={'.jpg', '.png', '.jpeg'}
            )
            
            if not downloaded_files:
                return "No files were downloaded for embedding generation"
            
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
            
            return message
            
        except Exception as e:
            logger.error(f"Error generating embeddings: {str(e)}")
            return f"Error generating embeddings: {str(e)}"
    
    def _handle_get_metadata(self, arguments: dict) -> str:
        """Handle get metadata tool call"""
        filename = arguments.get("filename", "")
        if not filename:
            return "Error: No filename provided"
        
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
            
            return json.dumps(result, indent=2)
            
        except Exception as e:
            logger.error(f"Error retrieving metadata: {str(e)}")
            return f"Error retrieving metadata: {str(e)}"
    
    def _handle_health_check(self, arguments: dict) -> str:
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
            
            return json.dumps(status_info, indent=2)
            
        except Exception as e:
            logger.error(f"Error in health check: {str(e)}")
            return f"Error in health check: {str(e)}"
    
    def _handle_system_status(self, arguments: dict) -> str:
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
            
            return json.dumps(status, indent=2)
            
        except Exception as e:
            logger.error(f"Error getting system status: {str(e)}")
            return f"Error getting system status: {str(e)}"

# Create the server instance
mcp_http_server = EarningsAnalysisHTTPMCPServer()
app = mcp_http_server.app

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 8081))
    logger.info(f"Starting HTTP MCP Server on port {port}")
    app.run(host='0.0.0.0', port=port, debug=False)
