# Internet Search Agent - Integration Flow Diagram

## High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                        SAP UI5 Frontend                              │
│  ┌────────────┐  ┌────────────┐  ┌──────────────┐  ┌─────────────┐ │
│  │    Chat    │  │  Document  │  │    Agent     │  │   Settings  │ │
│  │  Interface │  │   Library  │  │  Directory   │  │    Panel    │ │
│  └─────┬──────┘  └────────────┘  └──────┬───────┘  └──────┬──────┘ │
└────────┼──────────────────────────────────┼─────────────────┼────────┘
         │                                  │                 │
         │ POST /api/chat/agentic           │ GET /registry   │ Enable
         │                                  │                 │ External
         ▼                                  ▼                 ▼ Search
┌─────────────────────────────────────────────────────────────────────┐
│                    A2A Orchestration Layer                           │
│                                                                      │
│  ┌──────────────────────────────────────────────────────────────┐  │
│  │               Capability Router                               │  │
│  │  determine_capability_from_query()                           │  │
│  │                                                              │  │
│  │  Query Intent Classification:                                │  │
│  │  • "Salesforce Q4 earnings" → vector_search (internal)      │  │
│  │  • "Tesla stock price today" → web_search (external)        │  │
│  │  • "Recent news about Apple" → web_search (external)        │  │
│  │  • "Analyze this earnings + news" → hybrid (both)           │  │
│  └──────────────┬───────────────────────────────────────────────┘  │
│                 │                                                    │
│                 ├─────────────┬──────────────┬──────────────────┐  │
│                 │             │              │                  │  │
│                 ▼             ▼              ▼                  ▼  │
│  ┌──────────────────┐  ┌─────────────┐  ┌──────────┐  ┌──────────┐│
│  │  vector_search   │  │ web_search  │  │ excel_   │  │ dublin_  ││
│  │  (Internal KB)   │  │ (External)  │  │ analysis │  │ core     ││
│  │                  │  │  🆕 NEW     │  │          │  │ metadata ││
│  └────────┬─────────┘  └──────┬──────┘  └──────────┘  └──────────┘│
└───────────┼────────────────────┼─────────────────────────────────────┘
            │                    │
            ▼                    ▼
┌───────────────────────┐  ┌─────────────────────────────────────────┐
│   Internal Agents     │  │    🆕 Internet Search Agent             │
│                       │  │                                         │
│  ┌─────────────────┐ │  │  ┌───────────────────────────────────┐ │
│  │  GateKeeper     │ │  │  │   Search Orchestrator             │ │
│  │  • Validate     │ │  │  │   • Query classification          │ │
│  │  • Copyright    │ │  │  │   • Provider selection            │ │
│  │  • Metadata     │ │  │  │   • Cache management              │ │
│  └─────────────────┘ │  │  │   • Rate limiting                 │ │
│                       │  │  └───────────┬───────────────────────┘ │
│  ┌─────────────────┐ │  │              │                         │
│  │  Local AI       │ │  │              ├──────────┬──────────────┤│
│  │  • Ollama       │ │  │              │          │              ││
│  │  • Copyright    │ │  │              ▼          ▼              ▼│
│  │  • Consent      │ │  │  ┌──────────────┐ ┌──────────┐ ┌────────┐
│  └─────────────────┘ │  │  │ Financial    │ │  News    │ │  Web  ││
│                       │  │  │ Data Provider│ │  Search  │ │ Search││
│  ┌─────────────────┐ │  │  │              │ │ Provider │ │Provider││
│  │ Main Ecosystem  │ │  │  │ • yfinance   │ │          │ │        ││
│  │  • Vector DB    │ │  │  │ • Alpha Vnt  │ │ • NewsAPI│ │• Google││
│  │  • AI Core      │ │  │  │ • IEX Cloud  │ │ • Polygon│ │• Bing  ││
│  └────────┬────────┘ │  │  └──────┬───────┘ └────┬─────┘ └───┬────┘
└───────────┼──────────┘  └─────────┼────────────────┼──────────┼─────┘
            │                       │                │          │
            ▼                       ▼                ▼          ▼
┌─────────────────────────────────────────────────────────────────────┐
│                      Data Storage Layer                              │
│                                                                      │
│  ┌──────────────────┐  ┌──────────────────┐  ┌──────────────────┐ │
│  │  HANA Vector DB  │  │  HANA BLOB       │  │  Redis Cache     │ │
│  │  • AI Core       │  │  • Documents     │  │  • Web results   │ │
│  │  • Ollama        │  │  • Metadata      │  │  • Stock data    │ │
│  │  • 6 tables      │  │  • Status        │  │  • News feeds    │ │
│  └──────────────────┘  └──────────────────┘  └──────────────────┘ │
│                                                                      │
│  ┌──────────────────────────────────────────────────────────────┐  │
│  │  A2A Protocol Tables                                          │  │
│  │  • A2A_TASKS (task tracking)                                 │  │
│  │  • A2A_MESSAGES (conversation history)                       │  │
│  │  • A2A_AGENTS (registry)                                     │  │
│  └──────────────────────────────────────────────────────────────┘  │
└──────────────────────────────────────────────────────────────────────┘
```

---

## Query Flow Example: Hybrid Search

### Scenario: "Analyze Salesforce Q4 2025 earnings and current stock performance"

```
┌────────────────────────────────────────────────────────────────┐
│ Step 1: User Query                                             │
│ "Analyze Salesforce Q4 2025 earnings and current stock        │
│  performance"                                                  │
└────────────────────┬───────────────────────────────────────────┘
                     │
                     ▼
┌────────────────────────────────────────────────────────────────┐
│ Step 2: A2A Task Creation                                      │
│ task_id: abc-123                                               │
│ session_id: user-session-456                                   │
│ capability: HYBRID (vector_search + web_search)                │
└────────────────────┬───────────────────────────────────────────┘
                     │
                     ▼
┌────────────────────────────────────────────────────────────────┐
│ Step 3: Capability Router - Query Classification               │
│                                                                │
│ Keywords detected:                                             │
│ • "Salesforce Q4 2025 earnings" → HISTORICAL (internal)       │
│ • "current stock performance" → REAL-TIME (external)          │
│                                                                │
│ Decision: Execute BOTH searches in PARALLEL                    │
└──────────┬─────────────────────────────────────────┬───────────┘
           │                                         │
           │ Thread 1                                │ Thread 2
           ▼                                         ▼
┌──────────────────────────┐            ┌──────────────────────────┐
│ Internal Vector Search   │            │ Internet Search Agent    │
│                          │            │                          │
│ Query: "Salesforce Q4    │            │ Query: "CRM stock price" │
│         2025 earnings"   │            │                          │
│                          │            │ Provider: yfinance       │
│ Tables:                  │            │ Cache: Check first       │
│ • TRANSCRIPTS            │            │ API Call: GET /quote/CRM │
│ • NON_TRANSCRIPTS        │            │                          │
│ • OLLAMA_TRANSCRIPTS     │            │ Response:                │
│                          │            │ {                        │
│ Top-K: 10 documents      │            │   "symbol": "CRM",       │
│ Similarity threshold: 0.7│            │   "price": 242.50,       │
│                          │            │   "change": +2.3%,       │
│ Results:                 │            │   "volume": 5.2M,        │
│ • Salesforce Q4 Report   │            │   "timestamp": "now"     │
│ • Earnings Call Transcript│           │ }                        │
│ • Revenue: $8.4B (+11%)  │            │                          │
│ • EPS: $1.48             │            │ Cache: Store (TTL: 5min)│
└──────────┬───────────────┘            └──────────┬───────────────┘
           │                                       │
           │ 1.2s                                  │ 0.8s
           │                                       │
           └─────────────┬─────────────────────────┘
                         │
                         ▼
┌────────────────────────────────────────────────────────────────┐
│ Step 4: Results Merging & Ranking                              │
│                                                                │
│ Internal Results (trusted, historical):                        │
│ • Document: Salesforce Q4 2025 Earnings Report                │
│   Relevance: 0.92                                             │
│   Date: 2025-02-01                                            │
│                                                                │
│ External Results (real-time, current):                        │
│ • Financial Data: CRM stock price                             │
│   Relevance: 0.88                                             │
│   Timestamp: 2026-02-14 11:35 AM                              │
│                                                                │
│ Combined Context Window:                                       │
│ [Internal KB] + [Live Financial Data]                         │
└────────────────────┬───────────────────────────────────────────┘
                     │
                     ▼
┌────────────────────────────────────────────────────────────────┐
│ Step 5: LLM Response Generation                                │
│                                                                │
│ System Prompt:                                                 │
│ "You have access to historical earnings data from internal    │
│  knowledge base and real-time stock price from external API.  │
│  Provide comprehensive analysis combining both sources."       │
│                                                                │
│ Context:                                                       │
│ • Q4 2025 Revenue: $8.4B (+11% YoY)                           │
│ • Current Stock: $242.50 (+2.3% today)                        │
│                                                                │
│ LLM Generation... (10-15s)                                     │
└────────────────────┬───────────────────────────────────────────┘
                     │
                     ▼
┌────────────────────────────────────────────────────────────────┐
│ Step 6: Formatted Response with Source Attribution            │
│                                                                │
│ ┌──────────────────────────────────────────────────────────┐ │
│ │ 📊 Salesforce Q4 2025 Earnings Analysis                   │ │
│ │                                                            │ │
│ │ **Historical Performance (Q4 2025)**                      │ │
│ │ 📄 Source: Internal Knowledge Base                        │ │
│ │ • Revenue: $8.4B (+11% YoY)                               │ │
│ │ • EPS: $1.48 (beat estimates of $1.44)                    │ │
│ │ • Subscription Revenue: $7.1B (+12%)                      │ │
│ │                                                            │ │
│ │ **Current Stock Performance**                             │ │
│ │ 🌐 Source: Yahoo Finance (live data)                      │ │
│ │ • Price: $242.50 (+2.3% today)                            │ │
│ │ • 52-week range: $211 - $308                              │ │
│ │ • P/E Ratio: 68.4                                         │ │
│ │ • Last updated: 2 minutes ago                             │ │
│ │                                                            │ │
│ │ **Analysis**                                               │ │
│ │ Salesforce's Q4 earnings showed strong growth with 11%    │ │
│ │ YoY revenue increase. The current stock price reflects... │ │
│ └──────────────────────────────────────────────────────────┘ │
│                                                                │
│ Metadata:                                                      │
│ • Task ID: abc-123                                             │
│ • Processing Time: 12.1s                                       │
│ • Agents Used: [Main Ecosystem, Internet Search Agent]        │
│ • Data Sources: [Internal KB, Yahoo Finance]                  │
└────────────────────────────────────────────────────────────────┘
```

---

## Agent Communication Sequence

```
┌─────────┐        ┌──────────┐        ┌──────────┐        ┌─────────────┐
│   UI    │        │   A2A    │        │ Internal │        │  Internet   │
│         │        │  Router  │        │  Agent   │        │Search Agent │
└────┬────┘        └─────┬────┘        └─────┬────┘        └──────┬──────┘
     │                   │                   │                    │
     │ 1. POST /api/chat │                   │                    │
     │──────────────────>│                   │                    │
     │                   │                   │                    │
     │                   │ 2. Create Task    │                    │
     │                   │   (A2A_TASKS)     │                    │
     │                   │                   │                    │
     │                   │ 3. Classify Query │                    │
     │                   │   → "hybrid"      │                    │
     │                   │                   │                    │
     │                   │ 4. Route: vector_search                │
     │                   │────────────────────>                   │
     │                   │                   │                    │
     │                   │                   │ 5. Query HANA      │
     │                   │                   │   Vector Store     │
     │                   │                   │                    │
     │                   │ 6. Route: web_search (parallel)       │
     │                   │───────────────────────────────────────>│
     │                   │                   │                    │
     │                   │                   │                    │ 7. Check Cache
     │                   │                   │                    │    (miss)
     │                   │                   │                    │
     │                   │                   │                    │ 8. Call API
     │                   │                   │                    │   (yfinance)
     │                   │                   │                    │
     │                   │                   │ 9. Results         │
     │                   │<────────────────────                   │
     │                   │                   │                    │
     │                   │                   │               10. Results
     │                   │<───────────────────────────────────────│
     │                   │                   │                    │
     │                   │ 11. Merge Results │                    │
     │                   │     & Generate    │                    │
     │                   │     Response      │                    │
     │                   │                   │                    │
     │                   │ 12. Update Task   │                    │
     │                   │     (completed)   │                    │
     │                   │                   │                    │
     │ 13. Response      │                   │                    │
     │<──────────────────│                   │                    │
     │    (JSON)         │                   │                    │
     │                   │                   │                    │
```

---

## Cache & Rate Limiting Flow

```
┌──────────────────────────────────────────────────────────────────┐
│                    Search Request Flow                            │
└──────────────────────────────────────────────────────────────────┘

Query: "AAPL stock price"
         │
         ▼
    ┌─────────────────┐
    │ Cache Manager   │
    │ Check: aapl:price│
    └────────┬─────────┘
             │
        Found?│
         ┌───┴───┐
         │       │
        Yes     No
         │       │
         │       ▼
         │  ┌──────────────────┐
         │  │  Rate Limiter    │
         │  │  Check Quota     │
         │  └────────┬─────────┘
         │           │
         │      OK?  │
         │      ┌────┴────┐
         │     Yes       No
         │      │         │
         │      │         ▼
         │      │    ┌─────────────────┐
         │      │    │ Return Error    │
         │      │    │ "Quota exceeded"│
         │      │    └─────────────────┘
         │      │
         │      ▼
         │  ┌──────────────────┐
         │  │  API Call        │
         │  │  (yfinance/      │
         │  │   Alpha Vantage) │
         │  └────────┬─────────┘
         │           │
         │           ▼
         │  ┌──────────────────┐
         │  │  Store in Cache  │
         │  │  TTL: 5 minutes  │
         │  └────────┬─────────┘
         │           │
         └───────────┘
                 │
                 ▼
        ┌──────────────────┐
        │  Return Result   │
        │  {price: 178.25} │
        └──────────────────┘
```

---

## Cost Monitoring Dashboard (Future Enhancement)

```
┌────────────────────────────────────────────────────────────────┐
│ 💰 Internet Search Agent - Cost Dashboard                      │
├────────────────────────────────────────────────────────────────┤
│                                                                │
│ Today's Usage:                                                 │
│ ┌──────────────────────┬───────────┬──────────┬──────────────┐│
│ │ Provider             │  Requests │   Cost   │ Quota Usage  ││
│ ├──────────────────────┼───────────┼──────────┼──────────────┤│
│ │ yfinance (Free)      │    247    │  $0.00   │    ∞         ││
│ │ NewsAPI (Free Tier)  │     68    │  $0.00   │   68/100     ││
│ │ Google Search        │      0    │  $0.00   │    0/10k     ││
│ └──────────────────────┴───────────┴──────────┴──────────────┘│
│                                                                │
│ Monthly Projection:                                            │
│ • Current pace: 9,450 requests/month                          │
│ • Projected cost: $0.00 (all free tier)                       │
│ • Warning: NewsAPI limit exceeded in 17 days                  │
│                                                                │
│ Cache Performance:                                             │
│ • Hit Rate: 68% (saves ~213 API calls/day)                   │
│ • Avg Cache TTL: 18 minutes                                   │
│ • Cache Size: 1,247 entries (24 MB)                           │
│                                                                │
│ Recommendations:                                               │
│ ✓ Cache performing well (>60% hit rate)                       │
│ ⚠️ Consider upgrading NewsAPI before limit                    │
│ ✓ yfinance stable, no issues                                  │
└────────────────────────────────────────────────────────────────┘
```

---

This flow diagram shows exactly how the Internet Search Agent would integrate into your existing A2A architecture without disrupting current functionality.
