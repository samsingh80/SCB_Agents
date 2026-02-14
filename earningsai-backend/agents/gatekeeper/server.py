"""
GateKeeper Agent A2A Server

Flask server exposing GateKeeper capabilities via A2A protocol.
Provides endpoints for document validation, copyright checking, metadata extraction, and overrides.
"""

from a2a.auth import require_a2a_auth, get_current_user_info
from agents.gatekeeper.gatekeeper_agent import GateKeeperAgent
from logger_setup import get_logger
import json
import os
import sys
from pathlib import Path
from flask import Flask, request, jsonify, Blueprint
from typing import Dict, Any

# Add parent directories to path for imports
sys.path.append(str(Path(__file__).parent.parent.parent))


logger = get_logger()

# Load configuration
config_path = Path(__file__).parent / 'config.json'
with open(config_path, 'r') as f:
    CONFIG = json.load(f)

# Initialize GateKeeper Agent
gatekeeper = GateKeeperAgent(config=CONFIG)
logger.info("GateKeeper Agent initialized")

# Create Blueprint
gatekeeper_bp = Blueprint('gatekeeper', __name__,
                          url_prefix='/agents/gatekeeper')


# ==================== A2A CAPABILITY ENDPOINTS ====================

@gatekeeper_bp.route('/a2a/validate_document', methods=['POST'])
@require_a2a_auth('earningsai.write')
def validate_document():
    """
    POST /agents/gatekeeper/a2a/validate_document

    Complete document validation workflow.

    Request body:
    {
        "file_path": "/tmp/session_files/report.pdf",
        "filename": "Q4_2025_Earnings.pdf",
        "file_type": "pdf",
        "perform_copyright_scan": true,
        "pattern_hints": {},
        "user_override": {
            "choice": "approve_anyway",
            "reason": "User verified this is okay",
            "user_id": "user123"
        }
    }

    Response: Validation result with decision, reasoning, recommendations
    """
    try:
        data = request.get_json()

        if not data:
            return jsonify({
                'status': 'error',
                'error': 'Invalid request',
                'message': 'Request body must be JSON'
            }), 400

        # Extract required parameters
        file_path = data.get('file_path')
        filename = data.get('filename')
        file_type = data.get('file_type')

        if not all([file_path, filename, file_type]):
            return jsonify({
                'status': 'error',
                'error': 'Missing required parameters',
                'message': 'file_path, filename, and file_type are required'
            }), 400

        # Extract optional parameters
        perform_copyright_scan = data.get('perform_copyright_scan', True)
        pattern_hints = data.get('pattern_hints')
        user_override = data.get('user_override')

        # Call agent
        logger.info(f"Validating document: {filename}")
        result = gatekeeper.validate_document(
            file_path=file_path,
            filename=filename,
            file_type=file_type,
            perform_copyright_scan=perform_copyright_scan,
            pattern_hints=pattern_hints,
            user_override=user_override
        )

        # Wrap result in standard A2A response
        return jsonify({
            'status': 'success',
            'result': result
        }), 200

    except Exception as e:
        logger.error(f"Error in validate_document: {e}", exc_info=True)
        return jsonify({
            'status': 'error',
            'error': str(e),
            'message': 'Failed to validate document'
        }), 500


@gatekeeper_bp.route('/a2a/check_copyright', methods=['POST'])
@require_a2a_auth('earningsai.read')
def check_copyright():
    """
    POST /agents/gatekeeper/a2a/check_copyright

    Quick copyright check without full validation.

    Request body:
    {
        "file_path": "/tmp/session_files/report.pdf",
        "filename": "Q4_2025_Earnings.pdf"
    }

    Response: Copyright status and recommendation
    """
    try:
        data = request.get_json()

        if not data:
            return jsonify({
                'status': 'error',
                'error': 'Invalid request',
                'message': 'Request body must be JSON'
            }), 400

        # Extract parameters
        file_path = data.get('file_path')
        filename = data.get('filename')

        if not all([file_path, filename]):
            return jsonify({
                'status': 'error',
                'error': 'Missing required parameters',
                'message': 'file_path and filename are required'
            }), 400

        # Call agent
        logger.info(f"Quick copyright check: {filename}")
        result = gatekeeper.check_copyright(
            file_path=file_path,
            filename=filename
        )

        return jsonify({
            'status': 'success',
            'result': result
        }), 200

    except Exception as e:
        logger.error(f"Error in check_copyright: {e}", exc_info=True)
        return jsonify({
            'status': 'error',
            'error': str(e),
            'message': 'Failed to check copyright'
        }), 500


@gatekeeper_bp.route('/a2a/extract_metadata', methods=['POST'])
@require_a2a_auth('earningsai.read')
def extract_metadata():
    """
    POST /agents/gatekeeper/a2a/extract_metadata

    Extract Dublin Core metadata only (no validation).

    Request body:
    {
        "file_path": "/tmp/session_files/report.pdf",
        "filename": "Q4_2025_Earnings.pdf",
        "file_type": "pdf"
    }

    Response: Dublin Core metadata
    """
    try:
        data = request.get_json()

        if not data:
            return jsonify({
                'status': 'error',
                'error': 'Invalid request',
                'message': 'Request body must be JSON'
            }), 400

        # Extract parameters
        file_path = data.get('file_path')
        filename = data.get('filename')
        file_type = data.get('file_type')

        if not all([file_path, filename, file_type]):
            return jsonify({
                'status': 'error',
                'error': 'Missing required parameters',
                'message': 'file_path, filename, and file_type are required'
            }), 400

        # Call agent
        logger.info(f"Extracting metadata: {filename}")
        result = gatekeeper.extract_metadata(
            file_path=file_path,
            filename=filename,
            file_type=file_type
        )

        return jsonify({
            'status': 'success',
            'result': result
        }), 200

    except Exception as e:
        logger.error(f"Error in extract_metadata: {e}", exc_info=True)
        return jsonify({
            'status': 'error',
            'error': str(e),
            'message': 'Failed to extract metadata'
        }), 500


@gatekeeper_bp.route('/a2a/apply_override', methods=['POST'])
@require_a2a_auth('earningsai.write')
def apply_override():
    """
    POST /agents/gatekeeper/a2a/apply_override

    Apply user override to a previous validation decision.

    Request body:
    {
        "document_id": "doc-uuid-123",
        "original_decision": {...},
        "user_choice": "approve_anyway",
        "user_reason": "This is a public earnings report",
        "user_id": "user123"
    }

    Response: Updated decision
    """
    try:
        data = request.get_json()

        if not data:
            return jsonify({
                'status': 'error',
                'error': 'Invalid request',
                'message': 'Request body must be JSON'
            }), 400

        # Extract parameters
        document_id = data.get('document_id')
        original_decision = data.get('original_decision')
        user_choice = data.get('user_choice')
        user_reason = data.get('user_reason')
        user_id = data.get('user_id')

        if not all([document_id, original_decision, user_choice]):
            return jsonify({
                'status': 'error',
                'error': 'Missing required parameters',
                'message': 'document_id, original_decision, and user_choice are required'
            }), 400

        # Call agent
        logger.info(
            f"Applying override for document {document_id}: {user_choice}")
        result = gatekeeper.apply_override(
            document_id=document_id,
            original_decision=original_decision,
            user_choice=user_choice,
            user_reason=user_reason,
            user_id=user_id
        )

        return jsonify({
            'status': 'success',
            'result': result
        }), 200

    except Exception as e:
        logger.error(f"Error in apply_override: {e}", exc_info=True)
        return jsonify({
            'status': 'error',
            'error': str(e),
            'message': 'Failed to apply override'
        }), 500


# ==================== UTILITY ENDPOINTS ====================

@gatekeeper_bp.route('/health', methods=['GET'])
def health_check():
    """GET /agents/gatekeeper/health - Health check endpoint"""
    try:
        agent_info = gatekeeper.get_agent_info()
        return jsonify({
            'status': 'healthy',
            'agent': agent_info,
            'config': {
                'validation_mode': CONFIG['validation']['mode'],
                'user_prompts_enabled': CONFIG['user_prompts']['enabled'],
                'overrides_enabled': CONFIG['overrides']['enabled'],
                'cache_enabled': CONFIG['cache']['enabled']
            }
        }), 200
    except Exception as e:
        logger.error(f"Health check failed: {e}", exc_info=True)
        return jsonify({
            'status': 'unhealthy',
            'error': str(e)
        }), 500


@gatekeeper_bp.route('/card', methods=['GET'])
def get_agent_card():
    """GET /agents/gatekeeper/card - Get agent card (A2A protocol)"""
    try:
        card_path = Path(__file__).parent / 'agent_card.json'
        with open(card_path, 'r') as f:
            agent_card = json.load(f)

        return jsonify(agent_card), 200
    except Exception as e:
        logger.error(f"Error loading agent card: {e}", exc_info=True)
        return jsonify({
            'status': 'error',
            'error': str(e)
        }), 500


@gatekeeper_bp.route('/info', methods=['GET'])
def get_info():
    """GET /agents/gatekeeper/info - Get agent information"""
    try:
        agent_info = gatekeeper.get_agent_info()
        return jsonify(agent_info), 200
    except Exception as e:
        logger.error(f"Error getting agent info: {e}", exc_info=True)
        return jsonify({
            'status': 'error',
            'error': str(e)
        }), 500


# ==================== FLASK APP SETUP ====================

def create_app():
    """Create and configure Flask app for GateKeeper Agent"""
    app = Flask(__name__)

    # Register blueprint
    app.register_blueprint(gatekeeper_bp)

    logger.info("GateKeeper Agent A2A server initialized")
    logger.info("Available endpoints:")
    logger.info("  POST /agents/gatekeeper/a2a/validate_document")
    logger.info("  POST /agents/gatekeeper/a2a/check_copyright")
    logger.info("  POST /agents/gatekeeper/a2a/extract_metadata")
    logger.info("  POST /agents/gatekeeper/a2a/apply_override")
    logger.info("  GET  /agents/gatekeeper/health")
    logger.info("  GET  /agents/gatekeeper/card")
    logger.info("  GET  /agents/gatekeeper/info")

    return app


def register_gatekeeper_routes(app):
    """
    Register GateKeeper routes with main Flask app.

    Args:
        app: Flask application instance
    """
    app.register_blueprint(gatekeeper_bp)
    logger.info("GateKeeper Agent routes registered with main app")


# For standalone server mode
if __name__ == '__main__':
    app = create_app()

    # Get configuration
    host = CONFIG['agent']['host']
    port = CONFIG['agent']['port']

    logger.info(f"Starting GateKeeper Agent server on {host}:{port}")

    # Run server
    app.run(
        host=host,
        port=port,
        debug=True
    )
