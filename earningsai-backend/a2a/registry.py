"""
A2A Agent Registry

Manages agent registration and discovery for A2A protocol.
Supports both private (local) and public registry modes.
"""

import json
import os
from typing import Dict, Any, List, Optional
from datetime import datetime
from flask import Blueprint, request, jsonify
from logger_setup import get_logger

logger = get_logger()

# Create Blueprint for registry endpoints
registry_bp = Blueprint('a2a_registry', __name__, url_prefix='/registry')

# In-memory registry storage (replace with database in production)
_registered_agents = {}


class AgentRegistry:
    """Manages agent registration and discovery."""

    def __init__(self, registry_type: str = 'private'):
        """
        Initialize agent registry.

        Args:
            registry_type: Type of registry ('private' or 'public')
        """
        self.registry_type = registry_type
        self.agents = {}
        logger.info(f"AgentRegistry initialized (type: {registry_type})")

    def register_agent(self, agent_card: Dict[str, Any]) -> bool:
        """
        Register an agent in the registry.

        Args:
            agent_card: Agent card to register

        Returns:
            True if registration successful
        """
        try:
            agent_id = agent_card.get('agentCard', {}).get('id')
            if not agent_id:
                logger.error("Agent card missing ID")
                return False

            self.agents[agent_id] = {
                'agent_card': agent_card,
                'registered_at': datetime.utcnow().isoformat(),
                'last_health_check': None,
                'status': 'active'
            }

            logger.info(f"Agent registered: {agent_id}")
            return True

        except Exception as e:
            logger.error(f"Failed to register agent: {e}", exc_info=True)
            return False

    def unregister_agent(self, agent_id: str) -> bool:
        """
        Unregister an agent from the registry.

        Args:
            agent_id: ID of agent to unregister

        Returns:
            True if unregistration successful
        """
        if agent_id in self.agents:
            del self.agents[agent_id]
            logger.info(f"Agent unregistered: {agent_id}")
            return True

        logger.warning(f"Attempted to unregister unknown agent: {agent_id}")
        return False

    def get_agent(self, agent_id: str) -> Optional[Dict[str, Any]]:
        """
        Get agent card by ID.

        Args:
            agent_id: Agent ID

        Returns:
            Agent card or None if not found
        """
        agent_data = self.agents.get(agent_id)
        if agent_data:
            return agent_data['agent_card']
        return None

    def list_agents(self, capability: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        List all registered agents, optionally filtered by capability.

        Args:
            capability: Optional capability filter

        Returns:
            List of agent cards
        """
        agents = []

        for agent_id, agent_data in self.agents.items():
            agent_card = agent_data['agent_card']

            # Filter by capability if specified
            if capability:
                capabilities = agent_card.get(
                    'agentCard', {}).get('capabilities', [])
                has_capability = any(
                    cap.get('name') == capability for cap in capabilities
                )
                if not has_capability:
                    continue

            agents.append(agent_card)

        logger.info(
            f"Listed {len(agents)} agents (capability filter: {capability})")
        return agents

    def update_agent_health(self, agent_id: str, is_healthy: bool):
        """
        Update health status of an agent.

        Args:
            agent_id: Agent ID
            is_healthy: Health status
        """
        if agent_id in self.agents:
            self.agents[agent_id]['last_health_check'] = datetime.utcnow(
            ).isoformat()
            self.agents[agent_id]['status'] = 'active' if is_healthy else 'unhealthy'
            logger.info(
                f"Updated health for agent {agent_id}: {'healthy' if is_healthy else 'unhealthy'}")

    def get_registry_info(self) -> Dict[str, Any]:
        """
        Get registry information.

        Returns:
            Registry metadata
        """
        # Calculate total capabilities across all agents
        total_capabilities = 0
        for agent_data in self.agents.values():
            agent_card = agent_data.get('agent_card', {})
            capabilities = agent_card.get(
                'agentCard', {}).get('capabilities', [])
            total_capabilities += len(capabilities)

        return {
            'registry_type': self.registry_type,
            'total_agents': len(self.agents),
            'active_agents': sum(1 for a in self.agents.values() if a['status'] == 'active'),
            'unhealthy_agents': sum(1 for a in self.agents.values() if a['status'] == 'unhealthy'),
            'total_capabilities': total_capabilities
        }


# Global registry instance
_registry = AgentRegistry(
    registry_type=os.getenv('A2A_REGISTRY_TYPE', 'private'))


# Registry API Endpoints

@registry_bp.route('/agents', methods=['GET'])
def list_agents():
    """
    GET /registry/agents - List all registered agents

    Query parameters:
    - capability: Filter by capability (optional)
    """
    try:
        capability = request.args.get('capability')
        agents = _registry.list_agents(capability=capability)

        return jsonify({
            'status': 'success',
            'agents': agents,
            'total': len(agents)
        }), 200

    except Exception as e:
        logger.error(f"Error listing agents: {e}", exc_info=True)
        return jsonify({
            'status': 'error',
            'error': str(e)
        }), 500


@registry_bp.route('/agents', methods=['POST'])
def register_agent():
    """
    POST /registry/agents - Register a new agent

    Request body: Agent card JSON
    """
    try:
        agent_card = request.get_json()

        if not agent_card:
            return jsonify({
                'status': 'error',
                'message': 'Missing agent card in request body'
            }), 400

        success = _registry.register_agent(agent_card)

        if success:
            agent_id = agent_card.get('agentCard', {}).get('id')
            return jsonify({
                'status': 'success',
                'message': f'Agent {agent_id} registered successfully',
                'agent_id': agent_id
            }), 201
        else:
            return jsonify({
                'status': 'error',
                'message': 'Failed to register agent'
            }), 400

    except Exception as e:
        logger.error(f"Error registering agent: {e}", exc_info=True)
        return jsonify({
            'status': 'error',
            'error': str(e)
        }), 500


@registry_bp.route('/agents/<agent_id>', methods=['GET'])
def get_agent(agent_id):
    """GET /registry/agents/<agent_id> - Get specific agent card"""
    try:
        agent_card = _registry.get_agent(agent_id)

        if agent_card:
            return jsonify(agent_card), 200
        else:
            return jsonify({
                'status': 'error',
                'message': f'Agent {agent_id} not found'
            }), 404

    except Exception as e:
        logger.error(f"Error getting agent: {e}", exc_info=True)
        return jsonify({
            'status': 'error',
            'error': str(e)
        }), 500


@registry_bp.route('/agents/<agent_id>', methods=['DELETE'])
def unregister_agent(agent_id):
    """DELETE /registry/agents/<agent_id> - Unregister an agent"""
    try:
        success = _registry.unregister_agent(agent_id)

        if success:
            return jsonify({
                'status': 'success',
                'message': f'Agent {agent_id} unregistered successfully'
            }), 200
        else:
            return jsonify({
                'status': 'error',
                'message': f'Agent {agent_id} not found'
            }), 404

    except Exception as e:
        logger.error(f"Error unregistering agent: {e}", exc_info=True)
        return jsonify({
            'status': 'error',
            'error': str(e)
        }), 500


@registry_bp.route('/info', methods=['GET'])
def get_registry_info():
    """GET /registry/info - Get registry information"""
    try:
        info = _registry.get_registry_info()
        return jsonify(info), 200

    except Exception as e:
        logger.error(f"Error getting registry info: {e}", exc_info=True)
        return jsonify({
            'status': 'error',
            'error': str(e)
        }), 500


def register_registry_routes(app):
    """
    Register the registry blueprint with the Flask app.

    Args:
        app: Flask application instance
    """
    app.register_blueprint(registry_bp)
    logger.info("A2A registry routes registered successfully")
    logger.info("Available registry endpoints:")
    logger.info("  GET /registry/agents - List all agents")
    logger.info("  POST /registry/agents - Register new agent")
    logger.info("  GET /registry/agents/<id> - Get specific agent")
    logger.info("  DELETE /registry/agents/<id> - Unregister agent")
    logger.info("  GET /registry/info - Get registry info")


def register_self_in_registry(agent_card_path: str, registry_url: Optional[str] = None):
    """
    Register this agent in a remote registry.

    Args:
        agent_card_path: Path to agent card JSON file
        registry_url: URL of registry to register with (optional)
    """
    if not registry_url:
        logger.info("No registry URL provided, skipping self-registration")
        return

    try:
        # Load agent card
        with open(agent_card_path, 'r') as f:
            agent_card = json.load(f)

        # Register with remote registry
        import requests
        response = requests.post(
            f"{registry_url}/agents",
            json=agent_card,
            timeout=30
        )
        response.raise_for_status()

        logger.info(
            f"Successfully registered self in registry: {registry_url}")

    except Exception as e:
        logger.error(
            f"Failed to register self in registry: {e}", exc_info=True)


# Initialize local registry with self on module import
def init_local_registry():
    """Initialize local registry and register self."""
    try:
        agent_card_path = os.path.join(
            os.path.dirname(__file__),
            'agent_card.json'
        )

        if os.path.exists(agent_card_path):
            with open(agent_card_path, 'r') as f:
                agent_card = json.load(f)

            _registry.register_agent(agent_card)
            logger.info("Self-registered in local registry")

    except Exception as e:
        logger.warning(f"Failed to self-register in local registry: {e}")


# Auto-initialize on import
# init_local_registry()  # v1.0.136: DISABLED - use register_all_agents_in_registry() in server.py instead
