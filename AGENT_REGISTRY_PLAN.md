# Agent Registry Integration Plan

## Current Status

✅ **A2A Agent Registry is FULLY IMPLEMENTED** (`earningsai-backend/a2a/registry.py`)

### Existing Features

- Agent registration and discovery
- Capability-based filtering
- Health status tracking
- Auto self-registration
- RESTful API endpoints

### Current Deployment

- Document Processing Agent is self-registered
- Registry type: **private** (in-memory, single application)
- Endpoints available at `/registry/*`

---

## Integration Phases

### Phase 1: Connect UI to Registry (Immediate)

**Objective**: Make Home screen show real agents from registry instead of hardcoded count

**Changes Needed**:

1. **Update Backend** (`server.py`):

   - Modify `/api/dashboard/stats` endpoint
   - Call registry to get active agent count: `_registry.get_registry_info()`
   - Return real agent data

2. **Update Home Controller** (`Home.controller.js`):

   - Already fetches from `/api/dashboard/stats`
   - No changes needed (already dynamic)

3. **Update Home View** (`Home.view.xml`):
   - Already bound to `{app>/dashboardStats/activeAgents}`
   - Will automatically update when backend returns real count

**Result**: Home screen will show "1 Agent" (your Document Processing Agent)

---

### Phase 2: Agent List View (Near Future)

**Objective**: Show detailed list of all registered agents

**New Features**:

1. **New UI Screen**: "Agent Directory"

   - List all registered agents
   - Show capabilities per agent
   - Status indicators (active/unhealthy)
   - Click to view agent details

2. **New Backend Endpoint**:

   - `GET /api/agents/list` - Wrapper for registry
   - Returns agent cards with capabilities

3. **Navigation**:
   - Add "Agents" tile to Home screen
   - Links to Agent Directory

---

### Phase 3: Multi-Agent Ecosystem (Future)

**Objective**: Support multiple agents across infrastructure

**Capabilities**:

1. **Agent Discovery**:

   - New agents auto-register when deployed
   - UI automatically shows new agents
   - No manual configuration needed

2. **Agent Types** (Examples):

   - Document Processing Agent (current)
   - Data Analysis Agent (future)
   - Report Generation Agent (future)
   - Integration Agent (future)
   - Custom Agents (extensible)

3. **Registry Modes**:
   - **Private** (current): In-memory, single application
   - **Database**: Persist to HANA (survives restarts)
   - **Public**: Distributed registry across services

---

## Technical Architecture

### Current Registry Flow

```
Application Startup
    ↓
init_local_registry()
    ↓
Load agent_card.json
    ↓
Register in _registry
    ↓
Agent appears in registry
    ↓
UI can query /registry/agents
```

### Agent Card Structure

```json
{
  "agentCard": {
    "id": "earningsai-document-agent",
    "name": "Document Processing Agent",
    "description": "...",
    "version": "1.0.0",
    "capabilities": [
      {
        "name": "document_processing",
        "description": "...",
        "input_schema": {...},
        "output_schema": {...}
      },
      ...
    ]
  }
}
```

### Future: Adding New Agents

**Step 1**: Create new agent with agent_card.json
**Step 2**: Deploy agent
**Step 3**: Agent auto-registers with registry
**Step 4**: UI automatically shows new agent

**No manual updates needed!**

---

## Registry API Reference

### List All Agents

```
GET /registry/agents
Response: { agents: [...], total: 1 }
```

### Get Agent By ID

```
GET /registry/agents/<id>
Response: { agentCard: {...} }
```

### Register New Agent

```
POST /registry/agents
Body: { agentCard: {...} }
```

### Get Registry Stats

```
GET /registry/info
Response: {
  registry_type: "private",
  total_agents: 1,
  active_agents: 1,
  unhealthy_agents: 0
}
```

---

## Implementation Priority

### Immediate (Phase 1):

1. Connect Home screen to registry ✅ (Ready to implement)
2. Show real agent count from registry
3. Deploy and test

### Short-term (Phase 2):

1. Create Agent Directory screen
2. List all agents with capabilities
3. Agent health indicators

### Long-term (Phase 3):

1. Database-backed registry (persist to HANA)
2. Multi-agent orchestration
3. Agent-to-agent communication
4. Distributed agent network

---

## Benefits of This Approach

1. **Scalability**: Easy to add new agents
2. **Flexibility**: Agents can be in different services
3. **Discoverability**: UI automatically finds agents
4. **Maintainability**: No hardcoded agent lists
5. **A2A Standard**: Follows Agent-to-Agent protocol
6. **Future-proof**: Ready for distributed systems

---

## Next Steps

1. ✅ Wait for v1.0.32 deployment to complete
2. ✅ Fix Task Tracking issue (file uploads now create A2A tasks)
3. ⏭️ Connect Home screen to registry
4. ⏭️ Test agent metrics with real data
5. ⏭️ Plan Phase 2 (Agent Directory)

---

**Your idea is spot-on! The registry infrastructure is already there and ready to use.** 🎯
