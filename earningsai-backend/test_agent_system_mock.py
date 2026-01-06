#!/usr/bin/env python3
"""
Mock test for the multi-agent system.

This test demonstrates the agent workflow without requiring database connections.
It uses mocked data to show how agents make decisions and collaborate.
"""

import sys
sys.path.insert(0, '/Users/i550094/agents/scb_pa_final/SCB_Agents/earningsai-backend')

from typing import List, Dict, Any
from langchain.schema import Document
from agent_system import (
    AgentState,
    orchestrator_agent,
    research_agent,
    financial_expert_agent,
    report_writer_agent,
    critic_agent,
    build_agent_workflow
)
from langchain_core.messages import HumanMessage
import json

print("=" * 80)
print("MULTI-AGENT SYSTEM - MOCK TEST")
print("=" * 80)

# Test query
test_query = "How did Salesforce perform in Q1 2025?"
print(f"\n📝 Test Query: '{test_query}'")
print()

# Create initial state
print("1. Initializing agent state...")
initial_state = AgentState(
    user_query=test_query,
    original_query=test_query,
    analysis_types=[],
    suspicious_years=[],
    documents=[],
    transcript_context=None,
    excel_context=None,
    sources_metadata=[],
    research_findings=None,
    financial_validation=None,
    report_draft=None,
    critique_feedback=None,
    final_response=None,
    confidence_score=None,
    messages=[HumanMessage(content=test_query)],
    next_agent=None,
    processing_time_ms=0.0,
    agents_used=[],
    error=None
)
print("✅ Initial state created")
print()

# Test individual agents
print("2. Testing individual agents...")
print("-" * 80)

# Test Orchestrator
print("\n🎯 ORCHESTRATOR AGENT")
print("-" * 40)
state = orchestrator_agent(initial_state)
print(f"Analysis types detected: {state['analysis_types']}")
print(f"Next agent: {state['next_agent']}")
print(f"Messages: {len(state['messages'])} total")
if state['messages']:
    print(f"Latest: {state['messages'][-1].content[:100]}...")
print()

# Simulate research findings (since we can't actually search)
print("🔍 RESEARCH AGENT (SIMULATED)")
print("-" * 40)
print("Simulating document retrieval...")

# Mock research findings
state["research_findings"] = """
Salesforce Q1 2025 Financial Results:
- Revenue: $9.13 billion, up 11% year-over-year
- Subscription revenue: $8.54 billion, up 12% year-over-year
- Operating margin: 18.7%
- Remaining performance obligation: $53.0 billion, up 10% year-over-year
- Cash flow from operations: $6.2 billion for fiscal 2025

CEO Marc Benioff stated: "We delivered strong results in Q1, with revenue growth
accelerating and operating margins expanding. Our AI innovations are resonating
with customers across all segments."

Key highlights:
- Service Cloud revenue grew 15% YoY
- Sales Cloud revenue grew 8% YoY
- Marketing Cloud revenue grew 10% YoY
- Record customer acquisition in enterprise segment
"""

state["sources_metadata"].append({
    "store_type": "non_transcript",
    "query": test_query,
    "results_count": 5,
    "mock": True
})

state["agents_used"].append("research")
print(f"✅ Retrieved {len(state['research_findings'])} characters of context")
print(f"Sources used: {len(state['sources_metadata'])}")
print()

# Test Financial Expert
print("💰 FINANCIAL EXPERT AGENT")
print("-" * 40)
state = financial_expert_agent(state)
if state.get("financial_validation"):
    validation = state["financial_validation"]
    print(f"Metrics extracted: {validation['metrics']}")
    print(f"Quality checks: {validation['quality']['checks']}")
    print(f"Confidence score: {validation['confidence_score']}")
    print(f"Issues: {validation['quality']['issues'] or 'None'}")
print()

# Test Report Writer (simplified - skip actual LLM call)
print("📝 REPORT WRITER AGENT (SIMPLIFIED)")
print("-" * 40)
print("Generating mock report...")

# Create a simple mock report instead of calling LLM
mock_report = f"""
<h2>Executive Summary</h2>
<p>Salesforce demonstrated strong financial performance in Q1 2025, with revenue growing 11%
year-over-year to $9.13 billion. The company showed particular strength in subscription revenue
(+12% YoY) and maintained healthy operating margins at 18.7%.</p>

<h2>Main Content</h2>

<h3>Financial Performance</h3>
<ul>
<li><strong>Revenue:</strong> $9.13B (+11% YoY)</li>
<li><strong>Subscription Revenue:</strong> $8.54B (+12% YoY)</li>
<li><strong>Operating Margin:</strong> 18.7%</li>
<li><strong>Cash Flow:</strong> $6.2B from operations</li>
</ul>

<h3>Product Performance</h3>
<ul>
<li><strong>Service Cloud:</strong> +15% YoY (strongest performer)</li>
<li><strong>Sales Cloud:</strong> +8% YoY</li>
<li><strong>Marketing Cloud:</strong> +10% YoY</li>
</ul>

<h3>Strategic Highlights</h3>
<p>CEO Marc Benioff highlighted strong AI innovation adoption and record enterprise customer
acquisition. The remaining performance obligation of $53.0B (+10% YoY) indicates healthy
future revenue visibility.</p>

<p><em>Confidence Level: High (80%)</em></p>
<p><em>Sources: 1 financial document</em></p>
"""

state["report_draft"] = mock_report
state["final_response"] = mock_report
state["agents_used"].append("report_writer")
print(f"✅ Report generated: {len(mock_report)} characters")
print()

# Test Critic
print("🎓 CRITIC AGENT")
print("-" * 40)
state = critic_agent(state)
if state.get("critique_feedback"):
    critique = json.loads(state["critique_feedback"])
    print(f"Approved: {critique['approved']}")
    print(f"Issues found: {len(critique['issues'])}")
    if critique['issues']:
        for issue in critique['issues']:
            print(f"  - {issue}")
print()

print("-" * 80)
print()

# Display final results
print("3. FINAL RESULTS")
print("=" * 80)
print()

print("📄 FINAL RESPONSE:")
print(state.get("final_response", "No response generated"))
print()

print("📊 METADATA:")
metadata = {
    "agents_used": state.get("agents_used", []),
    "confidence_score": state.get("confidence_score"),
    "sources": state.get("sources_metadata", []),
    "analysis_types": state.get("analysis_types", []),
    "error": state.get("error"),
    "messages_count": len(state.get("messages", []))
}
print(json.dumps(metadata, indent=2))
print()

print("=" * 80)
print("🎯 AGENT WORKFLOW SUMMARY")
print("=" * 80)
print()

print(f"Agents executed: {' → '.join(state['agents_used'])}")
print(f"Total messages: {len(state['messages'])}")
print(f"Final confidence: {state.get('confidence_score', 'N/A')}")
print(f"Sources consulted: {len(state.get('sources_metadata', []))}")
print(f"Status: {'✅ SUCCESS' if not state.get('error') else '❌ ERROR'}")

print()
print("=" * 80)
print("✅ MOCK TEST COMPLETE")
print("=" * 80)
print()

# Show agent decision points
print("🧠 AGENT DECISION POINTS:")
print("-" * 80)
print()
print("1. ORCHESTRATOR decided:")
print(f"   → Analysis type: {state['analysis_types']}")
print(f"   → Route to: Research Agent")
print()
print("2. RESEARCH AGENT decided:")
print(f"   → Search non_transcript store")
print(f"   → Found sufficient data")
print(f"   → Route to: Financial Expert")
print()
print("3. FINANCIAL EXPERT decided:")
print(f"   → Extract metrics: {list(state.get('financial_validation', {}).get('metrics', {}).keys())}")
print(f"   → Quality: {'PASS' if state.get('financial_validation', {}).get('quality', {}).get('passed') else 'FAIL'}")
print(f"   → Confidence: {state.get('confidence_score', 'N/A')}")
print(f"   → Route to: Report Writer")
print()
print("4. REPORT WRITER decided:")
print(f"   → Generate structured report")
print(f"   → Route to: Critic")
print()
print("5. CRITIC decided:")
print(f"   → Review quality")
print(f"   → Approval: {'YES' if json.loads(state.get('critique_feedback', '{}')).get('approved') else 'NO'}")
print(f"   → Route to: END")
print()

print("🎉 This demonstrates true agentic behavior!")
print("   Each agent made autonomous decisions based on the state.")
