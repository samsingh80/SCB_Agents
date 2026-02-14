# A2A Protocol Testing Guide 🧪

**Version**: 1.0.15  
**Date**: January 6, 2026  
**Application Status**: ✅ DEPLOYED & RUNNING

---

## 📋 Prerequisites

The application is **already deployed** and running at:

- **Backend URL**: https://s4hanad-s-development-40qq74qu-dev-earningsai-backend.cfapps.us10.hana.ondemand.com
- **Approuter URL**: https://s4hanad-s-development-40qq74qu-dev-earningsai-approuter.cfapps.us10.hana.ondemand.com

### Tools Needed for Testing

```bash
# Install required tools (if not already installed)
brew install curl jq  # macOS
```

---

## 🚀 Quick Start - Test A2A Endpoints

### 1. Test Agent Discovery (Public - No Auth Required)

**Get Complete Agent Card:**

```bash
curl -s https://s4hanad-s-development-40qq74qu-dev-earningsai-backend.cfapps.us10.hana.ondemand.com/a2a/card | jq .
```

**Expected Response:**

```json
{
  "agentCard": {
    "id": "earningsai-ecosystem-agent",
    "name": "EarningsAI Ecosystem Agent",
    "version": "1.0.0",
    "description": "Financial document processing and analysis agent...",
    "capabilities": [
      {
        "name": "document_processing",
        "description": "Process PDF, Excel, text, and image documents..."
      },
      {
        "name": "vector_search",
        "description": "Semantic search across embedded financial documents..."
      },
      {
        "name": "excel_analysis",
        "description": "Analyze Excel data using Coda framework..."
      },
      {
        "name": "dublin_core_metadata",
        "description": "Extract and manage Dublin Core metadata..."
      }
    ]
  }
}
```

---

### 2. Test Health Check (Public - No Auth Required)

```bash
curl -s https://s4hanad-s-development-40qq74qu-dev-earningsai-backend.cfapps.us10.hana.ondemand.com/a2a/health | jq .
```

**Expected Response:**

```json
{
  "agent_id": "earningsai-ecosystem-agent",
  "agent_name": "EarningsAI Ecosystem Agent",
  "available": true,
  "registry_type": "private",
  "status": "healthy",
  "version": "1.0.0",
  "timestamp": "1767713839479"
}
```

---

### 3. Test Capability Discovery (Public - No Auth Required)

**List All Capabilities:**

```bash
curl -s https://s4hanad-s-development-40qq74qu-dev-earningsai-backend.cfapps.us10.hana.ondemand.com/a2a/card/capabilities | jq .
```

**Get Specific Capability Details:**

```bash
# Vector Search capability
curl -s https://s4hanad-s-development-40qq74qu-dev-earningsai-backend.cfapps.us10.hana.ondemand.com/a2a/card/capability/vector_search | jq .

# Document Processing capability
curl -s https://s4hanad-s-development-40qq74qu-dev-earningsai-backend.cfapps.us10.hana.ondemand.com/a2a/card/capability/document_processing | jq .

# Excel Analysis capability
curl -s https://s4hanad-s-development-40qq74qu-dev-earningsai-backend.cfapps.us10.hana.ondemand.com/a2a/card/capability/excel_analysis | jq .
```

---

### 4. Test Registry Info (Public - No Auth Required)

```bash
curl -s https://s4hanad-s-development-40qq74qu-dev-earningsai-backend.cfapps.us10.hana.ondemand.com/registry/info | jq .
```

**Expected Response:**

```json
{
  "registry_type": "private",
  "total_agents": 1,
  "active_agents": 1,
  "unhealthy_agents": 0
}
```

---

### 5. Test List Registered Agents (Public - No Auth Required)

```bash
curl -s https://s4hanad-s-development-40qq74qu-dev-earningsai-backend.cfapps.us10.hana.ondemand.com/registry/agents | jq .
```

---

## 🔐 Testing Authenticated Endpoints

For endpoints requiring authentication, you need an OAuth2 token from XSUAA.

### Step 1: Get XSUAA Service Details

```bash
cf env earningsai-backend | grep -A 20 '"xsuaa"'
```

This will show you:

- `clientid`
- `clientsecret`
- `url` (token endpoint)

### Step 2: Get OAuth2 Token

```bash
# Replace with actual values from cf env output
CLIENT_ID="your-client-id"
CLIENT_SECRET="your-client-secret"
TOKEN_URL="https://your-xsuaa-subdomain.authentication.us10.hana.ondemand.com/oauth/token"

# Get token
TOKEN=$(curl -s -X POST "$TOKEN_URL" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "grant_type=client_credentials" \
  -d "client_id=$CLIENT_ID" \
  -d "client_secret=$CLIENT_SECRET" | jq -r '.access_token')

echo "Token obtained: ${TOKEN:0:50}..."
```

### Step 3: Test Capability Execution

**Execute Vector Search:**

```bash
curl -X POST \
  "https://s4hanad-s-development-40qq74qu-dev-earningsai-backend.cfapps.us10.hana.ondemand.com/a2a/execute/vector_search" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "Q4 2025 earnings summary",
    "top_k": 5,
    "min_similarity": 0.7
  }' | jq .
```

**Execute Document Processing:**

```bash
curl -X POST \
  "https://s4hanad-s-development-40qq74qu-dev-earningsai-backend.cfapps.us10.hana.ondemand.com/a2a/execute/document_processing" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "document_url": "path/to/document.pdf",
    "document_type": "pdf",
    "processing_options": {
      "ocr_enabled": true,
      "extract_tables": true
    }
  }' | jq .
```

**Execute Batch Operations:**

```bash
curl -X POST \
  "https://s4hanad-s-development-40qq74qu-dev-earningsai-backend.cfapps.us10.hana.ondemand.com/a2a/execute/batch" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "operations": [
      {
        "capability": "vector_search",
        "input": {
          "query": "revenue trends",
          "top_k": 3
        }
      },
      {
        "capability": "excel_analysis",
        "input": {
          "excel_url": "path/to/data.xlsx",
          "query": "summarize financial metrics"
        }
      }
    ]
  }' | jq .
```

---

## 🧪 Complete Test Script

Save this as `test_a2a_endpoints.sh`:

```bash
#!/bin/bash

BASE_URL="https://s4hanad-s-development-40qq74qu-dev-earningsai-backend.cfapps.us10.hana.ondemand.com"

echo "=========================================="
echo "A2A Endpoint Testing Suite"
echo "=========================================="
echo ""

# Test 1: Agent Card
echo "1️⃣  Testing Agent Card..."
STATUS=$(curl -s -o /dev/null -w "%{http_code}" "$BASE_URL/a2a/card")
if [ "$STATUS" = "200" ]; then
  echo "   ✅ PASS - Status: $STATUS"
  CAPS=$(curl -s "$BASE_URL/a2a/card" | jq -r '.agentCard.capabilities | length')
  echo "   📊 Found $CAPS capabilities"
else
  echo "   ❌ FAIL - Status: $STATUS"
fi
echo ""

# Test 2: Health Check
echo "2️⃣  Testing Health Check..."
STATUS=$(curl -s -o /dev/null -w "%{http_code}" "$BASE_URL/a2a/health")
if [ "$STATUS" = "200" ]; then
  echo "   ✅ PASS - Status: $STATUS"
  HEALTH=$(curl -s "$BASE_URL/a2a/health" | jq -r '.status')
  echo "   ❤️  Agent Status: $HEALTH"
else
  echo "   ❌ FAIL - Status: $STATUS"
fi
echo ""

# Test 3: Capabilities List
echo "3️⃣  Testing Capabilities List..."
STATUS=$(curl -s -o /dev/null -w "%{http_code}" "$BASE_URL/a2a/card/capabilities")
if [ "$STATUS" = "200" ]; then
  echo "   ✅ PASS - Status: $STATUS"
  curl -s "$BASE_URL/a2a/card/capabilities" | jq -r '.capabilities[].name' | while read cap; do
    echo "   📌 $cap"
  done
else
  echo "   ❌ FAIL - Status: $STATUS"
fi
echo ""

# Test 4: Registry Info
echo "4️⃣  Testing Registry Info..."
STATUS=$(curl -s -o /dev/null -w "%{http_code}" "$BASE_URL/registry/info")
if [ "$STATUS" = "200" ]; then
  echo "   ✅ PASS - Status: $STATUS"
  AGENTS=$(curl -s "$BASE_URL/registry/info" | jq -r '.total_agents')
  echo "   🤖 Total Agents: $AGENTS"
else
  echo "   ❌ FAIL - Status: $STATUS"
fi
echo ""

# Test 5: Specific Capability Details
echo "5️⃣  Testing Specific Capability Details..."
for cap in "vector_search" "document_processing" "excel_analysis" "dublin_core_metadata"; do
  STATUS=$(curl -s -o /dev/null -w "%{http_code}" "$BASE_URL/a2a/card/capability/$cap")
  if [ "$STATUS" = "200" ]; then
    echo "   ✅ $cap - Status: $STATUS"
  else
    echo "   ❌ $cap - Status: $STATUS"
  fi
done
echo ""

echo "=========================================="
echo "Test Suite Complete!"
echo "=========================================="
```

**Run the test script:**

```bash
chmod +x test_a2a_endpoints.sh
./test_a2a_endpoints.sh
```

---

## 🌐 Testing via Browser

You can also test public endpoints directly in your browser:

1. **Agent Card:**

   ```
   https://s4hanad-s-development-40qq74qu-dev-earningsai-backend.cfapps.us10.hana.ondemand.com/a2a/card
   ```

2. **Health Check:**

   ```
   https://s4hanad-s-development-40qq74qu-dev-earningsai-backend.cfapps.us10.hana.ondemand.com/a2a/health
   ```

3. **Registry Info:**
   ```
   https://s4hanad-s-development-40qq74qu-dev-earningsai-backend.cfapps.us10.hana.ondemand.com/registry/info
   ```

---

## 📊 Monitoring & Logs

### View Application Logs

```bash
# Recent logs
cf logs earningsai-backend --recent | grep -i "a2a"

# Live tail
cf logs earningsai-backend | grep -i "a2a"

# Search for specific capability execution
cf logs earningsai-backend --recent | grep "vector_search"
```

### Check Application Health

```bash
# Application status
cf app earningsai-backend

# Application statistics
cf app earningsai-backend --guid
cf curl "/v3/apps/$(cf app earningsai-backend --guid)/stats"
```

### Monitor A2A Metrics

```bash
# Check A2A endpoint hits
cf logs earningsai-backend --recent | grep "GET /a2a" | wc -l

# Check execution requests
cf logs earningsai-backend --recent | grep "POST /a2a/execute" | wc -l
```

---

## 🔧 Troubleshooting

### Issue: 401 Unauthorized on Protected Endpoints

**Solution:** Ensure you have a valid OAuth2 token:

```bash
# Get new token
cf env earningsai-backend | grep -A 20 xsuaa

# Use the credentials to get fresh token
TOKEN=$(curl -s -X POST "https://[xsuaa-url]/oauth/token" \
  -d "grant_type=client_credentials" \
  -d "client_id=[client-id]" \
  -d "client_secret=[client-secret]" | jq -r '.access_token')
```

### Issue: 404 Not Found

**Check Application is Running:**

```bash
cf apps | grep earningsai-backend
```

**Restart if needed:**

```bash
cf restart earningsai-backend
```

### Issue: Slow Response Times

**Check Resource Utilization:**

```bash
cf app earningsai-backend
```

**Scale if needed:**

```bash
cf scale earningsai-backend -i 2  # Scale to 2 instances
```

---

## 🎯 Testing Checklist

Use this checklist to verify all A2A functionality:

### Public Endpoints (No Auth)

- [ ] GET /a2a/card - Returns complete agent card
- [ ] GET /a2a/health - Returns healthy status
- [ ] GET /a2a/card/capabilities - Lists all capabilities
- [ ] GET /a2a/card/capability/vector_search - Returns schema
- [ ] GET /a2a/card/capability/document_processing - Returns schema
- [ ] GET /a2a/card/capability/excel_analysis - Returns schema
- [ ] GET /a2a/card/capability/dublin_core_metadata - Returns schema
- [ ] GET /registry/info - Returns registry statistics
- [ ] GET /registry/agents - Lists registered agents

### Authenticated Endpoints (OAuth2 Required)

- [ ] POST /a2a/execute/vector_search - Executes search
- [ ] POST /a2a/execute/document_processing - Processes document
- [ ] POST /a2a/execute/excel_analysis - Analyzes Excel data
- [ ] POST /a2a/execute/dublin_core_metadata - Extracts metadata
- [ ] POST /a2a/execute/batch - Executes multiple operations
- [ ] POST /registry/agents - Registers new agent
- [ ] PUT /registry/agents/{id}/health - Updates agent health
- [ ] DELETE /registry/agents/{id} - Removes agent

### Performance Tests

- [ ] Response time < 200ms for /a2a/card
- [ ] Response time < 100ms for /a2a/health
- [ ] Memory utilization < 20%
- [ ] No errors in application logs

---

## 📈 Expected Test Results

| Test Type        | Endpoint               | Expected Status | Expected Response Time |
| ---------------- | ---------------------- | --------------- | ---------------------- |
| Discovery        | /a2a/card              | 200 OK          | < 200ms                |
| Health           | /a2a/health            | 200 OK          | < 100ms                |
| Capabilities     | /a2a/card/capabilities | 200 OK          | < 150ms                |
| Registry         | /registry/info         | 200 OK          | < 100ms                |
| Execution (Auth) | /a2a/execute/\*        | 200 OK          | < 2000ms               |
| Batch (Auth)     | /a2a/execute/batch     | 200 OK          | < 5000ms               |

---

## 🎉 Success Criteria

Your A2A implementation is working correctly when:

✅ All public endpoints return 200 OK  
✅ Agent card shows 4 capabilities  
✅ Health check reports "healthy" status  
✅ Registry shows 1 active agent  
✅ All capability schemas are valid  
✅ Authenticated execution endpoints require OAuth2  
✅ Application logs show A2A route registration  
✅ No errors in application logs  
✅ Response times meet performance targets

---

## 📞 Support

If you encounter issues:

1. Check application logs: `cf logs earningsai-backend --recent`
2. Verify application is running: `cf app earningsai-backend`
3. Test with the provided test script
4. Review documentation: [A2A_SPRINT6_COMPLETE.md](./A2A_SPRINT6_COMPLETE.md)

---

**Happy Testing! 🚀**

Your A2A-enabled EarningsAI agent is ready for agent-to-agent collaboration!
