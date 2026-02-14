# Multi-Agent Architecture Design - Showcasing Agent Collaboration

## Vision Statement

Transform the current monolithic agent into a **collaborative multi-agent ecosystem** where specialized agents communicate, delegate, and coordinate to solve complex financial analysis tasks.

## Current vs. Proposed Architecture

### Current State (Monolithic)

```
┌─────────────────────────────────────┐
│  EarningsAI Ecosystem Agent         │
│  ├─ document_processing             │
│  ├─ vector_search                   │
│  ├─ excel_analysis                  │
│  └─ dublin_core_metadata            │
└─────────────────────────────────────┘
```

### Proposed State (Multi-Agent Collaboration)

```
┌──────────────────────────────────────────────────────────────┐
│                    ORCHESTRATOR AGENT                         │
│              (Query Classification & Routing)                 │
└──────────────────────────────────────────────────────────────┘
                            │
        ┌───────────────────┼───────────────────┐
        ▼                   ▼                   ▼
┌───────────────┐   ┌───────────────┐   ┌───────────────┐
│ Document      │   │ Privacy       │   │ Internet      │
│ Intelligence  │   │ Guardian      │   │ Research      │
│ Agent         │   │ Agent         │   │ Agent         │
│               │   │               │   │               │
│ • Processing  │   │ • Local LLM   │   │ • Web Search  │
│ • Vector DB   │   │ • Confidential│   │ • News APIs   │
│ • Metadata    │   │   Data        │   │ • Market Data │
│ • Excel       │   │ • PII Masking │   │ • Real-time   │
└───────────────┘   └───────────────┘   └───────────────┘
        │                   │                   │
        └───────────────────┼───────────────────┘
                            ▼
                ┌───────────────────────┐
                │  Integration Layer    │
                │  (Response Synthesis) │
                └───────────────────────┘
```

## Proposed Agent Architecture

### 🎯 **1. Orchestrator Agent** (Already Exists - supervisor_agent.py)

**Role**: Master coordinator and query classifier

**Responsibilities**:

- Classify user intent
- Discover available agents
- Route to appropriate specialists
- Synthesize final responses
- Handle failures gracefully

**Capabilities**:

- `query_classification`
- `agent_discovery`
- `workflow_orchestration`

**Why This Design**: Single point of coordination prevents chaos, maintains conversation context

---

### 📚 **2. Document Intelligence Agent** (New - Split from Current)

**Role**: Master of document processing and knowledge retrieval

**Responsibilities**:

- Document upload and processing (PDF, Excel, images)
- Vector semantic search
- Metadata extraction and validation
- Excel data analysis
- Document summarization

**Capabilities**:

- `document_processing` (from current agent)
- `vector_search` (from current agent)
- `excel_analysis` (from current agent)
- `dublin_core_metadata` (from current agent)
- `document_summarization` (new)

**Technology Stack**:

- HANA Vector Store
- PyPDF2, python-docx
- Dublin Core standards
- Coda framework (Excel)

**Why This Design**: Documents are the core data source - grouping all document operations together makes sense

---

### 🔒 **3. Privacy Guardian Agent** (New - YOUR IDEA!)

**Role**: Secure processing of confidential/sensitive data using local models

**Responsibilities**:

- Detect PII and sensitive data
- Route confidential queries to local Ollama models (BTP)
- Mask/redact sensitive information
- Ensure data never leaves BTP environment
- Compliance validation (GDPR, data residency)

**Capabilities**:

- `confidential_analysis` - Process sensitive queries locally
- `pii_detection` - Identify personal information
- `data_masking` - Redact sensitive fields
- `local_llm_inference` - Use Ollama models on BTP
- `compliance_check` - Validate data handling policies

**Technology Stack**:

- Ollama inference service (deployed on BTP)
- Local LLM models (Llama, Mistral, etc.)
- PII detection libraries
- BTP secure compute

**Example Use Cases**:

- "Analyze employee compensation data" → Privacy Guardian
- "What's the CEO's salary trend?" → Privacy Guardian
- "Compare internal vs public earnings" → Privacy Guardian + Document Intelligence

**Why This Design**:

- ✅ Addresses data sovereignty concerns
- ✅ Enables air-gapped processing
- ✅ Differentiates your solution
- ✅ Shows hybrid cloud architecture

**Configuration**:

```json
{
  "agent": "privacy-guardian",
  "endpoint": "https://ollama-service.cfapps.sap.hana.ondemand.com",
  "models": {
    "default": "llama3.1:8b",
    "large": "llama3.1:70b",
    "code": "codellama:13b"
  },
  "data_classification": {
    "confidential": ["salary", "compensation", "internal", "employee"],
    "restricted": ["forecast", "projection", "strategy"],
    "public": ["earnings", "revenue", "public filings"]
  }
}
```

---

### 🌐 **4. Internet Research Agent** (New - YOUR IDEA!)

**Role**: Real-time external data acquisition and market intelligence

**Responsibilities**:

- Web search for latest news
- Market data retrieval
- Company information lookup
- Competitor analysis
- Real-time stock prices
- Social media sentiment

**Capabilities**:

- `web_search` - Google/Bing API integration
- `market_data` - Yahoo Finance, Alpha Vantage
- `news_aggregation` - News APIs (Reuters, Bloomberg)
- `company_lookup` - Crunchbase, LinkedIn APIs
- `sentiment_analysis` - Twitter/Reddit sentiment
- `fact_verification` - Cross-reference information

**Technology Stack**:

- SerpAPI / Google Search API
- Yahoo Finance API
- News API / Reuters API
- Beautiful Soup / Scrapy
- Twitter API / Reddit API

**Example Use Cases**:

- "What's the latest news about Apple?" → Internet Research
- "Compare Tesla stock vs competitors today" → Internet Research + Document Intelligence
- "What are analysts saying about Q4 earnings?" → Internet Research

**Why This Design**:

- ✅ Brings external context to internal data
- ✅ Shows real-time capabilities
- ✅ Demonstrates API orchestration
- ✅ Makes the system more impressive in demos

**Configuration**:

```json
{
  "agent": "internet-research",
  "endpoint": "https://research-agent.cfapps.sap.hana.ondemand.com",
  "apis": {
    "search": "SERP_API_KEY",
    "market_data": "ALPHA_VANTAGE_KEY",
    "news": "NEWS_API_KEY"
  },
  "rate_limits": {
    "web_search": 100,
    "market_data": 500,
    "news": 1000
  },
  "cache_ttl": 300
}
```

---

### 🎨 **5. Visualization Agent** (Optional - Future Enhancement)

**Role**: Generate charts, graphs, and visual insights

**Capabilities**:

- `chart_generation`
- `dashboard_creation`
- `trend_visualization`

**Why This Design**: Separates presentation from analysis

---

## Agent Interaction Patterns

### Pattern 1: Sequential Collaboration

```
User: "Analyze Apple's Q4 earnings and compare with market sentiment"

Orchestrator → Document Intelligence Agent
              → "Find Apple Q4 earnings in vector DB"
              ↓ Returns: Financial data

Orchestrator → Internet Research Agent
              → "Get current market sentiment for Apple"
              ↓ Returns: News, social sentiment

Orchestrator → Synthesizes both results
              ↓ Final Response
```

### Pattern 2: Parallel Execution

```
User: "Compare confidential internal forecast vs public analyst estimates"

Orchestrator ──┬→ Privacy Guardian Agent
               │   → Process internal forecast (Ollama local)
               │
               └→ Internet Research Agent
                   → Get analyst estimates (public APIs)

               ↓ Merge results
               Orchestrator synthesizes
```

### Pattern 3: Agent-to-Agent Delegation

```
Privacy Guardian detects non-sensitive data
    ↓
    Delegates to Document Intelligence
    (More efficient model for public data)
```

## Implementation Strategy

### Phase 1: Split Monolith (2-3 days)

**Goal**: Create 3 independent A2A agents from current monolith

1. **Keep**: Document Intelligence Agent
   - Use existing `agent_card.json` as template
   - All current 4 capabilities
2. **Create**: Privacy Guardian Agent

   - New agent card
   - New Flask service
   - Ollama integration
   - Deploy to BTP

3. **Create**: Internet Research Agent
   - New agent card
   - New Flask service
   - API integrations
   - Deploy to BTP

### Phase 2: Enhance Orchestrator (1-2 days)

**Goal**: Enable agent discovery and routing

1. Implement design from `UI_TO_ORCHESTRATOR_DESIGN.md`
2. Add agent selection logic
3. Add parallel execution support
4. Add agent-to-agent communication

### Phase 3: Demo Scenarios (1 day)

**Goal**: Create impressive demo workflows

1. **Confidential Analysis Demo**

   - "Analyze our internal compensation structure"
   - Shows: Privacy Guardian using local Ollama

2. **Market Intelligence Demo**

   - "Compare our earnings vs competitors and market reaction"
   - Shows: Document Intelligence + Internet Research

3. **Hybrid Query Demo**
   - "Should we adjust our forecast based on market trends?"
   - Shows: Privacy Guardian + Internet Research + Orchestrator

## File Structure

```
SCB_Agents/
├── earningsai-backend/
│   ├── agents/
│   │   ├── supervisor_agent.py          # Orchestrator (exists)
│   │   ├── document_orchestrator.py      # Document Intelligence (exists)
│   │   └── ...
│   ├── a2a/
│   │   ├── agent_card.json              # Document Intelligence card
│   │   ├── privacy_guardian_card.json   # NEW
│   │   └── internet_research_card.json  # NEW
│   └── ...
├── privacy-guardian-agent/               # NEW SERVICE
│   ├── server.py
│   ├── ollama_client.py
│   ├── pii_detector.py
│   ├── requirements.txt
│   └── manifest.yml
├── internet-research-agent/              # NEW SERVICE
│   ├── server.py
│   ├── search_client.py
│   ├── market_data_client.py
│   ├── requirements.txt
│   └── manifest.yml
└── MULTI_AGENT_ARCHITECTURE_DESIGN.md   # This file
```

## Agent Cards

### Privacy Guardian Agent Card (Skeleton)

```json
{
  "agentCard": {
    "id": "privacy-guardian-agent",
    "version": "1.0.0",
    "name": "Privacy Guardian Agent",
    "description": "Secure processing of confidential data using local BTP-hosted Ollama models",
    "capabilities": [
      {
        "name": "confidential_analysis",
        "description": "Analyze sensitive data using local LLM without data leaving BTP",
        "input_schema": {
          "type": "object",
          "properties": {
            "query": { "type": "string" },
            "data_classification": {
              "type": "string",
              "enum": ["confidential", "restricted", "public"]
            },
            "model": { "type": "string", "default": "llama3.1:8b" }
          },
          "required": ["query"]
        }
      },
      {
        "name": "pii_detection",
        "description": "Detect and classify personally identifiable information"
      },
      {
        "name": "data_masking",
        "description": "Redact or mask sensitive information in documents"
      }
    ],
    "endpoint": "https://privacy-guardian.cfapps.sap.hana.ondemand.com/a2a"
  }
}
```

### Internet Research Agent Card (Skeleton)

```json
{
  "agentCard": {
    "id": "internet-research-agent",
    "version": "1.0.0",
    "name": "Internet Research Agent",
    "description": "Real-time market intelligence and external data acquisition",
    "capabilities": [
      {
        "name": "web_search",
        "description": "Search the web for latest information",
        "input_schema": {
          "type": "object",
          "properties": {
            "query": { "type": "string" },
            "max_results": { "type": "integer", "default": 10 },
            "date_range": { "type": "string" }
          },
          "required": ["query"]
        }
      },
      {
        "name": "market_data",
        "description": "Retrieve real-time stock prices and market data"
      },
      {
        "name": "news_aggregation",
        "description": "Aggregate news from multiple sources"
      }
    ],
    "endpoint": "https://internet-research.cfapps.sap.hana.ondemand.com/a2a"
  }
}
```

## Benefits of This Architecture

### 1. **Scalability**

- ✅ Each agent can scale independently
- ✅ Easy to add new agents (e.g., Visualization Agent, Translation Agent)

### 2. **Security & Compliance**

- ✅ Privacy Guardian ensures sensitive data stays in BTP
- ✅ Clear data flow boundaries
- ✅ Audit trail for compliance

### 3. **Flexibility**

- ✅ Agents can be deployed in different regions
- ✅ Mix of public cloud, private cloud, on-premise
- ✅ Technology diversity (Python, Node.js, Go, etc.)

### 4. **Demo Impact** 🎯

- ✅ Impressive agent collaboration visualization
- ✅ Shows hybrid cloud architecture
- ✅ Demonstrates enterprise-grade security
- ✅ Real-world use cases

### 5. **Maintainability**

- ✅ Small, focused codebases
- ✅ Independent deployment cycles
- ✅ Clear ownership boundaries

## Comparison: Capability vs. Agent Grouping

### ❌ One Agent Per Capability (Not Recommended)

```
Agent 1: document_processing
Agent 2: vector_search
Agent 3: excel_analysis
Agent 4: dublin_core_metadata
Agent 5: web_search
Agent 6: market_data
...
```

**Problems**:

- Too granular
- High coordination overhead
- Network latency between agents
- Complex orchestration

### ✅ Domain-Based Agent Grouping (Recommended)

```
Agent 1: Document Intelligence (4 related capabilities)
Agent 2: Privacy Guardian (confidential processing)
Agent 3: Internet Research (external data)
```

**Benefits**:

- Natural boundaries
- Related capabilities together
- Reduced inter-agent communication
- Clear responsibilities

## Success Metrics

### Technical Metrics

- Agent discovery time: <100ms
- Inter-agent communication: <500ms
- Parallel execution: 2-3x faster than sequential
- Failure recovery: <2 seconds

### Demo Metrics

- **Wow Factor**: ⭐⭐⭐⭐⭐
- **Enterprise Relevance**: High (privacy, compliance)
- **Technical Depth**: Advanced (multi-agent, A2A, hybrid cloud)
- **Differentiation**: Strong (local LLM, agent collaboration)

## Next Steps

1. **Review & Approve** this architecture
2. **Priority Decision**: Which agent to build first?
   - Option A: Privacy Guardian (most impressive)
   - Option B: Internet Research (most practical)
   - Option C: Both in parallel
3. **Implementation**: Follow Phase 1 → Phase 2 → Phase 3

## Questions for You

1. Do you have Ollama already deployed on BTP? If not, we can set it up.
2. Which APIs do you have access to for Internet Research Agent?
   - News API key?
   - Market data API key?
   - Search API key?
3. Which demo scenario excites you most?
4. Should we prioritize Privacy Guardian or Internet Research first?

---

**Document Status**: ✅ Architecture Design Complete - Ready for Discussion
**Last Updated**: 2026-01-07
**Author**: AI Assistant (Cline)
