# A2A Orchestrator Architecture - Dynamic Agent Discovery & Routing

**Date**: January 7, 2026, 6:35 AM IST  
**Vision**: Agent Orchestrator dynamically discovers capabilities and routes requests  
**Status**: Design Phase - Ready for Implementation

---

## Your Vision - Correct Understanding ✅

### Ideal Flow (What You Want)

```
┌─────────────────────────────────────────────────────────────┐
│  USER enters prompt in UI:                                   │
│  "What are the Q1 2025 earnings for tech companies?"        │
└────────────────────────┬────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────┐
│  UI → POST /api/chat                                         │
│  { message, session_id }                                     │
└────────────────────────┬────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────┐
│  API Proxy → /a2a/execute                                    │
│  { capability: "orchestrate", input: {query, session_id} }  │
└────────────────────────┬────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────┐
│  🎯 AGENT ORCHESTRATOR (Central Intelligence)               │
│                                                               │
│  Step 1: Query Intent Analysis                               │
│  ├─ "earnings" → financial data query                        │
│  ├─ "tech companies" → needs filtering                       │
│  └─ "Q1 2025" → time-bound query                            │
│                                                               │
│  Step 2: Discover Available Agents                           │
│  ├─ Query Registry: GET /registry/agents                     │
│  ├─ Analyze Agent Cards (capabilities)                       │
│  └─ Match capabilities to intent                             │
│                                                               │
│  Step 3: Select Best Agent(s)                                │
│  ├─ Option 1: vector_search (semantic search)               │
│  ├─ Option 2: excel_analysis (if data in Excel)             │
│  └─ Selected: vector_search agent                            │
│                                                               │
│  Step 4: Execute via A2A Protocol                            │
│  ├─ POST /a2a/execute with selected capability               │
│  ├─ capability: "vector_search"                              │
│  └─ input: {query, filters: {date: "Q1 2025"}}             │
└────────────────────────┬────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────┐
│  CapabilityRouter → vector_search agent                      │
│  Returns: search results                                     │
└────────────────────────┬────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────┐
│  Orchestrator aggregates results                             │
│  Formats response for UI                                     │
└────────────────────────┬────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────┐
│  Response → API Proxy → UI                                   │
│  User sees: "Here are the Q1 2025 earnings..."              │
└─────────────────────────────────────────────────────────────┘
```

---

## Key Components

### 1. **Agent Orchestrator** (New Component Needed)

**Purpose**: Central intelligence that discovers and routes to appropriate agents

**Location**: `earningsai-backend/a2a/orchestrator.py`

**Responsibilities**:

- Analyze user query intent
- Query agent registry for available capabilities
- Match query requirements to agent capabilities
- Select best agent(s) for the task
- Execute via A2A protocol
- Aggregate results from multiple agents if needed
- Handle failures and fallbacks

**Core Logic**:

```python
class AgentOrchestrator:
    def __init__(self, registry: AgentRegistry):
        self.registry = registry
        self.llm = # LLM for intent analysis

    def orchestrate(self, query: str, session_id: str) -> Dict[str, Any]:
        # Step 1: Analyze intent
        intent = self.analyze_intent(query)

        # Step 2: Discover agents
        available_agents = self.registry.list_agents()

        # Step 3: Match capabilities
        matched_agents = self.match_capabilities(intent, available_agents)

        # Step 4: Select best agent(s)
        selected_agent = self.select_agent(matched_agents, intent)

        # Step 5: Execute
        result = self.execute_capability(selected_agent, query, session_id)

        return result
```

### 2. **Agent Registry** (Already Exists ✅)

**Location**: `earningsai-backend/a2a/registry.py`

**Current Capabilities**:

- ✅ Register agents with capability cards
- ✅ List all agents: `GET /registry/agents`
- ✅ Filter by capability: `GET /registry/agents?capability=vector_search`
- ✅ Get specific agent: `GET /registry/agents/{id}`
- ✅ In-memory storage (works for single instance)

**Agent Card Structure** (Already Defined ✅):

```json
{
  "agentCard": {
    "id": "earningsai-ecosystem-agent",
    "capabilities": [
      {
        "name": "document_processing",
        "description": "Process PDF, Excel, text, and image documents",
        "input_schema": {...},
        "output_schema": {...}
      },
      {
        "name": "vector_search",
        "description": "Semantic search across embedded documents",
        "input_schema": {...},
        "output_schema": {...}
      },
      {
        "name": "excel_analysis",
        "description": "Analyze Excel data using Coda framework",
        "input_schema": {...},
        "output_schema": {...}
      },
      {
        "name": "dublin_core_metadata",
        "description": "Extract Dublin Core metadata",
        "input_schema": {...},
        "output_schema": {...}
      }
    ]
  }
}
```

### 3. **Capability Router** (Already Exists ✅)

**Location**: `earningsai-backend/a2a/capability_router.py`

**Current Capabilities**:

- ✅ Routes to: document_processing, vector_search, excel_analysis, dublin_core_metadata
- ✅ Integrates with existing agent_system.py
- ✅ Returns standardized A2A responses

**Needs**:

- Add orchestrator capability handler
- Support multi-agent workflows

---

## Implementation Design

### Architecture Pattern: Orchestrator-First

```
Request Flow with Orchestrator:

UI Request
    ↓
API Proxy (/api/chat)
    ↓
A2A Server (/a2a/execute)
    ↓
Capability Router
    ↓
┌─────────────────────────────────────┐
│  Is capability = "orchestrate"?     │
│                                      │
│  YES → AgentOrchestrator             │
│    ├─ Query Registry                 │
│    ├─ Analyze Intent                 │
│    ├─ Match Capabilities             │
│    ├─ Select Agent(s)                │
│    └─ Execute via A2A                │
│                                      │
│  NO → Direct Capability Execution    │
│    └─ Execute specific capability    │
└─────────────────────────────────────┘
    ↓
Response back to UI
```

### Intent Analysis with LLM

The orchestrator uses an LLM to analyze user intent and extract:

1. **Primary Action**: search, analyze, process, extract
2. **Data Type**: documents, excel, metadata
3. **Filters**: date ranges, companies, document types
4. **Required Capabilities**: List of needed capabilities

**Example Intent Analysis**:

```python
Query: "What are the Q1 2025 earnings for tech companies?"

Intent Analysis:
{
    "primary_action": "search",
    "data_type": "financial_documents",
    "filters": {
        "time_period": "Q1 2025",
        "sector": "technology"
    },
    "required_capabilities": ["vector_search"],
    "confidence": 0.95
}
```

### Capability Matching Algorithm

```python
def match_capabilities(self, intent, available_agents):
    """
    Match user intent to agent capabilities.

    Returns ranked list of agents that can handle the request.
    """
    matches = []

    for agent_card in available_agents:
        for capability in agent_card['capabilities']:
            # Check if capability matches intent
            score = self.calculate_match_score(
                intent=intent,
                capability=capability
            )

            if score > 0.7:  # Threshold
                matches.append({
                    'agent_id': agent_card['id'],
                    'capability': capability['name'],
                    'score': score,
                    'agent_card': agent_card
                })

    # Sort by score (best match first)
    matches.sort(key=lambda x: x['score'], reverse=True)
    return matches
```

---

## Implementation Steps

### Phase 1: Add Orchestrator Capability ✅

**1. Create Orchestrator Class**
File: `earningsai-backend/a2a/orchestrator.py`

```python
class AgentOrchestrator:
    def __init__(self, registry: AgentRegistry, llm_client):
        self.registry = registry
        self.llm = llm_client
        logger.info("AgentOrchestrator initialized")

    def orchestrate(self, query: str, session_id: str, context: Dict = None):
        """
        Main orchestration logic.

        1. Analyze intent with LLM
        2. Query registry for available agents
        3. Match capabilities to intent
        4. Select best agent(s)
        5. Execute via A2A
        6. Aggregate results
        """
        logger.info(f"Orchestrating query: {query[:50]}...")

        # Step 1: Intent Analysis
        intent = self.analyze_intent(query)
        logger.info(f"Intent: {intent['primary_action']} - Capabilities: {intent['required_capabilities']}")

        # Step 2: Discover Agents
        available_agents = self.registry.list_agents()
        logger.info(f"Found {len(available_agents)} available agents")

        # Step 3: Match Capabilities
        matches = self.match_capabilities(intent, available_agents)

        if not matches:
            return {
                'status': 'error',
                'error': 'No agents found with required capabilities',
                'intent': intent
            }

        logger.info(f"Matched {len(matches)} capabilities")

        # Step 4: Select Best Agent
        selected = matches[0]  # Best match
        logger.info(f"Selected: {selected['agent_id']} - {selected['capability']}")

        # Step 5: Execute
        result = self.execute_capability(
            agent_id=selected['agent_id'],
            capability=selected['capability'],
            query=query,
            session_id=session_id,
            intent=intent
        )

        return result

    def analyze_intent(self, query: str) -> Dict[str, Any]:
        """Use LLM to analyze user intent."""
        prompt = f"""
        Analyze this user query and extract:
        1. Primary action (search, analyze, process, extract)
        2. Data type needed
        3. Any filters or constraints
        4. Required capabilities from: [vector_search, document_processing, excel_analysis, dublin_core_metadata]

        Query: {query}

        Return JSON format.
        """

        response = self.llm.complete(prompt)
        return json.loads(response)

    def match_capabilities(self, intent, available_agents):
        """Match intent to agent capabilities."""
        # Implementation as shown above
        pass

    def execute_capability(self, agent_id, capability, query, session_id, intent):
        """Execute the selected capability via A2A."""
        from a2a.a2a_client import A2AClient

        # Get agent card
        agent_card = self.registry.get_agent(agent_id)
        endpoint = agent_card['agentCard']['endpoint']

        # Create A2A client
        client = A2AClient(endpoint)

        # Prepare request based on capability
        if capability == 'vector_search':
            input_params = {
                'query': query,
                'top_k': intent.get('top_k', 10),
                'filters': intent.get('filters', {})
            }
        elif capability == 'excel_analysis':
            input_params = {
                'excel_url': intent.get('excel_url'),
                'query': query,
                'analysis_type': intent.get('analysis_type', 'general_query')
            }
        # ... other capabilities

        # Execute
        result = client.execute_capability(capability, input_params)
        return result
```

**2. Add to CapabilityRouter**
File: `earningsai-backend/a2a/capability_router.py`

```python
def __init__(self):
    logger.info("CapabilityRouter initialized")
    # Initialize orchestrator
    from a2a.orchestrator import AgentOrchestrator
    from a2a.registry import _registry
    from llm_client import LLMClient

    self.orchestrator = AgentOrchestrator(
        registry=_registry,
        llm_client=LLMClient()
    )

def route_capability(self, capability: str, parameters: Dict[str, Any]) -> Dict[str, Any]:
    """Route capability request to appropriate handler."""

    if capability == 'orchestrate':
        # NEW: Dynamic orchestration
        return self._handle_orchestrate(parameters)

    elif capability == 'document_processing':
        return self._handle_document_processing(parameters)

    # ... existing capabilities

def _handle_orchestrate(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
    """
    Handle orchestrate capability - dynamic agent discovery and routing.
    """
    logger.info("Handling orchestrate capability")

    try:
        query = parameters.get('query', '')
        session_id = parameters.get('session_id', 'default')
        context = parameters.get('context', {})

        if not query:
            return {
                'status': 'error',
                'error': 'Missing required parameter: query',
                'capability': 'orchestrate'
            }

        # Use orchestrator
        result = self.orchestrator.orchestrate(query, session_id, context)

        return {
            'status': 'success',
            'result': result,
            'query': query,
            'session_id': session_id,
            'capability': 'orchestrate'
        }

    except Exception as e:
        logger.error(f"Orchestration error: {e}", exc_info=True)
        return {
            'status': 'error',
            'error': str(e),
            'capability': 'orchestrate'
        }
```

**3. Update Agent Card**
File: `earningsai-backend/a2a/agent_card.json`

Add orchestrate capability:

```json
{
  "name": "orchestrate",
  "description": "Intelligent orchestration - analyzes query, discovers agents, and routes to best capability",
  "input_schema": {
    "type": "object",
    "properties": {
      "query": {
        "type": "string",
        "description": "Natural language query or request"
      },
      "session_id": {
        "type": "string",
        "description": "Session identifier for context"
      },
      "context": {
        "type": "object",
        "description": "Additional context"
      }
    },
    "required": ["query"]
  },
  "output_schema": {
    "type": "object",
    "properties": {
      "status": {
        "type": "string"
      },
      "result": {
        "type": "object",
        "description": "Result from selected agent"
      },
      "orchestration_metadata": {
        "type": "object",
        "description": "Metadata about orchestration decision",
        "properties": {
          "intent_analysis": {
            "type": "object"
          },
          "selected_agent": {
            "type": "string"
          },
          "selected_capability": {
            "type": "string"
          },
          "match_score": {
            "type": "number"
          }
        }
      }
    }
  }
}
```

**4. Update API Proxy**
File: `earningsai-backend/api_proxy.py`

```python
@api_proxy_bp.route('/api/chat', methods=['POST'])
@requires_session_auth
def proxy_chat():
    """Proxy chat queries to A2A orchestrator"""
    # ... existing code ...

    # NEW: Use orchestrate capability instead of conversational_query
    a2a_request = {
        'capability': 'orchestrate',  # Use orchestrator
        'input': {
            'query': message,
            'session_id': session_id,
            'context': data.get('context', {})
        }
    }

    # ... rest of code ...
```

---

## Benefits of Orchestrator Pattern

### 1. **Dynamic Discovery**

- Agents can be added/removed at runtime
- No hardcoded routing logic
- Registry-driven architecture

### 2. **Intelligent Routing**

- LLM analyzes user intent
- Matches to best available capability
- Fallback options if primary fails

### 3. **Extensibility**

- New agents just register with capabilities
- No code changes to orchestrator
- Plug-and-play architecture

### 4. **Multi-Agent Workflows**

- Can chain multiple agents
- Example: document_processing → vector_search
- Orchestrator manages workflow

### 5. **External Agent Support**

- External agents can register
- Same discovery mechanism
- Unified A2A protocol

---

## Example Scenarios

### Scenario 1: Simple Search Query

**User**: "What are the Q1 2025 earnings?"

**Orchestrator Flow**:

1. Intent: search, financial_data, Q1 2025
2. Required: vector_search
3. Discovers: earningsai-ecosystem-agent has vector_search
4. Executes: vector_search with filters
5. Returns: search results

### Scenario 2: Excel Analysis

**User**: "Analyze the peer comparison data in the uploaded Excel"

**Orchestrator Flow**:

1. Intent: analyze, excel_data
2. Required: excel_analysis
3. Discovers: earningsai-ecosystem-agent has excel_analysis
4. Executes: excel_analysis with query
5. Returns: analysis results

### Scenario 3: Multi-Step Workflow

**User**: "Upload this PDF and search for revenue trends"

**Orchestrator Flow**:

1. Intent: upload + search, multi_step
2. Required: document_processing, vector_search
3. Step 1: Execute document_processing
4. Step 2: Execute vector_search on processed doc
5. Returns: combined results

### Scenario 4: External Agent

**User**: "Get real-time stock price for AAPL"

**Orchestrator Flow**:

1. Intent: real_time_data, stock_price
2. Required: stock_data (not available internally)
3. Discovers: external-market-data-agent has stock_data
4. Executes: external agent via A2A
5. Returns: stock price data

---

## Implementation Timeline

### Sprint 8: Orchestrator Foundation (Week 1)

- [ ] Create AgentOrchestrator class
- [ ] Implement intent analysis with LLM
- [ ] Implement capability matching
- [ ] Add orchestrate to CapabilityRouter
- [ ] Update agent card
- [ ] Unit tests

### Sprint 9: Integration & Testing (Week 2)

- [ ] Update API Proxy to use orchestrator
- [ ] Update UI (no changes needed if API stays same)
- [ ] Integration tests
- [ ] E2E testing
- [ ] Performance tuning

### Sprint 10: Multi-Agent Workflows (Week 3)

- [ ] Support chaining multiple agents
- [ ] Workflow state management
- [ ] Parallel execution support
- [ ] Advanced orchestration patterns

### Sprint 11: External Agent Support (Week 4)

- [ ] External agent registration API
- [ ] Security for external agents
- [ ] Discovery protocol enhancements
- [ ] Documentation for external developers

---

## Success Criteria

- [x] Agent Registry operational
- [x] Agent cards defined with capabilities
- [ ] Orchestrator analyzes intent correctly
- [ ] Orchestrator queries registry successfully
- [ ] Orchestrator matches capabilities accurately
- [ ] Orchestrator executes via A2A protocol
- [ ] UI requests flow through orchestrator
- [ ] Responses maintain same format
- [ ] Performance < 2 seconds for orchestration
- [ ] Support for 4+ capabilities

---

## Your Understanding: ✅ CORRECT

Yes, your understanding is 100% correct! The flow you described is exactly the right A2A architecture pattern:

1. ✅ UI request flows to Agent Orchestrator
2. ✅ Orchestrator runs through agent discovery (registry)
3. ✅ Orchestrator identifies which agent can handle request
4. ✅ Orchestrator routes via A2A protocol
5. ✅ Response flows back through layers

This is the **industry-standard multi-agent orchestration pattern** used by:

- Microsoft AutoGen
- LangChain/LangGraph
- CrewAI
- Google's Agent Builder
- AWS Bedrock Agents

**Next Step**: Implement the AgentOrchestrator as described above!
