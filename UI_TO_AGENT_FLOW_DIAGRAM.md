# UI to Agent Discovery - Complete Code Flow 🔄

**Step-by-step execution trace from UI prompt to agent discovery**

---

## 📝 Step 1: User Types Prompt in UI

**File:** `earningsai-ui/webapp/controller/Chat.controller.js`

### Code Executed:

```javascript
onSendMessage: function () {
    var oModel = this.getModel("app");
    var sMessage = oModel.getProperty("/currentMessage");

    // Add user message to chat
    aMessages.push({
        type: "user",
        content: "<p>" + this._escapeHtml(sMessage) + "</p>",
        // ...
    });

    // Add "processing" message
    aMessages.push({
        type: "agent",
        content: "<p>🔍 Processing your request...</p>",
        status: "processing"
    });

    // Get session ID
    var sessionId = oModel.getProperty("/sessionId");

    // 👉 MAKE HTTP REQUEST TO BACKEND
    fetch("/api/chat/agentic", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
            message: sMessage,
            session_id: sessionId
        })
    })
    .then(response => response.json())
    .then(oData => {
        this._handleChatResponse(oData, sMessage);
    });
}
```

**What happens:**

1. Gets user's message from input field
2. Adds it to chat display
3. Shows "Processing..." message
4. **Sends POST request to `/api/chat/agentic`**

---

## 🚀 Step 2: Request Hits Backend API

**File:** `earningsai-backend/server.py`

### Code Executed (Line ~1310):

```python
@app.route('/api/chat/agentic', methods=['POST'])
@require_auth
def chat_agentic():
    """Process chat queries using the multi-agent system."""

    data = request.get_json()
    user_input = data.get('message', '')
    session_id = data.get('session_id', 'default')

    logger.info(f"Processing query with session_id: {session_id}")

    # 👉 CALL AGENT SYSTEM
    result = process_query_with_agents(
        user_input,
        transcript_store=transcript_store,
        non_transcript_store=non_transcript_store,
        excel_non_transcript_store=excel_non_transcript_store,
        session_id=session_id
    )

    return jsonify(result), 200
```

**What happens:**

1. Receives POST request with message and session_id
2. Extracts query text
3. **Calls `process_query_with_agents()` function**

---

## 🤖 Step 3: Agent System Initializes

**File:** `earningsai-backend/agent_system.py`

### Code Executed (Line ~1460):

```python
def process_query_with_agents(
    query: str,
    transcript_store=None,
    non_transcript_store=None,
    excel_non_transcript_store=None,
    session_id: str = "default"
) -> Dict[str, Any]:
    """Process a user query using the multi-agent system."""

    logger.info("=" * 80)
    logger.info(f"🤖 AGENTIC PROCESSING: {query}")
    logger.info(f"📂 Session ID: {session_id}")
    logger.info("=" * 80)

    # Set vector stores
    AgentTools.transcript_store = transcript_store
    AgentTools.non_transcript_store = non_transcript_store
    AgentTools.excel_non_transcript_store = excel_non_transcript_store

    # 👉 CREATE INITIAL STATE
    initial_state = AgentState(
        user_query=query,
        session_id=session_id,
        discovered_agents=None,  # Will be populated by orchestrator
        # ... other fields
    )

    # 👉 BUILD WORKFLOW
    workflow = build_agent_workflow()

    # 👉 EXECUTE WORKFLOW (starts with orchestrator)
    final_state = workflow.invoke(initial_state)

    return {
        "result": final_state.get("final_response"),
        "metadata": {
            "agents_used": final_state["agents_used"],
            "discovered_agents": final_state.get("discovered_agents")
        }
    }
```

**What happens:**

1. Logs query start
2. Creates initial state with your query
3. Builds the workflow graph
4. **Invokes workflow - starts at orchestrator agent**

---

## 🎯 Step 4: Orchestrator Agent - AGENT DISCOVERY!

**File:** `earningsai-backend/agent_system.py`

### Code Executed (Line ~488):

```python
def orchestrator_agent(state: AgentState) -> AgentState:
    """
    Orchestrator Agent: Coordinates workflow and discovers agents.
    """
    logger.info("🎯 ORCHESTRATOR AGENT: Analyzing query and planning workflow")

    query = state["user_query"]

    # ✨ NEW CODE - PHASE 1: AGENT DISCOVERY VIA A2A ✨
    try:
        # 👉 GET SUPERVISOR SINGLETON
        supervisor = get_supervisor()

        if supervisor.enable_a2a:
            # 👉 DISCOVER AGENTS FROM REGISTRY
            from a2a.registry import _registry
            discovered = _registry.list_agents()

            # 👉 STORE IN STATE
            state["discovered_agents"] = discovered

            logger.info(f"🔍 Discovered {len(discovered)} agents via A2A")

            # 👉 LOG EACH AGENT'S CAPABILITIES
            for agent_data in discovered:
                agent_card = agent_data.get('agentCard', {})
                agent_id = agent_card.get('id', 'unknown')
                capabilities = [cap.get('name') for cap in agent_card.get('capabilities', [])]
                logger.info(f"   - Agent: {agent_id}, Capabilities: {capabilities}")

    except Exception as e:
        logger.warning(f"Agent discovery failed: {e}")
        state["discovered_agents"] = []

    # Continue with rest of orchestrator logic...
    # (Check for save intent, parse query, route to next agent)

    return state
```

**What happens:**

1. **Calls `get_supervisor()`** - creates/retrieves SupervisorAgent singleton
2. **Queries A2A registry** - `_registry.list_agents()`
3. **Stores discovered agents in state** - `state["discovered_agents"] = discovered`
4. **Logs all discovered agents and their capabilities**
5. Continues with normal orchestrator logic (routing, etc.)

---

## 🔍 Step 5: Get Supervisor Singleton

**File:** `earningsai-backend/agent_system.py`

### Code Executed (Line ~471):

```python
_supervisor_instance = None

def get_supervisor() -> SupervisorAgent:
    """Get or create the supervisor agent singleton."""
    global _supervisor_instance

    if _supervisor_instance is None:
        # 👉 CREATE SUPERVISOR WITH A2A ENABLED
        _supervisor_instance = SupervisorAgent(enable_a2a=True)
        logger.info("✨ Supervisor Agent initialized for agent discovery")

    return _supervisor_instance
```

**What happens:**

1. Checks if supervisor already exists
2. If not, creates new `SupervisorAgent` with A2A enabled
3. Logs initialization
4. Returns supervisor instance

---

## 📋 Step 6: Query A2A Registry

**File:** `earningsai-backend/a2a/registry.py`

### Code Executed (Line ~82):

```python
class AgentRegistry:
    """Manages agent registration and discovery."""

    def list_agents(self, capability: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        List all registered agents, optionally filtered by capability.
        """
        agents = []

        # 👉 ITERATE THROUGH REGISTERED AGENTS
        for agent_id, agent_data in self.agents.items():
            agent_card = agent_data['agent_card']

            # Filter by capability if specified
            if capability:
                capabilities = agent_card.get('agentCard', {}).get('capabilities', [])
                has_capability = any(
                    cap.get('name') == capability for cap in capabilities
                )
                if not has_capability:
                    continue

            # 👉 ADD TO RESULTS
            agents.append(agent_card)

        logger.info(f"Listed {len(agents)} agents (capability filter: {capability})")
        return agents

# Global registry instance
_registry = AgentRegistry()
```

**What happens:**

1. Retrieves all registered agents from in-memory registry
2. Optionally filters by capability
3. Returns list of agent cards with metadata

---

## 📊 Step 7: Agent Card Contents

**File:** `earningsai-backend/a2a/agent_card.json`

```json
{
  "agentCard": {
    "id": "earningsai-ecosystem-agent",
    "name": "EarningsAI Ecosystem Agent",
    "description": "Multi-capability agent for financial document processing",
    "capabilities": [
      {
        "name": "document_processing",
        "description": "Process and analyze financial documents"
      },
      {
        "name": "vector_search",
        "description": "Semantic search across document embeddings"
      },
      {
        "name": "excel_analysis",
        "description": "Analyze and query Excel spreadsheets"
      },
      {
        "name": "dublin_core_metadata",
        "description": "Extract Dublin Core metadata from documents"
      }
    ],
    "endpoint": "http://localhost:5000/a2a/execute",
    "version": "1.0.0"
  }
}
```

---

## 📤 Step 8: Workflow Continues

**After agent discovery, the orchestrator continues:**

1. **Routes to research agent** (if needed)
2. **Research agent searches documents**
3. **Financial expert validates data**
4. **Report writer generates response**
5. **Returns to backend**

---

## 🔙 Step 9: Response Returns to UI

**File:** `earningsai-ui/webapp/controller/Chat.controller.js`

### Code Executed:

```javascript
_handleChatResponse: function(oResponse, sOriginalMessage) {
    var oModel = this.getModel("app");
    var aMessages = oModel.getProperty("/messages");

    // Remove "processing" message
    aMessages.pop();

    // Add agent response
    var sContent = oResponse.result;
    var oMetadata = oResponse.metadata || {};

    // 👉 STORE AGENT METADATA
    if (oMetadata.agents_used) {
        oModel.setProperty("/lastAgentsUsed", oMetadata.agents_used);
    }
    if (oMetadata.discovered_agents) {
        oModel.setProperty("/discoveredAgents", oMetadata.discovered_agents);
    }

    // Add to chat
    aMessages.push({
        type: "agent",
        content: sContent,
        metadata: oMetadata
    });

    // 👉 LOG AGENT ACTIVITY
    if (oMetadata.agents_used) {
        console.log("🤖 Agents Used:", oMetadata.agents_used.join(" → "));
    }
}
```

**What happens:**

1. Receives response from backend
2. Stores agent metadata in model
3. Displays response in chat
4. Logs agent workflow in browser console

---

## 🎯 Summary: Complete Flow

```
┌─────────────────────────────────────────────────────────────────┐
│ 1. USER TYPES PROMPT IN UI                                      │
│    Chat.controller.js::onSendMessage()                          │
│    → fetch("/api/chat/agentic", {message, session_id})         │
└────────────────────────┬────────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│ 2. BACKEND RECEIVES REQUEST                                     │
│    server.py::chat_agentic()                                    │
│    → process_query_with_agents(query, session_id)              │
└────────────────────────┬────────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│ 3. AGENT SYSTEM INITIALIZES                                     │
│    agent_system.py::process_query_with_agents()                 │
│    → workflow = build_agent_workflow()                          │
│    → workflow.invoke(initial_state)                             │
└────────────────────────┬────────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│ 4. ORCHESTRATOR AGENT STARTS (entry point)                      │
│    agent_system.py::orchestrator_agent()                        │
│    ┌─────────────────────────────────────────────────────────┐ │
│    │ ✨ PHASE 1: AGENT DISCOVERY (NEW!)                      │ │
│    │                                                           │ │
│    │ supervisor = get_supervisor()                            │ │
│    │    ↓                                                     │ │
│    │ discovered = _registry.list_agents()                    │ │
│    │    ↓                                                     │ │
│    │ state["discovered_agents"] = discovered                 │ │
│    │    ↓                                                     │ │
│    │ logger.info("Discovered X agents")                      │ │
│    │    ↓                                                     │ │
│    │ for each agent:                                         │ │
│    │   logger.info("Agent: {id}, Capabilities: {caps}")     │ │
│    └─────────────────────────────────────────────────────────┘ │
│                                                                 │
│    Then continues with normal orchestrator logic:              │
│    - Check for save intent                                     │
│    - Parse query                                               │
│    - Route to next agent (research, external_agent, etc.)     │
└────────────────────────┬────────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│ 5. WORKFLOW CONTINUES THROUGH OTHER AGENTS                      │
│    research → financial_expert → report_writer → END           │
└────────────────────────┬────────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│ 6. RESPONSE RETURNS TO UI                                       │
│    Chat.controller.js::_handleChatResponse()                    │
│    → Display response in chat                                   │
│    → Store discovered_agents in model                           │
│    → Log agents used in console                                 │
└─────────────────────────────────────────────────────────────────┘
```

---

## 🔍 Key Code Locations

| Step | File                 | Line     | Function/Section              |
| ---- | -------------------- | -------- | ----------------------------- |
| 1    | `Chat.controller.js` | ~45      | `onSendMessage()`             |
| 2    | `server.py`          | ~1310    | `chat_agentic()`              |
| 3    | `agent_system.py`    | ~1460    | `process_query_with_agents()` |
| 4    | `agent_system.py`    | ~488     | `orchestrator_agent()`        |
| 4a   | `agent_system.py`    | ~471     | `get_supervisor()`            |
| 4b   | `agent_system.py`    | ~500-517 | Agent discovery block (NEW!)  |
| 5    | `registry.py`        | ~82      | `list_agents()`               |
| 6    | `Chat.controller.js` | ~200     | `_handleChatResponse()`       |

---

## 📋 What Gets Logged

### Backend Logs:

```
🎯 ORCHESTRATOR AGENT: Analyzing query and planning workflow
✨ Supervisor Agent initialized for agent discovery
🔍 Discovered 1 agents via A2A
   - Agent: earningsai-ecosystem-agent, Capabilities: ['document_processing', 'vector_search', 'excel_analysis', 'dublin_core_metadata']
→ Routing to Research Agent (transcript needed)
```

### Browser Console Logs:

```javascript
🤖 Agents Used: orchestrator → research → financial_expert → report_writer
📊 Confidence: 0.8
⏱️ Processing Time: 2345ms
```

---

## ✅ Verification Steps

To confirm agent discovery is working:

1. **Check backend logs** for:

   - "Supervisor Agent initialized"
   - "Discovered X agents via A2A"
   - Agent IDs and capabilities listed

2. **Check browser console** for:

   - "Agents Used: orchestrator → ..."
   - Metadata object with discovered_agents

3. **Check response metadata**:
   ```javascript
   response.metadata.discovered_agents;
   // Should contain array of agent cards
   ```

---

**Implementation Status:** ✅ Complete  
**Ready for Testing:** Yes  
**Next Step:** Test with actual query and verify logs
