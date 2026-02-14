# Joule Skill API Configuration - Chat API Integration

**Date**: February 6, 2026  
**Purpose**: Configure Joule to call EarningsAI Chat API  
**Status**: 📋 Ready for Joule Skill Creation

## Overview

This document provides all the necessary API details to create Joule skills that can call your EarningsAI Chat API. Use these credentials to set up API connections in SAP Build or Joule Skill Builder.

---

## 🔑 Authentication Configuration

### OAuth 2.0 Configuration

**Grant Type**: `Client Credentials`

#### Auth URL (Token Endpoint)

```
https://development-40qq74qu.authentication.us10.hana.ondemand.com/oauth/token
```

#### Client Credentials

```
Client ID: sb-earningsai-platform-Dev!t111507
Client Secret: 63aca8b1-b86d-4c08-bb04-f4e695587df9$ssqC7jIDJcetQaFYgHQYpJf5QMS5T43yqt7yNGkGEFY=
```

**Source**: XSUAA service binding on `earningsai-backend` application (from VCAP_SERVICES)

#### Token Request Details

- **Method**: POST
- **Content-Type**: `application/x-www-form-urlencoded`
- **Grant Type**: `client_credentials`

**cURL Example to Get Token:**

```bash
curl -X POST \
  'https://development-40qq74qu.authentication.us10.hana.ondemand.com/oauth/token' \
  -H 'Content-Type: application/x-www-form-urlencoded' \
  -d 'grant_type=client_credentials' \
  -d 'client_id=sb-earningsai-platform-Dev!t111507' \
  -d 'client_secret=63aca8b1-b86d-4c08-bb04-f4e695587df9$ssqC7jIDJcetQaFYgHQYpJf5QMS5T43yqt7yNGkGEFY='
```

**Response:**

```json
{
  "access_token": "eyJhbGciOiJSUzI1NiIs...",
  "token_type": "Bearer",
  "expires_in": 3600,
  "scope": "uaa.resource"
}
```

---

## 🌐 API Endpoints

### Base URLs

**Approuter (Main Entry Point)**:

```
https://s4hanad-s-development-40qq74qu-dev-earningsai-approuter.cfapps.us10.hana.ondemand.com
```

**Backend Direct (Not Recommended - use Approuter)**:

```
https://s4hanad-s-development-40qq74qu-dev-earningsai-backend.cfapps.us10.hana.ondemand.com
```

### Chat API Endpoint

#### POST /api/chat/query

**Full URL:**

```
https://s4hanad-s-development-40qq74qu-dev-earningsai-approuter.cfapps.us10.hana.ondemand.com/api/chat/query
```

**Method**: POST  
**Content-Type**: `application/json`  
**Authorization**: `Bearer {access_token}`

**Request Body:**

```json
{
  "query": "What is the revenue for Q3?",
  "session_id": "optional-session-id",
  "max_results": 5,
  "include_context": true
}
```

**Request Parameters:**

| Parameter         | Type    | Required | Description                              |
| ----------------- | ------- | -------- | ---------------------------------------- |
| `query`           | string  | Yes      | The user's question or chat message      |
| `session_id`      | string  | No       | Session ID for conversation continuity   |
| `max_results`     | integer | No       | Maximum number of results (default: 5)   |
| `include_context` | boolean | No       | Include document context (default: true) |

**Response (200 OK):**

```json
{
  "status": "success",
  "response": "The revenue for Q3 2024 was $1.2B, representing a 15% increase year-over-year.",
  "context": [
    {
      "document_id": "doc-123",
      "document_name": "Q3 Earnings Report.pdf",
      "chunk_text": "Q3 2024 Revenue: $1.2B (↑15% YoY)",
      "relevance_score": 0.95
    }
  ],
  "session_id": "sess-abc-123",
  "tokens_used": 450,
  "processing_time_ms": 1250
}
```

**Error Response (4xx/5xx):**

```json
{
  "status": "error",
  "error": "Invalid query parameter",
  "details": "Query cannot be empty"
}
```

---

## 📋 Complete API Call Example

### Step 1: Get Access Token

```bash
# Get OAuth token
TOKEN=$(curl -s -X POST \
  'https://development-40qq74qu.authentication.us10.hana.ondemand.com/oauth/token' \
  -H 'Content-Type: application/x-www-form-urlencoded' \
  -d 'grant_type=client_credentials' \
  -d 'client_id=sb-earningsai-platform-Dev!t111507' \
  -d 'client_secret=63aca8b1-b86d-4c08-bb04-f4e695587df9$ssqC7jIDJcetQaFYgHQYpJf5QMS5T43yqt7yNGkGEFY=' \
  | jq -r '.access_token')

echo "Token: $TOKEN"
```

### Step 2: Call Chat API

```bash
# Call chat API
curl -X POST \
  'https://s4hanad-s-development-40qq74qu-dev-earningsai-approuter.cfapps.us10.hana.ondemand.com/api/chat/query' \
  -H "Authorization: Bearer $TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{
    "query": "What were the key highlights from the latest earnings call?",
    "max_results": 3,
    "include_context": true
  }'
```

### Step 3: Process Response

```json
{
  "status": "success",
  "response": "The key highlights from the latest earnings call include: 1) Revenue grew 18% YoY to $4.5B, 2) Net profit margin improved to 22%, and 3) Strong cloud adoption with 150K new users.",
  "context": [
    {
      "document_id": "earnings-q4-2024",
      "document_name": "Q4 2024 Earnings Call Transcript.pdf",
      "chunk_text": "Revenue: $4.5B (+18% YoY)...",
      "relevance_score": 0.98
    }
  ],
  "session_id": "sess-xyz-789",
  "tokens_used": 520,
  "processing_time_ms": 1450
}
```

---

## 🛠️ Joule Skill Configuration

### Option 1: SAP Build - HTTP Action

**Action Configuration:**

1. **Action Name**: `QueryEarningsAI`
2. **Action Type**: `HTTP Request`
3. **URL**: `https://s4hanad-s-development-40qq74qu-dev-earningsai-approuter.cfapps.us10.hana.ondemand.com/api/chat/query`
4. **Method**: `POST`
5. **Authentication**: `OAuth 2.0`

**OAuth Settings:**

- **Grant Type**: Client Credentials
- **Token URL**: `https://development-40qq74qu.authentication.us10.hana.ondemand.com/oauth/token`
- **Client ID**: `sb-earningsai-platform-Dev!t111507`
- **Client Secret**: `63aca8b1-b86d-4c08-bb04-f4e695587df9$ssqC7jIDJcetQaFYgHQYpJf5QMS5T43yqt7yNGkGEFY=`
- **Scope**: (leave empty or use `uaa.resource`)

**Request Body Template:**

```json
{
  "query": "{{user_query}}",
  "session_id": "{{session_id}}",
  "max_results": 5,
  "include_context": true
}
```

**Input Parameters:**

- `user_query` (String, Required): The user's question
- `session_id` (String, Optional): Session identifier for continuity

**Output Mapping:**

- `response` → Map to Joule response text
- `context` → Use for citations/sources
- `session_id` → Store for next interaction

### Option 2: SAP Build - Destination-Based

**Create Destination in BTP Cockpit:**

**Destination Name**: `EARNINGSAI_CHAT`

**Configuration:**

```properties
Name: EARNINGSAI_CHAT
Type: HTTP
URL: https://s4hanad-s-development-40qq74qu-dev-earningsai-approuter.cfapps.us10.hana.ondemand.com
ProxyType: Internet
Authentication: OAuth2ClientCredentials
tokenServiceURL: https://development-40qq74qu.authentication.us10.hana.ondemand.com/oauth/token
clientId: sb-earningsai-platform-Dev!t111507
clientSecret: 63aca8b1-b86d-4c08-bb04-f4e695587df9$ssqC7jIDJcetQaFYgHQYpJf5QMS5T43yqt7yNGkGEFY=
```

**Additional Properties:**

```properties
HTML5.DynamicDestination: true
WebIDEEnabled: true
WebIDEUsage: odata_gen,odata_abap,ui5_execute_abap
sap-client: (if needed)
```

Then in Joule Skill, use:

- **Connection**: Select destination `EARNINGSAI_CHAT`
- **Path**: `/api/chat/query`
- **Method**: POST

---

## 🎯 Sample Joule Skill Scenarios

### Scenario 1: Simple Q&A

**User Input**: "What was the revenue last quarter?"

**Skill Action**:

```json
POST /api/chat/query
{
  "query": "What was the revenue last quarter?",
  "max_results": 3
}
```

**Joule Response**:
"Based on the Q3 2024 earnings report, the revenue last quarter was $1.2B, which represents a 15% increase compared to Q3 2023."

### Scenario 2: Multi-Turn Conversation

**Turn 1**:

```json
POST /api/chat/query
{
  "query": "Show me the revenue breakdown by region",
  "session_id": null
}
```

Response includes: `"session_id": "sess-abc-123"`

**Turn 2** (Follow-up):

```json
POST /api/chat/query
{
  "query": "Which region had the highest growth?",
  "session_id": "sess-abc-123"
}
```

Joule maintains context through session_id.

### Scenario 3: Document Analysis

**User Input**: "Analyze the risk factors mentioned in the latest 10-K"

**Skill Action**:

```json
POST /api/chat/query
{
  "query": "Analyze the risk factors mentioned in the latest 10-K filing",
  "include_context": true,
  "max_results": 10
}
```

**Joule Response**: Returns detailed analysis with citations to specific sections of the 10-K document.

---

## 🔒 Security Considerations

### Token Management

1. **Token Expiry**: Access tokens expire after 3600 seconds (1 hour)
2. **Token Refresh**: No refresh token in client credentials flow - request new token when expired
3. **Token Caching**: Joule/SAP Build should cache tokens until expiry

### Best Practices

1. ✅ **Use Approuter URL** - Don't call backend directly
2. ✅ **Validate Input** - Sanitize user queries before sending
3. ✅ **Handle Errors** - Implement proper error handling for 4xx/5xx responses
4. ✅ **Session Management** - Use session_id for multi-turn conversations
5. ✅ **Rate Limiting** - Be mindful of API rate limits
6. ✅ **Secure Storage** - Store credentials in SAP BTP Destination service, not in skill code

### Scopes Available

Your XSUAA configuration includes these scopes:

- `earningsai-platform-Dev.User` - Standard user access
- `earningsai-platform-Dev.Admin` - Administrator access
- `earningsai-platform-Dev.Agent.Execute` - Execute AI agents
- `earningsai-platform-Dev.Document.Upload` - Upload documents
- `earningsai-platform-Dev.Document.View` - View documents
- `earningsai-platform-Dev.Analysis.View` - View analysis results

**Note**: Client credentials grant provides all configured scopes.

---

## 🧪 Testing Your Integration

### Test 1: Authentication

```bash
# Test token generation
curl -X POST \
  'https://development-40qq74qu.authentication.us10.hana.ondemand.com/oauth/token' \
  -H 'Content-Type: application/x-www-form-urlencoded' \
  -d 'grant_type=client_credentials' \
  -d 'client_id=sb-earningsai-platform-Dev!t111507' \
  -d 'client_secret=e1f58b6b-f0e9-44e4-a570-d4f84858d65a$q-NPvTVTYkWN4KaYip5AUZfZILk_1zh3fOdynVjgD5M='
```

**Expected**: 200 OK with access_token

### Test 2: Chat API Call

```bash
# Get token first
TOKEN=$(curl -s -X POST \
  'https://development-40qq74qu.authentication.us10.hana.ondemand.com/oauth/token' \
  -H 'Content-Type: application/x-www-form-urlencoded' \
  -d 'grant_type=client_credentials' \
  -d 'client_id=sb-earningsai-platform-Dev!t111507' \
  -d 'client_secret=e1f58b6b-f0e9-44e4-a570-d4f84858d65a$q-NPvTVTYkWN4KaYip5AUZfZILk_1zh3fOdynVjgD5M=' \
  | jq -r '.access_token')

# Test chat query
curl -X POST \
  'https://s4hanad-s-development-40qq74qu-dev-earningsai-approuter.cfapps.us10.hana.ondemand.com/api/chat/query' \
  -H "Authorization: Bearer $TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{
    "query": "Test query: What documents are available?",
    "max_results": 3
  }'
```

**Expected**: 200 OK with response containing chat answer

### Test 3: Error Handling

```bash
# Test with invalid token
curl -X POST \
  'https://s4hanad-s-development-40qq74qu-dev-earningsai-approuter.cfapps.us10.hana.ondemand.com/api/chat/query' \
  -H "Authorization: Bearer invalid-token" \
  -H 'Content-Type: application/json' \
  -d '{"query": "test"}'
```

**Expected**: 401 Unauthorized

### Test 4: Empty Query

```bash
curl -X POST \
  'https://s4hanad-s-development-40qq74qu-dev-earningsai-approuter.cfapps.us10.hana.ondemand.com/api/chat/query' \
  -H "Authorization: Bearer $TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"query": ""}'
```

**Expected**: 400 Bad Request with error message

---

## 📝 Quick Reference Card

### Credentials Summary

```
AUTH URL: https://development-40qq74qu.authentication.us10.hana.ondemand.com/oauth/token
CLIENT ID: sb-earningsai-platform-Dev!t111507
CLIENT SECRET: 63aca8b1-b86d-4c08-bb04-f4e695587df9$ssqC7jIDJcetQaFYgHQYpJf5QMS5T43yqt7yNGkGEFY=
GRANT TYPE: client_credentials

API BASE URL: https://s4hanad-s-development-40qq74qu-dev-earningsai-approuter.cfapps.us10.hana.ondemand.com
CHAT ENDPOINT: /api/chat/query
METHOD: POST
AUTH HEADER: Bearer {access_token}
```

### Minimum Working Request

```bash
# 1. Get token
TOKEN=$(curl -s -X POST 'https://development-40qq74qu.authentication.us10.hana.ondemand.com/oauth/token' \
  -H 'Content-Type: application/x-www-form-urlencoded' \
  -d 'grant_type=client_credentials' \
  -d 'client_id=sb-earningsai-platform-Dev!t111507' \
  -d 'client_secret=63aca8b1-b86d-4c08-bb04-f4e695587df9$ssqC7jIDJcetQaFYgHQYpJf5QMS5T43yqt7yNGkGEFY=' \
  | jq -r '.access_token')

# 2. Call API
curl -X POST 'https://s4hanad-s-development-40qq74qu-dev-earningsai-approuter.cfapps.us10.hana.ondemand.com/api/chat/query' \
  -H "Authorization: Bearer $TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"query":"Your question here"}'
```

---

## 🚀 Next Steps

1. **Test Authentication** - Verify you can get an access token using the credentials provided
2. **Test Chat API** - Make a test call to `/api/chat/query` endpoint
3. **Create Joule Skill** - Use these details to configure your Joule skill in SAP Build
4. **Test Skill** - Verify the skill works end-to-end
5. **Deploy Skill** - Make skill available in Joule
6. **Integrate in App** - Once working, integrate Joule into the application UI (v1.0.158)

---

## 📞 Support

If you encounter issues:

- **401 Unauthorized**: Check token generation and ensure client credentials are correct
- **404 Not Found**: Verify the API endpoint URL is correct
- **500 Internal Server Error**: Check backend logs for application errors
- **Timeout**: Increase timeout settings (current: 600 seconds on destination)

**Backend Logs**:

```bash
cf logs earningsai-backend --recent
```

---

**Last Updated**: February 6, 2026  
**Version**: 1.0.157  
**Environment**: Development (Dev space)
