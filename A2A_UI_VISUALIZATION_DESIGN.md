# A2A Agent Communication UI Visualization Design

## Overview

When A2A protocol is implemented, users should be able to see:

1. **Which agents are involved** in processing their request
2. **Real-time agent communication** flow
3. **Each agent's contribution** to the final result
4. **Performance metrics** per agent
5. **Success/failure status** of each agent interaction

This creates **transparency** and **trust** in the multi-agent system.

## Current UI vs Enhanced A2A UI

### Current UI (v1.0.15)

```
User Query → [Black Box Processing] → Result

UI shows:
- User's question
- Final answer
- (Behind the scenes: supervisor → document processor → embedding agent)
```

**Problem**: User has no visibility into the agent orchestration happening behind the scenes.

---

### Enhanced A2A UI (Proposed)

```
User Query → [Visible Agent Orchestration] → Result

UI shows:
- User's question
- Real-time agent activity visualization
- Agent communication flow diagram
- Each agent's contribution
- Final synthesized answer
```

**Benefit**: Complete transparency into how agents collaborate to answer the query.

---

## UI Components Design

### 1. Agent Activity Timeline (Real-time Stream)

**Location**: Center panel, below query input

**Design**:

```
┌─────────────────────────────────────────────────────┐
│  🎯 Query: "Analyze Q1 2025 earnings trends"        │
├─────────────────────────────────────────────────────┤
│                                                      │
│  ⏱️ 0.2s  🧠 Supervisor Agent                        │
│           ├─ Analyzed query intent                  │
│           ├─ Identified required capabilities:      │
│           │   • Document retrieval                  │
│           │   • Financial analysis                  │
│           └─ Routing to specialized agents...       │
│                                                      │
│  ⏱️ 0.8s  📄 Document Processing Agent               │
│           ├─ Retrieved 15 relevant documents        │
│           ├─ Extracted Q1 earnings data             │
│           └─ Passed to analysis agent...            │
│                                                      │
│  ⏱️ 1.5s  🌐 External: Financial Analysis Agent      │
│           ├─ Source: Private A2A Registry           │
│           ├─ Computed trend analysis                │
│           ├─ Identified growth patterns             │
│           └─ Returned insights...                   │
│                                                      │
│  ⏱️ 2.1s  🧠 Supervisor Agent                        │
│           ├─ Synthesized multi-agent results        │
│           └─ Generated final response ✓             │
│                                                      │
│  ✅ Complete (2.1s total)                           │
└─────────────────────────────────────────────────────┘
```

**Features**:

- Real-time streaming updates (WebSocket)
- Color coding by agent type
- Expandable sections for detailed logs
- Performance timing for each step

---

### 2. Agent Communication Flow Diagram

**Location**: Right sidebar panel

**Design**:

```
┌─────────────────────────────┐
│   Agent Flow Visualization  │
├─────────────────────────────┤
│                             │
│     👤 User                 │
│      │                      │
│      ↓                      │
│   🧠 Supervisor             │
│      │                      │
│      ├──→ 📄 Doc Processor  │
│      │     ↓                │
│      │   💾 Vector Search   │
│      │                      │
│      └──→ 🌐 External:      │
│           Financial Agent   │
│           (A2A Protocol)    │
│                             │
│      ← ← Results            │
│      │                      │
│      ↓                      │
│   🧠 Supervisor             │
│   (Synthesis)               │
│      │                      │
│      ↓                      │
│     👤 User                 │
│                             │
└─────────────────────────────┘
```

**Features**:

- Interactive nodes (click to see agent details)
- Animated data flow arrows
- Status indicators (processing/complete/error)
- Agent type icons

---

### 3. Agent Contribution Cards

**Location**: Below timeline, expandable sections

**Design**:

```
┌────────────────────────────────────────────────────┐
│  📄 Document Processing Agent                      │
│  ─────────────────────────────────────────────────│
│  Contribution:                                     │
│  • Retrieved 15 earnings documents                │
│  • Extracted 127 data points                      │
│  • Filtered to Q1 2025 timeframe                  │
│                                                    │
│  Performance:                                      │
│  • Response Time: 0.6s                            │
│  • Documents Processed: 15                        │
│  • Confidence: 94%                                │
│                                                    │
│  [View Details] [View Documents]                  │
└────────────────────────────────────────────────────┘

┌────────────────────────────────────────────────────┐
│  🌐 Financial Analysis Agent (External - A2A)      │
│  ─────────────────────────────────────────────────│
│  Source: Private A2A Registry                      │
│  Provider: FinancialInsights Corp                 │
│                                                    │
│  Contribution:                                     │
│  • Trend analysis: +12% growth trend              │
│  • Risk assessment: Low volatility                │
│  • Comparative benchmarks vs Q4 2024              │
│                                                    │
│  Performance:                                      │
│  • Response Time: 0.7s (external call)            │
│  • Confidence: 89%                                │
│  • Cost: $0.03 (API usage)                        │
│                                                    │
│  [View Analysis Details] [Agent Info]             │
└────────────────────────────────────────────────────┘
```

**Features**:

- Expandable/collapsible cards
- Agent-specific metrics
- Source identification (internal vs A2A external)
- Cost tracking for external agents

---

### 4. Agent Registry Browser (New Feature)

**Location**: Separate tab/modal

**Design**:

```
┌─────────────────────────────────────────────────────┐
│  🔍 Agent Registry Browser                          │
│  ─────────────────────────────────────────────────  │
│                                                      │
│  Search: [_____________________] 🔍                  │
│  Filter: [All] [Internal] [External-A2A] [Public]   │
│                                                      │
│  ┌──────────────────────────────────────────────┐  │
│  │ 📄 Document Processing Agent                  │  │
│  │ Type: Internal                                │  │
│  │ Capabilities: PDF, Excel, Text, Image         │  │
│  │ Status: ✅ Available                          │  │
│  │ [View Details]                                │  │
│  └──────────────────────────────────────────────┘  │
│                                                      │
│  ┌──────────────────────────────────────────────┐  │
│  │ 🌐 Financial Analysis Agent                   │  │
│  │ Type: External (A2A Protocol)                 │  │
│  │ Source: Private Registry                      │  │
│  │ Provider: FinancialInsights Corp              │  │
│  │ Capabilities: Trend Analysis, Forecasting     │  │
│  │ Status: ✅ Available                          │  │
│  │ Cost: $0.03/request                           │  │
│  │ [View Details] [Test Agent]                   │  │
│  └──────────────────────────────────────────────┘  │
│                                                      │
│  ┌──────────────────────────────────────────────┐  │
│  │ 🔗 Market Data Agent                          │  │
│  │ Type: External (A2A Protocol)                 │  │
│  │ Source: Public Registry                       │  │
│  │ Capabilities: Real-time market data           │  │
│  │ Status: ✅ Available                          │  │
│  │ [View Details] [Connect]                      │  │
│  └──────────────────────────────────────────────┘  │
│                                                      │
└─────────────────────────────────────────────────────┘
```

**Features**:

- Browse available agents (internal + A2A)
- Search by capability
- View agent details and pricing
- Test agent connections
- Add/remove external agents

---

### 5. Agent Performance Dashboard

**Location**: New tab in UI

**Design**:

```
┌─────────────────────────────────────────────────────┐
│  📊 Agent Performance Dashboard                     │
├─────────────────────────────────────────────────────┤
│                                                      │
│  Last 7 Days Performance:                           │
│                                                      │
│  📄 Document Processing Agent                       │
│  ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓ 94% Success Rate             │
│  Avg Response: 0.6s | Requests: 1,247               │
│                                                      │
│  🌐 Financial Analysis Agent (External)             │
│  ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓░░ 89% Success Rate              │
│  Avg Response: 0.8s | Requests: 342                 │
│  Cost: $10.26 total                                 │
│                                                      │
│  💾 Vector Search Agent                             │
│  ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓ 98% Success Rate             │
│  Avg Response: 0.3s | Requests: 2,156               │
│                                                      │
│  ┌─────────────────────────────────────────────┐   │
│  │  Agent Response Time Trends (7 days)        │   │
│  │                                              │   │
│  │  1.0s ┤                                      │   │
│  │  0.8s ┤     ●─●                              │   │
│  │  0.6s ┤   ●─●─●─●─●                          │   │
│  │  0.4s ┤ ●─●─────────●─●─●                    │   │
│  │  0.2s ┼────────────────────────►             │   │
│  │       Mon Tue Wed Thu Fri Sat Sun            │   │
│  └─────────────────────────────────────────────┘   │
│                                                      │
│  [Export Report] [Configure Alerts]                 │
└─────────────────────────────────────────────────────┘
```

**Features**:

- Success rates per agent
- Response time trends
- Cost tracking for external agents
- Alert configuration for failures

---

## UI Implementation Plan

### Phase 1: Backend WebSocket Support (Sprint 2)

**New Backend File**: `SCB_Agents/earningsai-backend/websocket_handler.py`

```python
from flask_socketio import SocketIO, emit
import json

socketio = SocketIO(app, cors_allowed_origins="*")

class AgentActivityLogger:
    def __init__(self, session_id):
        self.session_id = session_id

    def log_agent_start(self, agent_name, agent_type, task):
        """Log when an agent starts processing"""
        event = {
            "type": "agent_start",
            "agent_name": agent_name,
            "agent_type": agent_type,  # "internal" or "a2a_external"
            "task": task,
            "timestamp": time.time()
        }
        socketio.emit('agent_activity', event, room=self.session_id)

    def log_agent_progress(self, agent_name, message):
        """Log agent progress updates"""
        event = {
            "type": "agent_progress",
            "agent_name": agent_name,
            "message": message,
            "timestamp": time.time()
        }
        socketio.emit('agent_activity', event, room=self.session_id)

    def log_agent_complete(self, agent_name, result, metrics):
        """Log when an agent completes"""
        event = {
            "type": "agent_complete",
            "agent_name": agent_name,
            "result_summary": result,
            "metrics": {
                "response_time": metrics.get("response_time"),
                "confidence": metrics.get("confidence"),
                "cost": metrics.get("cost", 0)
            },
            "timestamp": time.time()
        }
        socketio.emit('agent_activity', event, room=self.session_id)

    def log_a2a_call(self, agent_name, registry_source, endpoint):
        """Log external A2A agent calls"""
        event = {
            "type": "a2a_call",
            "agent_name": agent_name,
            "registry_source": registry_source,  # "private" or "public"
            "endpoint": endpoint,
            "timestamp": time.time()
        }
        socketio.emit('agent_activity', event, room=self.session_id)
```

**Integration with Supervisor Agent**:

```python
# In supervisor_agent.py
from websocket_handler import AgentActivityLogger

class SupervisorAgent:
    def __init__(self, session_id):
        self.activity_logger = AgentActivityLogger(session_id)

    def process_query(self, query):
        # Log supervisor activity
        self.activity_logger.log_agent_start(
            "Supervisor Agent",
            "internal",
            "Query Analysis"
        )

        # Analyze query
        self.activity_logger.log_agent_progress(
            "Supervisor Agent",
            "Identified required capabilities: document_processing, financial_analysis"
        )

        # Route to internal agent
        result = self.document_agent.process()
        self.activity_logger.log_agent_complete(
            "Document Processing Agent",
            "Retrieved 15 documents",
            {"response_time": 0.6, "confidence": 0.94}
        )

        # Check if external A2A agent needed
        if self.needs_external_analysis(query):
            self.activity_logger.log_a2a_call(
                "Financial Analysis Agent",
                "private",
                "https://finanalysis.example.com/a2a"
            )

            external_result = self.a2a_client.call_agent(...)
            self.activity_logger.log_agent_complete(
                "Financial Analysis Agent (A2A)",
                "Trend analysis complete",
                {"response_time": 0.8, "confidence": 0.89, "cost": 0.03}
            )
```

---

### Phase 2: Frontend UI Components (Sprint 3)

**New Frontend Files**:

```
SCB_Agents/earningsai-ui/webapp/
├── components/
│   ├── AgentTimeline.js           # Real-time activity timeline
│   ├── AgentFlowDiagram.js        # Visual flow diagram
│   ├── AgentContributionCard.js   # Individual agent cards
│   ├── AgentRegistryBrowser.js    # Registry browser
│   └── AgentDashboard.js          # Performance dashboard
│
└── utils/
    └── websocket.js                # WebSocket connection manager
```

**Component: AgentTimeline.js** (React/UI5)

```javascript
import React, { useState, useEffect } from "react";
import io from "socket.io-client";

export const AgentTimeline = ({ sessionId }) => {
  const [activities, setActivities] = useState([]);
  const [socket, setSocket] = useState(null);

  useEffect(() => {
    // Connect to WebSocket
    const newSocket = io("https://your-backend.cfapps.sap.hana.ondemand.com");
    newSocket.emit("join", { session_id: sessionId });

    // Listen for agent activity events
    newSocket.on("agent_activity", (event) => {
      setActivities((prev) => [...prev, event]);
    });

    setSocket(newSocket);

    return () => newSocket.close();
  }, [sessionId]);

  return (
    <div className="agent-timeline">
      <h3>🎯 Query Processing</h3>
      {activities.map((activity, idx) => (
        <AgentActivityItem key={idx} activity={activity} />
      ))}
    </div>
  );
};

const AgentActivityItem = ({ activity }) => {
  const getIcon = (agentName) => {
    if (agentName.includes("Supervisor")) return "🧠";
    if (agentName.includes("Document")) return "📄";
    if (agentName.includes("External") || agentName.includes("A2A"))
      return "🌐";
    return "⚙️";
  };

  return (
    <div className={`activity-item ${activity.type}`}>
      <span className="timestamp">⏱️ {activity.elapsed}s</span>
      <span className="agent-icon">{getIcon(activity.agent_name)}</span>
      <div className="activity-details">
        <strong>{activity.agent_name}</strong>
        {activity.type === "agent_start" && <p>Starting: {activity.task}</p>}
        {activity.type === "agent_progress" && <p>{activity.message}</p>}
        {activity.type === "agent_complete" && (
          <div>
            <p>✅ {activity.result_summary}</p>
            <div className="metrics">
              <span>⏱️ {activity.metrics.response_time}s</span>
              <span>📊 {activity.metrics.confidence * 100}% confidence</span>
              {activity.metrics.cost > 0 && (
                <span>💰 ${activity.metrics.cost}</span>
              )}
            </div>
          </div>
        )}
        {activity.type === "a2a_call" && (
          <p>🌐 Calling external agent via A2A Protocol</p>
        )}
      </div>
    </div>
  );
};
```

**Component: AgentFlowDiagram.js** (Using D3.js or React Flow)

```javascript
import React, { useState, useEffect } from "react";
import ReactFlow, { Background, Controls } from "react-flow-renderer";

export const AgentFlowDiagram = ({ activities }) => {
  const [nodes, setNodes] = useState([]);
  const [edges, setEdges] = useState([]);

  useEffect(() => {
    // Build flow diagram from activities
    const flowData = buildFlowFromActivities(activities);
    setNodes(flowData.nodes);
    setEdges(flowData.edges);
  }, [activities]);

  return (
    <div className="agent-flow-diagram" style={{ height: "400px" }}>
      <ReactFlow nodes={nodes} edges={edges} fitView>
        <Background />
        <Controls />
      </ReactFlow>
    </div>
  );
};

function buildFlowFromActivities(activities) {
  const nodes = [
    { id: "user", data: { label: "👤 User" }, position: { x: 250, y: 0 } },
  ];

  const edges = [];
  let yPosition = 100;

  activities.forEach((activity, idx) => {
    if (activity.type === "agent_start") {
      const nodeId = `agent_${idx}`;
      nodes.push({
        id: nodeId,
        data: {
          label: `${getIcon(activity.agent_name)} ${activity.agent_name}`,
          type: activity.agent_type,
        },
        position: { x: 250, y: yPosition },
        style: {
          background:
            activity.agent_type === "a2a_external" ? "#e3f2fd" : "#f5f5f5",
          border:
            activity.agent_type === "a2a_external"
              ? "2px solid #2196f3"
              : "1px solid #ccc",
        },
      });

      edges.push({
        id: `edge_${idx}`,
        source: idx === 0 ? "user" : `agent_${idx - 1}`,
        target: nodeId,
        animated: true,
      });

      yPosition += 100;
    }
  });

  return { nodes, edges };
}
```

---

### Phase 3: UI Layout Integration (Sprint 3-4)

**Update Main UI View** (`SCB_Agents/earningsai-ui/webapp/view/Main.view.xml`):

```xml
<mvc:View xmlns:mvc="sap.ui.core.mvc" xmlns="sap.m" xmlns:l="sap.ui.layout">
  <Page title="EarningsAI Ecosystem Agent">

    <!-- Query Input Section -->
    <l:VerticalLayout class="query-section">
      <TextArea id="queryInput" rows="3" placeholder="Ask a question..."/>
      <Button text="Submit Query" press=".onSubmitQuery"/>
    </l:VerticalLayout>

    <!-- Split View: Main Content + Agent Activity -->
    <l:HorizontalLayout>

      <!-- Left: Query Results (70%) -->
      <l:VerticalLayout width="70%">
        <Panel headerText="Response">
          <Text id="responseText"/>
        </Panel>

        <!-- Agent Contributions -->
        <Panel headerText="Agent Contributions" expandable="true">
          <List id="agentContributionsList"/>
        </Panel>
      </l:VerticalLayout>

      <!-- Right: Real-time Agent Activity (30%) -->
      <l:VerticalLayout width="30%" class="agent-activity-sidebar">

        <!-- Agent Timeline -->
        <Panel headerText="🎯 Agent Activity">
          <custom:AgentTimeline id="agentTimeline"/>
        </Panel>

        <!-- Agent Flow Diagram -->
        <Panel headerText="📊 Agent Flow" expandable="true" expanded="false">
          <custom:AgentFlowDiagram id="agentFlow"/>
        </Panel>

      </l:VerticalLayout>

    </l:HorizontalLayout>

    <!-- Bottom Tabs -->
    <IconTabBar>
      <items>
        <IconTabFilter text="Agent Registry" key="registry">
          <custom:AgentRegistryBrowser/>
        </IconTabFilter>
        <IconTabFilter text="Performance" key="performance">
          <custom:AgentDashboard/>
        </IconTabFilter>
      </items>
    </IconTabBar>

  </Page>
</mvc:View>
```

---

## User Experience Flow

### Example: User asks "Analyze Q1 2025 earnings trends"

**Step 1**: User submits query

- UI shows loading state
- WebSocket connection established

**Step 2**: Real-time agent activity appears

```
⏱️ 0.1s 🧠 Supervisor Agent
        ├─ Query received and analyzed
        └─ Routing to specialized agents...

⏱️ 0.3s 📄 Document Processing Agent
        ├─ Searching vector database...
        └─ Found 15 relevant documents

⏱️ 0.8s 🌐 Financial Analysis Agent (External - A2A)
        ├─ Source: Private Registry
        ├─ Provider: FinancialInsights Corp
        └─ Running trend analysis...

⏱️ 1.5s 🧠 Supervisor Agent
        ├─ Synthesizing results
        └─ Generating response ✓
```

**Step 3**: Final response displayed with agent contributions

**Step 4**: User can:

- Click on any agent to see detailed logs
- View the flow diagram showing agent communication
- Check performance metrics
- Browse the agent registry to see available agents

---

## Benefits of UI Visualization

1. **Transparency**: Users understand how their query is processed
2. **Trust**: Seeing the process builds confidence in results
3. **Debugging**: Easy to identify which agent failed or is slow
4. **Cost Awareness**: Users see costs of external A2A agents
5. **Discovery**: Agent registry browser helps users understand capabilities
6. **Performance Monitoring**: Dashboard shows system health

---

## UI Settings & Configuration

Add user preferences for agent visualization:

```
Settings → Agent Activity Display
├─ [x] Show real-time agent activity
├─ [x] Show agent flow diagram
├─ [x] Show external A2A agent calls
├─ [x] Show performance metrics
├─ [ ] Show detailed logs (advanced)
└─ [ ] Show cost breakdown
```

---

## Mobile Responsive Design

For mobile devices, simplify the view:

```
Mobile View:
┌─────────────────────┐
│  Query Input        │
├─────────────────────┤
│  Response           │
├─────────────────────┤
│  🎯 Agent Activity  │
│  [Expandable]       │
│                     │
│  ⏱️ 0.3s 🧠 Super.  │
│  ⏱️ 0.8s 📄 Doc.    │
│  ⏱️ 1.5s 🌐 Ext.    │
│                     │
└─────────────────────┘
```

---

## Implementation Timeline

| Sprint       | Backend Work                           | Frontend Work                            |
| ------------ | -------------------------------------- | ---------------------------------------- |
| **Sprint 2** | WebSocket support, AgentActivityLogger | -                                        |
| **Sprint 3** | Integrate with agent system            | AgentTimeline, AgentFlowDiagram          |
| **Sprint 4** | A2A call logging, metrics              | AgentContributionCards, Registry Browser |
| **Sprint 5** | Performance tracking API               | AgentDashboard, Settings                 |
| **Sprint 6** | Polish, testing                        | UI polish, responsive design             |

---

## Summary

**Yes, the UI should definitely be updated!**

**Changes needed**:

1. ✅ Add WebSocket support for real-time updates
2. ✅ Create agent activity timeline component
3. ✅ Create agent flow visualization
4. ✅ Add agent contribution cards
5. ✅ Build agent registry browser
6. ✅ Add performance dashboard

**Benefits**:

- Complete transparency into agent orchestration
- Better debugging and monitoring
- User trust and engagement
- Cost awareness for external agents

**When to implement**:

- Backend WebSocket: Sprint 2 (while building A2A server)
- Frontend Components: Sprint 3-4 (parallel with A2A client)
- Polish & Integration: Sprint 5-6

This creates a **true multi-agent ecosystem UI** where users can see and understand how agents collaborate!

---

**Document Status**: UI Design Guide v1.0
**Created**: 2026-01-06
**Purpose**: Define UI visualization for A2A agent communication
