"""
A2A Server

Handles incoming A2A protocol requests from external agents.
Routes requests to appropriate internal agents based on capability.
"""

import json
import uuid
import time
from datetime import datetime
from flask import Blueprint, request, jsonify, current_app

# Try to import dependencies with fallbacks
try:
    from logger_setup import get_logger
    logger = get_logger()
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

try:
    from a2a.capability_router import CapabilityRouter
    _capability_router = CapabilityRouter()
    logger.info("CapabilityRouter initialized successfully")
except ImportError as e:
    logger.error(f"Failed to import CapabilityRouter: {e}")
    _capability_router = None

# Create Blueprint for A2A server endpoints
a2a_bp = Blueprint('a2a_server', __name__, url_prefix='/a2a')

# Task storage (in-memory for backward compatibility, also persisted to database)
_tasks = {}


# Database Persistence Functions (A2A Protocol Compliance)

def get_db_connection():
    """
    Get HANA database connection for A2A operations.

    Uses destination-based connection (db_connection.py) which has DBADMIN privileges.
    This fixes Error 258 "insufficient privilege" when writing to A2A tables.
    """
    try:
        # Use destination-based connection for full DBADMIN privileges
        from db_connection import get_db_connection as get_dest_connection
        conn = get_dest_connection()

        if conn:
            logger.info(
                "✓ Using destination-based DB connection for A2A (DBADMIN privileges)")
            return conn
        else:
            logger.error("✗ Failed to get destination-based DB connection")
            return None

    except Exception as e:
        logger.error(f"✗ Error getting DB connection for A2A: {e}")
        return None


def persist_task_to_db(task):
    """
    Persist task to A2A_TASKS table per A2A protocol requirements.

    Args:
        task: Task dictionary

    Returns:
        bool: Success status
    """
    conn = get_db_connection()
    if not conn:
        logger.warning("No database connection - task not persisted")
        return False

    try:
        cursor = conn.cursor()
        cursor.execute("SET SCHEMA EARNINGSAI_ECOSYSTEM")

        # Insert task
        cursor.execute("""
            INSERT INTO A2A_TASKS (
                TASK_ID, SESSION_ID, AGENT_ID, CAPABILITY,
                INPUT_PARAMS, STATUS, CREATED_AT, METADATA
            ) VALUES (?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP, ?)
        """, (
            task['task_id'],
            task.get('session_id', 'default'),
            'earningsai-agent',
            task['capability'],
            json.dumps(task['parameters']),
            task['status'],
            json.dumps(task.get('user_info', {}))
        ))

        conn.commit()
        cursor.close()
        logger.info(f"✓ Task {task['task_id']} persisted to database")
        return True

    except Exception as e:
        logger.error(f"Failed to persist task to database: {e}")
        return False


def update_task_in_db(task_id, status, result=None, error=None, duration_ms=None):
    """
    Update task in A2A_TASKS table per A2A protocol requirements.

    Args:
        task_id: Task ID
        status: New status
        result: Result data (optional)
        error: Error message (optional)
        duration_ms: Execution duration (optional)

    Returns:
        bool: Success status
    """
    conn = get_db_connection()
    if not conn:
        return False

    try:
        cursor = conn.cursor()
        cursor.execute("SET SCHEMA EARNINGSAI_ECOSYSTEM")

        # Build update query
        update_fields = ["STATUS = ?", "UPDATED_AT = CURRENT_TIMESTAMP"]
        values = [status]

        if status == 'in_progress' and duration_ms is None:
            update_fields.append("STARTED_AT = CURRENT_TIMESTAMP")

        if status in ['completed', 'failed']:
            update_fields.append("COMPLETED_AT = CURRENT_TIMESTAMP")

        if result is not None:
            update_fields.append("OUTPUT_RESULT = ?")
            values.append(json.dumps(result))

        if error is not None:
            update_fields.append("ERROR_MESSAGE = ?")
            values.append(str(error))

        if duration_ms is not None:
            update_fields.append("DURATION_MS = ?")
            values.append(duration_ms)

        values.append(task_id)

        cursor.execute(f"""
            UPDATE A2A_TASKS
            SET {', '.join(update_fields)}
            WHERE TASK_ID = ?
        """, values)

        conn.commit()
        cursor.close()
        logger.info(f"✓ Task {task_id} updated in database: {status}")
        return True

    except Exception as e:
        logger.error(f"Failed to update task in database: {e}")
        return False


def persist_message_to_db(session_id, task_id, role, content, metadata=None):
    """
    Persist message to A2A_MESSAGES table per A2A protocol requirements.

    Args:
        session_id: Session ID
        task_id: Associated task ID
        role: Message role (user/assistant/system)
        content: Message content
        metadata: Additional metadata (optional)

    Returns:
        str: Message ID or None on failure
    """
    conn = get_db_connection()
    if not conn:
        return None

    try:
        cursor = conn.cursor()
        cursor.execute("SET SCHEMA EARNINGSAI_ECOSYSTEM")

        message_id = str(uuid.uuid4())

        cursor.execute("""
            INSERT INTO A2A_MESSAGES (
                MESSAGE_ID, SESSION_ID, TASK_ID, ROLE,
                CONTENT, METADATA, TIMESTAMP, CREATED_AT
            ) VALUES (?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
        """, (
            message_id,
            session_id,
            task_id,
            role,
            content,
            json.dumps(metadata) if metadata else None
        ))

        conn.commit()
        cursor.close()
        logger.info(f"✓ Message {message_id} persisted to database")
        return message_id

    except Exception as e:
        logger.error(f"Failed to persist message to database: {e}")
        return None


def get_conversation_history(session_id, limit=50):
    """
    Retrieve conversation history from A2A_MESSAGES table.

    Args:
        session_id: Session ID to retrieve history for
        limit: Maximum number of messages to retrieve (default: 50)

    Returns:
        list: List of message dictionaries, ordered by timestamp (oldest first)
              Each message contains: message_id, role, content, metadata, timestamp
    """
    conn = get_db_connection()
    if not conn:
        logger.warning("No database connection - cannot retrieve history")
        return []

    try:
        cursor = conn.cursor()
        cursor.execute("SET SCHEMA EARNINGSAI_ECOSYSTEM")

        # Retrieve messages for this session, ordered by timestamp
        cursor.execute("""
            SELECT 
                MESSAGE_ID,
                SESSION_ID,
                TASK_ID,
                ROLE,
                CONTENT,
                METADATA,
                TIMESTAMP,
                CREATED_AT
            FROM A2A_MESSAGES
            WHERE SESSION_ID = ?
            ORDER BY TIMESTAMP ASC
            LIMIT ?
        """, (session_id, limit))

        rows = cursor.fetchall()
        cursor.close()

        # Convert to list of dictionaries
        messages = []
        for row in rows:
            message = {
                'message_id': row[0],
                'session_id': row[1],
                'task_id': row[2],
                'role': row[3],
                'content': row[4],
                'metadata': json.loads(row[5]) if row[5] else {},
                'timestamp': row[6].isoformat() if row[6] else None,
                'created_at': row[7].isoformat() if row[7] else None
            }
            messages.append(message)

        logger.info(
            f"✓ Retrieved {len(messages)} messages for session {session_id}")
        return messages

    except Exception as e:
        logger.error(f"Failed to retrieve conversation history: {e}")
        import traceback
        traceback.print_exc()
        return []


def generate_task_id():
    """Generate unique task ID."""
    return str(uuid.uuid4())


def create_task(capability, parameters, session_id='default', user_info=None):
    """
    Create a new task for processing.
    NOW PERSISTS TO DATABASE per A2A protocol requirements.

    Args:
        capability: Capability name to execute
        parameters: Parameters for the capability
        session_id: Session ID (default: 'default')
        user_info: User information (optional, will call get_current_user_info() if not provided)

    Returns:
        dict: Task information
    """
    task_id = generate_task_id()

    # Use provided user_info or try to get it from request context
    if user_info is None:
        try:
            user_info = get_current_user_info()
        except:
            user_info = None

    task = {
        'task_id': task_id,
        'session_id': session_id,
        'capability': capability,
        'parameters': parameters,
        'status': 'pending',
        'created_at': datetime.utcnow().isoformat(),
        'updated_at': datetime.utcnow().isoformat(),
        'result': None,
        'error': None,
        'user_info': user_info
    }

    # Store in memory (for backward compatibility)
    _tasks[task_id] = task

    # Persist to database (A2A protocol requirement)
    persist_task_to_db(task)

    logger.info(f"Task created: {task_id} for capability: {capability}")
    return task


def update_task_status(task_id, status, result=None, error=None, duration_ms=None):
    """
    Update task status.
    NOW PERSISTS TO DATABASE per A2A protocol requirements.

    Args:
        task_id: Task ID
        status: New status (pending, processing, completed, failed)
        result: Result data (optional)
        error: Error information (optional)
        duration_ms: Execution duration in milliseconds (optional)
    """
    # Update in-memory (for backward compatibility)
    if task_id in _tasks:
        _tasks[task_id]['status'] = status
        _tasks[task_id]['updated_at'] = datetime.utcnow().isoformat()
        if result is not None:
            _tasks[task_id]['result'] = result
        if error is not None:
            _tasks[task_id]['error'] = error

    # Update in database (A2A protocol requirement)
    update_task_in_db(task_id, status, result, error, duration_ms)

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
        session_id = data.get('session_id', 'default')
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

        # Create task (now persists to DB)
        task = create_task(capability, parameters, session_id)

        # Persist request message to DB (A2A protocol requirement)
        persist_message_to_db(
            session_id=session_id,
            task_id=task['task_id'],
            role='user',
            content=json.dumps(
                {'capability': capability, 'parameters': parameters}),
            metadata={'async': async_mode}
        )

        # Execute based on mode
        if async_mode:
            # Async mode: return task ID immediately
            # TODO: Queue task for background processing
            logger.info(
                f"Async execution requested for task: {task['task_id']}")
            return jsonify({
                'task_id': task['task_id'],
                'status': 'pending',
                'message': 'Task queued for processing',
                'status_url': f"/a2a/status/{task['task_id']}",
                'result_url': f"/a2a/result/{task['task_id']}"
            }), 202

        else:
            # Sync mode: execute immediately and return result with timing
            logger.info(
                f"Sync execution requested for task: {task['task_id']}")

            # Track execution time
            start_time = time.time()

            # Route to appropriate handler
            result = route_to_capability(capability, parameters)

            # Calculate duration
            duration_ms = int((time.time() - start_time) * 1000)

            # Update task (now persists to DB with duration)
            update_task_status(task['task_id'], 'completed',
                               result=result, duration_ms=duration_ms)

            # Persist response message to DB (A2A protocol requirement)
            persist_message_to_db(
                session_id=session_id,
                task_id=task['task_id'],
                role='assistant',
                content=json.dumps(result),
                metadata={'duration_ms': duration_ms}
            )

            return jsonify({
                'task_id': task['task_id'],
                'status': 'completed',
                'result': result,
                'execution_time_ms': duration_ms
            }), 200

    except Exception as e:
        logger.error(f"Error executing capability: {e}", exc_info=True)
        # Update task status to failed if task was created
        if 'task' in locals():
            update_task_status(task['task_id'], 'failed', error=str(e))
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


@a2a_bp.route('/conversation/<session_id>', methods=['GET'])
@require_a2a_auth('earningsai.read')
def get_conversation_history_endpoint(session_id):
    """
    GET /a2a/conversation/<session_id> - Get conversation history for a session

    Query parameters:
    - limit: Maximum number of messages to return (default: 50)
    - format: 'full' or 'compact' (default: 'full')
            - full: includes all message metadata
            - compact: only role and content

    Returns:
    {
        "session_id": "uuid",
        "message_count": 10,
        "messages": [
            {
                "message_id": "uuid",
                "role": "user",
                "content": "...",
                "timestamp": "...",
                "metadata": {...}
            },
            ...
        ]
    }
    """
    try:
        # Get query parameters
        limit = int(request.args.get('limit', 50))
        format_type = request.args.get('format', 'full')

        # Retrieve conversation history
        messages = get_conversation_history(session_id, limit=limit)

        # Format messages based on requested format
        if format_type == 'compact':
            # Compact format: only role and content
            formatted_messages = [
                {
                    'role': msg['role'],
                    'content': msg['content'],
                    'timestamp': msg['timestamp']
                }
                for msg in messages
            ]
        else:
            # Full format: all fields
            formatted_messages = messages

        return jsonify({
            'success': True,
            'session_id': session_id,
            'message_count': len(formatted_messages),
            'messages': formatted_messages
        }), 200

    except Exception as e:
        logger.error(
            f"Error retrieving conversation history: {e}", exc_info=True)
        return jsonify({
            'error': 'Server error',
            'message': str(e)
        }), 500


def route_to_capability(capability, parameters):
    """
    Route A2A request to appropriate internal capability handler.

    This is the integration point between A2A protocol and internal agents.
    NOW USES CapabilityRouter for real agent integration.

    Args:
        capability: Capability name
        parameters: Parameters for the capability

    Returns:
        dict: Result from capability execution
    """
    logger.info(f"Routing to capability: {capability}")

    try:
        # Use CapabilityRouter for real agent integration
        if _capability_router:
            result = _capability_router.route_capability(
                capability, parameters)
            return result
        else:
            logger.error("CapabilityRouter not available")
            return {
                'status': 'error',
                'error': 'CapabilityRouter not initialized',
                'message': 'Internal routing system unavailable'
            }

    except Exception as e:
        logger.error(f"Error in route_to_capability: {e}", exc_info=True)
        return {
            'status': 'error',
            'error': str(e),
            'message': f"Failed to execute capability: {capability}"
        }


def register_a2a_routes(app):
    """
    Register the A2A server blueprint with the Flask app.

    Args:
        app: Flask application instance
    """
    # Store HANA connection in app config for database persistence
    if hasattr(app, 'HANA_CONN'):
        app.config['HANA_CONN'] = app.HANA_CONN
        logger.info(
            "✓ HANA connection stored in app config for A2A persistence")

    app.register_blueprint(a2a_bp)
    logger.info("A2A server routes registered successfully")
    logger.info("Available A2A server endpoints:")
    logger.info("  POST /a2a/execute - Execute capability (with DB persistence)")
    logger.info("  GET /a2a/status/<task_id> - Get task status")
    logger.info("  GET /a2a/result/<task_id> - Get task result")
    logger.info(
        "  GET /a2a/conversation/<session_id> - Get conversation history")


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
            print(
                f"   Results: {len(data.get('result', {}).get('results', []))} items")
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
