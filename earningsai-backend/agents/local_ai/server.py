"""
Local AI Agent A2A Server

Exposes Local AI Agent capabilities via A2A protocol endpoints.
"""

from a2a.protocol import (
    validate_capability_request,
    format_a2a_response,
    format_error_response,
    validate_parameters
)
from agents.local_ai.local_ai_agent import LocalAIAgent
from flask import Flask, request, jsonify
import logging
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.append(str(Path(__file__).parent.parent.parent))


app = Flask(__name__)
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize agent
local_ai_agent = LocalAIAgent()


@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'agent_id': 'local-ai-agent',
        'version': '1.0.0'
    })


@app.route('/info', methods=['GET'])
def agent_info():
    """Agent information endpoint"""
    return jsonify(local_ai_agent.get_agent_info())


@app.route('/capabilities', methods=['GET'])
def list_capabilities():
    """List available capabilities"""
    info = local_ai_agent.get_agent_info()
    return jsonify({
        'capabilities': info['capabilities']
    })


@app.route('/invoke', methods=['POST'])
def invoke_capability():
    """
    Invoke agent capability via A2A protocol

    Expected request body:
    {
        "capability": "process_document | search_local | get_stats",
        "parameters": { ... },
        "context": { ... }
    }
    """
    try:
        # Parse A2A request
        data = request.get_json()

        # Validate request format
        validation_error = validate_capability_request(data)
        if validation_error:
            return jsonify(format_error_response(validation_error)), 400

        capability = data.get('capability')
        parameters = data.get('parameters', {})
        context = data.get('context', {})

        logger.info(f"Received A2A request: capability={capability}")

        # Route to appropriate capability
        if capability == 'process_document':
            result = _handle_process_document(parameters, context)
        elif capability == 'search_local':
            result = _handle_search_local(parameters, context)
        elif capability == 'get_stats':
            result = _handle_get_stats(parameters, context)
        else:
            error_msg = f"Unknown capability: {capability}"
            return jsonify(format_error_response(error_msg)), 400

        # Return A2A formatted response
        response = format_a2a_response(
            result=result,
            metadata={
                'agent_id': 'local-ai-agent',
                'capability': capability,
                'embedding_provider': 'ollama'
            }
        )

        return jsonify(response)

    except Exception as e:
        logger.error(f"Error processing request: {str(e)}", exc_info=True)
        return jsonify(format_error_response(str(e))), 500


def _handle_process_document(parameters: dict, context: dict) -> dict:
    """Handle process_document capability"""
    # Validate required parameters
    required = ['file_path', 'filename', 'file_type',
                'consent_id', 'user_id', 'document_metadata']
    missing = [p for p in required if p not in parameters]
    if missing:
        raise ValueError(f"Missing required parameters: {missing}")

    # Extract progress callback from context if provided
    progress_callback = context.get('progress_callback')

    # Invoke agent
    result = local_ai_agent.process_document(
        file_path=parameters['file_path'],
        filename=parameters['filename'],
        file_type=parameters['file_type'],
        consent_id=parameters['consent_id'],
        user_id=parameters['user_id'],
        document_metadata=parameters['document_metadata'],
        progress_callback=progress_callback
    )

    return result


def _handle_search_local(parameters: dict, context: dict) -> dict:
    """Handle search_local capability"""
    # Validate required parameters
    if 'query' not in parameters:
        raise ValueError("Missing required parameter: query")

    # Invoke agent
    result = local_ai_agent.search_local(
        query=parameters['query'],
        top_k=parameters.get('top_k', 10),
        filters=parameters.get('filters')
    )

    return result


def _handle_get_stats(parameters: dict, context: dict) -> dict:
    """Handle get_stats capability"""
    # Invoke agent
    result = local_ai_agent.get_stats()
    return result


def register_local_ai_routes(flask_app):
    """
    Register Local AI Agent routes on the main Flask app

    Args:
        flask_app: Main Flask application instance
    """
    # Register all routes with the main app
    flask_app.add_url_rule(
        '/agents/local_ai/health',
        'local_ai_health',
        health_check,
        methods=['GET']
    )
    flask_app.add_url_rule(
        '/agents/local_ai/info',
        'local_ai_info',
        agent_info,
        methods=['GET']
    )
    flask_app.add_url_rule(
        '/agents/local_ai/capabilities',
        'local_ai_capabilities',
        list_capabilities,
        methods=['GET']
    )
    flask_app.add_url_rule(
        '/agents/local_ai/a2a/invoke',
        'local_ai_invoke',
        invoke_capability,
        methods=['POST']
    )

    logger.info("✓ Local AI Agent routes registered on main app")


if __name__ == '__main__':
    # Run server
    port = 5002  # Different port from gatekeeper (5001)
    logger.info(f"Starting Local AI Agent A2A server on port {port}")
    app.run(host='0.0.0.0', port=port, debug=False)
