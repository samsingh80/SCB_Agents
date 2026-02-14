# OAuth Client Credentials Issue - Token Invalid

## Problem

OAuth token generated successfully with `client_credentials` grant type, but Chat API rejects it with "token is invalid".

## Root Cause Analysis

### Token Generated

- ✅ OAuth endpoint accepts client_credentials grant type
- ✅ Token generated successfully
- ❌ Token only contains `uaa.resource` scope

### Token Payload

```json
{
  "scope": ["uaa.resource"],
  "grant_type": "client_credentials",
  "authorities": ["uaa.resource"]
}
```

### API Requirements (from xs-security.json)

The Chat API requires application-specific scopes:

- `earningsai-platform.User`
- `earningsai-platform.Agent.Execute`
- `earningsai-platform.Document.View`
- etc.

### The Issue

**Client credentials flow tokens don't automatically get application scopes** - they only get `uaa.resource` by default.

## Solutions

### Solution 1: Add Scopes to OAuth Client (RECOMMENDED)

Update `mta.yaml` to grant scopes to the OAuth client used by external systems:

```yaml
resources:
  - name: earningsai-uaa
    type: org.cloudfoundry.managed-service
    parameters:
      service: xsuaa
      service-plan: application
      path: ./xs-security.json
      config:
        # Add this section
        oauth2-configuration:
          autoapprove: true
          grant-types:
            - authorization_code
            - refresh_token
            - client_credentials
          # Grant these scopes to client_credentials tokens
          system-attributes:
            - name: xs.rolecollections
              value:
                [
                  "earningsai-platform.User",
                  "earningsai-platform.Agent.Execute",
                ]
```

**OR** manually via BTP Cockpit:

1. Go to Security → Role Collections
2. Create role collection "JouleAccess"
3. Assign scopes: `User`, `Agent.Execute`, `Document.View`
4. Assign OAuth client `sb-earningsai-platform-Dev!t111507` to this role collection

### Solution 2: Create Dedicated Service Key for External Access

Create a dedicated service key with explicit scopes:

```bash
cf create-service-key earningsai-uaa joule-key -c '{
  "xsuaa": {
    "credential-type": "x509",
    "x509": {
      "key-length": 2048,
      "validity": 365,
      "validity-type": "DAYS"
    }
  }
}'
```

Then assign role collection to this service key.

### Solution 3: Use Different Authentication Method (WORKAROUND)

Instead of client_credentials, use:

**Option A: JWT Bearer Token Exchange**

- Frontend gets user token via authorization_code flow
- Pass user token to Joule
- Joule uses that token (which has proper scopes)

**Option B: Dedicated API Key Service**

- Create separate endpoint that generates API keys
- API keys map to pre-authorized service accounts
- Joule uses API key authentication

### Solution 4: Bypass Scope Check for External Clients (NOT RECOMMENDED)

Modify `xsuaa_srv.py` to allow `uaa.resource` scope for specific endpoints:

```python
def verify_jwt_token(token, credentials, required_scope=None):
    # ... existing code ...

    # Allow uaa.resource for external API access
    if required_scope and 'uaa.resource' in token_scopes:
        logger.info("External client with uaa.resource scope - allowing access")
        return True

    # ... rest of existing code ...
```

**⚠️ Security Risk**: This bypasses authorization checks.

## Recommended Implementation

### Immediate Fix (Quick)

Update `earningsai-backend/xsuaa_srv.py` to accept `uaa.resource` scope temporarily:

```python
def require_auth(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        # ... existing auth code ...

        # TEMPORARY: Allow uaa.resource for client_credentials
        token_scopes = token_data.get('scope', [])
        if 'uaa.resource' in token_scopes:
            logger.info("Client credentials token with uaa.resource - allowing access")
            flask.request.environ['security_context'] = {
                'user_id': token_data.get('client_id', 'external_client'),
                'scopes': token_scopes
            }
            return f(*args, **kwargs)

        # ... rest of existing scope checks ...
    return decorated_function
```

###Long-Term Fix (Proper)

1. Update xs-security.json to define API scopes
2. Create role collection for external systems
3. Assign OAuth client to role collection
4. Redeploy application

## Current Working Credentials

**Client ID**: `sb-earningsai-platform-Dev!t111507`

**Client Secret**: `68aff55b-3c24-4904-bd87-bd89777385c3$iRIg4QZWzhEdMaTvV2WDnufKYqcYL-JGhpvfpMyZkwY=`

**Token URL**: `https://development-40qq74qu.authentication.us10.hana.ondemand.com/oauth/token`

**Chat API**: `https://s4hanad-s-development-40qq74qu-dev-earningsai-approuter.cfapps.us10.hana.ondemand.com/api/chat/query`

## Test Commands

### Get Token (✅ Working)

```bash
curl -X POST \
  'https://development-40qq74qu.authentication.us10.hana.ondemand.com/oauth/token' \
  -H 'Content-Type: application/x-www-form-urlencoded' \
  -d 'grant_type=client_credentials' \
  -d 'client_id=sb-earningsai-platform-Dev!t111507' \
  -d 'client_secret=68aff55b-3c24-4904-bd87-bd89777385c3$iRIg4QZWzhEdMaTvV2WDnufKYqcYL-JGhpvfpMyZkwY='
```

### Call Chat API (❌ Token Invalid)

```bash
TOKEN="<your_token_here>"
curl -X POST \
  'https://s4hanad-s-development-40qq74qu-dev-earningsai-approuter.cfapps.us10.hana.ondemand.com/api/chat/query' \
  -H "Authorization: Bearer $TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"message": "Test query"}'
```

**Response**: `token is invalid, please re-authenticate`

## Next Steps

Choose one of the solutions above. I recommend **Solution 1 (Immediate Fix)** to unblock Joule testing immediately, then implement proper role collection assignment later.

Would you like me to implement the immediate fix (update xsuaa_srv.py to accept uaa.resource)?
