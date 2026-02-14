# AI Core Claude + Tavily: The Optimal Solution

## Critical Context Change

**You have free access to Claude Sonnet via SAP AI Core** → This fundamentally changes the recommendation.

## New Cost Analysis

### Original Comparison (Without AI Core Access)

| Approach               | Monthly Cost | 3-Year Cost |
| ---------------------- | ------------ | ----------- |
| Perplexity (sonar-pro) | $45          | $1,620      |
| Claude + Tavily        | $60          | $2,160      |

### **NEW Comparison (With AI Core Claude Access)**

| Approach                    | Monthly Cost | 3-Year Cost | Winner          |
| --------------------------- | ------------ | ----------- | --------------- |
| Perplexity (sonar-pro)      | $45          | $1,620      |                 |
| **AI Core Claude + Tavily** | **$30**      | **$1,080**  | ✅ **CHEAPEST** |

**You save $540 over 3 years vs Perplexity!**

---

## Why AI Core Claude + Tavily is NOW the Best Choice

### 1. **Cost Advantage** (NEW)

- ✅ **$30/month** (only Tavily costs, Claude is free via AI Core)
- ✅ **33% cheaper than Perplexity** ($30 vs $45)
- ✅ **$540 saved over 3 years**

### 2. **Quality Advantage**

- ✅ **Claude Sonnet reasoning** (superior to Perplexity models)
- ✅ **Tavily AI-optimized search** (built for agents)
- ✅ **Best-in-class synthesis** of search results

### 3. **Integration Advantage**

- ✅ **Unified infrastructure** - Already using AI Core
- ✅ **No new vendor** - Leverage existing AI Core setup
- ✅ **Consistent architecture** - Claude for both document processing AND web search

### 4. **Flexibility Advantage**

- ✅ **Full control** over search parameters
- ✅ **Customizable prompts** for Claude
- ✅ **Domain filtering** via Tavily
- ✅ **Recency control** (last hour/day/week/month)

---

## Architecture: AI Core Claude + Tavily

### High-Level Flow

```
User Query
    ↓
Tavily Search API ($0.01/search)
    ↓
Returns AI-optimized web results
    ↓
AI Core Claude Sonnet (FREE)
    ↓
Synthesizes + reasons about results
    ↓
Formatted response with citations
```

### Key Components

1. **Tavily API Client** (~100 lines)
   - Search with domain filtering
   - Recency filtering
   - AI-optimized content extraction

2. **AI Core Claude Client** (Already exists!)
   - Leverage existing `llm_client.py`
   - Use same deployment/credentials
   - Add search synthesis system prompts

3. **Citation Formatter** (~50 lines)
   - Extract sources from Tavily results
   - Format as clickable HTML links
   - Match citations to Claude response

4. **Internet Search Agent** (~300 lines total)
   - Implements A2A protocol
   - Orchestrates Tavily → Claude flow
   - Handles errors and fallbacks

---

## Detailed Cost Breakdown

### Tavily Pricing

**Free Tier:**

- 1,000 searches/month free
- Perfect for initial testing/POC

**Paid Tier:**

- $0.01 per search
- No monthly minimum

**Monthly Cost Examples:**

| Queries/Day | Searches/Month | Cost/Month          |
| ----------- | -------------- | ------------------- |
| 10          | 300            | **Free** (under 1K) |
| 50          | 1,500          | **$5**              |
| 100         | 3,000          | **$30**             |
| 500         | 15,000         | **$150**            |

**For 100 queries/day: $30/month**

### AI Core Claude Cost

**$0** - Already included in your AI Core subscription

### Total Monthly Cost

**$30/month** (100 queries/day)

---

## Comparison Matrix (Updated)

### Cost (3 Years)

```
AI Core Claude + Tavily:  ████░░░░░░ $1,080 ✅ CHEAPEST
Perplexity:              ██████░░░░ $1,620
Claude API + Tavily:     ████████░░ $2,160
Claude API + Google:     ██████████ $6,480
```

### Quality

```
AI Core Claude + Tavily:  ██████████ (10/10) ✅ BEST REASONING
Perplexity:              ████████░░ (8/10)
```

### Implementation Complexity

```
Perplexity:                 ████░░░░░░ (4/10) - Simpler
AI Core Claude + Tavily:    ██████░░░░ (6/10) - Moderate
```

### Development Time

```
Perplexity:                 5 weeks
AI Core Claude + Tavily:    7 weeks
```

---

## Why This Changes Everything

### Before (Without Free Claude)

**Perplexity was recommended because:**

- Cheaper ($45 vs $60)
- Simpler (1 API vs 2)
- Faster to implement (5 vs 7 weeks)

### After (With Free AI Core Claude)

**AI Core Claude + Tavily is now superior because:**

- ✅ **33% cheaper** ($30 vs $45)
- ✅ **Better reasoning** (Claude > Perplexity models)
- ✅ **Unified infrastructure** (already using AI Core)
- ✅ **More control** (customize search + synthesis)
- ⚠️ **Slightly more complex** (6/10 vs 4/10)
- ⚠️ **2 weeks longer** (7 vs 5 weeks) - but worth it

---

## Implementation Plan: AI Core Claude + Tavily

### Phase 1: Foundation (Week 1)

**Deliverables:**

- Tavily API client (`tavily_client.py`)
- Integration with existing `llm_client.py` (AI Core)
- POC test script

**Tasks:**

1. Get Tavily API key (free tier)
2. Create Tavily client class
3. Test Tavily search functionality
4. Modify `llm_client.py` to add search synthesis mode
5. Test end-to-end flow (Tavily → AI Core Claude)

**Code Structure:**

```python
# tavily_client.py (~100 lines)
class TavilySearchClient:
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.base_url = "https://api.tavily.com"

    def search(self, query: str, **kwargs) -> dict:
        """
        Search with AI-optimized results

        Args:
            query: Search query
            search_depth: "basic" or "advanced"
            max_results: Number of results (default 10)
            include_domains: List of domains to prioritize
            exclude_domains: List of domains to exclude
            search_recency: Filter by time period
        """
        pass

    def get_financial_data(self, company: str) -> dict:
        """Specialized search for financial info"""
        pass

    def get_news(self, topic: str, days: int = 7) -> dict:
        """Get recent news on topic"""
        pass
```

```python
# Modified llm_client.py
class LLMClient:
    # ... existing code ...

    def synthesize_search_results(
        self,
        query: str,
        search_results: dict,
        model: str = "claude-sonnet"
    ) -> str:
        """
        Synthesize search results using AI Core Claude

        This leverages your existing AI Core connection
        but adds search-specific system prompts
        """
        system_prompt = """You are a research assistant that synthesizes
        web search results into clear, accurate answers. Always cite your
        sources using [1], [2] format."""

        context = self._format_search_context(search_results)

        response = self.get_completion(
            model=model,
            system=system_prompt,
            user_message=f"Search results:\n{context}\n\nQuery: {query}"
        )

        return response
```

### Phase 2: Agent Structure (Week 2)

**Deliverables:**

- Internet Search Agent skeleton
- A2A protocol integration
- Agent card (agent_card.json)

**Tasks:**

1. Create `earningsai-backend/agents/internet_search/` directory
2. Implement agent server with A2A endpoints
3. Define capabilities: web_search, financial_summary, company_news
4. Register in A2A registry

### Phase 3: Capability Router Integration (Week 3)

**Deliverables:**

- New `_handle_web_search()` in capability_router.py
- Hybrid search logic (internal KB + external web)
- Citation formatting

**Tasks:**

1. Add web_search capability handler
2. Implement hybrid ranking logic
3. Format citations for UI display
4. Error handling & fallbacks

### Phase 4: Testing & Optimization (Week 4)

**Deliverables:**

- Unit tests
- Integration tests
- Performance optimization

**Tasks:**

1. Test various query types
2. Optimize Tavily parameters
3. Tune Claude synthesis prompts
4. Add caching for repeated queries

### Phase 5: UI Integration (Week 5)

**Deliverables:**

- Agent Directory display
- Citation rendering in chat
- Progress indicators

**Tasks:**

1. Update Agent Directory to show Internet Search Agent
2. Format citations as clickable links
3. Add loading states for web searches
4. Test end-to-end user experience

### Phases 6-7: Production Hardening (Weeks 6-7)

**Deliverables:**

- Rate limiting
- Cost monitoring
- Error recovery
- Documentation

**Tasks:**

1. Implement rate limits (both Tavily + AI Core)
2. Add cost tracking for Tavily usage
3. Comprehensive error handling
4. User documentation

---

## Code Example: Complete Flow

```python
# earningsai-backend/agents/internet_search/search_agent.py
from tavily_client import TavilySearchClient
from llm_client import LLMClient

class InternetSearchAgent:
    def __init__(self):
        self.tavily = TavilySearchClient(os.getenv('TAVILY_API_KEY'))
        self.llm = LLMClient()  # Uses existing AI Core connection

    def handle_web_search(self, query: str, **params) -> dict:
        """
        Main entry point for web search requests

        Args:
            query: User's search query
            depth: "basic" or "advanced"
            recency: "hour", "day", "week", "month", "year"
            domains: Optional list of domains to prioritize
        """
        try:
            # Step 1: Search with Tavily
            search_results = self.tavily.search(
                query=query,
                search_depth=params.get('depth', 'advanced'),
                max_results=10,
                search_recency=params.get('recency')
            )

            # Step 2: Synthesize with AI Core Claude
            synthesis = self.llm.synthesize_search_results(
                query=query,
                search_results=search_results,
                model="claude-sonnet"
            )

            # Step 3: Format response with citations
            return {
                'success': True,
                'answer': synthesis,
                'citations': self._format_citations(search_results),
                'sources_count': len(search_results.get('results', [])),
                'model': 'ai-core-claude-sonnet',
                'search_provider': 'tavily'
            }

        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'fallback': 'Search temporarily unavailable'
            }

    def _format_citations(self, search_results: dict) -> list:
        """Format Tavily results as citation list"""
        citations = []
        for i, result in enumerate(search_results.get('results', []), 1):
            citations.append({
                'number': i,
                'title': result.get('title'),
                'url': result.get('url'),
                'snippet': result.get('content', '')[:200]
            })
        return citations
```

---

## POC Test Plan

### Test 1: Basic Web Search

**Query:** "Latest developments in SAP AI Core"
**Expected:** Synthesized answer + 5-10 citations
**Validates:** Tavily search + Claude synthesis + citation formatting

### Test 2: Financial Query

**Query:** "What is Microsoft's current stock price and recent earnings?"
**Expected:** Current data + sources
**Validates:** Recency filter + financial data accuracy

### Test 3: Domain-Filtered Search

**Query:** "Best practices for RAG implementation"
**Domains:** ["github.com", "python.org", "openai.com"]
**Expected:** Technical content from specified domains
**Validates:** Domain filtering works

### Test 4: Cost Tracking

**Queries:** Run 20 searches
**Expected:** Track Tavily API calls + confirm Claude usage is free
**Validates:** Cost monitoring

---

## Updated Recommendation

### ✅ **RECOMMENDED: AI Core Claude + Tavily**

**Why:**

1. **Cheapest** - $30/month (33% less than Perplexity)
2. **Best Quality** - Claude Sonnet reasoning
3. **Unified Stack** - Leverage existing AI Core
4. **More Control** - Customizable search + synthesis
5. **Long-term Value** - Better for complex queries

**Trade-offs:**

- 2 weeks longer implementation (7 vs 5 weeks)
- Slightly more complex (2 APIs vs 1)
- Need to manage citations manually

**This is worth it because:**

- You're already using AI Core (infrastructure in place)
- Claude reasoning is significantly better for complex queries
- 33% cost savings compounds over time
- More flexibility for future enhancements

---

## Next Steps

**Immediate Actions:**

1. **Get Tavily API Key** (free tier)
   - Sign up at https://tavily.com/
   - Free 1,000 searches/month for testing

2. **Create POC Test Script**
   - I can create `test_aicore_claude_tavily_poc.py`
   - Tests Tavily search + AI Core Claude synthesis
   - Validates cost tracking

3. **Begin Phase 1 Implementation**
   - Create `tavily_client.py`
   - Modify `llm_client.py` for search synthesis
   - Test end-to-end flow

**Would you like me to:**

1. Create the POC test script for AI Core Claude + Tavily?
2. Start implementing Phase 1 (Tavily client + AI Core integration)?
3. Create detailed technical specs for the Internet Search Agent?

---

## Summary

**Original Recommendation:** Perplexity ($45/month)

**NEW Recommendation:** AI Core Claude + Tavily ($30/month)

**Key Change:** Free Claude access via AI Core makes this the superior choice on every dimension except implementation simplicity.

**Bottom Line:** You get better quality (Claude reasoning), lower cost ($30 vs $45), and unified infrastructure (all AI Core). The extra 2 weeks of development is absolutely worth it.
