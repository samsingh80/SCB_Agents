# OAuth Grant Type Fix - Summary for Joule Integration

**Version**: 1.0.158  
**Issue Fixed**: "Unauthorized grant type" error when using BTP Destinations  
**Status**: 🔄 Deploying

---

## Quick Summary

### The Problem

When you configured a BTP Destination with `OAuth2ClientCredentials` authentication to call the Chat API from Joule/SAP Build, you got:

```
Error: Unauthorized grant type
```

### The Solution

Added `client_credentials` to the `grant-types` array in `xs-security.json`:

```json
"grant-types": [
  "authorization_code",
  "refresh_token",
  "client_credentials"  ← ADDED THIS
]
```

### Why This Fixes It

- XSUAA was configured to only allow user login flows (`authorization_code`)
- BTP Destinations need machine-to-machine authentication (`client_credentials`)
- Adding this grant type enables OAuth2ClientCredentials authentication

---

## What You Can Do After Deployment

### ✅ Use OAuth2ClientCredentials in BTP Destinations

```properties
Authentication: OAuth2ClientCredentials
tokenServiceURL: https://development-40qq74qu.authentication.us10.hana.ondemand.com/oauth/token
clientId: sb-earningsai-platform-Dev!t111507
clientSecret: 63aca8b1-b86d-4c08-bb04-f4e695587df9$ssqC7jIDJcetQaFYgHQYpJf5QMS5T43yqt7yNGkGEFY=
```

### ✅ Call Chat API from Joule Skills

Your Joule skills can now authenticate and call:

```
POST https://s4hanad-s-development-40qq74qu-dev-earningsai-approuter.cfapps.us10.hana.ondemand.com/api/chat/query
```

### ✅ Use SAP Build HTTP Actions

HTTP actions in SAP Build can use OAuth 2.0 with Client Credentials

---

## Test After Deployment Completes

### Quick Test Command

```bash
# Get token (should work now, no "Unauthorized grant type" error)
TOKEN=$(curl -s -X POST \
  'https://development-40qq74qu.authentication.us10.hana.ondemand.com/oauth/token' \
  -H 'Content-Type: application/x-www-form-urlencoded' \
  -d 'grant_type=client_credentials' \
  -d 'client_id=sb-earningsai-platform-Dev!t111507' \
  -d 'client_secret=63aca8b1-b86d-4c08-bb04-f4e695587df9$ssqC7jIDJcetQaFYgHQYpJf5QMS5T43yqt7yNGkGEFY=' \
  | jq -r '.access_token')

echo "✅ Token: ${TOKEN:0:50}..."

# Test Chat API
curl -X POST \
  'https://s4hanad-s-development-40qq74qu-dev-earningsai-approuter.cfapps.us10.hana.ondemand.com/api/chat/query' \
  -H "Authorization: Bearer $TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"query":"Test query","max_results":5}'
```

### Expected Results

1. **Token Request**: Should return access token (no error)
2. **Chat API Call**: Should return 200 OK with chat response

---

## What to Do in Joule/SAP Build

### Step 1: Verify Destination Works

1. Go to BTP Cockpit → Destinations
2. Find or create `EARNINGSAI_CHAT` destination
3. Click "Check Connection"
4. Should now succeed ✅

### Step 2: Update Your Joule Skill

1. Open your Joule skill in SAP Build
2. Verify OAuth configuration uses client_credentials
3. Test the action - should now work without auth errors
4. Deploy skill to Joule

### Step 3: Test End-to-End

1. Ask Joule a question that uses your skill
2. Skill should successfully call Chat API
3. You should receive response from your documents

---

## Technical Details

### Grant Types Now Supported

| Grant Type           | Purpose                | Who Uses It                            |
| -------------------- | ---------------------- | -------------------------------------- |
| `authorization_code` | User login via browser | End users accessing UI                 |
| `refresh_token`      | Extend user sessions   | UI application                         |
| `client_credentials` | Machine-to-machine     | **Joule, SAP Build, BTP Destinations** |

### Security Impact

**No security reduction**:

- Client ID and secret still required
- Tokens still expire after 1 hour
- All scopes and roles still enforced
- Only trusted clients can authenticate

**Enhanced capability**:

- Enable proper API integration patterns
- Support standard OAuth 2.0 flows
- Allow legitimate external access

---

## Files Modified in v1.0.158

1. **xs-security.json** - Added `client_credentials` grant type
2. **earningsai-backend/version.txt** - Updated to 1.0.158
3. **mta.yaml** - Updated version and description
4. **deploy_v1.0.158.sh** - Created deployment script

---

## Deployment Timeline

| Phase            | Status      | Notes             |
| ---------------- | ----------- | ----------------- |
| Build Backend    | ✅ Complete | 1s                |
| Build UI         | ✅ Complete | 19s               |
| Build Approuter  | 🔄 Running  | ~26s expected     |
| Generate MTA     | ⏳ Pending  | ~1s               |
| Upload to CF     | ⏳ Pending  | ~40s              |
| **Update XSUAA** | ⏳ Pending  | **Critical step** |
| Stage Apps       | ⏳ Pending  | ~2 min            |
| Start Apps       | ⏳ Pending  | ~30s              |

**Total Expected Time**: ~8-10 minutes

---

## Why XSUAA Update is Critical

**The XSUAA service update is the key step that fixes your issue**:

1. Cloud Foundry reads updated `xs-security.json`
2. XSUAA service (`earningsai-uaa`) is reconfigured
3. New grant type `client_credentials` is enabled
4. OAuth token endpoint now accepts client_credentials requests
5. BTP Destinations can now authenticate successfully

**After this deployment, the "Unauthorized grant type" error will be resolved.**

---

**Deployment Running**: Check log for progress  
**Estimated Completion**: ~8-10 minutes from start (14:22:55)  
**Expected Completion Time**: ~14:31-14:33 IST
