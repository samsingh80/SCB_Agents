# Joule Skill - Chat API Request Format

## ✅ Deployment Status: v1.0.158 COMPLETE

Authentication is now working with `client_credentials` grant type!

---

## API Endpoint

**URL**: `https://s4hanad-s-development-40qq74qu-dev-earningsai-approuter.cfapps.us10.hana.ondemand.com/api/chat/query`

**Method**: `POST`

**Authentication**: OAuth 2.0 Bearer Token (client credentials flow)

---

## Request Format

### Required JSON Body

```json
{
  "message": "Your query text here"
}
```

### Optional Parameters

```json
{
  "message": "Your query text here",
  "session_id": "optional-session-uuid"
}
```

**Note**: The endpoint uses `message` as the key (not `query` or `prompt`).

---

## Complete cURL Example

```bash
# Step 1: Get OAuth token
TOKEN=$(curl -s -X POST \
  'https://development-40qq74qu.authentication.us10.hana.ondemand.com/oauth/token' \
  -H 'Content-Type: application/x-www-form-urlencoded' \
  -d 'grant_type=client_credentials' \
  -d 'client_id=sb-earningsai-platform-Dev!t111507' \
  -d 'client_secret=63aca8b1-b86d-4c08-bb04-f4e695587df9$ssqC7jIDJcetQaFYgHQYpJf5QMS5T43yqt7yNGkGEFY=' \
  | jq -r '.access_token')

# Step 2: Call Chat API
curl -X POST \
  'https://s4hanad-s-development-40qq74qu-dev-earningsai-approuter.cfapps.us10.hana.ondemand.com/api/chat/query' \
  -H "Authorization: Bearer $TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{
    "message": "What were Salesforce Q1 2025 earnings?"
  }'
```

---

## Response Format

### Success Response (200)

```json
{
  "result": "Answer text here with HTML formatting..."
}
```

### Error Response (4xx/5xx)

```json
{
  "error": "Error message here"
}
```

---

## SAP Build / Joule Skill Configuration

### 1. Create Destination in BTP Cockpit

**Destination Name**: `EARNINGSAI_CHAT_API`

**Configuration**:

- **URL**: `https://s4hanad-s-development-40qq74qu-dev-earningsai-approuter.cfapps.us10.hana.ondemand.com`
- **Proxy Type**: Internet
- **Authentication**: OAuth2ClientCredentials
- **Client ID**: `sb-earningsai-platform-Dev!t111507`
- **Client Secret**: `63aca8b1-b86d-4c08-bb04-f4e695587df9$ssqC7jIDJcetQaFYgHQYpJf5QMS5T43yqt7yNGkGEFY=`
- **Token Service URL**: `https://development-40qq74qu.authentication.us10.hana.ondemand.com/oauth/token`
- **Token Service URL Type**: Dedicated

**Additional Properties**:

```
URL.headers.Content-Type = application/json
```

### 2. SAP Build Action Configuration

**HTTP Request Configuration**:

- **Method**: POST
- **Path**: `/api/chat/query`
- **Headers**:
  ```
  Content-Type: application/json
  ```
- **Body** (use Joule's input parameter):
  ```json
  {
    "message": "{{input.userQuery}}"
  }
  ```

### 3. Joule Skill Input/Output Mapping

**Input Parameter**:

```json
{
  "userQuery": {
    "type": "string",
    "description": "User's question about documents",
    "required": true
  }
}
```

**Output Mapping**:

- Map API response `result` field to Joule's output
- The result contains HTML-formatted text that can be displayed to the user

---

## Test Examples

### Example 1: Simple Query

**Request**:

```json
{
  "message": "What is the total revenue?"
}
```

### Example 2: Complex Query

**Request**:

```json
{
  "message": "Compare Q1 2024 and Q1 2025 revenue for Salesforce and analyze the growth rate"
}
```

### Example 3: With Session ID

**Request**:

```json
{
  "message": "What are the key highlights?",
  "session_id": "550e8400-e29b-41d4-a716-446655440000"
}
```

---

## Important Notes

1. **Authentication**:
   - The endpoint REQUIRES OAuth authentication
   - Use `client_credentials` grant type (now enabled in v1.0.158)
   - Token expires after 43200 seconds (12 hours)

2. **Content-Type**:
   - Must be `application/json`
   - Both request and response use JSON

3. **Field Name**:
   - Use `"message"` NOT `"query"` or `"prompt"`
   - This is the key field the endpoint expects

4. **Response Format**:
   - Response is in `result` field
   - Contains HTML formatting for better display
   - Can include tables, lists, and styling

5. **Error Handling**:
   - 400: Bad request (missing message field)
   - 401: Authentication failed
   - 500: Server error

---

## Troubleshooting

### Error: "Missing 'message' in request body"

**Solution**: Ensure JSON body uses `"message"` as key

### Error: "Unauthorized grant type"

**Solution**: This was fixed in v1.0.158 - redeploy if you see this error

### Error: 401 Unauthorized

**Solution**:

1. Verify OAuth token is valid
2. Check token hasn't expired
3. Ensure token is included in Authorization header as `Bearer <token>`

### Error: 403 Forbidden

**Solution**: Check that the OAuth client has proper scopes

---

## Next Steps

1. ✅ Create BTP Destination with OAuth2ClientCredentials
2. ✅ Test destination connection
3. ✅ Create SAP Build Action using the destination
4. ✅ Create Joule Skill that uses the action
5. ✅ Test Joule Skill with sample queries
6. Deploy native Joule Web Client integration in UI (future v1.0.159)
