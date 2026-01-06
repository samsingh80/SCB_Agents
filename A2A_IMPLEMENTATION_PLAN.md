# A2A Protocol Implementation Plan

## Repository Status ✅

- **GitHub Repository**: https://github.com/samsingh80/ecosystemagent.git
- **Baseline Version**: v1.0.15 (Production Ready)
- **Main Branch**: Protected - Working embedding creation system
- **Development Branch**: feature/a2a-protocol (Current)

## Overview

Implement Agent-to-Agent (A2A) protocol capabilities to enable the EarningsAI ecosystem to:

1. **Expose capabilities** via agent cards for discovery by external orchestrators
2. **Discover external agents** through A2A registry/directory services
3. **Communicate with other agents** using standardized A2A protocol
4. **Extend functionality** by delegating tasks to specialized external agents

## A2A Protocol Reference

- **Specification**: https://a2a-protocol.org
- **Key Concepts**:
  - Agent Cards: JSON descriptors for agent discovery
  - Standardized Communication: REST/HTTP based inter-agent communication
  - Authentication: OAuth2/API key based security
  - Task Delegation: Agents can call other agents for specialized tasks

## Current Architecture (v1.0.15)

### Existing Agents

1. **Supervisor Agent** (`supervisor_agent.py`)

   - Orchestrates document processing workflow
   - Routes tasks to specialized agents
   - Currently internal-only orchestration

2. **Document Processing Agent** (`document_processing_agent.py`)

   - Handles PDF, Excel, text, image processing
   - Converts documents to structured data

3. **Embedding Agent** (`embedding_agent.py`)
   - Creates vector embeddings
   - Stores in HANA vector tables
   - **Status**: Working in production ✅

### Current Tool Framework

- **MCP (Model Context Protocol)**: Used for internal tool management
- **Tools Available**:
  - Document upload/processing
  - Vector search
  - Excel analysis (Coda analyzer)
  - Dublin Core metadata extraction

## A2A Implementation Architecture

### Phase 1: Agent Card Creation (Foundation)

#### 1.1 Create EarningsAI Agent Card

**File**: `SCB_Agents/earningsai-backend/a2a/agent_card.json`

```json
{
  "agentCard": {
    "id": "earningsai-ecosystem-agent",
    "version": "1.0.0",
    "name": "EarningsAI Ecosystem Agent",
    "description": "Financial document processing and analysis agent with vector search, Excel analysis, and multi-format document understanding capabilities",
    "capabilities": [
      {
        "name": "document_processing",
        "description": "Process PDF, Excel, text, and image documents",
        "input_schema": {
          "type": "object",
          "properties": {
            "document_url": { "type": "string" },
            "document_type": {
              "type": "string",
              "enum": ["pdf", "excel", "text", "image"]
            },
            "processing_options": { "type": "object" }
          },
          "required": ["document_url", "document_type"]
        }
      },
      {
        "name": "vector_search",
        "description": "Semantic search across embedded financial documents",
        "input_schema": {
          "type": "object",
          "properties": {
            "query": { "type": "string" },
            "top_k": { "type": "integer", "default": 10 },
            "filters": { "type": "object" }
          },
          "required": ["query"]
        }
      },
      {
        "name": "excel_analysis",
        "description": "Analyze Excel data using Coda framework",
        "input_schema": {
          "type": "object",
          "properties": {
            "excel_url": { "type": "string" },
            "analysis_type": { "type": "string" },
            "query": { "type": "string" }
          },
          "required": ["excel_url", "query"]
        }
      }
    ],
    "endpoint": "https://[your-app-url].cfapps.sap.hana.ondemand.com/a2a",
    "authentication": {
      "type": "oauth2",
      "token_url": "https://[your-xsuaa-url]/oauth/token"
    },
    "metadata": {
      "vendor": "SAP BTP",
      "deployment": "Cloud Foundry",
      "region": "US10",
      "version": "1.0.15"
    }
  }
}
```

#### 1.2 Create Agent Card Server

**File**: `SCB_Agents/earningsai-backend/a2a/card_server.py`

Endpoint to serve agent card for discovery:

- `GET /a2a/card` - Returns agent card JSON
- Includes agent capabilities, endpoints, authentication info

### Phase 2: A2A Server Implementation (Receive)

#### 2.1 Create A2A Request Handler

**File**: `SCB_Agents/earningsai-backend/a2a/a2a_server.py`

Functionality:

- Accept incoming A2A requests from external agents
- Validate authentication (OAuth2/API key)
- Parse A2A protocol messages
- Route to appropriate internal agent (Supervisor, Document Processing, Embedding)
- Return responses in A2A format

**Endpoints**:

- `POST /a2a/execute` - Execute capability
- `GET /a2a/status/{task_id}` - Check task status
- `GET /a2a/result/{task_id}` - Retrieve results

#### 2.2 Authentication Layer

**File**: `SCB_Agents/earningsai-backend/a2a/auth.py`

- Integrate with existing XSUAA authentication
- Support OAuth2 token validation
- API key management for agent-to-agent calls

### Phase 3: A2A Client Implementation (Send)

#### 3.1 Create A2A Client

**File**: `SCB_Agents/earningsai-backend/a2a/a2a_client.py`

Functionality:

- Discover external agents via registry/directory
- Read agent cards to understand capabilities
- Send requests to external agents
- Handle responses and errors
- Manage authentication tokens

#### 3.2 Agent Registry Integration

**File**: `SCB_Agents/earningsai-backend/a2a/registry.py`

- Connect to A2A agent registry/directory service
- Cache discovered agent cards
- Update agent capabilities periodically
- Handle agent availability/health checks

### Phase 4: Supervisor Agent Enhancement

#### 4.1 Extend Supervisor with A2A Awareness

**File**: `SCB_Agents/earningsai-backend/agents/supervisor_agent.py`

Enhancements:

- Analyze task requirements
- Check if external agent capabilities can help
- Decide: internal agent vs. external agent delegation
- Orchestrate multi-agent workflows (internal + external)

Example Decision Logic:

```python
def route_task(self, task):
    # Check internal capabilities first
    if self.can_handle_internally(task):
        return self.route_to_internal_agent(task)

    # Check A2A registry for external agents
    external_agents = self.a2a_client.discover_agents(task.required_capability)

    if external_agents:
        return self.delegate_to_external_agent(task, external_agents[0])

    return self.handle_unsupported_task(task)
```

### Phase 5: MCP + A2A Integration

#### 5.1 Create Unified Tool Interface

**File**: `SCB_Agents/earningsai-backend/unified_tools/tool_manager.py`

Purpose: Single interface for both MCP tools and A2A agent capabilities

```python
class UnifiedToolManager:
    def __init__(self):
        self.mcp_tools = MCPToolManager()
        self.a2a_client = A2AClient()

    def execute_tool(self, tool_name, parameters):
        # Check if MCP tool
        if self.mcp_tools.has_tool(tool_name):
            return self.mcp_tools.execute(tool_name, parameters)

        # Check if A2A agent capability
        agent_card = self.a2a_client.find_agent_with_capability(tool_name)
        if agent_card:
            return self.a2a_client.call_agent(agent_card, tool_name, parameters)

        raise ToolNotFoundError(f"Tool {tool_name} not found")
```

## Implementation Roadmap

### Sprint 1: Foundation (Week 1)

- [x] Create GitHub repository and push v1.0.15 baseline
- [x] Create feature/a2a-protocol branch
- [ ] Design and implement agent card (card_server.py)
- [ ] Create A2A server skeleton (a2a_server.py)
- [ ] Set up authentication framework (auth.py)

### Sprint 2: Server Capabilities (Week 2)

- [ ] Implement A2A request handler
- [ ] Integrate with existing agent system
- [ ] Create capability endpoints (execute, status, result)
- [ ] Add comprehensive error handling
- [ ] Unit tests for A2A server

### Sprint 3: Client Capabilities (Week 3)

- [ ] Implement A2A client (a2a_client.py)
- [ ] Agent registry integration (registry.py)
- [ ] External agent discovery
- [ ] Request/response handling
- [ ] Unit tests for A2A client

### Sprint 4: Supervisor Enhancement (Week 4)

- [ ] Extend supervisor_agent.py with A2A awareness
- [ ] Implement task routing logic (internal vs external)
- [ ] Multi-agent orchestration
- [ ] Integration tests

### Sprint 5: Unified Tools & Testing (Week 5)

- [ ] Create UnifiedToolManager
- [ ] MCP + A2A integration layer
- [ ] End-to-end testing
- [ ] Performance optimization
- [ ] Documentation updates

### Sprint 6: Deployment & Validation (Week 6)

- [ ] Update mta.yaml for A2A endpoints
- [ ] Deploy to Cloud Foundry
- [ ] Register agent card in A2A registry
- [ ] Validation with external agents
- [ ] Production monitoring setup

## File Structure (New Components)

```
SCB_Agents/earningsai-backend/
├── a2a/
│   ├── __init__.py
│   ├── agent_card.json          # Agent capability descriptor
│   ├── card_server.py            # Serve agent card
│   ├── a2a_server.py             # Handle incoming A2A requests
│   ├── a2a_client.py             # Send requests to external agents
│   ├── auth.py                   # A2A authentication
│   ├── registry.py               # Agent discovery/registry
│   └── protocol.py               # A2A protocol utilities
│
├── unified_tools/
│   ├── __init__.py
│   └── tool_manager.py           # Unified MCP + A2A interface
│
└── tests/
    └── test_a2a/
        ├── test_server.py
        ├── test_client.py
        └── test_integration.py
```

## Configuration Changes

### Update mta.yaml

Add A2A endpoints to routing:

```yaml
- name: earningsai-backend
  properties:
    routes:
      - route: /a2a/card
      - route: /a2a/execute
      - route: /a2a/status/*
      - route: /a2a/result/*
```

### Environment Variables

Add to Cloud Foundry environment:

```yaml
A2A_ENABLED: true
A2A_REGISTRY_URL: https://a2a-registry.example.com
A2A_AGENT_ID: earningsai-ecosystem-agent
```

## Security Considerations

1. **Authentication**: OAuth2 with XSUAA integration
2. **Authorization**: Role-based access for A2A endpoints
3. **Rate Limiting**: Prevent abuse from external agents
4. **Input Validation**: Strict schema validation for A2A requests
5. **Audit Logging**: Log all inter-agent communications

## Success Metrics

1. **Agent Card Visibility**: Successfully registered in A2A registry
2. **External Agent Discovery**: Can discover and call 3+ external agents
3. **Request Handling**: <500ms latency for A2A requests
4. **Reliability**: 99.9% uptime for A2A endpoints
5. **Integration**: Seamless MCP + A2A tool usage

## Rollback Plan

If A2A implementation causes issues:

1. Switch back to `main` branch (v1.0.15)
2. Redeploy from baseline
3. A2A is isolated in feature branch - no impact on production

## Next Steps

1. **Review this plan** with stakeholders
2. **Start Sprint 1**: Agent card design and implementation
3. **Set up A2A development environment**
4. **Create test external agent** for validation

## Questions to Address

1. **A2A Registry**: Which registry service will we use? (Public or private?)
2. **External Agents**: Which external agents do we want to integrate with first?
3. **Use Cases**: What specific tasks should be delegated to external agents?
4. **Security Model**: What level of access should external agents have?

---

**Document Status**: Draft v1.0
**Created**: 2026-01-06
**Branch**: feature/a2a-protocol
**Baseline**: v1.0.15 (protected in main branch)
