"""
A2A Client

Client for discovering and calling external agents via A2A protocol.
Handles agent discovery, request/response, authentication, and error handling.
"""

import requests
import json
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from logger_setup import get_logger

logger = get_logger()


class A2AClient:
    """Client for interacting with external A2A agents."""

    def __init__(self, registry_url: Optional[str] = None, timeout: int = 30):
        """
        Initialize A2A client.

        Args:
            registry_url: URL of A2A registry (optional)
            timeout: Request timeout in seconds
        """
        self.registry_url = registry_url
        self.timeout = timeout
        self.agent_cache = {}  # Cache for discovered agents
        self.cache_ttl = 3600  # Cache TTL in seconds (1 hour)
        logger.info(
            f"A2AClient initialized (registry: {registry_url}, timeout: {timeout}s)")

    def discover_agents(self, capability: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Discover available agents from registry.

        Args:
            capability: Optional capability filter

        Returns:
            List of agent cards
        """
        if not self.registry_url:
            logger.warning(
                "No registry URL configured, returning empty agent list")
            return []

        try:
            logger.info(
                f"Discovering agents from registry: {self.registry_url}")

            # Query registry for agents
            response = requests.get(
                f"{self.registry_url}/agents",
                params={'capability': capability} if capability else {},
                timeout=self.timeout
            )
            response.raise_for_status()

            agents = response.json().get('agents', [])
            logger.info(f"Discovered {len(agents)} agents")

            # Update cache
            for agent in agents:
                agent_id = agent.get('agentCard', {}).get('id')
                if agent_id:
                    self.agent_cache[agent_id] = {
                        'agent_card': agent,
                        'cached_at': datetime.utcnow()
                    }

            return agents

        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to discover agents: {e}", exc_info=True)
            return []

    def get_agent_card(self, agent_url: str) -> Optional[Dict[str, Any]]:
        """
        Get agent card from specific agent.

        Args:
            agent_url: Base URL of the agent

        Returns:
            Agent card or None if failed
        """
        try:
            logger.info(f"Fetching agent card from: {agent_url}")

            response = requests.get(
                f"{agent_url}/a2a/card",
                timeout=self.timeout
            )
            response.raise_for_status()

            agent_card = response.json()
            logger.info(
                f"Successfully retrieved agent card: {agent_card.get('agentCard', {}).get('id')}")

            return agent_card

        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to get agent card from {agent_url}: {e}")
            return None

    def find_agent_with_capability(self, capability: str) -> Optional[Dict[str, Any]]:
        """
        Find an agent that provides a specific capability.

        Args:
            capability: Capability name to search for

        Returns:
            Agent card or None if not found
        """
        logger.info(f"Searching for agent with capability: {capability}")

        # Check cache first
        for agent_id, cached in self.agent_cache.items():
            if self._is_cache_valid(cached['cached_at']):
                agent_card = cached['agent_card']
                capabilities = agent_card.get(
                    'agentCard', {}).get('capabilities', [])

                for cap in capabilities:
                    if cap.get('name') == capability:
                        logger.info(
                            f"Found cached agent {agent_id} with capability {capability}")
                        return agent_card

        # Discover from registry if not in cache
        agents = self.discover_agents(capability=capability)

        for agent in agents:
            capabilities = agent.get('agentCard', {}).get('capabilities', [])
            for cap in capabilities:
                if cap.get('name') == capability:
                    logger.info(
                        f"Found agent {agent.get('agentCard', {}).get('id')} with capability {capability}")
                    return agent

        logger.warning(f"No agent found with capability: {capability}")
        return None

    def call_agent(self, agent_url: str, capability: str,
                   parameters: Dict[str, Any], async_mode: bool = False) -> Dict[str, Any]:
        """
        Call an external agent to execute a capability.

        Args:
            agent_url: Base URL of the agent
            capability: Capability to execute
            parameters: Parameters for the capability
            async_mode: Whether to execute asynchronously

        Returns:
            Response from the agent
        """
        try:
            logger.info(
                f"Calling agent {agent_url} for capability: {capability}")

            # Prepare request
            request_data = {
                'capability': capability,
                'parameters': parameters,
                'async': async_mode
            }

            # Send request
            response = requests.post(
                f"{agent_url}/a2a/execute",
                json=request_data,
                timeout=self.timeout
            )
            response.raise_for_status()

            result = response.json()
            logger.info(
                f"Agent call successful: task_id={result.get('task_id')}, status={result.get('status')}")

            return result

        except requests.exceptions.RequestException as e:
            logger.error(f"Agent call failed: {e}", exc_info=True)
            return {
                'status': 'error',
                'error': str(e),
                'message': f'Failed to call agent at {agent_url}'
            }

    def get_task_status(self, agent_url: str, task_id: str) -> Dict[str, Any]:
        """
        Get status of an asynchronous task.

        Args:
            agent_url: Base URL of the agent
            task_id: Task ID to check

        Returns:
            Task status information
        """
        try:
            logger.info(f"Checking task status: {task_id} at {agent_url}")

            response = requests.get(
                f"{agent_url}/a2a/status/{task_id}",
                timeout=self.timeout
            )
            response.raise_for_status()

            return response.json()

        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to get task status: {e}")
            return {
                'status': 'error',
                'error': str(e)
            }

    def get_task_result(self, agent_url: str, task_id: str) -> Dict[str, Any]:
        """
        Get result of an asynchronous task.

        Args:
            agent_url: Base URL of the agent
            task_id: Task ID to retrieve result for

        Returns:
            Task result
        """
        try:
            logger.info(f"Retrieving task result: {task_id} from {agent_url}")

            response = requests.get(
                f"{agent_url}/a2a/result/{task_id}",
                timeout=self.timeout
            )
            response.raise_for_status()

            return response.json()

        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to get task result: {e}")
            return {
                'status': 'error',
                'error': str(e)
            }

    def check_agent_health(self, agent_url: str) -> bool:
        """
        Check if an agent is healthy and responsive.

        Args:
            agent_url: Base URL of the agent

        Returns:
            True if agent is healthy, False otherwise
        """
        try:
            logger.info(f"Checking health of agent: {agent_url}")

            response = requests.get(
                f"{agent_url}/a2a/health",
                timeout=5  # Short timeout for health check
            )
            response.raise_for_status()

            health_data = response.json()
            is_healthy = health_data.get('status') == 'healthy'

            logger.info(
                f"Agent health check: {agent_url} - {'healthy' if is_healthy else 'unhealthy'}")
            return is_healthy

        except requests.exceptions.RequestException as e:
            logger.warning(f"Agent health check failed for {agent_url}: {e}")
            return False

    def call_agent_with_retry(self, agent_url: str, capability: str,
                              parameters: Dict[str, Any], max_retries: int = 3) -> Dict[str, Any]:
        """
        Call an agent with automatic retry on failure.

        Args:
            agent_url: Base URL of the agent
            capability: Capability to execute
            parameters: Parameters for the capability
            max_retries: Maximum number of retry attempts

        Returns:
            Response from the agent
        """
        last_error = None

        for attempt in range(max_retries):
            try:
                logger.info(f"Agent call attempt {attempt + 1}/{max_retries}")

                result = self.call_agent(agent_url, capability, parameters)

                if result.get('status') != 'error':
                    return result

                last_error = result.get('error', 'Unknown error')
                logger.warning(f"Agent call returned error: {last_error}")

            except Exception as e:
                last_error = str(e)
                logger.error(f"Agent call attempt {attempt + 1} failed: {e}")

            # Wait before retry (exponential backoff)
            if attempt < max_retries - 1:
                import time
                wait_time = 2 ** attempt  # 1s, 2s, 4s
                logger.info(f"Waiting {wait_time}s before retry...")
                time.sleep(wait_time)

        logger.error(f"All {max_retries} agent call attempts failed")
        return {
            'status': 'error',
            'error': last_error,
            'message': f'Failed after {max_retries} attempts'
        }

    def _is_cache_valid(self, cached_at: datetime) -> bool:
        """Check if cached agent card is still valid."""
        age = (datetime.utcnow() - cached_at).total_seconds()
        return age < self.cache_ttl

    def clear_cache(self):
        """Clear the agent cache."""
        self.agent_cache.clear()
        logger.info("Agent cache cleared")

    def get_cached_agents(self) -> List[str]:
        """Get list of cached agent IDs."""
        return list(self.agent_cache.keys())


# Convenience function for quick agent calls
def call_external_agent(agent_url: str, capability: str,
                        parameters: Dict[str, Any]) -> Dict[str, Any]:
    """
    Quick function to call an external agent.

    Args:
        agent_url: Base URL of the agent
        capability: Capability to execute
        parameters: Parameters for the capability

    Returns:
        Response from the agent
    """
    client = A2AClient()
    return client.call_agent(agent_url, capability, parameters)
