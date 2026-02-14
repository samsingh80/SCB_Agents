# Multi-Agent System Implementation Plan

**Date**: January 10, 2026
**Status**: Ready for Implementation
**Goal**: Transform monolithic agent into collaborative multi-agent ecosystem

## Overview

Building on the existing Document Processing Agent and Supervisor Agent, we will create 2 new specialized agents that work synchronously through A2A protocol orchestration.

## Current System Analysis

### ✅ What's Already Working

1. **Document Processing Agent**

   - File: `earningsai-backend/agents/document_processing_agent.py`
   - Capabilities: Document analysis, Dublin Core decisions, chunking strategies
   - Status: Fully functional

2. **Supervisor Agent (Orchestrator)**

   - File: `earningsai-backend/agents/supervisor_agent.py`
   - Features: Query classification, workflow planning, A2A integration
   - Status: Ready for enhanced orchestration

3. **A2A Infrastructure**

   - Protocol: `earningsai-backend/a2a/protocol.py`
   - Registry: `earningsai-backend/a2a/registry.py`
   - Client: `earningsai-backend/a2a/a2a_client.py`
   - Server: `earningsai-backend/a2a/a2a_server.py`
   - Status: Production-ready

4. **Database Tables**
   - AGENT_DECISIONS_LOG
   - DOCUMENT_PROCESSING_STATUS
   - A2A_AGENT_REGISTRY
   - A2A_MESSAGE_LOG
   - Status: Schema complete

## New Agents to Build

### 🔒 Agent 1: Privacy Guardian Agent (Priority 1)

**Purpose**: Secure processing of confidential data using local Ollama models

**Capabilities**:

1. `confidential_analysis` - Process sensitive queries with local LLM
2. `pii_detection` - Identify personally identifiable information
3. `data_masking` - Redact sensitive fields
4. `compliance_check` - Validate data handling

**Technology Stack**:

- Ollama (local LLM inference)
- Flask (API server)
- spaCy (PII detection)
- Python presidio (data masking)

**Deployment**: BTP Cloud Foundry as separate service

**Why First**: Demonstrates enterprise security, hybrid architecture, high demo impact

---

### 🌐 Agent 2: Market Intelligence Agent (Priority 2)

**Purpose**: Real-time external data acquisition and market research

**Capabilities**:

1. `web_search` - Latest news and information
2. `market_data` - Stock prices, market trends
3. `company_research` - Company profiles
4. `sentiment_analysis` - News/social sentiment

**Technology Stack**:

- Flask (API server)
- yfinance (Yahoo Finance)
- newsapi-python (News API)
- requests (HTTP client)

**Deployment**: BTP Cloud Foundry as separate service

**Why Second**: Complements internal analysis with external context

## Synchronous Workflow Patterns

### Pattern 1: Sequential Delegation

```
User Query
    ↓
Supervisor (classify & plan)
    ↓
Agent 1 (executes, returns result)
    ↓
Agent 2 (executes with context, returns result)
    ↓
Supervisor (synthesizes final response)
    ↓
User Response
```

**Example**: "Analyze Apple earnings and compare with market sentiment"

- Supervisor → Document Agent (internal data)
- Supervisor → Market Intelligence (external data)
- Supervisor → Synthesize both

### Pattern 2: Parallel Execution

```
User Query
    ↓
Supervisor (classify & plan)
    ├─→ Agent 1 (parallel execution)
    └─→ Agent 2 (parallel execution)
        ↓ Both complete
Supervisor (merge results)
    ↓
User Response
```

**Example**: "Compare internal forecast vs analyst estimates"

- Privacy Guardian → Internal forecast (Ollama)
- Market Intelligence → Public estimates (APIs)
- Supervisor → Combine results

### Pattern 3: Conditional Handoff

```
Agent 1 (detects condition)
    ↓
Delegates to Agent 2
    ↓
Returns to Agent 1
    ↓
Completes task
```

**Example**: Privacy Guardian detects non-sensitive data

- Routes to Document Agent for efficiency
- Returns result to complete workflow

## Implementation Phases

### Phase 1: Privacy Guardian Agent (3-4 days)

#### Day 1: Setup & Infrastructure

- [ ] Create `privacy-guardian-agent/` directory structure
- [ ] Setup Flask service skeleton
- [ ] Install Ollama on local/BTP
- [ ] Create agent card JSON
- [ ] Configure manifest.yml for BTP deployment

#### Day 2: Core Capabilities

- [ ] Implement `confidential_analysis` capability
- [ ] Integrate Ollama client for local LLM inference
- [ ] Implement `pii_detection` capability
- [ ] Add data classification logic

#### Day 3: Integration & Registration

- [ ] Implement `data_masking` capability
- [ ] Implement `compliance_check` capability
- [ ] Register agent with A2A registry
- [ ] Create test suite

#### Day 4: Testing & Demo

- [ ] Integration testing with supervisor
- [ ] Create demo scenarios
- [ ] Performance optimization
- [ ] Documentation

**Deliverables**:

- Privacy Guardian Agent service
- Agent card with 4 capabilities
- Integration tests
- Demo scenarios

---

### Phase 2: Market Intelligence Agent (3-4 days)

#### Day 1: Setup & API Integration

- [ ] Create `market-intelligence-agent/` directory structure
- [ ] Setup Flask service skeleton
- [ ] Configure API keys (News API, Yahoo Finance)
- [ ] Create agent card JSON
- [ ] Configure manifest.yml

#### Day 2: Core Capabilities

- [ ] Implement `web_search` capability
- [ ] Implement `market_data` capability
- [ ] Integrate yfinance library
- [ ] Add API rate limiting

#### Day 3: Advanced Capabilities

- [ ] Implement `company_research` capability
- [ ] Implement `sentiment_analysis` capability
- [ ] Add result caching
- [ ] Register with A2A registry

#### Day 4: Testing & Demo

- [ ] Integration testing with supervisor
- [ ] Create demo scenarios
- [ ] Performance optimization
- [ ] Documentation

**Deliverables**:

- Market Intelligence Agent service
- Agent card with 4 capabilities
- Integration tests
- Demo scenarios

---

### Phase 3: Enhanced Orchestration (2-3 days)

#### Day 1: Parallel Execution

- [ ] Enhance supervisor for concurrent agent calls
- [ ] Implement async/await pattern in supervisor
- [ ] Add result merging logic
- [ ] Add timeout handling

#### Day 2: Agent-to-Agent Handoff

- [ ] Implement delegation logic in Privacy Guardian
- [ ] Add handoff protocol in supervisor
- [ ] Create state management for multi-hop workflows
- [ ] Add failure recovery

#### Day 3: Demo Workflows

- [ ] Create 5 impressive demo scenarios
- [ ] Document agent collaboration patterns
- [ ] Create visualization of agent interactions
- [ ] Performance benchmarking

**Deliverables**:

- Enhanced supervisor agent
- Multi-agent demo workflows
- Performance metrics
- Architecture documentation

---

### Phase 4: Monitoring & Analytics (2 days)

#### Day 1: Agent Interaction Logging

- [ ] Create AGENT_INTERACTIONS table
- [ ] Log all agent-to-agent communications
- [ ] Add performance metrics collection
- [ ] Create dashboard queries

#### Day 2: Health Monitoring

- [ ] Implement health check endpoints for all agents
- [ ] Add agent availability monitoring
- [ ] Create alert system for agent failures
- [ ] Dashboard integration

**Deliverables**:

- Agent interaction logging
- Health monitoring system
- Dashboard integration
- Alert system

## Directory Structure

```
SCB_Agents/
├── earningsai-backend/
│   ├── agents/
│   │   ├── supervisor_agent.py          # Orchestrator (enhanced)
│   │   ├── document_processing_agent.py # Document Intelligence
│   │   └── ...
│   ├── a2a/
│   │   ├── agent_card.json              # Document Intelligence card
│   │   ├── protocol.py
│   │   ├── registry.py
│   │   └── ...
│
├── privacy-guardian-agent/               # NEW SERVICE
│   ├── server.py                         # Flask API server
│   ├── agent_card.json                   # Agent card
│   ├── ollama_client.py                  # Ollama integration
│   ├── pii_detector.py                   # PII detection
│   ├── data_masker.py                    # Data masking
```
