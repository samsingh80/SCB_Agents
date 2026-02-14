# SAP Joule Integration Guide

## Overview

This guide explains how to integrate SAP Joule with the EarningsAI Platform Flask API. When users prompt SAP Joule with questions, Joule can call this Flask API to retrieve answers from your document embeddings and AI agents.

## API Endpoint for Joule

### Primary Chat Endpoint

**Endpoint**: `POST /api/chat/agentic`

**Base URL**: `https://your-cf-app-url/api/chat/agentic`

**Authentication**: Bearer Token (XSUAA JWT)

### Request Structure

```json
{
  "message": "What was Salesforce's Q1 2025 revenue?",
  "session_id": "optional-session-uuid"
}
```

### Request Parameters

| Parameter    | Type   | Required    | Description                                                     |
| ------------ | ------ | ----------- | --------------------------------------------------------------- |
| `message`    | string | ✅ Yes      | User's question/query                                           |
| `session_id` | string | ⚠️ Optional | Session identifier for context (generates UUID if not provided) |

### Response Structure

```json
{
  "result": "HTML-formatted answer with styling",
  "metadata": {
    "agent": "Document Processing Agent",
    "capability": "vector_search",
    "task_id": "uuid",
    "processing_time_ms": 1234,
    "agents_used": ["Document Processing Agent"],
    "protocol": "A2A"
  }
}
```

### Response Fields

| Field                         | Type    | Description                                                                |
| ----------------------------- | ------- | -------------------------------------------------------------------------- |
| `result`                      | string  | HTML-formatted answer (can be rendered directly or stripped to plain text) |
| `metadata.agent`              | string  | Primary agent that handled the request                                     |
| `metadata.capability`         | string  | A2A capability used (`vector_search`, `excel_analysis`, etc.)              |
| `metadata.task_id`            | string  | Unique task ID for tracking                                                |
| `metadata.processing_time_ms` | integer | Time taken to process request                                              |
| `metadata.protocol`           | string  | Always "A2A" (Agent-to-Agent Protocol)                                     |

## Authentication

### Getting Bearer Token

The API requires XSUAA authentication. Joule needs to obtain a Bearer token from your XSUAA service:

**Token Endpoint**: `https://development-40qq74qu.authentication.us10.hana.ondemand.com/oauth/token`

**Client Credentials**:

- Located in VCAP_SERVICES under `xsuaa` service
- Use `grant_type=client_credentials`
- Scope: `openid`

**Example Token Request**:

```bash
curl -X POST \
  'https://development-40qq74qu.authentication.us10.hana.ondemand.com/oauth/token' \
  -H 'Content-Type: application/x-www-form-urlencoded' \
  -d 'grant_type=client_credentials&client_id=YOUR_CLIENT_ID&client_secret=YOUR_CLIENT_SECRET'
```

**Use Token in API Calls**:

```bash
curl -X POST \
  'https://your-cf-app-url/api/chat/agentic' \
  -H 'Authorization: Bearer YOUR_JWT_TOKEN' \
  -H 'Content-Type: application/json' \
  -d '{"message": "What was Salesforce Q1 2025 revenue?"}'
```

## Capability Routing

The API automatically routes queries to the appropriate capability based on keywords:

### Capability Types

| Capability             | Keywords                             | Description                              |
| ---------------------- | ------------------------------------ | ---------------------------------------- |
| `vector_search`        | (default)                            | General document search using embeddings |
| `excel_analysis`       | excel, spreadsheet, xlsx, csv, table | Excel/spreadsheet analysis               |
| `dublin_core_metadata` | metadata, dublin core, document info | Document metadata retrieval              |
| `document_processing`  | upload, process document             | Document upload/processing               |

**Example Routing**:

- "What was Q1 revenue?" → `vector_search`
- "Show me the excel data for revenue" → `excel_analysis`
- "Get metadata for document" → `dublin_core_metadata`

## Example Integration

### Python Example (for Joule Skills)

```python
import requests
import json

class EarningsAIJouleSkill:
    def __init__(self, api_base_url, oauth_token_url, client_id, client_secret):
        self.api_base_url = api_base_url
        self.oauth_token_url = oauth_token_url
        self.client_id = client_id
        self.client_secret = client_secret
        self.token = None

    def get_token(self):
        """Get OAuth token from XSUAA"""
        response = requests.post(
            self.oauth_token_url,
            data={
                'grant_type': 'client_credentials',
                'client_id': self.client_id,
                'client_secret': self.client_secret
            },
            headers={'Content-Type': 'application/x-www-form-urlencoded'}
        )
        response.raise_for_status()
        self.token = response.json()['access_token']
        return self.token

    def query(self, user_question, session_id=None):
        """
        Query EarningsAI Platform from Joule

        Args:
            user_question: User's question from Joule
            session_id: Optional session ID for context

        Returns:
            Answer from EarningsAI Platform
        """
        # Get fresh token if needed
        if not self.token:
            self.get_token()

        # Call API
        response = requests.post(
            f"{self.api_base_url}/api/chat/agentic",
            headers={
                'Authorization': f'Bearer {self.token}',
                'Content-Type': 'application/json'
            },
            json={
                'message': user_question,
                'session_id': session_id or 'joule-session'
            },
            timeout=120
        )

        # Handle token expiration
        if response.status_code == 401:
            # Token expired, refresh and retry
            self.get_token()
            response = requests.post(
                f"{self.api_base_url}/api/chat/agentic",
                headers={
                    'Authorization': f'Bearer {self.token}',
                    'Content-Type': 'application/json'
                },
                json={
                    'message': user_question,
                    'session_id': session_id or 'joule-session'
                },
                timeout=120
            )

        response.raise_for_status()
        data = response.json()

        # Extract plain text from HTML result (Joule may not support HTML)
        from bs4 import BeautifulSoup
        html_result = data.get('result', '')
        plain_text = BeautifulSoup(html_result, 'html.parser').get_text()

        return {
            'answer': plain_text,
            'metadata': data.get('metadata', {})
        }

# Usage in Joule Skill
skill = EarningsAIJouleSkill(
    api_base_url='https://your-cf-app-url',
    oauth_token_url='https://development-40qq74qu.authentication.us10.hana.ondemand.com/oauth/token',
    client_id='your-client-id',
    client_secret='your-client-secret'
)

# When user asks Joule a question
user_question = "What was Salesforce's Q1 2025 revenue?"
result = skill.query(user_question)
print(result['answer'])
```

### cURL Example

```bash
# Step 1: Get token
TOKEN=$(curl -X POST \
  'https://development-40qq74qu.authentication.us10.hana.ondemand.com/oauth/token' \
  -H 'Content-Type: application/x-www-form-urlencoded' \
  -d 'grant_type=client_credentials&client_id=YOUR_CLIENT_ID&client_secret=YOUR_CLIENT_SECRET' \
  | jq -r '.access_token')

# Step 2: Call API
curl -X POST \
  'https://your-cf-app-url/api/chat/agentic' \
  -H "Authorization: Bearer $TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{
    "message": "What was Salesforce Q1 2025 revenue?",
    "session_id": "joule-session-123"
  }'
```

## Response Handling

### Success Response (200 OK)

```json
{
  "result": "<div>Salesforce Q1 2025 revenue was $9.13 billion...</div>",
  "metadata": {
    "agent": "Document Processing Agent",
    "capability": "vector_search",
    "task_id": "abc-123-def",
    "processing_time_ms": 1234,
    "agents_used": ["Document Processing Agent"],
    "protocol": "A2A"
  }
}
```

**For Joule**: Strip HTML tags from `result` to get plain text:

```python
from bs4 import BeautifulSoup
plain_text = BeautifulSoup(html_result, 'html.parser').get_text()
```

### Error Response (4xx/5xx)

```json
{
  "error": "Error processing query: ...",
  "metadata": {
    "error": "Detailed error message"
  }
}
```

## Alternative Endpoints

### 1. Direct Chat (No A2A Protocol)

**Endpoint**: `POST /api/chat`

**Use Case**: Simpler endpoint without A2A task tracking

**Request**:

```json
{
  "message": "What was Q1 revenue?"
}
```

**Response**:

```json
{
  "result": "Plain text answer without HTML formatting"
}
```

### 2. A2A Protocol Direct Execution

**Endpoint**: `POST /a2a/execute`

**Use Case**: Direct A2A protocol execution with specific capability

**Request**:

```json
{
  "capability": "vector_search",
  "parameters": {
    "query": "What was Q1 revenue?",
    "session_id": "joule-session"
  }
}
```

## Vector Search Capabilities

The API has access to multiple vector stores:

### AI Core Vector Stores (3072-dim embeddings)

- **Transcripts**: Earnings call transcripts
- **Non-Transcripts**: PDFs, financial documents
- **Excel**: Spreadsheet data

### Ollama Vector Stores (768-dim embeddings)

- **Transcripts**: Local AI processing
- **Non-Transcripts**: Local AI processing
- **Excel**: Local AI processing

The API automatically selects the appropriate vector store based on:

1. Query type
2. Document type in question
3. Embedding availability

## Session Management

### Session Context

Sessions maintain context across multiple queries:

```python
# First query - creates session
response1 = query("Upload Q1 earnings report", session_id="session-123")

# Second query - uses same session context
response2 = query("What was the revenue?", session_id="session-123")
# Response will reference the Q1 report from previous query
```

### Session Best Practices

1. **Persist Session ID**: Joule should maintain session ID across conversation
2. **Session Expiry**: Sessions expire after inactivity (backend clears old sessions)
3. **New Topic**: Start new session ID when user changes topic

## Error Handling

### Common Errors

| Status Code | Error Type         | Joule Should                               |
| ----------- | ------------------ | ------------------------------------------ |
| 400         | Missing message    | Show "Please provide a question"           |
| 401         | Invalid token      | Refresh token and retry                    |
| 403         | Permission denied  | Show "Access denied"                       |
| 404         | Endpoint not found | Check URL configuration                    |
| 500         | Internal error     | Show "Service temporarily unavailable"     |
| 504         | Gateway timeout    | Show "Request timed out, please try again" |

### Retry Logic

```python
def query_with_retry(message, max_retries=2):
    for attempt in range(max_retries + 1):
        try:
            response = skill.query(message)
            return response
        except requests.exceptions.Timeout:
            if attempt < max_retries:
                time.sleep(2 ** attempt)  # Exponential backoff
                continue
            else:
                return {"error": "Service timed out after multiple retries"}
        except requests.exceptions.HTTPError as e:
            if e.response.status_code == 401 and attempt < max_retries:
                # Token expired, refresh and retry
                skill.get_token()
                continue
            else:
                raise
```

## Performance Considerations

### Response Times

- **Vector Search**: 1-3 seconds
- **Excel Analysis**: 2-5 seconds
- **Document Upload**: 5-10 seconds (with GateKeeper validation)

### Timeouts

- Set Joule timeout to **120 seconds** for API calls
- Backend timeout: 600 seconds (10 minutes)
- Document processing may take longer for large files

### Rate Limiting

- **Upload Limit**: 500 files per hour per IP
- **Query Limit**: No explicit limit (handled by workers)
- With v1.0.144: 8 concurrent requests supported

## Monitoring

### Check API Health

```bash
curl https://your-cf-app-url/api/health_check
```

**Response**:

```json
{
  "status": "Server is running",
  "aic_credentials_loaded": true,
  "hana_connected": true
}
```

### Check Agent Status

```bash
curl -H "Authorization: Bearer $TOKEN" \
  https://your-cf-app-url/api/agents/list
```

## Complete Joule Integration Example

### Joule Skill Configuration

```yaml
name: earnings-ai-skill
description: Query earnings reports and financial documents
version: 1.0.0

api:
  base_url: https://your-cf-app-url
  auth:
    type: oauth2
    token_url: https://development-40qq74qu.authentication.us10.hana.ondemand.com/oauth/token
    client_id: ${CLIENT_ID}
    client_secret: ${CLIENT_SECRET}
    grant_type: client_credentials

endpoints:
  - name: query_earnings
    path: /api/chat/agentic
    method: POST
    headers:
      Content-Type: application/json
    body:
      message: ${user_input}
      session_id: ${session_id}
    timeout: 120s
```

### Joule Prompt Template

```
When user asks about financial documents or earnings:
1. Extract the query from user's question
2. Call earnings-ai-skill.query_earnings with:
   - message: user's question
   - session_id: current conversation ID
3. Parse the response and present to user
4. If HTML formatting in result, strip to plain text
5. If error, show user-friendly message
```

## SAP Joule Specific Considerations

### 1. HTML to Plain Text Conversion

Joule may not support HTML rendering. Strip HTML from response:

```python
from bs4 import BeautifulSoup

def format_for_joule(api_response):
    html_result = api_response.get('result', '')

    # Strip HTML tags
    soup = BeautifulSoup(html_result, 'html.parser')
    plain_text = soup.get_text()

    # Remove extra whitespace
    plain_text = ' '.join(plain_text.split())

    return plain_text
```

### 2. Session Context Management

```python
# Joule should maintain session across conversation
current_session = None

def handle_joule_query(user_input):
    global current_session

    # Create new session for new topics
    if is_new_topic(user_input):
        current_session = str(uuid.uuid4())

    # Query with session context
    response = skill.query(user_input, session_id=current_session)
    return response
```

### 3. Error Message Translation

```python
def translate_error_for_joule(error_response):
    """Convert technical errors to user-friendly Joule messages"""
    error_map = {
        'rate_limit': "I'm processing many requests right now. Please try again in a moment.",
        'database': "I'm having trouble accessing the document database. Please try again.",
        'timeout': "The query is taking longer than expected. Please try again.",
        'internal': "I encountered an issue processing your request. Please rephrase your question."
    }

    error_type = error_response.get('error_type', 'internal')
    return error_map.get(error_type, "I couldn't process your request. Please try again.")
```

## Advanced Features

### 1. Document Upload via Joule

If Joule can handle file uploads, use the upload API:

**Endpoint**: `POST /api/upload`

**Request**: Multipart form data

```
file: [binary file content]
storage_type: "create_embeddings" | "session_only"
session_id: "optional-uuid"
```

### 2. Real-Time Progress (SSE)

For long-running operations, Joule can subscribe to progress updates:

**Endpoint**: `GET /api/progress/<stream_id>`

**Response**: Server-Sent Events stream

```
data: {"type": "agent_activity", "agent": "GateKeeper", "status": "started"}
data: {"type": "stage_progress", "stage": "validation", "progress": 50}
data: {"type": "agent_activity", "agent": "GateKeeper", "status": "completed"}
```

### 3. Conversation History

Retrieve past conversation:

**Endpoint**: `GET /api/conversation/history/<session_id>`

**Response**:

```json
{
  "success": true,
  "session_id": "session-123",
  "message_count": 10,
  "messages": [
    {
      "role": "user",
      "content": "What was Q1 revenue?",
      "timestamp": "2026-01-28T10:00:00Z"
    },
    {
      "role": "assistant",
      "content": "Q1 revenue was $9.13 billion...",
      "timestamp": "2026-01-28T10:00:03Z"
    }
  ]
}
```

## Testing

### Test from Joule Development Environment

```python
# Test query
test_query = "What was Salesforce's Q1 2025 revenue from AI Cloud?"

skill = EarningsAIJouleSkill(
    api_base_url='https://your-cf-app-url',
    oauth_token_url='https://development-40qq74qu.authentication.us10.hana.ondemand.com/oauth/token',
    client_id='your-client-id',
    client_secret='your-client-secret'
)

result = skill.query(test_query)
print(f"Answer: {result['answer']}")
print(f"Processing time: {result['metadata']['processing_time_ms']}ms")
```

### Expected Response

```
Answer: Based on the Q1 2025 earnings report, Salesforce's AI Cloud revenue was $1.2 billion, representing 35% growth year-over-year...

Processing time: 1234ms
```

## Deployment Configuration

### Cloud Foundry App URL

Your deployed Flask API URL (after v1.0.144 deployment completes):

- Replace `your-cf-app-url` with actual CF route
- Example: `https://earningsai-backend-dev.cfapps.sap.hana.ondemand.com`

### XSUAA Configuration

From `xs-security.json`:

```json
{
  "xsappname": "earningsai-platform-${space}",
  "tenant-mode": "dedicated",
  "oauth2-configuration": {
    "redirect-uris": [
      "https://*.cfapps.sap.hana.ondemand.com/**",
      "https://*.hana.ondemand.com/**"
    ]
  }
}
```

Joule needs:

- Client ID from XSUAA service binding
- Client Secret from XSUAA service binding
- Token URL: `{xsuaa-url}/oauth/token`

## Summary for Joule Integration

**Endpoint**: `POST /api/chat/agentic`

**Request**:

```json
{
  "message": "User's question",
  "session_id": "optional-uuid"
}
```

**Authentication**: Bearer token from XSUAA OAuth2

**Response**: HTML-formatted answer (strip HTML for Joule)

**Timeout**: 120 seconds recommended

**Error Handling**: Retry on 401 (token expiry), show friendly messages on other errors

---

## Next Steps

1. ✅ Configure Joule skill with API base URL
2. ✅ Set up OAuth2 credentials in Joule
3. ✅ Implement token refresh logic
4. ✅ Add HTML-to-plain-text conversion
5. ✅ Test with sample queries
6. ✅ Deploy to Joule production

For questions or issues, check deployment logs:

```bash
cf logs earningsai-backend --recent
```
