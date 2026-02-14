# A2A Database Persistence Implementation

## Status: IN PROGRESS - Phase 1 Complete

## Overview

Implementing database persistence for A2A protocol messages and tasks to comply with A2A protocol requirements.

## Phase 1: Database Setup ✅ COMPLETE

- [x] Created SQL schema for A2A_MESSAGES and A2A_TASKS tables
- [x] Added `initialize_a2a_tables()` function to table_initializer.py
- [x] Integrated table initialization into server.py startup sequence
- [x] Tables will be created automatically on next deployment

## Phase 2: A2A Server Database Integration (CURRENT)

### Required Changes to a2a_server.py

#### 1. Add Database Helper Functions

```python
def get_db_connection():
    """Get HANA database connection from Flask app context"""
    try:
        from flask import current_app
        return current_app.config.get('HANA_CONN')
    except:
        return None

def persist_task_to_db(task):
    """
    Persist task to A2A_TASKS table.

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
            'earningsai-agent',  # From agent_card.json
            task['capability'],
            json.dumps(task['parameters']),
            task['status'],
            json.dumps(task.get('user_info', {}))
        ))

        conn.commit()
        cursor.close()
        logger.info(f"Task {task['task_id']} persisted to database")
        return True

    except Exception as e:
        logger.error(f"Failed to persist task to database: {e}")
        return False

def update_task_in_db(task_id, status, result=None, error=None, duration_ms=None):
    """
    Update task in A2A_TASKS table.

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
        logger.info(f"Task {task_id} updated in database: {status}")
        return True

    except Exception as e:
        logger.error(f"Failed to update task in database: {e}")
        return False

def persist_message_to_db(session_id, task_id, role, content, metadata=None):
    """
    Persist message to A2A_MESSAGES table.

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
        logger.info(f"Message {message_id} persisted to database")
        return message_id

    except Exception as e:
        logger.error(f"Failed to persist message to database: {e}")
        return None
```

#### 2. Update create_task() Function

```python
def create_task(capability, parameters, session_id='default'):
    """
    Create a new task for processing.
    NOW PERSISTS TO DATABASE per A2A protocol requirements.
    """
    task_id = generate_task_id()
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
        'user_info': get_current_user_info()
    }

    # Store in memory (for backward compatibility)
    _tasks[task_id] = task

    # Persist to database (A2A protocol requirement)
    persist_task_to_db(task)

    logger.info(f"Task created: {task_id} for capability: {capability}")
    return task
```

#### 3. Update update_task_status() Function

```python
def update_task_status(task_id, status, result=None, error=None, duration_ms=None):
    """
    Update task status.
    NOW PERSISTS TO DATABASE per A2A protocol requirements.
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
```

#### 4. Update execute_capability() Endpoint

Add message persistence and duration tracking:

```python
@a2a_bp.route('/execute', methods=['POST'])
@require_a2a_auth('earningsai.write')
def execute_capability():
    try:
        data = request.get_json()

        # ... existing validation ...

        capability = data.get('capability')
        parameters = data.get('parameters', {})
        session_id = data.get('session_id', 'default')
        async_mode = data.get('async', False)

        # Create task (now persists to DB)
        task = create_task(capability, parameters, session_id)

        # Persist request message
        persist_message_to_db(
            session_id=session_id,
            task_id=task['task_id'],
            role='user',
            content=json.dumps({'capability': capability, 'parameters': parameters}),
            metadata={'async': async_mode}
        )

        if async_mode:
            # Async mode
            return jsonify({
                'task_id': task['task_id'],
                'status': 'pending',
                'message': 'Task queued for processing'
            }), 202
        else:
            # Sync mode - track execution time
            start_time = time.time()

            # Route to capability
            result = route_to_capability(capability, parameters)

            # Calculate duration
            duration_ms = int((time.time() - start_time) * 1000)

            # Update task (now persists to DB)
            update_task_status(task['task_id'], 'completed', result=result, duration_ms=duration_ms)

            # Persist response message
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
        return jsonify({'error': 'Execution error', 'message': str(e)}), 500
```

#### 5. Update register_a2a_routes() Function

Pass HANA connection to Flask app config:

```python
def register_a2a_routes(app):
    """
    Register the A2A server blueprint with the Flask app.
    """
    # Store HANA connection in app config for database persistence
    if hasattr(app, 'HANA_CONN'):
        app.config['HANA_CONN'] = app.HANA_CONN

    app.register_blueprint(a2a_bp)
    logger.info("A2A server routes registered successfully")
```

## Phase 3: Metrics Endpoints (TODO)

### Create /api/agent-health/metrics Endpoint

Returns real metrics from A2A_TASKS table:

- Total tasks executed
- Tasks by capability
- Success/failure rates
- Average execution time
- Recent task history

### Create /api/dashboard/stats Endpoint

Returns dashboard statistics from A2A_TASKS and other tables:

- Active sessions
- Total documents processed
- Agent utilization
- System health indicators

## Phase 4: UI Integration (TODO)

### Update AgentHealth.controller.js

- Remove dummy data
- Fetch real capabilities from agent_card.json via new endpoint
- Display real metrics from /api/agent-health/metrics

### Update App.controller.js

- Remove dummy dashboard data
- Fetch real stats from /api/dashboard/stats
- Update charts and counters with real data

## Benefits of Database Persistence

1. **A2A Protocol Compliance**: Meets protocol requirement for message/task persistence
2. **Audit Trail**: Complete history of all agent interactions
3. **System Resilience**: Tasks survive server restarts
4. **Analytics**: Enable performance analysis and optimization
5. **Debugging**: Detailed logs for troubleshooting
6. **Metrics**: Real-time dashboard with actual system metrics

## Next Steps

1. Implement database persistence functions in a2a_server.py
2. Update create_task() and update_task_status() to use database
3. Add message persistence to execute_capability() endpoint
4. Create metrics endpoints in server.py
5. Update UI controllers to fetch real data
6. Test thoroughly
7. Deploy v1.0.29
