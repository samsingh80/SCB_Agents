"""
A2A Protocol Utilities

Helper functions for A2A protocol compliance and data transformation.
"""

import jsonschema
from datetime import datetime
from typing import Dict, Any, Tuple
from logger_setup import get_logger

logger = get_logger()


def validate_capability_request(capability: str, parameters: Dict[str, Any],
                                agent_card: Dict) -> Tuple[bool, str]:
    """
    Validate A2A capability request against agent card schema.

    Args:
        capability: Capability name
        parameters: Request parameters
        agent_card: Agent card with capability definitions

    Returns:
        Tuple of (is_valid, error_message)
    """
    try:
        # Find capability in agent card
        capabilities = agent_card.get('agentCard', {}).get('capabilities', [])
        capability_def = None

        for cap in capabilities:
            if cap.get('name') == capability:
                capability_def = cap
                break

        if not capability_def:
            return False, f"Unknown capability: {capability}"

        # Get input schema
        input_schema = capability_def.get('input_schema')
        if not input_schema:
            return True, None  # No schema to validate against

        # Validate parameters against schema
        jsonschema.validate(instance=parameters, schema=input_schema)

        return True, None

    except jsonschema.ValidationError as e:
        logger.error(f"Schema validation error: {e}")
        return False, f"Invalid parameters: {e.message}"

    except Exception as e:
        logger.error(f"Validation error: {e}", exc_info=True)
        return False, str(e)


def format_a2a_response(status: str, data: Dict[str, Any],
                        capability: str) -> Dict[str, Any]:
    """
    Format response in A2A protocol format.

    Args:
        status: Response status (success, error)
        data: Response data
        capability: Capability name

    Returns:
        Formatted A2A response
    """
    response = {
        'status': status,
        'capability': capability,
        'timestamp': datetime.utcnow().isoformat()
    }

    if status == 'success':
        response['result'] = data
    elif status == 'error':
        response['error'] = data

    return response


def convert_internal_to_a2a_format(internal_result: Dict,
                                   capability: str) -> Dict[str, Any]:
    """
    Convert internal agent result format to A2A protocol format.

    Args:
        internal_result: Result from internal agent
        capability: Capability name

    Returns:
        A2A formatted result
    """
    # Map internal formats to A2A formats per capability
    # This ensures consistency in external API responses

    if capability == 'vector_search':
        # Internal format → A2A format
        return {
            'status': 'success',
            'results': internal_result.get('results', []),
            'query': internal_result.get('query', ''),
            'query_time_ms': internal_result.get('execution_time', internal_result.get('query_time_ms', 0)),
            'total_results': internal_result.get('total_results', len(internal_result.get('results', [])))
        }

    elif capability == 'document_processing':
        # Internal format → A2A format
        return {
            'status': 'success',
            'document_id': internal_result.get('document_id', ''),
            'extracted_text': internal_result.get('extracted_text', internal_result.get('text', '')),
            'tables': internal_result.get('tables', []),
            'metadata': internal_result.get('metadata', {}),
            'message': internal_result.get('message', 'Document processed successfully')
        }

    elif capability == 'excel_analysis':
        # Internal format → A2A format
        return {
            'status': 'success',
            'analysis_result': internal_result.get('analysis_result', internal_result.get('response', '')),
            'query': internal_result.get('query', ''),
            'data_summary': internal_result.get('data_summary', {}),
            'insights': internal_result.get('insights', [])
        }

    elif capability == 'dublin_core_metadata':
        # Internal format → A2A format
        return {
            'status': 'success',
            'metadata': internal_result.get('metadata', {}),
            'document_url': internal_result.get('document_url', ''),
            'message': internal_result.get('message', 'Metadata extracted successfully')
        }

    # Default: return as-is if no specific mapping
    return internal_result


def format_error_response(error: Exception, capability: str,
                          task_id: str = None) -> Dict[str, Any]:
    """
    Format error response in A2A protocol format.

    Args:
        error: Exception that occurred
        capability: Capability name
        task_id: Task ID (optional)

    Returns:
        Formatted error response
    """
    error_response = {
        'status': 'error',
        'error': {
            'code': 'CAPABILITY_EXECUTION_FAILED',
            'message': str(error),
            'details': type(error).__name__,
            'timestamp': datetime.utcnow().isoformat()
        },
        'capability': capability
    }

    if task_id:
        error_response['task_id'] = task_id

    return error_response


def validate_parameters(parameters: Dict[str, Any],
                        required_params: list,
                        optional_params: list = None) -> Tuple[bool, str]:
    """
    Validate that required parameters are present.

    Args:
        parameters: Parameters to validate
        required_params: List of required parameter names
        optional_params: List of optional parameter names

    Returns:
        Tuple of (is_valid, error_message)
    """
    if not isinstance(parameters, dict):
        return False, "Parameters must be a dictionary"

    # Check required parameters
    missing_params = []
    for param in required_params:
        if param not in parameters or parameters[param] is None or parameters[param] == '':
            missing_params.append(param)

    if missing_params:
        return False, f"Missing required parameters: {', '.join(missing_params)}"

    return True, None


def extract_agent_card_from_file(file_path: str) -> Dict[str, Any]:
    """
    Load and parse agent card from JSON file.

    Args:
        file_path: Path to agent card JSON file

    Returns:
        Parsed agent card dictionary
    """
    try:
        import json
        with open(file_path, 'r') as f:
            agent_card = json.load(f)
        logger.info(f"Agent card loaded from {file_path}")
        return agent_card
    except Exception as e:
        logger.error(f"Failed to load agent card: {e}", exc_info=True)
        return {}


def get_capability_info(agent_card: Dict, capability_name: str) -> Dict[str, Any]:
    """
    Get capability information from agent card.

    Args:
        agent_card: Agent card dictionary
        capability_name: Name of capability to retrieve

    Returns:
        Capability information or empty dict if not found
    """
    capabilities = agent_card.get('agentCard', {}).get('capabilities', [])

    for cap in capabilities:
        if cap.get('name') == capability_name:
            return cap

    logger.warning(f"Capability '{capability_name}' not found in agent card")
    return {}


def format_success_response(result: Dict[str, Any],
                            capability: str,
                            message: str = None) -> Dict[str, Any]:
    """
    Format success response in A2A protocol format.

    Args:
        result: Result data
        capability: Capability name
        message: Optional success message

    Returns:
        Formatted success response
    """
    response = {
        'status': 'success',
        'capability': capability,
        'timestamp': datetime.utcnow().isoformat(),
        'result': result
    }

    if message:
        response['message'] = message

    return response
