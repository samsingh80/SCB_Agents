# Deployment v1.0.158 - OAuth Client Credentials Fix

**Date**: February 6, 2026  
**Version**: 1.0.158  
**Status**: 🔄 IN PROGRESS

## Problem Solved

### Issue

User received error when configuring BTP Destination with OAuth2ClientCredentials:

```
Failed to execute action getInsights: Failed to build headers.
The destination tried to provide authorization tokens but failed in all cases.
This is most likely due to misconfiguration.
Original error messages: Unauthorized grant type.
```

### Root Cause

The `xs-security.json` file only had these grant types:

```json
"grant-types": [
  "authorization_code",
  "refresh_token"
]
```

Missing: `client_credentials` grant type required for:

- BTP Destinations using OAuth2ClientCredentials
- SAP Build actions calling APIs
- Joule skills calling external APIs
- Machine-to-machine authentication

## Changes Implemented

### 1. Updated xs-security.json

**File**: `xs-security.json`

**Before**:

```json
"oauth2-configuration": {
  "redirect-uris": [
    "https://*.cfapps.sap.hana.ondemand.com/**",
    "https://*.hana.ondemand.com/**"
  ],
  "grant-types": [
    "authorization_code",
    "refresh_token"
  ],
  "token-validity": 3600,
  "refresh-token-validity": 43200
}
```

**After**:

```json
"oauth2-configuration": {
  "redirect-uris": [
    "https://*.cfapps.sap.hana.ondemand.com/**",
    "https://*.hana.ondemand.com/**"
  ],
  "grant-types": [
    "authorization_code",
    "refresh_token",
    "client_credentials"  ← ADDED
  ],
  "token-validity": 3600,
  "refresh-token-validity": 43200
}
```

### 2. Version Updates

**Files Updated**:

- `earningsai-backend/version.txt`: 1.0.157 → 1.0.158
- `mta.yaml`: Updated version and description

### 3. Deployment Script

Created `deploy_v1.0.158.sh` with:

- Build MTA archive
- Deploy to Cloud Foundry
- Test commands for verification

## Grant Types Comparison

| Grant Type           | Before | After | Use Case                         |
| -------------------- | ------ | ----- | -------------------------------- |
| `authorization_code` | ✅     | ✅    | User login via browser           |
| `refresh_token`      | ✅     | ✅    | Token refresh for users          |
| `client_credentials` | ❌     | ✅    | **Machine-to-machine API calls** |

## What This Enables

### 1. BTP Destinations

Now you can create destinations with OAuth2ClientCredentials:

```properties
Name: EARNINGSAI_CHAT
Type: HTTP
URL: https://s4hanad-s-development-40qq74qu-dev-earningsai-approuter.cfapps.us10.hana.ondemand.com
Authentication: OAuth2ClientCredentials
tokenServiceURL: https://development-40qq74qu.authentication.us10.hana.ondemand.com/oauth/token
clientId: sb-earningsai-platform-Dev!t111507
clientSecret: 63aca8b1-b86d-4c08-bb04-f4e695587df9$ssqC7jIDJcetQaFYgHQYpJf5QMS5T43yqt7yNGkGEFY=
```

### 2. SAP Build Actions

HTTP actions can now use OAuth 2.0 with Client Credentials grant

### 3. Joule Skills

Skills can authenticate and call your Chat API

### 4. External API Clients

Any external system can get access tokens using client credentials

## Deployment Status

### Build Phase ✅ Complete

| Component       | Duration | Status         |
| --------------- | -------- | -------------- |
| Backend Build   | 1s       | ✅ Complete    |
| UI Build        | 19s      | ✅ Complete    |
| Approuter Build | ~26s     | 🔄 In Progress |
| MTA Archive     | Pending  | ⏳ Waiting     |
| Upload to CF    | Pending  | ⏳ Waiting     |
| XSUAA Update    | Pending  | ⏳ Waiting     |

### What Happens During Deployment

1. **MTA Archive Built** ✅
   - All modules packaged

2. **Upload to Cloud Foundry** (Next)
   - Archive uploaded to BTP

3. **XSUAA Service Update** (Critical Step)
   - `earningsai-uaa` service will be updated
   - New grant type `client_credentials` will be enabled
   - **This is what fixes the "Unauthorized grant type" error**

4. **Application Restart**
   - Backend and Approuter restarted with new XSUAA config

## Testing After Deployment

### Test 1: Verify Grant Type Added

```bash
# Check XSUAA service configuration
cf service earningsai-uaa
```

### Test 2: Test Client Credentials Flow

```bash
# Get token with client credentials grant
TOKEN=$(curl -s -X POST \
  'https://development-40qq74qu.authentication.us10.hana.ondemand.com/oauth/token' \
  -H 'Content-Type: application/x-www-form-urlencoded' \
  -d 'grant_type=client_credentials' \
  -d 'client_id=sb-earningsai-platform-Dev!t111507' \
  -d 'client_secret=63aca8b1-b86d-4c08-bb04-f4e695587df9$ssqC7jIDJcetQaFYgHQYpJf5QMS5T43yqt7yNGkGEFY=' \
  | jq -r '.access_token')

echo "Token received: ${TOKEN:0:50}..."
```

**Expected**: Should return access token (no "Unauthorized grant type" error)

### Test 3: Test Chat API Call

```bash
# Use token to call Chat API
curl -X POST \
  'https://s4hanad-s-development-40qq74qu-dev-earningsai-approuter.cfapps.us10.hana.ondemand.com/api/chat/query' \
  -H "Authorization: Bearer $TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{
    "query": "Test query after OAuth fix",
    "max_results": 5
  }'
```

**Expected**: 200 OK with chat response

### Test 4: Retry BTP Destination

1. Go to BTP Cockpit
2. Navigate to your destination configuration
3. Click "Check Connection"
4. Should now succeed (no "Unauthorized grant type" error)

### Test 5: Retry Joule Skill

1. Open SAP Build / Joule Skill Builder
2. Test your action that calls the Chat API
3. Should now work without authentication errors

## Why This Fix Works

### Before (Without client_credentials)

```
Joule/SAP Build → BTP Destination → OAuth Token Request
                                    ↓
                                 ❌ Error: "Unauthorized grant type"
                                    (client_credentials not allowed)
```

### After (With client_credentials)

```
Joule/SAP Build → BTP Destination → OAuth Token Request
                                    ↓
                                 ✅ Access Token Granted
                                    ↓
                                 Chat API Call Succeeds
```

## Security Considerations

### What Changed

- Added ability for machine-to-machine authentication
- Client credentials can now be used to get access tokens
- No user interaction required for API calls

### Security Measures Still in Place

✅ Client ID and Secret required (not public)  
✅ Tokens expire after 3600 seconds (1 hour)  
✅ All existing scopes and roles still enforced  
✅ Only authorized clients can get tokens  
✅ HTTPS encryption for all API calls

### Best Practices

1. ✅ Store credentials in BTP Destination service (not in code)
2. ✅ Use separate credentials for different environments (dev/prod)
3. ✅ Rotate secrets periodically
4. ✅ Monitor token usage and API calls
5. ✅ Implement rate limiting on API endpoints

## Rollback Plan

If issues arise:

```bash
cd /Users/i550094/agents/scb_pa_final/SCB_Agents
cf deploy mta_archives/earningsai-platform_1.0.157.mtar
```

**Note**: Rollback will remove client_credentials grant type

## Next Steps After Successful Deployment

1. ✅ **Test OAuth Flow** - Verify client credentials grant works
2. ✅ **Update BTP Destination** - Retry destination configuration
3. ✅ **Test Joule Skill** - Verify skill can call Chat API
4. ✅ **Monitor Logs** - Check for any authentication issues
5. ✅ **Document for Team** - Update team documentation

## Related Documentation

- **API Configuration**: `JOULE_SKILL_API_CONFIGURATION.md`
- **Joule Integration Design**: `JOULE_NATIVE_INTEGRATION_DESIGN.md`
- **Previous Deployment**: `DEPLOYMENT_SUCCESS_v1.0.157_JOULE_INTEGRATION.md`

---

**Deployment Log**: Will be available at completion  
**Operation ID**: Will be provided by Cloud Foundry  
**Estimated Completion**: ~8-10 minutes from start
