"""
A2A Agent Card Server

Serves the EarningsAI agent card for discovery by external agents.
Implements the A2A protocol specification for agent discovery.
"""

import json
import os
import sys
from flask import Blueprint, jsonify, request

# Try to import logger_setup, fallback to basic logging if not available
try:
    from logger_setup import get_logger
    logger = get_logger(__name__)
except ImportError:
    import logging
    logging.basicConfig(level=logging.INFO)
    logger = logging.getLogger(__name__)

# Create Blueprint for A2A card endpoints
card_bp = Blueprint('a2a_card', __name__, url_prefix='/a2a')

# Cache the agent card
_agent_card_cache = None


def load_agent_card():
    """
    Load the agent card from JSON file.
    
    Returns:
        dict: Agent card configuration
    """
    global _agent_card_cache
    
    if _agent_card_cache is not None:
        return _agent_card_cache
    
    try:
        # Get the directory containing this file
        current_dir = os.path.dirname(os.path.abspath(__file__))
        card_path = os.path.join(current_dir, 'agent_card.json')
        
        with open(card_path, 'r') as f:
            _agent_card_cache = json.load(f)
        
        logger.info(f"Agent card loaded successfully from {card_path}")
        return _agent_card_cache
    
    except FileNotFoundError:
        logger.error(f"Agent card file not found: {card_path}")
        raise
    except json.JSONDecodeError as e:
        logger.error(f"Invalid JSON in agent card: {e}")
        raise
    except Exception as e:
        logger.error(f"Error loading agent card: {e}")
        raise


@card_bp.route('/card', methods=['GET'])
def get_agent_card():
    """
    GET /a2a/card - Returns the agent card for discovery
    
    This endpoint is used by external agents and orchestrators to discover
    the capabilities of the EarningsAI agent.
    
    Returns:
        JSON response with agent card
    """
    try:
        agent_card = load_agent_card()
        
        logger.info(f"Agent card requested from {request.remote_addr}")
        
        return jsonify(agent_card), 200
    
    except Exception as e:
        logger.error(f"Error serving agent card: {e}")
        return jsonify({
            "error": "Failed to load agent card",
            "message": str(e)
        }), 500


@card_bp.route('/card/capabilities', methods=['GET'])
def get_capabilities():
    """
    GET /a2a/card/capabilities - Returns just the capabilities list
    
    Convenience endpoint for quickly checking available capabilities
    without loading the full agent card.
    
    Returns:
        JSON response with capabilities list
    """
    try:
        agent_card = load_agent_card()
        capabilities = agent_card.get('agentCard', {}).get('capabilities', [])
        
        # Extract just capability names and descriptions
        capability_summary = [
            {
                'name': cap['name'],
                'description': cap['description']
            }
            for cap in capabilities
        ]
        
        logger.info(f"Capabilities list requested from {request.remote_addr}")
        
        return jsonify({
            'agent_id': agent_card.get('agentCard', {}).get('id'),
            'agent_name': agent_card.get('agentCard', {}).get('name'),
            'capabilities': capability_summary,
            'total_capabilities': len(capability_summary)
        }), 200
    
    except Exception as e:
        logger.error(f"Error serving capabilities: {e}")
        return jsonify({
            "error": "Failed to load capabilities",
            "message": str(e)
        }), 500


@card_bp.route('/card/capability/<capability_name>', methods=['GET'])
def get_capability_detail(capability_name):
    """
    GET /a2a/card/capability/<name> - Returns detailed schema for a specific capability
    
    Args:
        capability_name: Name of the capability to get details for
    
    Returns:
        JSON response with capability details including input/output schemas
    """
    try:
        agent_card = load_agent_card()
        capabilities = agent_card.get('agentCard', {}).get('capabilities', [])
        
        # Find the requested capability
        capability = next(
            (cap for cap in capabilities if cap['name'] == capability_name),
            None
        )
        
        if capability is None:
            return jsonify({
                'error': 'Capability not found',
                'capability': capability_name,
                'available_capabilities': [cap['name'] for cap in capabilities]
            }), 404
        
        logger.info(f"Capability '{capability_name}' details requested from {request.remote_addr}")
        
        return jsonify({
            'capability': capability,
            'agent_id': agent_card.get('agentCard', {}).get('id'),
            'endpoint': agent_card.get('agentCard', {}).get('endpoint')
        }), 200
    
    except Exception as e:
        logger.error(f"Error serving capability detail: {e}")
        return jsonify({
            "error": "Failed to load capability details",
            "message": str(e)
        }), 500


@card_bp.route('/health', methods=['GET'])
def health_check():
    """
    GET /a2a/health - Health check endpoint
    
    Returns agent availability status and basic information.
    
    Returns:
        JSON response with health status
    """
    try:
        agent_card = load_agent_card()
        
        return jsonify({
            'status': 'healthy',
            'agent_id': agent_card.get('agentCard', {}).get('id'),
            'agent_name': agent_card.get('agentCard', {}).get('name'),
            'version': agent_card.get('agentCard', {}).get('version'),
            'registry_type': agent_card.get('agentCard', {}).get('metadata', {}).get('registry_type'),
            'available': True,
            'timestamp': request.environ.get('HTTP_X_REQUEST_START', 'N/A')
        }), 200
    
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return jsonify({
            'status': 'unhealthy',
            'available': False,
            'error': str(e)
        }), 500


def register_card_routes(app):
    """
    Register the A2A card blueprint with the Flask app.
    
    Args:
        app: Flask application instance
    """
    app.register_blueprint(card_bp)
    logger.info("A2A card server routes registered successfully")
    logger.info("Available A2A card endpoints:")
    logger.info("  GET /a2a/card - Full agent card")
    logger.info("  GET /a2a/card/capabilities - Capabilities list")
    logger.info("  GET /a2a/card/capability/<name> - Capability details")
    logger.info("  GET /a2a/health - Health check")


# For testing purposes
if __name__ == '__main__':
    from flask import Flask
    
    app = Flask(__name__)
    register_card_routes(app)
    
    print("\n" + "="*60)
    print("A2A Card Server - Test Mode")
    print("="*60)
    print("Testing agent card endpoints...")
    
    with app.test_client() as client:
        # Test GET /a2a/card
        print("\n1. Testing GET /a2a/card")
        response = client.get('/a2a/card')
        print(f"   Status: {response.status_code}")
        if response.status_code == 200:
            data = response.get_json()
            print(f"   Agent ID: {data.get('agentCard', {}).get('id')}")
            print(f"   Agent Name: {data.get('agentCard', {}).get('name')}")
            print(f"   Capabilities: {len(data.get('agentCard', {}).get('capabilities', []))}")
        
        # Test GET /a2a/card/capabilities
        print("\n2. Testing GET /a2a/card/capabilities")
        response = client.get('/a2a/card/capabilities')
        print(f"   Status: {response.status_code}")
        if response.status_code == 200:
            data = response.get_json()
            print(f"   Total Capabilities: {data.get('total_capabilities')}")
            for cap in data.get('capabilities', []):
                print(f"   - {cap['name']}: {cap['description'][:50]}...")
        
        # Test GET /a2a/card/capability/vector_search
        print("\n3. Testing GET /a2a/card/capability/vector_search")
        response = client.get('/a2a/card/capability/vector_search')
        print(f"   Status: {response.status_code}")
        if response.status_code == 200:
            data = response.get_json()
            print(f"   Capability: {data.get('capability', {}).get('name')}")
            print(f"   Description: {data.get('capability', {}).get('description')}")
        
        # Test GET /a2a/health
        print("\n4. Testing GET /a2a/health")
        response = client.get('/a2a/health')
        print(f"   Status: {response.status_code}")
        if response.status_code == 200:
            data = response.get_json()
            print(f"   Health Status: {data.get('status')}")
            print(f"   Available: {data.get('available')}")
    
    print("\n" + "="*60)
    print("All tests completed!")
    print("="*60 + "\n")
