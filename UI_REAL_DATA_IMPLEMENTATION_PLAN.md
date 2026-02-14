# UI Real Data Implementation Plan - v1.0.29

**Date:** January 8, 2026  
**Current Version:** 1.0.28  
**Target Version:** 1.0.29  
**Objective:** Replace dummy data with real data & implement A2A message/task tracking

---

## 🎯 Implementation Strategy

### Phase 1: A2A Protocol Compliance (Priority 1)

**Issue:** We're creating tasks in-memory but not persisting messages/tasks to database per A2A spec

### Phase 2: Real Data Integration (Priority 2)

**Issue:** UI dashboards showing dummy data instead of actual system metrics

---

## 📊 Current State Analysis

### What We Have:

✅ Tasks created in `a2a_server.py` (in-memory `_tasks` dict)  
✅ Agent tables in HANA (preferences, decisions, performance, feedback)  
✅ Agent capabilities defined in `agent_card.json` (4 capabilities)  
❌ No MESSAGE table (required by A2A protocol)  
❌ No TASK table (required by A2A protocol)  
❌ UI showing dummy data instead of real metrics

### What A2A Protocol Requires:

According to https://a2a-protocol.org/latest/topics/key-concepts/#core-actors-in-a2a-interactions:

1. **MESSAGE Table** - Store all agent communications
2. **TASK Table** - Store all task executions
3. **Messages** should have:
   - message_id
   - session_id
   - agent_id (sender/receiver)
   - content
   - timestamp
   - parent_message_id (for threading)
4. **Tasks** should have:
   - task_id
   - capability
   - status
   - parameters
   - result
   - created/updated timestamps

---

## 🏗️ Implementation Plan

### Step 1: Create A2A Database Tables

**New Tables Needed:**

```sql
-- A2A_MESSAGES table
CREATE TABLE EARNINGSAI_ECOSYSTEM.A2A_MESSAGES (
    MESSAGE_ID NVARCHAR(36) PRIMARY KEY DEFAULT SYSUUID,
    SESSION_ID NVARCHAR(36) NOT NULL,
    TASK_ID NVARCHAR(36),
    SENDER_AGENT_ID NVARCHAR(100) NOT NULL,
    RECEIVER_AGENT_ID NVARCHAR(100),
    MESSAGE_TYPE NVARCHAR(50) NOT NULL, -- 'user_query', 'agent_response', 'agent_to_agent'
    CONTENT NCLOB,
    PARENT_MESSAGE_ID NVARCHAR(36),
    METADATA NCLOB, -- JSON metadata
    CREATED_DATE TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- A2A_TASKS table
CREATE TABLE EARNINGSAI_ECOSYSTEM.A2A_TASKS (
    TASK_ID NVARCHAR(36) PRIMARY KEY,
    SESSION_ID NVARCHAR(36) NOT NULL,
    CAPABILITY NVARCHAR(100) NOT NULL,
    STATUS NVARCHAR(20) NOT NULL, -- 'pending', 'processing', 'completed', 'failed'
    PARAMETERS NCLOB, -- JSON parameters
    RESULT NCLOB, -- JSON result
    ERROR_MESSAGE NCLOB,
    EXECUTION_TIME_MS INTEGER,
    CREATED_DATE TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UPDATED_DATE TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    COMPLETED_DATE TIMESTAMP
);

-- Indexes for performance
CREATE INDEX IDX_MESSAGES_SESSION ON EARNINGSAI_ECOSYSTEM.A2A_MESSAGES(SESSION_ID);
CREATE INDEX IDX_MESSAGES_TASK ON EARNINGSAI_ECOSYSTEM.A2A_MESSAGES(TASK_ID);
CREATE INDEX IDX_TASKS_SESSION ON EARNINGSAI_ECOSYSTEM.A2A_TASKS(SESSION_ID);
CREATE INDEX IDX_TASKS_STATUS ON EARNINGSAI_ECOSYSTEM.A2A_TASKS(STATUS);
CREATE INDEX IDX_TASKS_CREATED ON EARNINGSAI_ECOSYSTEM.A2A_TASKS(CREATED_DATE DESC);
```

**File:** `earningsai-backend/database/create_a2a_tables.sql`

---

### Step 2: Update A2A Server to Persist Messages/Tasks

**Changes to `earningsai-backend/a2a/a2a_server.py`:**

```python
# Add database persistence functions

def persist_task_to_db(task, db_connection):
    """Save task to A2A_TASKS table"""
    cursor = db_connection.cursor()
    cursor.execute("""
        INSERT INTO EARNINGSAI_ECOSYSTEM.A2A_TASKS
        (TASK_ID, SESSION_ID, CAPABILITY, STATUS, PARAMETERS, CREATED_DATE)
        VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
    """, (
        task['task_id'],
        task.get('session_id', 'default'),
        task['capability'],
        task['status'],
        json.dumps(task['parameters'])
    ))
    db_connection.commit()
    cursor.close()

def persist_message_to_db(message, db_connection):
    """Save message to A2A_MESSAGES table"""
    cursor = db_connection.cursor()
    cursor.execute("""
        INSERT INTO EARNINGSAI_ECOSYSTEM.A2A_MESSAGES
        (MESSAGE_ID, SESSION_ID, TASK_ID, SENDER_AGENT_ID, MESSAGE_TYPE, CONTENT, CREATED_DATE)
        VALUES (?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
    """, (
        message['message_id'],
        message['session_id'],
        message.get('task_id'),
        message['sender_agent_id'],
        message['message_type'],
        json.dumps(message['content'])
    ))
    db_connection.commit()
    cursor.close()

# Update execute_capability to persist
def execute_capability():
    # ... existing code ...
    task = create_task(capability, parameters)

    # PERSIST TASK
    persist_task_to_db(task, get_db_connection())

    # Execute and persist result
    result = route_to_capability(capability, parameters)
    update_task_status(task_id, 'completed', result=result)

    # UPDATE TASK IN DB
    update_task_in_db(task_id, 'completed', result, db_connection)
```

---

### Step 3: Create Backend Endpoints for Real Metrics

**New Endpoints in `server.py`:**

```python
@app.route('/api/agent-health/metrics', methods=['GET'])
@require_auth
def get_agent_health_metrics():
    """
    Get real-time agent health metrics

    Returns:
    {
        "system_health": "operational" | "degraded" | "critical",
        "active_agents": 4,
        "total_agents": 4,
        "tasks_today": 127,
        "avg_response_time_ms": 3842,
        "capabilities": [
            {
                "name": "document_processing",
                "description": "...",
                "status": "active",
                "tasks_completed": 45,
                "avg_time_ms": 2100
            },
            ...
        ],
        "recent_workflows": [
            {
                "workflow_id": "WF-001234",
                "type": "Financial Query",
                "status": "complete",
                "duration_s": 12.4,
                "timestamp": "10:23 AM"
            },
            ...
        ]
    }
    """
    # Query A2A_TASKS table for real data
    # Query agent_card.json for capabilities
    # Calculate metrics from database

@app.route('/api/dashboard/stats', methods=['GET'])
@require_auth
def get_dashboard_stats():
    """
    Get real-time dashboard statistics

    Returns:
    {
        "documents_uploaded": 47,
        "active_agents": 4,
        "tasks_today": 127,
        "avg_response_time_s": 3.8,
        "system_status": "operational"
    }
    """
    # Query HANA for real counts and metrics
```

---

### Step 4: Update Agent Health UI Controller

**Changes to `earningsai-ui/webapp/controller/AgentHealth.controller.js`:**

```javascript
onInit: function() {
    // Load real metrics from backend
    this.loadAgentMetrics();

    // Set up auto-refresh every 30 seconds
    this._autoRefreshInterval = setInterval(() => {
        this.loadAgentMetrics();
    }, 30000);
},

loadAgentMetrics: function() {
    var that = this;

    fetch("/api/agent-health/metrics")
        .then(response => response.json())
        .then(data => {
            // Update system health
            var oModel = this.getModel("app");
            oModel.setProperty("/agentHealth/systemStatus", data.system_health);
            oModel.setProperty("/agentHealth/activeAgents", data.active_agents);
            oModel.setProperty("/agentHealth/totalAgents", data.total_agents);
            oModel.setProperty("/agentHealth/tasksToday", data.tasks_today);
            oModel.setProperty("/agentHealth/avgResponseTime", data.avg_response_time_ms / 1000);

            // Update capabilities (show agent cards with real capabilities)
            oModel.setProperty("/agentHealth/capabilities", data.capabilities);

            // Update recent workflows
            oModel.setProperty("/agentHealth/recentWorkflows", data.recent_workflows);
        })
        .catch(error => {
            that.showErrorMessage("Failed to load agent metrics: " + error.message);
        });
}
```

---

### Step 5: Update Home Screen UI Controller

**Changes to `earningsai-ui/webapp/controller/Home.controller.js`:**

```javascript
onInit: function() {
    this.loadDashboardStats();
},

loadDashboardStats: function() {
    var that = this;

    fetch("/api/dashboard/stats")
        .then(response => response.json())
        .then(data => {
            var oModel = this.getModel("app");
            oModel.setProperty("/dashboard/documentsUploaded", data.documents_uploaded);
            oModel.setProperty("/dashboard/activeAgents", data.active_agents);
            oModel.setProperty("/dashboard/tasksToday", data.tasks_today);
            oModel.setProperty("/dashboard/avgResponseTime", data.avg_response_time_s);
            oModel.setProperty("/dashboard/systemStatus", data.system_status);
        })
        .catch(error => {
            console.error("Failed to load dashboard stats:", error);
        });
}
```

---

### Step 6: Update Agent Health View XML

**Changes to `earningsai-ui/webapp/view/AgentHealth.view.xml`:**

```xml
<!-- Active Agents Section - Display Real Capabilities -->
<VBox class="sapUiSmallMarginTop">
    <Title text="Active Agents" level="H3"/>
    <List items="{app>/agentHealth/capabilities}">
        <CustomListItem>
            <HBox class="sapUiTinyMargin">
                <core:Icon
                    src="sap-icon://workflow-tasks"
                    size="3rem"
                    class="sapUiSmallMarginEnd"
                    color="{= ${app>status} === 'active' ? 'Positive' : 'Critical' }"
                />
                <VBox class="sapUiSmallMarginBegin">
                    <Title text="{app>name}" level="H4"/>
                    <Text text="{app>description}" class="sapUiTinyMarginTop"/>
                    <HBox class="sapUiTinyMarginTop">
                        <Text text="Tasks: {app>tasks_completed}"/>
                        <Text text=" | Avg Time: {app>avg_time_ms}ms" class="sapUiSmallMarginBegin"/>
                        <ObjectStatus
                            text="{app>status}"
                            state="{= ${app>status} === 'active' ? 'Success' : 'Error' }"
                            class="sapUiSmallMarginBegin"
                        />
                    </HBox>
                </VBox>
            </HBox>
        </CustomListItem>
    </List>
</VBox>

<!-- Recent Workflows - Real Data -->
<Table items="{app>/agentHealth/recentWorkflows}">
    <!-- Bind to real workflow data -->
</Table>
```

---

## 📋 Implementation Checklist

### Phase 1: Database & A2A Protocol (Days 1-2)

- [ ] Create `create_a2a_tables.sql` script
- [ ] Add table initialization to `table_initializer.py`
- [ ] Update `a2a_server.py` to persist tasks to database
- [ ] Add message persistence when agents respond
- [ ] Create `/api/agent-health/metrics` endpoint
- [ ] Create `/api/dashboard/stats` endpoint
- [ ] Test database persistence

### Phase 2: UI Integration (Day 2)

- [ ] Update `AgentHealth.controller.js` to load real data
- [ ] Update `Home.controller.js` to load real stats
- [ ] Update `AgentHealth.view.xml` to show capabilities
- [ ] Add auto-refresh functionality
- [ ] Add loading indicators
- [ ] Test UI with real data

### Phase 3: Testing & Deployment (Day 3)

- [ ] Integration testing
- [ ] Verify A2A protocol compliance
- [ ] Build MTA package v1.0.29
- [ ] Deploy to Cloud Foundry
- [ ] User acceptance testing
- [ ] Documentation

---

## 🔍 Key Insights from Agent Card

**Current Capabilities (to display in UI):**

1. **document_processing**

   - Process PDF, Excel, text, and image documents
   - OCR and content extraction
   - Status: Active

2. **vector_search**

   - Semantic search across financial documents
   - HANA vector database
   - Status: Active

3. **excel_analysis**

   - Coda framework for financial insights
   - Peer/trend/variance analysis
   - Status: Active

4. **dublin_core_metadata**
   - Extract and manage document metadata
   - Dublin Core standards
   - Status: Active

---

## 💡 A2A Protocol Compliance Gap

### Current Implementation:

```python
# a2a_server.py - Line ~40
_tasks = {}  # In-memory only! ❌

def create_task(capability, parameters):
    task_id = generate_task_id()
    task = {
        'task_id': task_id,
        'capability': capability,
        'parameters': parameters,
        'status': 'pending',
        # ... more fields
    }
    _tasks[task_id] = task  # Only in memory!
    return task
```

### What's Missing:

- ❌ Tasks lost on server restart
- ❌ No message history
- ❌ No conversation threading
- ❌ Can't query historical tasks
- ❌ Can't generate reports/analytics

### What We Need:

```python
def create_task(capability, parameters, session_id, db_connection):
    task = {
        'task_id': generate_task_id(),
        'session_id': session_id,
        'capability': capability,
        'parameters': parameters,
        'status': 'pending',
        'created_at': datetime.utcnow().isoformat()
    }

    # PERSIST TO DATABASE
    cursor = db_connection.cursor()
    cursor.execute("""
        INSERT INTO A2A_TASKS
        (TASK_ID, SESSION_ID, CAPABILITY, STATUS, PARAMETERS, CREATED_DATE)
        VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
    """, (task['task_id'], task['session_id'], task['capability'],
          task['status'], json.dumps(task['parameters'])))
    db_connection.commit()
    cursor.close()

    # Also store in memory for fast access
    _tasks[task['task_id']] = task

    return task
```

---

## 🎨 UI Mockup - What Users Will See

### Agent Health Screen - After Implementation:

```
System Health
┌─────────────────────────────────────────────────┐
│ ✅ All Systems Operational                      │
└─────────────────────────────────────────────────┘

Active Agents: 4/4    Tasks Today: 127    Avg Response: 3.8s

Active Agents
┌─────────────────────────────────────────────────┐
│ 🤖 Document Processing                          │
│    Process PDFs, Excel, text with OCR           │
│    Tasks: 45 | Avg Time: 2100ms | ✅ Active    │
├─────────────────────────────────────────────────┤
│ 🔍 Vector Search                                │
│    Semantic search across financial docs         │
│    Tasks: 67 | Avg Time: 1200ms | ✅ Active    │
├─────────────────────────────────────────────────┤
│ 📊 Excel Analysis                               │
│    Financial insights via Coda framework         │
│    Tasks: 12 | Avg Time: 3500ms | ✅ Active    │
├─────────────────────────────────────────────────┤
│ 📋 Dublin Core Metadata                         │
│    Extract and manage document metadata          │
│    Tasks: 3 | Avg Time: 800ms | ✅ Active      │
└─────────────────────────────────────────────────┘

Recent Workflow Executions (Real Data from A2A_TASKS)
┌──────────┬──────────────────┬────────────┬──────────┬──────────┐
│ ID       │ Type             │ Status     │ Duration │ Time     │
├──────────┼──────────────────┼────────────┼──────────┼──────────┤
│ WF-12347 │ Vector Search    │ Complete   │ 1.2s     │ 2:15 PM  │
│ WF-12346 │ Document Upload  │ Complete   │ 4.5s     │ 2:10 PM  │
│ WF-12345 │ Excel Analysis   │ Complete   │ 3.2s     │ 2:05 PM  │
└──────────┴──────────────────┴────────────┴──────────┴──────────┘
```

---

## 🚀 Implementation Steps (Detailed)

### Day 1 Morning: Database Setup

1. Create `create_a2a_tables.sql`
2. Add initialization to `table_initializer.py`
3. Test table creation locally
4. Deploy schema updates

### Day 1 Afternoon: A2A Persistence

1. Add database helper functions to `a2a_server.py`
2. Update `create_task()` to persist to database
3. Update `update_task_status()` to update database
4. Add message persistence functions
5. Test task/message persistence

### Day 2 Morning: Backend Metrics Endpoints

1. Implement `/api/agent-health/metrics`

   - Query A2A_TASKS for task counts
   - Calculate response times from AGENT_PERFORMANCE_METRICS
   - Load capabilities from agent_card.json
   - Query recent workflows

2. Implement `/api/dashboard/stats`
   - Get document count from DOCUMENTS table
   - Get active agents count (4 capabilities)
   - Get today's tasks from A2A_TASKS
   - Calculate avg response time

### Day 2 Afternoon: UI Updates

1. Update `AgentHealth.controller.js`

   - Replace dummy data with API calls
   - Add auto-refresh
   - Add error handling

2. Update `Home.controller.js`

   - Connect to real stats endpoint
   - Update Quick Stats cards

3. Update view XML files
   - Bind to real data models
   - Show capability details

### Day 3: Testing & Deployment

1. Integration testing
2. Verify all screens show real data
3. Build v1.0.29
4. Deploy to Cloud Foundry
5. User acceptance testing

---

## 📈 Expected Outcomes

### What Users Will See:

✅ **Home Screen:**

- Real document count from HANA
- Actual number of active agents (4)
- Today's actual task count
- Real average response time

✅ **Agent Health Screen:**

- 4 capability cards with real data:
  - document_processing
  - vector_search
  - excel_analysis
  - dublin_core_metadata
- Real task counts per capability
- Actual response times per capability
- Real workflow executions from database

✅ **A2A Protocol Compliance:**

- All messages persisted to A2A_MESSAGES
- All tasks persisted to A2A_TASKS
- Full audit trail available
- Can generate analytics/reports
- System survives restarts

---

## ⚠️ Important Notes

1. **Database Migration:** Need to run schema updates on existing deployment
2. **Backward Compatibility:** Existing in-memory tasks won't be migrated
3. **Performance:** Add indexes for query optimization
4. **Monitoring:** Can now track all agent activity historically

---

## 🎯 Success Criteria

- [ ] A2A_MESSAGES table created and populated
- [ ] A2A_TASKS table created and populated
- [ ] Agent Health shows 4 real capabilities
- [ ] Home screen shows real statistics
- [ ] Recent workflows show actual executions
- [ ] No dummy data anywhere
- [ ] Auto-refresh working
- [ ] A2A protocol compliant

---

**Ready to start implementation!** 🚀

This plan ensures we:

1. Fix A2A protocol compliance (persist messages/tasks)
2. Show real data in UI
3. Display actual agent capabilities
4. Provide monitoring foundation for future agents
