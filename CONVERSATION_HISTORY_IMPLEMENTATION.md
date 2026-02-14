# Conversation History Implementation - v1.0.44

## Overview

Implemented conversation history functionality to track and retrieve all user-assistant messages from A2A_MESSAGES table. This enables users to view complete conversation transcripts for any session.

## Problem Solved

**Issue**: User reported that A2A_TASKS table was getting populated, but A2A_MESSAGES table remained empty. No way to retrieve conversation history.

**Root Cause**:

1. Message persistence was added in v1.0.43 but deployment didn't complete
2. No API endpoint existed to retrieve conversation history from A2A_MESSAGES table

## Solution Implemented (v1.0.44)

### 1. Database Schema (Already Exists)

A2A_MESSAGES table structure:

```sql
CREATE COLUMN TABLE A2A_MESSAGES (
    MESSAGE_ID NVARCHAR(36) PRIMARY KEY,
    SESSION_ID NVARCHAR(36),
    TASK_ID NVARCHAR(36),
    ROLE NVARCHAR(20) NOT NULL,          -- 'user', 'assistant', 'system'
    CONTENT NCLOB,                        -- Message content
    METADATA NCLOB,                       -- JSON metadata
    TIMESTAMP TIMESTAMP,
    CREATED_AT TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX IDX_A2A_MSG_SESSION (SESSION_ID),
    INDEX IDX_A2A_MSG_TASK (TASK_ID),
    INDEX IDX_A2A_MSG_CREATED (CREATED_AT)
);
```

### 2. Backend Implementation

#### A. Message Persistence (earningsai-backend/server.py)

**Location**: `/api/chat/agentic` endpoint (lines ~697-733)

**User Message Persistence**:

```python
# After task creation
user_msg_id = persist_message_to_db(
    session_id=session_id,
    task_id=task['task_id'],
    role='user',
    content=user_input,
    metadata={'capability': capability}
)
```

**Assistant Message Persistence**:

```python
# After task completion
assistant_msg_id = persist_message_to_db(
    session_id=session_id,
    task_id=task['task_id'],
    role='assistant',
    content=result.get('result', ''),
    metadata={'duration_ms': duration_ms, 'capability': capability}
)
```

#### B. Conversation History Retrieval (earningsai-backend/a2a/a2a_server.py)

**Function**: `get_conversation_history(session_id, limit=50)`

```python
def get_conversation_history(session_id, limit=50):
    """
    Retrieve conversation history from A2A_MESSAGES table.

    Args:
        session_id: Session ID to retrieve history for
        limit: Maximum number of messages (default: 50)

    Returns:
        List of message dictionaries, ordered by timestamp (oldest first)
    """
    # Queries A2A_MESSAGES table
    # Returns messages with: message_id, role, content, metadata, timestamp
```

**A2A Protocol Endpoint**: `GET /a2a/conversation/<session_id>`

- Query params: `limit` (default: 50), `format` ('full' or 'compact')
- Returns full conversation history with all messages

**User-Facing API Endpoint**: `GET /api/conversation/history/<session_id>`

- Located in: `earningsai-backend/server.py` (lines ~2439-2504)
- Protected by `@require_auth` decorator
- Query params: `limit` (default: 50), `format` (default: 'compact')
- Returns conversation history in user-friendly format

### 3. API Endpoints

#### Primary Endpoint (User-Facing)

**GET** `/api/conversation/history/<session_id>`

**Query Parameters**:

- `limit`: Maximum messages to return (default: 50)
- `format`: Response format
  - `compact`: Only role, content, timestamp
  - `full`: All fields including message_id, task_id, metadata

**Response Format (Compact)**:

```json
{
  "success": true,
  "session_id": "uuid-here",
  "message_count": 10,
  "messages": [
    {
      "role": "user",
      "content": "What are the earnings trends?",
      "timestamp": "2026-01-09T04:30:00.000Z"
    },
    {
      "role": "assistant",
      "content": "<div>Analysis results...</div>",
      "timestamp": "2026-01-09T04:30:05.000Z"
    }
  ]
}
```

**Response Format (Full)**:

```json
{
  "success": true,
  "session_id": "uuid-here",
  "message_count": 10,
  "messages": [
    {
      "message_id": "msg-uuid",
      "session_id": "session-uuid",
      "task_id": "task-uuid",
      "role": "user",
      "content": "What are the earnings trends?",
      "metadata": { "capability": "vector_search" },
      "timestamp": "2026-01-09T04:30:00.000Z",
      "created_at": "2026-01-09T04:30:00.000Z"
    }
  ]
}
```

#### A2A Protocol Endpoint

**GET** `/a2a/conversation/<session_id>`

Same functionality as user-facing endpoint, but requires A2A authentication.

## Usage Examples

### 1. Retrieve Last 20 Messages (Compact)

```bash
curl -X GET "https://your-backend.cfapps.us10.hana.ondemand.com/api/conversation/history/session-123?limit=20&format=compact" \
  -H "Authorization: Bearer <token>"
```

### 2. Retrieve Full Message History

```bash
curl -X GET "https://your-backend.cfapps.us10.hana.ondemand.com/api/conversation/history/session-123?format=full" \
  -H "Authorization: Bearer <token>"
```

### 3. JavaScript/Frontend Example

```javascript
async function getConversationHistory(sessionId, limit = 50) {
  const response = await fetch(
    `/api/conversation/history/${sessionId}?limit=${limit}&format=compact`,
    {
      headers: {
        Authorization: `Bearer ${token}`,
      },
    }
  );

  const data = await response.json();
  if (data.success) {
    console.log(`Retrieved ${data.message_count} messages`);
    return data.messages;
  }
}
```

## Message Flow

1. **User sends query** → Creates task in A2A_TASKS
2. **User message saved** → Persisted to A2A_MESSAGES with role='user'
3. **Task executes** → Processing happens
4. **Assistant response saved** → Persisted to A2A_MESSAGES with role='assistant'
5. **History retrieval** → Both messages available via `/api/conversation/history/<session_id>`

## Database Queries

### Messages Being Saved

Every chat interaction now creates 2 entries in A2A_MESSAGES:

- 1 user message (role='user', content=query)
- 1 assistant message (role='assistant', content=response)

### Verify Messages in Database

```sql
-- Check message count by session
SELECT SESSION_ID, COUNT(*) as message_count
FROM EARNINGSAI_ECOSYSTEM.A2A_MESSAGES
GROUP BY SESSION_ID;

-- View recent messages
SELECT MESSAGE_ID, ROLE, SUBSTRING(CONTENT, 1, 100) as preview, TIMESTAMP
FROM EARNINGSAI_ECOSYSTEM.A2A_MESSAGES
ORDER BY TIMESTAMP DESC
LIMIT 10;

-- View full conversation for a session
SELECT ROLE, CONTENT, TIMESTAMP
FROM EARNINGSAI_ECOSYSTEM.A2A_MESSAGES
WHERE SESSION_ID = '<session-id>'
ORDER BY TIMESTAMP ASC;
```

## Changes Made

### Files Modified

1. **earningsai-backend/a2a/a2a_server.py**

   - Added `get_conversation_history(session_id, limit=50)` function
   - Added `GET /a2a/conversation/<session_id>` endpoint
   - Updated route registration logging

2. **earningsai-backend/server.py** (v1.0.43 changes carried forward)

   - Message persistence in `/api/chat/agentic`:
     - User message saved after task creation
     - Assistant message saved after task completion
   - Added `GET /api/conversation/history/<session_id>` endpoint

3. **earningsai-backend/version.txt**
   - Updated to 1.0.44

## Testing Plan

### 1. Verify Message Persistence

```bash
# Send a test query
curl -X POST "https://backend.cfapps.us10.hana.ondemand.com/api/chat/agentic" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <token>" \
  -d '{"message": "Test query", "session_id": "test-session-123"}'

# Check database for messages
# Should see 2 new entries in A2A_MESSAGES (user + assistant)
```

### 2. Retrieve Conversation History

```bash
# Get history for test session
curl -X GET "https://backend.cfapps.us10.hana.ondemand.com/api/conversation/history/test-session-123" \
  -H "Authorization: Bearer <token>"

# Expected: 2 messages (user query + assistant response)
```

### 3. Verify Message Content

- User message should contain original query text
- Assistant message should contain HTML-formatted response
- Timestamps should be sequential
- Metadata should include capability and duration_ms

## Benefits

1. **Complete Audit Trail**: Every conversation interaction is logged
2. **Session Continuity**: Can retrieve full conversation context at any time
3. **Analytics**: Can analyze conversation patterns, query types, response times
4. **Debugging**: Easy to trace issues by reviewing exact message exchanges
5. **Future Features**: Foundation for:
   - Context-aware responses (using conversation history)
   - Conversation summarization
   - User behavior analysis
   - Multi-turn dialogue improvements

## Next Steps (Future Enhancements)

1. **Context-Aware Chat**: Use conversation history to provide context-aware responses
2. **Session Management UI**: Show conversation history in chat interface
3. **Export Functionality**: Export conversation transcripts
4. **Search/Filter**: Search within conversation history
5. **Analytics Dashboard**: Visualize conversation patterns

## Deployment

**Version**: 1.0.44
**Deployment Method**: Backend-only (`cf push earningsai-backend`)
**Date**: January 9, 2026
**Status**: Deploying

### Why Backend-Only Deployment?

- Avoids XSUAA authentication issues (learned from v1.0.41 incident)
- Faster deployment (no full MTA rebuild)
- Code-only changes don't require service reconfiguration

## API Documentation

### Endpoint: GET /api/conversation/history/<session_id>

**Description**: Retrieve conversation history for a session

**Authentication**: Required (Bearer token)

**Path Parameters**:

- `session_id` (required): Session identifier

**Query Parameters**:

- `limit` (optional): Max messages to return (default: 50)
- `format` (optional): Response format - 'compact' or 'full' (default: 'compact')

**Success Response (200)**:

```json
{
    "success": true,
    "session_id": "string",
    "message_count": number,
    "messages": [
        {
            "role": "user|assistant|system",
            "content": "string",
            "timestamp": "ISO8601"
        }
    ]
}
```

**Error Response (500)**:

```json
{
  "error": "string",
  "message": "string"
}
```

## Related Tables

### A2A_TASKS

- Stores task-level information (capability, status, duration)
- INPUT_PARAMS column stores user query
- OUTPUT_RESULT column stores agent response
- One entry per chat query

### A2A_MESSAGES

- Stores conversational messages
- Multiple entries per task (user query + assistant response)
- Enables conversation history retrieval
- Better suited for chat UI display

## Key Differences: TASK vs MESSAGE

| Aspect                | A2A_TASKS                    | A2A_MESSAGES                  |
| --------------------- | ---------------------------- | ----------------------------- |
| **Purpose**           | Task execution tracking      | Conversational messages       |
| **Entries per Query** | 1 task                       | 2 messages (user + assistant) |
| **Content**           | INPUT_PARAMS, OUTPUT_RESULT  | Individual messages           |
| **Best For**          | Execution metrics, debugging | Chat history, UI display      |
| **Relationship**      | Parent                       | Child (linked via TASK_ID)    |

## Performance Notes

- Conversation history queries are indexed by SESSION_ID
- Limit parameter prevents large result sets
- Messages ordered by TIMESTAMP for chronological display
- Compact format reduces response size for UI

---

**Implementation Complete**: v1.0.44 includes both message persistence and conversation history retrieval. Once deployed, all chat interactions will be fully trackable and retrievable.
