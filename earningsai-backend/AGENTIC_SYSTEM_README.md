# Multi-Agent System for Financial Analysis

## Overview

This implementation transforms the EarningsAI platform from an AI-powered RAG system into a **truly agentic system** using LangGraph, where specialized agents autonomously collaborate to answer financial analysis queries.

---

## ✅ What Was Implemented (Phase 1)

### 1. **Agent Framework** (`agent_system.py`)

A complete multi-agent system built with LangGraph that includes:

#### **5 Specialized Agents:**

1. **Orchestrator Agent** 🎯
   - **Role**: Coordinates the entire workflow
   - **Decisions**:
     - Analyzes user query to determine intent
     - Detects required analysis types (financial, trends, quotes, topics)
     - Validates year constraints (flags future years)
     - Routes to appropriate specialized agents
   - **Autonomous**: Decides which agents to activate based on query analysis

2. **Research Agent** 🔍
   - **Role**: Searches and retrieves relevant documents
   - **Decisions**:
     - Chooses which data sources to search (transcript, non-transcript, excel)
     - Determines number of results needed per source
     - Validates document quality using Dublin Core metadata
     - Decides if findings are sufficient or if expert validation is needed
   - **Autonomous**: Creates custom search plans based on query requirements

3. **Financial Expert Agent** 💰
   - **Role**: Validates financial metrics and data quality
   - **Decisions**:
     - Extracts structured financial data (revenue, growth rates, EPS)
     - Performs quality checks (completeness, freshness, consistency)
     - Assigns confidence scores
     - Flags anomalies or suspicious data
   - **Autonomous**: Determines if data quality meets standards

4. **Report Writer Agent** 📝
   - **Role**: Formats final analysis with proper structure
   - **Decisions**:
     - Synthesizes all agent findings
     - Generates structured response (Executive Summary + Main Content)
     - Includes sources and metadata
     - Decides if output quality warrants critique review
   - **Autonomous**: Chooses report structure based on available data

5. **Critic Agent** 🎓
   - **Role**: Reviews output for quality, accuracy, and completeness
   - **Decisions**:
     - Evaluates report quality (length, sources, disclaimers)
     - Checks for logical consistency
     - Identifies missing information
     - Decides if iteration is needed or if output is acceptable
   - **Autonomous**: Can reject and send back for revision (in current implementation, approves with warnings)

### 2. **Agent Tools**

Tools that agents can use to accomplish tasks:

- **`vector_search()`**: Search HANA vector database for relevant documents
- **`validate_document_metadata()`**: Validate documents using Dublin Core standards
- **`extract_financial_metrics()`**: Extract structured financial data from text
- **`check_data_quality()`**: Perform quality checks on data

### 3. **State Machine**

The LangGraph StateGraph that connects all agents:

```
User Query
    ↓
Orchestrator Agent (analyzes & routes)
    ↓
Research Agent (searches documents)
    ↓
    ├──→ Financial Expert Agent (validates) → Report Writer
    └──→ Report Writer Agent (formats)
             ↓
         Critic Agent (reviews)
             ↓
         Final Response
```

### 4. **Agent State**

The `AgentState` TypedDict that flows between agents contains:
- User query and analysis types
- Retrieved documents and context
- Agent outputs (research findings, validations, reports)
- Final response and confidence scores
- Metadata (processing time, agents used, sources)
- Error handling

### 5. **API Integration**

New endpoint added to `server.py`:
- **`POST /api/chat/agentic`**: Uses the multi-agent system
- **`POST /api/chat`**: Original endpoint (still available for comparison)

---

## 🆚 Key Differences: AI vs Agentic

| Aspect | Original (AI) | New (Agentic) |
|--------|--------------|---------------|
| **Query Parsing** | Hardcoded if/else logic | Orchestrator analyzes and plans |
| **Data Retrieval** | Fixed pipeline | Research Agent chooses sources |
| **Processing** | Parallel threads (fixed tasks) | Agents collaborate dynamically |
| **Validation** | None | Financial Expert validates |
| **Quality Control** | None | Critic reviews output |
| **Routing** | Predetermined | Agents decide next steps |
| **Error Handling** | Return error | Agents try alternatives |
| **Reasoning** | Single LLM call | Multi-step agent reasoning |
| **Transparency** | Black box | Full agent activity log |

---

## 🚀 How to Use

### Option 1: Test Script

```bash
cd /Users/i550094/agents/scb_pa_final/SCB_Agents/earningsai-backend
python test_agent_system.py
```

This will:
1. Load vector stores
2. Run a test query: "How did Salesforce perform in Q1 2025?"
3. Show the agent workflow execution
4. Display final response and metadata

### Option 2: API Endpoint

**Deploy to Cloud Foundry:**
```bash
cf push earningsai-backend
```

**Make API calls:**

**Traditional endpoint (AI):**
```bash
curl -X POST https://your-app-url/api/chat \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -d '{"message": "How did Salesforce perform in Q1 2025?"}'
```

**Agentic endpoint (NEW):**
```bash
curl -X POST https://your-app-url/api/chat/agentic \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -d '{"message": "How did Salesforce perform in Q1 2025?"}'
```

**Response format (Agentic):**
```json
{
  "result": "Executive Summary...",
  "metadata": {
    "agents_used": ["orchestrator", "research", "financial_expert", "report_writer", "critic"],
    "processing_time_ms": 12340,
    "confidence_score": 0.8,
    "sources": [
      {
        "store_type": "non_transcript",
        "query": "How did Salesforce perform in Q1 2025?",
        "results_count": 5
      }
    ],
    "analysis_types": ["general"],
    "error": null
  }
}
```

---

## 📊 Agent Activity Tracking

The system logs detailed agent activities:

```
🎯 ORCHESTRATOR AGENT: Analyzing query and planning workflow
→ Routing to Research Agent (financial data needed)

🔍 RESEARCH AGENT: Searching for relevant documents
📋 Research plan: [('non_transcript', 5)]
🔍 Vector search completed: non_transcript, query='How did Salesforce...', results=5
→ Routing to Financial Expert (validation needed)

💰 FINANCIAL EXPERT AGENT: Validating financial data
📊 Extracted metrics: {'revenue': '$9.13B', 'growth_rate': '11%'}
✓ Quality check: True, issues=0
→ Routing to Report Writer

📝 REPORT WRITER AGENT: Generating final report
→ Ending workflow (sufficient confidence)

✅ WORKFLOW COMPLETE
   Agents used: ['orchestrator', 'research', 'financial_expert', 'report_writer']
   Processing time: 12340ms
   Confidence: 0.8
```

---

## 🔧 Dublin Core Integration

The Dublin Core metadata validation is integrated as an **Agent Tool**:

```python
# Agents can call this tool to validate documents
validation = AgentTools.validate_document_metadata("Salesforce_Q1_2025.pdf")

# Returns:
{
  "valid": true,
  "filename": "Salesforce_Q1_2025.pdf",
  "metadata": {
    "TITLE": "Salesforce Q1 2025 Earnings",
    "CREATOR": "Salesforce Inc.",
    "SUBJECT": "Financial Results",
    "DOCUMENT_DATE": "2025-05-28"
  },
  "missing_fields": [],
  "quality_score": 1.0
}
```

This allows agents to:
- Verify document authenticity
- Check metadata completeness
- Assess document quality before using it
- Filter low-quality sources

---

## 🎯 Why This is Truly Agentic

### 1. **Autonomous Decision-Making**
- Orchestrator decides which agents to activate
- Research Agent chooses which sources to search
- Financial Expert decides if data quality is sufficient
- Report Writer decides if critique is needed
- Critic decides if output is acceptable

### 2. **Multi-Agent Collaboration**
- Agents communicate through shared state
- Each agent builds on previous agent's work
- Agents can route to different paths based on findings

### 3. **Tool Use**
- Agents select appropriate tools for their tasks
- Same tools can be used by different agents in different ways
- Tools are decoupled from agent logic

### 4. **Planning & Reasoning**
- Orchestrator analyzes query and creates execution plan
- Research Agent plans which sources to search
- Agents use conditional logic to decide next steps

### 5. **Reflection (Basic)**
- Critic reviews output quality
- Agents can assess their own output (confidence scores)
- Foundation for iteration and self-correction

---

## 📈 Next Steps (Phase 2-4)

### Phase 2: Enhanced Tool Use
- [ ] Add calculator tool for financial computations
- [ ] Add chart generation tool
- [ ] Add web search tool for market data
- [ ] Agents decide which tools to use based on task

### Phase 3: Memory & Context
- [ ] Conversation memory (remember past queries)
- [ ] User preference memory (learn user's style)
- [ ] Knowledge base memory (company profiles)
- [ ] Agents learn from past analyses

### Phase 4: Advanced Agentic Features
- [ ] Iterative refinement (agents revise outputs)
- [ ] Multi-turn investigation (agents ask follow-ups)
- [ ] Parallel agent execution (multiple Research Agents)
- [ ] Human-in-the-loop (agents ask user for guidance)
- [ ] Agent self-improvement (learn from feedback)

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                      User Query                             │
└──────────────────────────┬──────────────────────────────────┘
                           │
                           ▼
                  ┌─────────────────┐
                  │  Orchestrator   │  ← Analyzes & Plans
                  │     Agent       │
                  └────────┬────────┘
                           │
            ┌──────────────┼──────────────┐
            │              │              │
            ▼              ▼              ▼
     ┌──────────┐   ┌──────────┐  ┌──────────┐
     │ Research │   │Financial │  │  Report  │
     │  Agent   │──→│  Expert  │──→│  Writer  │
     │          │   │  Agent   │  │   Agent  │
     └──────────┘   └──────────┘  └────┬─────┘
                                        │
                                        ▼
                                  ┌──────────┐
                                  │  Critic  │
                                  │  Agent   │
                                  └────┬─────┘
                                       │
                                       ▼
                              ┌─────────────────┐
                              │ Final Response  │
                              └─────────────────┘

Shared Tools:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
• Vector Search (HANA)
• Dublin Core Validation
• Financial Metrics Extraction
• Data Quality Checks
• LLM Analysis
```

---

## 📝 Example Agent Workflow

**Query:** "Compare Salesforce and Microsoft's Q1 2025 revenue growth"

**Agent Execution:**

1. **Orchestrator**:
   - Detects: Comparison query requiring data for 2 companies
   - Plans: Need financial data for both companies
   - Routes: → Research Agent

2. **Research Agent**:
   - Decides: Search non-transcript store for both companies
   - Executes: 2 parallel searches (Salesforce, Microsoft)
   - Assessment: Found data for both companies
   - Routes: → Financial Expert (validation needed)

3. **Financial Expert**:
   - Extracts: Revenue and growth rates for both
   - Validates: Cross-checks numbers, flags if inconsistent
   - Confidence: High (0.85)
   - Routes: → Report Writer

4. **Report Writer**:
   - Synthesizes: Comparison table
   - Formats: Executive summary + detailed breakdown
   - Routes: → Critic (given high confidence)

5. **Critic**:
   - Reviews: Checks for both companies, sources cited
   - Approves: Output quality acceptable
   - Routes: → END

**Final Response:**
```
Executive Summary:
Salesforce Q1 2025 revenue grew 11% YoY to $9.13B.
Microsoft Q1 2025 revenue grew 16% YoY to $61.9B.
Microsoft outpaced Salesforce in growth rate by 5 percentage points.

[Detailed breakdown with sources...]

Confidence: 85%
Sources: 2 documents
Agents: Orchestrator, Research, Financial Expert, Report Writer, Critic
```

---

## 🎓 Key Takeaways

### What Makes This Agentic:

✅ **Agents make decisions** - Not just executing predefined tasks
✅ **Agents collaborate** - Communication through shared state
✅ **Agents use tools** - Select appropriate tools for tasks
✅ **Agents plan** - Orchestrator analyzes and creates workflow
✅ **Agents reflect** - Critic reviews and can iterate
✅ **Transparent** - Full visibility into agent reasoning
✅ **Extensible** - Easy to add new agents or tools

### What This Enables:

📊 **True Agentic Use Cases** - Can now legitimately showcase agentic behavior
🔍 **Autonomous Analysis** - Agents discover insights without explicit instructions
🎯 **Adaptive Workflow** - Different queries trigger different agent paths
✅ **Quality Assurance** - Built-in validation and critique
📈 **Continuous Improvement** - Foundation for learning and iteration

---

## 📞 Support

For questions or issues:
- Check the logs for detailed agent activity
- Review `agent_system.py` for agent implementation
- Test with `test_agent_system.py` to debug workflow

---

**Built with LangGraph for autonomous, collaborative AI agents** 🤖
