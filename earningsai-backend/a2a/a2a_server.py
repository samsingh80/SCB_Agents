"""
A2A Server

Handles incoming A2A protocol requests from external agents.
Routes requests to appropriate internal agents based on capability.
"""

import json
import uuid
import time
from datetime import datetime
from flask import Blueprint, request, jsonify

# Try to import dependencies with fallbacks
try:
    from logger_setup import get_logger
    logger = get_logger(__name__)
except ImportError:
    import logging
    logging.basicConfig(level=logging.INFO)
    logger = logging.getLogger(__name__)

try:
    from a2a.auth import require_a2a_auth, get_current_user_info
except ImportError:
    # Fallback for testing
    def require_a2a_auth(scope='earningsai.read'):
        def decorator(f):
            return f
        return decorator
    def get_current_user_info():
        return {'user_name': 'test-user', 'org_id': 'test-org'}

# Create Blueprint for A2A server endpoints
a2a_bp = Blueprint('a2a_server', __name__, url_prefix='/a2a')

# Task storage (in-memory for now, should be database in production)
_tasks = {}


def generate_task_id():
    """Generate unique task ID."""
    return str(uuid.uuid4())


def create_task(capability, parameters):
    """
    Create a new task for processing.
    
    Args:
        capability: Capability name to execute
        parameters: Parameters for the capability
    
    Returns:
        dict: Task information
    """
    task_id = generate_task_id()
    task = {
        'task_id': task_id,
        'capability': capability,
        'parameters': parameters,
        'status': 'pending',
        'created_at': datetime.utcnow().isoformat(),
        'updated_at': datetime.utcnow().isoformat(),
        'result': None,
        'error': None,
        'user_info': get_current_user_info()
    }
    _tasks[task_id] = task
    logger.info(f"Task created: {task_id} for capability: {capability}")
    return task


def update_task_status(task_id, status, result=None, error=None):
    """
    Update task status.
    
    Args:
        task_id: Task ID
        status: New status (pending, processing, completed, failed)
        result: Result data (optional)
        error: Error information (optional)
    """
    if task_id in _tasks:
        _tasks[task_id]['status'] = status
        _tasks[task_id]['updated_at'] = datetime.utcnow().isoformat()
        if result is not None:
            _tasks[task_id]['result'] = result
        if error is not None:
            _tasks[task_id]['error'] = error
        logger.info(f"Task {task_id} status updated: {status}")


def validate_request_schema(data, capability):
    """
    Validate request data against capability schema.
    
    Args:
        data: Request data
        capability: Capability name
    
    Returns:
        tuple: (is_valid: bool, error_message: str or None)
    """
    # TODO: Implement proper JSON schema validation using jsonschema
    # For now, basic validation
    
    if not isinstance(data, dict):
        return False, "Request data must be a JSON object"
    
    if 'parameters' not in data:
        return False, "Missing 'parameters' field"
    
    return True, None


@a2a_bp.route('/execute', methods=['POST'])
@require_a2a_auth('earningsai.write')
def execute_capability():
    """
    POST /a2a/execute - Execute a capability
    
    Request body:
    {
        "capability": "vector_search",
        "parameters": {
            "query": "earnings trends",
            "top_k": 10
        },
        "async": false
    }
    
    Response:
    {
        "task_id": "uuid",
        "status": "completed",
        "result": {...}
    }
    """
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({
                'error': 'Invalid request',
                'message': 'Request body must be JSON'
            }), 400
        
        # Extract capability and parameters
        capability = data.get('capability')
        parameters = data.get('parameters', {})
        async_mode = data.get('async', False)
        
        if not capability:
            return jsonify({
                'error': 'Invalid request',
                'message': 'Missing required field: capability'
            }), 400
        
        # Validate request schema
        is_valid, error_msg = validate_request_schema(data, capability)
        if not is_valid:
            return jsonify({
                'error': 'Validation error',
                'message': error_msg
            }), 400
        
        # Create task
        task = create_task(capability, parameters)
        
        # Execute based on mode
        if async_mode:
            # Async mode: return task ID immediately
            # TODO: Queue task for background processing
            logger.info(f"Async execution requested for task: {task['task_id']}")
            return jsonify({
                'task_id': task['task_id'],
                'status': 'pending',
                'message': 'Task queued for processing',
                'status_url': f"/a2a/status/{task['task_id']}",
                'result_url': f"/a2a/result/{task['task_id']}"
            }), 202
        
        else:
            # Sync mode: execute immediately and return result
            logger.info(f"Sync execution requested for task: {task['task_id']}")
            
            # Route to appropriate handler
            result = route_to_capability(capability, parameters)
            
            # Update task
            update_task_status(task['task_id'], 'completed', result=result)
            
            return jsonify({
                'task_id': task['task_id'],
                'status': 'completed',
                'result': result,
                'execution_time_ms': 0  # TODO: Track actual execution time
            }), 200
    
    except Exception as e:
        logger.error(f"Error executing capability: {e}", exc_info=True)
        return jsonify({
            'error': 'Execution error',
            'message': str(e)
        }), 500


@a2a_bp.route('/status/<task_id>', methods=['GET'])
@require_a2a_auth('earningsai.read')
def get_task_status(task_id):
    """
    GET /a2a/status/<task_id> - Get task status
    
    Returns:
    {
        "task_id": "uuid",
        "status": "completed",
        "created_at": "2026-01-06T...",
        "updated_at": "2026-01-06T..."
    }
    """
    try:
        task = _tasks.get(task_id)
        
        if not task:
            return jsonify({
                'error': 'Task not found',
                'task_id': task_id
            }), 404
        
        # Return task status without result
        return jsonify({
            'task_id': task['task_id'],
            'capability': task['capability'],
            'status': task['status'],
            'created_at': task['created_at'],
            'updated_at': task['updated_at'],
            'has_result': task['result'] is not None,
            'has_error': task['error'] is not None
        }), 200
    
    except Exception as e:
        logger.error(f"Error getting task status: {e}", exc_info=True)
        return jsonify({
            'error': 'Server error',
            'message': str(e)
        }), 500


@a2a_bp.route('/result/<task_id>', methods=['GET'])
@require_a2a_auth('earningsai.read')
def get_task_result(task_id):
    """
    GET /a2a/result/<task_id> - Get task result
    
    Returns:
    {
        "task_id": "uuid",
        "status": "completed",
        "result": {...}
    }
    """
    try:
        task = _tasks.get(task_id)
        
        if not task:
            return jsonify({
                'error': 'Task not found',
                'task_id': task_id
            }), 404
        
        # Check task status
        if task['status'] == 'pending' or task['status'] == 'processing':
            return jsonify({
                'task_id': task['task_id'],
                'status': task['status'],
                'message': 'Task is still processing',
                'status_url': f"/a2a/status/{task_id}"
            }), 202
        
        # Return full task info including result
        response = {
            'task_id': task['task_id'],
            'capability': task['capability'],
            'status': task['status'],
            'created_at': task['created_at'],
            'updated_at': task['updated_at']
        }
        
        if task['status'] == 'completed':
            response['result'] = task['result']
        elif task['status'] == 'failed':
            response['error'] = task['error']
        
        return jsonify(response), 200
    
    except Exception as e:
        logger.error(f"Error getting task result: {e}", exc_info=True)
        return jsonify({
            'error': 'Server error',
            'message': str(e)
        }), 500


def route_to_capability(capability, parameters):
    """
    Route A2A request to appropriate internal capability handler.
    
    This is the integration point between A2A protocol and internal agents.
    
    Args:
        capability: Capability name
        parameters: Parameters for the capability
    
    Returns:
        dict: Result from capability execution
    """
    logger.info(f"Routing to capability: {capability} with parameters: {parameters}")
    
    # TODO: Integrate with actual agent system
    # For now, return mock responses based on capability
    
    if capability == 'document_processing':
        return {
            'status': 'success',
            'document_id': str(uuid.uuid4()),
            'extracted_text': 'Mock extracted text...',
            'tables': [],
            'metadata': {'pages': 5, 'size_kb': 245},
            'message': 'Document processed successfully (mock)'
        }
    
    elif capability == 'vector_search':
        return {
            'status': 'success',
            'results': [
                {
                    'chunk_text': 'Earnings increased by 15% year-over-year...',
                    'similarity_score': 0.92,
                    'metadata': {'document': 'Q1_2025_Report.pdf', 'page': 3}
                },
                {
                    'chunk_text': 'Revenue growth driven by product expansion...',
                    'similarity_score': 0.87,
                    'metadata': {'document': 'Q1_2025_Report.pdf', 'page': 5}
                }
            ],
            'query_time_ms': 125,
            'message': 'Vector search completed (mock)'
        }
    
    elif capability == 'excel_analysis':
        return {
            'status': 'success',
            'analysis_result': 'Analysis shows positive trends in Q1 2025 data...',
            'data_summary': {
                'rows': 150,
                'columns': 12,
                'sheets': 3
            },
            'insights': [
                'Revenue increased 20% QoQ',
                'Operating expenses down 5%'
            ],
            'message': 'Excel analysis completed (mock)'
        }
    
    elif capability == 'dublin_core_metadata':
        return {
            'status': 'success',
            'metadata': {
                'title': 'Q1 2025 Earnings Report',
                'creator': 'Finance Team',
                'subject': 'Financial Results',
                'description': 'Quarterly earnings analysis',
                'date': '2025-04-01',
                'type': 'Report',
                'format': 'application/pdf'
            },
            'message': 'Metadata extracted successfully (mock)'
        }
    
    else:
        raise ValueError(f"Unknown capability: {capability}")


def register_a2a_routes(app):
    """
    Register the A2A server blueprint with the Flask app.
    
    Args:
        app: Flask application instance
    """
    app.register_blueprint(a2a_bp)
    logger.info("A2A server routes registered successfully")
    logger.info("Available A2A server endpoints:")
    logger.info("  POST /a2a/execute - Execute capability")
    logger.info("  GET /a2a/status/<task_id> - Get task status")
    logger.info("  GET /a2a/result/<task_id> - Get task result")


# For testing purposes
if __name__ == '__main__':
    from flask import Flask
    
    app = Flask(__name__)
    register_a2a_routes(app)
    
    print("\n" + "="*60)
    print("A2A Server - Test Mode")
    print("="*60)
    print("Testing A2A server endpoints...")
    
    with app.test_client() as client:
        # Test POST /a2a/execute (sync)
        print("\n1. Testing POST /a2a/execute (sync mode)")
        response = client.post('/a2a/execute', 
            json={
                'capability': 'vector_search',
                'parameters': {
                    'query': 'earnings trends Q1 2025',
                    'top_k': 5
                },
                'async': False
            },
            content_type='application/json'
        )
        print(f"   Status: {response.status_code}")
        if response.status_code == 200:
            data = response.get_json()
            print(f"   Task ID: {data.get('task_id')}")
            print(f"   Status: {data.get('status')}")
            print(f"   Results: {len(data.get('result', {}).get('results', []))} items")
            task_id = data.get('task_id')
        
        # Test POST /a2a/execute (async)
        print("\n2. Testing POST /a2a/execute (async mode)")
        response = client.post('/a2a/execute',
            json={
                'capability': 'document_processing',
                'parameters': {
                    'document_url': 'https://example.com/report.pdf',
                    'document_type': 'pdf'
                },
                'async': True
            },
            content_type='application/json'
        )
        print(f"   Status: {response.status_code}")
        if response.status_code == 202:
            data = response.get_json()
            print(f"   Task ID: {data.get('task_id')}")
            print(f"   Status: {data.get('status')}")
            async_task_id = data.get('task_id')
        
        # Test GET /a2a/status/<task_id>
        if 'task_id' in locals():
            print(f"\n3. Testing GET /a2a/status/{task_id}")
            response = client.get(f'/a2a/status/{task_id}')
            print(f"   Status: {response.status_code}")
            if response.status_code == 200:
                data = response.get_json()
                print(f"   Task Status: {data.get('status')}")
                print(f"   Has Result: {data.get('has_result')}")
        
        # Test GET /a2a/result/<task_id>
        if 'task_id' in locals():
            print(f"\n4. Testing GET /a2a/result/{task_id}")
            response = client.get(f'/a2a/result/{task_id}')
            print(f"   Status: {response.status_code}")
            if response.status_code == 200:
                data = response.get_json()
                print(f"   Task Status: {data.get('status')}")
                if data.get('result'):
                    print(f"   Result Status: {data['result'].get('status')}")
    
    print("\n" + "="*60)
    print("All tests completed!")
    print("="*60 + "\n")
