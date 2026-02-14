# UI to Orchestrator Agent Discovery - Design Document

## Current Architecture Analysis

### Existing Flow (Current Implementation)

```
UI Chat Input
    ↓
    POST /api/chat/agentic
    ↓
server.py: chat_agentic()
    ↓
agent_system.py: process_query_with_agents()
    ↓
LangGraph Workflow:
    • orchestrator_agent (query classification)
    • research_agent (vector search)
    • financial_expert_agent (validation)
    • report_writer_agent (response generation)
    • critic_agent (quality check)
    ↓
    Response back to UI
```

## Problem Statement

**Current State**: The orchestrator agent (`agent_system.py`) handles query classification and routing, but it does NOT discover other agents dynamically.

**Desired State**: When a user enters a prompt, the request should:

1. Go to an orchestrator agent
2. The orchestrator discovers available agents (internal + A2A external)
3. Routes to appropriate specialized agents based on capabilities
4. Returns integrated response

## Key Components Analysis

### 1. **UI Layer** (`earningsai-ui/webapp/controller/Chat.controller.js`)

- **Entry Point**: `onSendMessage()` function
- **Current Endpoint**: `POST /api/chat/agentic`
- **Payload**: `{ message: string, session_id: string }`

### 2. **Backend Entry** (`earningsai-backend/server.py`)

- **Route**: `@app.route('/api/chat/agentic', methods=['POST'])`
- **Handler**: `chat_agentic()`
- **Calls**: `process_query_with_agents()` from `agent_system.py`

### 3. **Agent System** (`earningsai-backend/agent_system.py`)

- **Main Function**: `process_query_with_agents()`
- **Agents**:
  - `orchestrator_agent` - Query classification
  - `research_agent` - Vector search
  - `financial_expert_agent` - Validation
  - `report_writer_agent` - Response formatting
  - `critic_agent` - Quality check
  - `document_promoter_agent` - Session document management

### 4. **Supervisor Agent** (`earningsai-backend/agents/supervisor_agent.py`)

- **Purpose**: Alternative orchestrator with A2A integration
- **Key Methods**:
  - `classify_and_route()` - Query classification
  - `_check_external_agent_availability()` - A2A agent discovery
  - `call_external_agent()` - A2A agent invocation
- **Status**: EXISTS but NOT currently used by main flow

### 5. **A2A Integration** (`earningsai-backend/a2a/`)

- **Registry**: `registry.py` - Local agent registry
- **Client**: `a2a_client.py` - Discovers and calls remote agents
- **Server**: `a2a_server.py` - Exposes local agents via A2A
- **Status**: Fully implemented and registered in `server.py`

## Design Solution

### Option 1: Integrate SupervisorAgent into Existing Flow (RECOMMENDED)

**Pros**:

- Minimal changes to UI
- Leverages existing agent_system.py workflow
- Adds A2A discovery capability to current orchestrator

**Cons**:

- Need to merge two orchestrator implementations

**Implementation**:

#### Step 1: Enhance `orchestrator_agent` in `agent_system.py`

```python
# In agent_system.py - orchestrator_agent()

from agents.supervisor_agent import SupervisorAgent

# Initialize supervisor (singleton)
_supervisor_instance = None

def get_supervisor():
    global _supervisor_instance
    if _supervisor_instance is None:
        _supervisor_instance = SupervisorAgent(enable_a2a=True)
    return _supervisor_instance

def orchestrator_agent(state: AgentState) -> AgentState:
    """
    Enhanced orchestrator with A2A agent discovery.
    """
    logger.info("🎯 ORCHESTRATOR AGENT: Analyzing query and discovering agents")

    supervisor = get_supervisor()

    # 1. Classify query intent
    query_intent = supervisor._classify_query(state["user_query"])
    state["analysis_types"] = [query_intent]

    # 2. Check for external agents via A2A
    capability = _map_intent_to_capability(query_intent)
    external_agents = supervisor._check_external_agent_availability(capability)

    # 3. Decide routing (internal vs external)
    if external_agents and supervisor._should_delegate_to_external(capability, state):
        logger.info(f"🌐 Discovered external agent for {capability}")
        state["next_agent"] = "external_agent"
        state["external_capability"] = capability
    else:
        # Use internal agents
        state["next_agent"] = "research"

    return state

def _map_intent_to_capability(intent: str) -> str:
    """Map query intent to A2A capability"""
    mapping = {
        "financial_analysis": "financial_analysis",
        "comparison": "comparison_analysis",
        "trend_analysis": "trend_analysis"
    }
    return mapping.get(intent, "general_query")
```

#### Step 2: Add External Agent Node to Workflow

```python
# In agent_system.py - build_agent_workflow()

def external_agent_node(state: AgentState) -> AgentState:
    """
    Call external agent via A2A protocol.
    """
    logger.info("🌐 EXTERNAL AGENT: Calling A2A agent")

    supervisor = get_supervisor()
    state = supervisor.call_external_agent(state)

    # Route to report writer to integrate results
    state["next_agent"] = "report_writer"
    return state

def build_agent_workflow() -> StateGraph:
    workflow = StateGraph(AgentState)

    # Add nodes
    workflow.add_node("orchestrator", orchestrator_agent)
    workflow.add_node("research", research_agent)
    workflow.add_node("external_agent", external_agent_node)  # NEW
    workflow.add_node("financial_expert", financial_expert_agent)
    workflow.add_node("report_writer", report_writer_agent)
    workflow.add_node("critic", critic_agent)

    # Routing
    workflow.add_conditional_edges(
        "orchestrator",
        route_next_agent,
        {
            "research": "research",
            "external_agent": "external_agent",  # NEW
            END: END
        }
    )

    workflow.add_conditional_edges(
        "external_agent",
        route_next_agent,
        {
            "report_writer": "report_writer",
            END: END
        }
    )

    # ... rest of workflow
```

#### Step 3: Update AgentState Type

```python
# In agent_system.py - AgentState definition

class AgentState(TypedDict):
    # ... existing fields ...

    # A2A Integration (NEW)
    external_capability: Optional[str]  # Capability to request
    external_agent_result: Optional[Dict[str, Any]]  # Result from A2A call
    discovered_agents: Annotated[List[Dict], operator.add]  # Agents found
```

### Option 2: Replace with Pure SupervisorAgent (Alternative)

**Pros**:

- Cleaner architecture
- Full A2A integration from start
- Uses existing SupervisorAgent

**Cons**:

- More refactoring required
- Need to migrate specialized agents

**Implementation**: Use `SupervisorAgent.classify_and_route()` as main entry point instead of LangGraph workflow.

## Detailed Integration Points

### Where to Write Code

#### 1. **agent_system.py** (Primary Changes)

- **Line ~540**: Add `get_supervisor()` helper
- **Line ~560**: Enhance `orchestrator_agent()`
- **Line ~800**: Add `external_agent_node()`
- **Line ~900**: Update `build_agent_workflow()`
- **Line ~50**: Update `AgentState` TypedDict

#### 2. **agents/supervisor_agent.py** (Minor Enhancements)

- **Line ~150**: Improve `_check_external_agent_availability()`
- **Line ~200**: Enhance `_should_delegate_to_external()`
- **Line ~250**: Optimize `call_external_agent()`

#### 3. **server.py** (Minimal/No Changes)

- Current flow is correct
- No changes needed if using Option 1

#### 4. **UI Chat.controller.js** (No Changes)

- Existing implementation is correct
- Response handling already supports metadata

## Implementation Plan

### Phase 1: Core Integration (Option 1)

1. ✅ Create this design document
2. ⬜ Add SupervisorAgent import to agent_system.py
3. ⬜ Enhance orchestrator_agent with A2A discovery
4. ⬜ Add external_agent_node to workflow
5. ⬜ Update AgentState with A2A fields
6. ⬜ Test internal agent routing (no changes)

### Phase 2: A2A Discovery

7. ⬜ Implement agent discovery in orchestrator
8. ⬜ Add capability mapping logic
9. ⬜ Test with local registry agents
10. ⬜ Test with remote registry (if configured)

### Phase 3: External Agent Routing

11. ⬜ Implement routing decision logic
12. ⬜ Test external agent calls via A2A
13. ⬜ Integrate external results with internal flow
14. ⬜ Add error handling for A2A failures

### Phase 4: UI Enhancements (Optional)

15. ⬜ Display discovered agents in UI
16. ⬜ Show agent routing decisions
17. ⬜ Add agent selection preference

## Key Design Decisions

### 1. **Orchestrator Location**

- **Decision**: Enhance existing `orchestrator_agent` in `agent_system.py`
- **Rationale**: Minimal disruption, leverages LangGraph workflow

### 2. **A2A Integration Point**

- **Decision**: Use `SupervisorAgent` as helper, not replacement
- **Rationale**: Preserve existing agent workflow, add A2A as capability

### 3. **Discovery Timing**

- **Decision**: Discover agents during orchestrator phase
- **Rationale**: Early discovery allows informed routing decisions

### 4. **Fallback Strategy**

- **Decision**: Always have internal agent fallback
- **Rationale**: Ensures system works even if A2A unavailable

### 5. **Session Context**

- **Decision**: Pass session_id through entire workflow
- **Rationale**: Maintain session document isolation

## Testing Strategy

### Unit Tests

1. Test orchestrator with A2A disabled (existing behavior)
2. Test orchestrator with A2A enabled (new behavior)
3. Test external agent node independently
4. Test capability mapping

### Integration Tests

1. End-to-end flow: UI → Orchestrator → Internal Agent
2. End-to-end flow: UI → Orchestrator → External Agent
3. Mixed flow: UI → Orchestrator → Internal + External
4. Error scenarios: A2A timeout, agent not found

### Manual Tests

1. Submit financial query → verify agent routing
2. Check A2A registry → verify agent discovery
3. Monitor logs → verify orchestrator decisions
4. Test with/without A2A_REGISTRY_URL env var

## Configuration

### Environment Variables

```bash
# Optional: Remote A2A registry
A2A_REGISTRY_URL=http://registry.example.com:8000

# Agent behavior flags
ENABLE_A2A_DISCOVERY=true
PREFER_EXTERNAL_AGENTS=false
```

### Agent Card (agent_card.json)

Already exists and registered in `server.py`:

- `/a2a/card` - Agent discovery endpoint
- `/a2a/execute` - Agent execution endpoint

## Success Criteria

✅ **Must Have**:

1. Orchestrator discovers internal agents (no regression)
2. Orchestrator discovers A2A agents (new capability)
3. Routes to internal agents by default
4. Routes to external agents when beneficial
5. Handles A2A failures gracefully

✅ **Should Have**:

1. Logs show agent discovery process
2. UI displays which agents were used
3. Response metadata includes routing decisions
4. Performance: <100ms overhead for discovery

✅ **Nice to Have**:

1. UI visualizes agent workflow
2. User can prefer internal/external agents
3. Caching of agent discovery results
4. Load balancing across multiple external agents

## Risk Mitigation

### Risk 1: A2A Registry Unavailable

- **Mitigation**: Fallback to internal agents immediately
- **Detection**: Timeout after 2 seconds

### Risk 2: External Agent Returns Invalid Data

- **Mitigation**: Validate response schema, fallback if invalid
- **Detection**: JSON schema validation

### Risk 3: Performance Degradation

- **Mitigation**: Cache agent discovery for 5 minutes
- **Detection**: Monitor response time metrics

### Risk 4: Breaking Existing Functionality

- **Mitigation**: Feature flag for A2A (disabled by default)
- **Detection**: Comprehensive regression tests

## Next Steps

After reviewing this design, we can proceed with:

1. **Phase 1 Implementation**: Core integration (Steps 2-6)
2. **Code Review**: Review changes before Phase 2
3. **Testing**: Execute test strategy
4. **Deployment**: Feature flag rollout

---

**Document Status**: ✅ Design Complete - Ready for Implementation Review
**Last Updated**: 2026-01-07
**Author**: AI Assistant (Cline)
