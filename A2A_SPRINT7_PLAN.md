# A2A Sprint 7: Unified A2A Interface - Implementation Plan 🚀

**Date**: January 6, 2026  
**Goal**: Route ALL operations (UI + External) through A2A protocol  
**Status**: Planning Phase

---

## 🎯 Objective

Transform the system to use A2A protocol as the **single entry point** for both:

- Internal UI operations (document upload, search, etc.)
- External agent operations (via A2A protocol)

**Architecture Goal:**

```
ALL CLIENTS (UI + External Agents)
         ↓
    A2A Protocol
         ↓
  CapabilityRouter
         ↓
   Supervisor Agent
         ↓
  Internal Agents
```

---

## 📋 Sprint 7 Implementation Steps

### Step 1: Backend Changes ✅ (Mostly Done)

**What's Already Working:**

- ✅ A2A endpoints: `/a2a/execute/document_processing`, `/a2a/execute/vector_search`, etc.
- ✅ CapabilityRouter routes to internal agents
- ✅ OAuth2 authentication configured
- ✅ All 11 A2A endpoints operational

**What Needs Enhancement:**

- [ ] Add internal authentication mode for UI calls
- [ ] Create authentication bypass for internal UI (optional)
- [ ] Add session-based auth alongside OAuth2

---

### Step 2: UI Changes (New Work Required)

**Current UI Upload Flow:**

```javascript
// Current: Direct endpoint call
fetch("/api/upload", {
  method: "POST",
  body: formData,
});
```

**New UI Upload Flow:**

```javascript
// New: Via A2A execute endpoint
fetch("/a2a/execute/document_processing", {
  method: "POST",
  headers: {
    Authorization: "Bearer " + token,
    "Content-Type": "application/json",
  },
  body: JSON.stringify({
    document_url: uploadedFileUrl,
    document_type: "pdf",
    processing_options: {
      ocr_enabled: true,
      extract_tables: true,
    },
  }),
});
```

**UI Files to Modify:**

1. `earningsai-ui/webapp/controller/DocumentLibrary.controller.js`

   - Change upload endpoint from `/api/upload` → `/a2a/execute/document_processing`
   - Add authentication token management
   - Update request payload format

2. `earningsai-ui/webapp/controller/Chat.controller.js`

   - Change search endpoint from `/api/search` → `/a2a/execute/vector_search`
   - Add authentication token management
   - Update request/response format

3. `earningsai-ui/webapp/controller/Home.controller.js`
   - Update any direct API calls to use A2A endpoints

---

### Step 3: Authentication Strategy

**Challenge:** UI needs OAuth2 tokens to call A2A endpoints

**Solution Options:**

#### Option A: Client Credentials Flow (Service Account)

```javascript
// UI gets its own service account token
async function getA2AToken() {
  const response = await fetch("/auth/token", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      grant_type: "client_credentials",
      client_id: "ui-client-id",
      client_secret: "ui-client-secret",
    }),
  });
  return response.json().access_token;
}
```

#### Option B: Backend Proxy with Session Auth (Recommended)

```javascript
// UI continues using session auth
// Backend proxy translates to A2A calls

// Frontend (no change needed)
fetch('/api/upload', { /* session auth */ })

// Backend proxy route
@app.route('/api/upload', methods=['POST'])
@login_required  # Session auth
def upload_proxy():
    # Get internal A2A token
    token = get_internal_token()

    # Call A2A endpoint internally
    response = requests.post(
        'http://localhost:5000/a2a/execute/document_processing',
        headers={'Authorization': f'Bearer {token}'},
        json=request.json
    )
    return response.json()
```

#### Option C: Hybrid Mode (Best of Both)

- Internal calls: Session auth → Backend proxy → A2A
- External calls: OAuth2 → A2A directly
- CapabilityRouter handles both

---

### Step 4: Backend Proxy Layer (Recommended Approach)

**Create new file: `earningsai-backend/api_proxy.py`**

```python
"""
API Proxy Layer
Translates legacy API calls to A2A protocol
Maintains backward compatibility while using A2A internally
"""

from flask import Blueprint, request, jsonify
from functools import wraps
import requests
import os

api_proxy_bp = Blueprint('api_proxy', __name__)

def get_internal_a2a_token():
    """Get OAuth2 token for internal A2A calls"""
    # Use service account credentials
    # Cache token until expiry
    pass

@api_proxy_bp.route('/api/upload', methods=['POST'])
@login_required  # Existing session auth
def upload_document():
    """Proxy upload to A2A document_processing"""

    # Get file from request
    file_data = request.files.get('file')

    # Prepare A2A request
    a2a_request = {
        'document_url': save_temp_file(file_data),
        'document_type': get_file_type(file_data),
        'processing_options': {
            'ocr_enabled': True,
            'extract_tables': True,
            'extract_images': False
        }
    }

    # Call A2A endpoint internally
    token = get_internal_a2a_token()
    response = requests.post(
        f"{os.getenv('BASE_URL')}/a2a/execute/document_processing",
        headers={'Authorization': f'Bearer {token}'},
        json=a2a_request
    )

    return jsonify(response.json())

@api_proxy_bp.route('/api/search', methods=['POST'])
@login_required
def search_documents():
    """Proxy search to A2A vector_search"""

    data = request.json

    # Prepare A2A request
    a2a_request = {
        'query': data.get('query'),
        'top_k': data.get('limit', 10),
        'min_similarity': data.get('threshold', 0.7),
        'filters': data.get('filters', {})
    }

    # Call A2A endpoint internally
    token = get_internal_a2a_token()
    response = requests.post(
        f"{os.getenv('BASE_URL')}/a2a/execute/vector_search",
        headers={'Authorization': f'Bearer {token}'},
        json=a2a_request
    )

    return jsonify(response.json())
```

---

### Step 5: Server Integration

**Modify `earningsai-backend/server.py`:**

```python
# Add after existing A2A routes registration

# Register API Proxy Routes
logger.info("=" * 60)
logger.info("Registering API Proxy Routes (Legacy → A2A)")
try:
    from api_proxy import api_proxy_bp
    app.register_blueprint(api_proxy_bp)
    logger.info("✓ API Proxy routes registered")
    logger.info("  - /api/upload → /a2a/execute/document_processing")
    logger.info("  - /api/search → /a2a/execute/vector_search")
    logger.info("✅ All traffic now flows through A2A protocol")
except Exception as e:
    logger.error(f"Failed to register API proxy: {e}")
```

---

## 🏗️ Implementation Architecture

### Before (Current State)

```
UI → Direct API Endpoints → Agents
External → A2A Endpoints → CapabilityRouter → Agents
```

### After (Sprint 7 - Option B: Backend Proxy)

```
UI → API Proxy ──┐
                 ├→ A2A Endpoints → CapabilityRouter → Agents
External ────────┘
```

### After (Sprint 7 - Option C: Hybrid - Full A2A)

```
UI (with token) ──┐
                  ├→ A2A Endpoints → CapabilityRouter → Agents
External ─────────┘
```

---

## 📝 Implementation Tasks

### Phase 1: Backend Proxy (Minimal UI Changes)

- [ ] Create `api_proxy.py` with internal token management
- [ ] Implement `/api/upload` proxy to `/a2a/execute/document_processing`
- [ ] Implement `/api/search` proxy to `/a2a/execute/vector_search`
- [ ] Register proxy routes in `server.py`
- [ ] Test internal token generation
- [ ] Test proxy functionality
- [ ] Update mta.yaml with internal client credentials (optional)

### Phase 2: UI Token Management (Future Enhancement)

- [ ] Add token service in UI
- [ ] Modify upload controller to use A2A endpoint directly
- [ ] Modify search controller to use A2A endpoint directly
- [ ] Update request/response format handling
- [ ] Remove API proxy layer (optional)

### Phase 3: Testing & Validation

- [ ] Test UI upload via proxy
- [ ] Test UI search via proxy
- [ ] Test external agent access (unchanged)
- [ ] Verify all operations use A2A protocol
- [ ] Performance testing
- [ ] Error handling validation

---

## 🎯 Benefits of This Approach

### Immediate Benefits (Phase 1 - Backend Proxy)

✅ **Unified architecture** - All operations flow through A2A  
✅ **No UI changes** - Maintains backward compatibility  
✅ **Single code path** - A2A protocol handles all logic  
✅ **Consistent monitoring** - All operations logged through A2A  
✅ **Easy debugging** - Single entry point for all operations

### Future Benefits (Phase 2 - Direct A2A)

✅ **Simplified architecture** - Remove proxy layer  
✅ **Better performance** - Direct A2A calls from UI  
✅ **Consistent auth** - OAuth2 everywhere

---

## 🔧 Configuration Changes

### Environment Variables to Add

```yaml
# In mta.yaml - earningsai-backend module
A2A_INTERNAL_CLIENT_ID: ${generated-client-id}
A2A_INTERNAL_CLIENT_SECRET: ${generated-client-secret}
A2A_INTERNAL_MODE: true # Enable internal proxy mode
```

### XSUAA Configuration Update

```json
// xs-security.json - Add internal UI scope
{
  "scopes": [
    {
      "name": "$XSAPPNAME.internal",
      "description": "Internal UI access to A2A endpoints"
    }
  ]
}
```

---

## 📊 Rollout Strategy

### Step 1: Implement Backend Proxy (This Sprint)

- Create proxy layer
- Test internally
- Deploy to production
- UI continues working unchanged

### Step 2: Monitor & Optimize

- Monitor proxy performance
- Identify bottlenecks
- Optimize token caching

### Step 3: Migrate UI (Future Sprint)

- Add token management to UI
- Direct A2A calls from UI
- Remove proxy layer

---

## 🎉 Success Criteria

### Sprint 7 Complete When:

✅ All UI operations route through A2A protocol (via proxy)  
✅ External agents continue working via A2A  
✅ Single code path for all operations  
✅ No regression in UI functionality  
✅ Performance within acceptable range  
✅ Comprehensive testing passed  
✅ Documentation updated

---

## 📞 Decision Points

### Recommended Approach: **Option B - Backend Proxy**

**Why?**

1. **No UI changes required** - Deploy immediately
2. **Maintains backward compatibility** - UI keeps working
3. **Achieves unified architecture** - All through A2A
4. **Can evolve to full A2A later** - When ready

### Alternative: **Option C - Full A2A from UI**

- More work upfront
- Better long-term architecture
- Requires UI changes and testing

**Your choice - which approach do you prefer?**

---

## 🚀 Ready to Implement?

Once you confirm the approach (Backend Proxy recommended), we can start implementing:

1. Create `api_proxy.py`
2. Implement internal token management
3. Add proxy routes
4. Test and deploy

All operations will then flow through A2A protocol! 🎊
