# Agent Directory UI Enhancement Design - v1.0.137

**Date**: 2026-01-25  
**Status**: Design Recommendation (No Code Changes)  
**User Request**: "lets a table like how it is now with list of agents.. each row in the table call be trea which we can expland to see it capability.. each capability should have some 1 or 2 line description on what i can do"

---

## 📊 Current State Analysis

### Existing UI (Card-Based Layout)

**✅ Strengths:**

- Clean visual hierarchy with agent cards
- Shows key metrics: Total Agents (3), Active Agents (3), Total Capabilities (11)
- Registry Overview panel provides health status
- Color-coded status indicators (Success/Active states)

**⚠️ Limitations:**

- Capability descriptions are missing (only names shown as tokens)
- No expandable details for capabilities
- Difficult to compare agents side-by-side
- Limited scalability for many agents
- No sorting/filtering by capability features

---

## 🎨 Recommended UI Enhancement: Tree Table Design

### Design Concept

**"Expandable Agent Table with Capability Drill-Down"**

Transform from card-based layout to a **hierarchical tree table** where:

- **Level 1 (Parent Rows)**: Agents with summary information
- **Level 2 (Expandable Children)**: Individual capabilities with descriptions

---

## 📐 Detailed Layout Specification

### 1. Registry Overview Panel (Keep Current)

```
┌─────────────────────────────────────────────────────────────────┐
│ Registry Overview                                               │
├─────────────────────────────────────────────────────────────────┤
│ Total Agents: 3  │  Active: 3  │  Capabilities: 11  │  Status: ✓│
└─────────────────────────────────────────────────────────────────┘
```

**No changes needed** - current panel works well

---

### 2. Agent Tree Table (NEW Design)

#### Table Header

```
┌──────────────────────────────────────────────────────────────────────────────────┐
│ Registered Agents (3)                              [🔄 Refresh] [🔍 Filter] [➕ Add]│
├──────────────────────────────────────────────────────────────────────────────────┤
│ ▼ Agent Name        │ Version │ Status    │ Capabilities │ Last Updated │ Actions│
├──────────────────────────────────────────────────────────────────────────────────┤
```

#### Collapsed Agent Row (Parent)

```
│ ▶ [🤖] EarningsAI Ecosystem Agent  │ v1.0.0 │ 🟢 Active │ 4 capabilities │ 2026-01-06 │ [👁️][⚙️]│
│   Financial document processing and analysis agent with vector search...          │
├──────────────────────────────────────────────────────────────────────────────────┤
```

#### Expanded Agent Row (With Capabilities)

```
│ ▼ [🤖] EarningsAI Ecosystem Agent  │ v1.0.0 │ 🟢 Active │ 4 capabilities │ 2026-01-06 │ [👁️][⚙️]│
│   Financial document processing and analysis agent with vector search...          │
│   ├─────────────────────────────────────────────────────────────────────────────┤
│   │ 📄 document_processing                                                      │
│   │ ↳ Process PDF, Excel, text, and image documents with OCR and content       │
│   │   extraction. Supports table extraction, image processing, and metadata.   │
│   │   [Input: document_url, document_type] [Output: document_id, extracted_text]│
│   │                                                           [📖 Details] [▶️ Test]│
│   ├─────────────────────────────────────────────────────────────────────────────┤
│   │ 🔍 vector_search                                                            │
│   │ ↳ Semantic search across embedded financial documents using HANA vector    │
│   │   database. Returns ranked results with similarity scores and metadata.    │
│   │   [Input: query, top_k] [Output: results, similarity_scores]                │
│   │                                                           [📖 Details] [▶️ Test]│
│   ├─────────────────────────────────────────────────────────────────────────────┤
│   │ 📊 excel_analysis                                                           │
│   │ ↳ Analyze Excel data using Coda framework for financial insights including │
│   │   peer analysis, trend analysis, and variance detection.                   │
│   │   [Input: excel_url, query] [Output: analysis_result, insights]             │
│   │                                                           [📖 Details] [▶️ Test]│
│   ├─────────────────────────────────────────────────────────────────────────────┤
│   │ 📋 dublin_core_metadata                                                     │
│   │ ↳ Extract and manage Dublin Core metadata for documents including title,   │
│   │   creator, subject, and description fields.                                │
│   │   [Input: document_url, operation] [Output: metadata]                       │
│   │                                                           [📖 Details] [▶️ Test]│
│   └─────────────────────────────────────────────────────────────────────────────┘
├──────────────────────────────────────────────────────────────────────────────────┤
│ ▶ [🛡️] GateKeeper Agent            │ v1.0.0 │ 🟢 Active │ 4 capabilities │ 2026-01-10 │ [👁️][⚙️]│
│   Document validation and compliance gateway. Validates metadata, checks...       │
├──────────────────────────────────────────────────────────────────────────────────┤
│ ▶ [🏠] Local AI Agent               │ v1.0.0 │ 🟢 Active │ 3 capabilities │ 2026-01-12 │ [👁️][⚙️]│
│   Processes copyright-protected documents with on-premise Ollama models...        │
└──────────────────────────────────────────────────────────────────────────────────┘
```

---

## 🎯 Key Design Features

### Feature 1: Expandable Tree Structure

**Implementation**: `sap.ui.table.TreeTable` with master-detail pattern

**Behavior:**

- Click **▶** arrow to expand agent and show capabilities
- Click **▼** arrow to collapse agent
- **Smooth animation** on expand/collapse (300ms transition)
- **Persist expansion state** in session storage

### Feature 2: Capability Cards (Nested Rows)

Each capability displays:

1. **Icon** (📄 document, 🔍 search, 📊 analysis, 🛡️ validation)
2. **Capability Name** (Bold, 14px font)
3. **Description** (1-2 lines, Gray text, 12px font)
4. **Input/Output Tags** (Compact chips showing key parameters)
5. **Action Buttons**:
   - 📖 **Details**: Opens capability specification dialog
   - ▶️ **Test**: Opens capability testing interface

### Feature 3: Enhanced Agent Row

**Primary Information:**

- **Agent Icon** (Color-coded: 🤖 blue, 🛡️ orange, 🏠 green)
- **Agent Name** (Bold, 16px)
- **Version Badge** (Chip style)
- **Status Indicator** (🟢 Active, 🟡 Warning, 🔴 Error)
- **Capability Count** (e.g., "4 capabilities")
- **Last Updated Date**

**Secondary Information (Subtitle Row):**

- **Agent Description** (Gray text, italic, truncated to 100 chars)

**Action Buttons:**

- 👁️ **View**: Navigate to Agent Health page
- ⚙️ **Configure**: Opens agent settings dialog

### Feature 4: Advanced Filtering & Search

**Filter Panel (Collapsible):**

```
┌──────────────────────────────────────────────────────┐
│ Filters                                        [×]   │
├──────────────────────────────────────────────────────┤
│ 🔍 Search: [_________________] (Search by name/capability)│
│                                                      │
│ Status:     [✓ Active] [ ] Inactive  [ ] Error     │
│ Capability: [✓ All] [ ] Document [ ] Search [ ] Validation│
│ Provider:   [✓ All] [ ] SCB [ ] SAP [ ] External    │
│                                                      │
│                        [Apply Filter] [Clear]       │
└──────────────────────────────────────────────────────┘
```

### Feature 5: Responsive Column Visibility

**Desktop View (>1024px):** Show all columns  
**Tablet View (768px-1024px):** Hide "Last Updated"  
**Mobile View (<768px):** Show only Agent Name + Capabilities count, stack other info

---

## 🎨 Visual Design Specifications

### Color Palette (Fiori Horizon Theme)

```css
/* Agent Status Colors */
Active:    #2AD62A (Success Green)
Warning:   #FFD700 (Warning Yellow)
Error:     #FF4444 (Error Red)
Inactive:  #999999 (Gray)

/* Agent Type Colors */
Ecosystem: #0854A0 (SAP Blue)
GateKeeper: #FF8C00 (Orange)
Local AI:   #10A010 (Green)

/* Background Colors */
Agent Row (Collapsed):  #FFFFFF
Agent Row (Expanded):   #F5F5F5
Capability Row:         #FAFAFA
Table Header:           #EDEFF0

/* Text Colors */
Primary:    #32363A (Dark Gray)
Secondary:  #6A6D70 (Medium Gray)
Disabled:   #CCCCCC (Light Gray)
Link:       #0854A0 (SAP Blue)
```

### Typography

```css
/* Agent Name */
font-family: "72", "Arial", sans-serif;
font-size: 16px;
font-weight: 600;
line-height: 24px;

/* Capability Name */
font-size: 14px;
font-weight: 500;
line-height: 20px;

/* Description Text */
font-size: 12px;
font-weight: 400;
line-height: 18px;
color: #6a6d70;
font-style: normal;
```

### Spacing & Layout

```css
/* Row Heights */
Agent Row (Collapsed):    60px
Agent Row (Expanded):     80px
Capability Row:           80px
Table Header:             48px

/* Padding */
Cell Padding:            12px
Capability Card Padding:  16px
Nested Indent:            32px

/* Margins */
Between Rows:            1px (separator line)
Between Capabilities:    8px
```

---

## 🔄 Interactive Behaviors

### 1. Expand/Collapse Animation

```
Agent Row Click →
  ├─ Rotate arrow icon (0° → 90°) [200ms]
  ├─ Slide down capability rows [300ms ease-out]
  └─ Highlight expanded row [100ms]
```

### 2. Hover States

- **Agent Row**: Background → #F5F5F5, cursor: pointer
- **Capability Row**: Background → #F0F0F0, show action buttons
- **Action Buttons**: Scale 1.05, shadow depth +2

### 3. Selection State

- **Selected Agent**: Left border (4px, SAP Blue), background #EBF5FF
- **Keyboard Navigation**: Tab through rows, Enter to expand/collapse

### 4. Loading States

```
[Loading Agents...]
  ├─ Skeleton screen with 3 placeholder rows
  ├─ Shimmer animation
  └─ Replace with actual data when loaded
```

---

## 📱 Responsive Design Breakpoints

### Desktop (>1200px)

- Full table with all columns
- 6 columns visible
- Capability descriptions: Full 2 lines

### Tablet (768px - 1200px)

- Condensed view, hide "Last Updated"
- 5 columns visible
- Capability descriptions: Truncated to 1 line

### Mobile (<768px)

- Card-based fallback layout
- Agent name + capability count only
- Tap agent → Navigate to detail page
- **No tree table** (use stacked cards instead)

---

## 🚀 Future Feature: Dynamic Agent Registration

### "Add Agent" Button Flow

```
Click [➕ Add Agent] →
  ├─ Open Dialog: "Register External Agent"
  │   ├─ Input: Agent Discovery URL
  │   │   ↳ Example: https://external-agent.com/a2a/discovery
  │   ├─ Input: Authentication Type
  │   │   ↳ Options: [OAuth2] [API Key] [Bearer Token]
  │   ├─ Input: Credentials
  │   │   ↳ Fields based on auth type
  │   ├─ Button: [Test Connection]
  │   └─ Button: [Register Agent]
  │
  ├─ Validate Connection →
  │   ├─ Fetch agent_card.json from discovery URL
  │   ├─ Validate schema
  │   ├─ Test authentication
  │   └─ Show preview of agent info
  │
  ├─ Register →
  │   ├─ Add to A2A registry
  │   ├─ Store credentials (encrypted)
  │   ├─ Enable agent in registry
  │   └─ Show success message
  │
  └─ Refresh Agent List → New agent appears in table
```

### Registration Dialog Mockup

```
┌────────────────────────────────────────────────────┐
│ Register External A2A Agent                   [×] │
├────────────────────────────────────────────────────┤
│                                                    │
│ Discovery URL *                                    │
│ [____________________________________________]     │
│ Example: https://api.example.com/a2a/discovery     │
│                                                    │
│ Authentication Type *                              │
│ [▼ OAuth2          ]                              │
│                                                    │
│ Client ID *                                        │
│ [____________________________________________]     │
│                                                    │
│ Client Secret *                                    │
│ [••••••••••••••••••••••••••••••••••••••••]     │
│                                                    │
│ Token URL                                          │
│ [____________________________________________]     │
│                                                    │
│ Scopes (comma-separated)                           │
│ [____________________________________________]     │
│                                                    │
│              [Test Connection] [Cancel] [Register] │
│                                                    │
│ ℹ️ The agent must support A2A protocol v1.0+      │
└────────────────────────────────────────────────────┘
```

---

## 🎯 Capability Description Examples

### EarningsAI Ecosystem Agent

```
1. document_processing
   "Process PDF, Excel, text, and image documents with OCR and content
    extraction. Supports table extraction, image processing, and metadata."

2. vector_search
   "Semantic search across embedded financial documents using HANA vector
    database. Returns ranked results with similarity scores and metadata."

3. excel_analysis
   "Analyze Excel data using Coda framework for financial insights including
    peer analysis, trend analysis, and variance detection."

4. dublin_core_metadata
   "Extract and manage Dublin Core metadata for documents including title,
    creator, subject, and description fields."
```

### GateKeeper Agent

```
1. validate_document
   "Complete document validation workflow: extracts metadata, scans for
    copyright, makes APPROVED/REJECTED/NEEDS_REVIEW decision with user prompts."

2. check_copyright
   "Quick copyright check without full validation. Returns copyright status
    and processing recommendation (AI Core vs Local Model)."

3. extract_metadata
   "Extract Dublin Core metadata without validation or copyright scanning.
    Use when you only need metadata for cataloging purposes."

4. apply_override
   "Apply user override to previous validation decision. Logs override
    reason and updates decision for audit trail and compliance."
```

### Local AI Agent

```
1. process_document
   "Process copyright-protected document with user consent using Ollama
    embeddings. Ensures on-premise processing for sensitive data."

2. search_local
   "Search only locally-processed (Ollama) documents with on-premise
    embeddings. Maintains data residency for compliance requirements."

3. get_stats
   "Get statistics on locally-processed documents including count, storage,
    and processing metrics for monitoring and reporting."
```

---

## 📊 Information Architecture

### Data Binding Structure

```javascript
{
  registryInfo: {
    total_agents: 3,
    active_agents: 3,
    total_capabilities: 11,
    status: "Healthy"
  },
  agents: [
    {
      id: "earningsai-ecosystem-agent",
      name: "EarningsAI Ecosystem Agent",
      version: "1.0.0",
      description: "Financial document processing...",
      status: "active",
      icon: "customer",
      iconColor: "#0854A0",
      last_updated: "2026-01-06",
      capability_count: 4,
      capabilities: [
        {
          name: "document_processing",
          display_name: "Document Processing",
          icon: "document",
          description: "Process PDF, Excel, text, and image documents with OCR and content extraction. Supports table extraction, image processing, and metadata.",
          input_summary: "document_url, document_type",
          output_summary: "document_id, extracted_text",
          schema: { /* Full JSON schema */ }
        },
        // ... more capabilities
      ]
    },
    // ... more agents
  ]
}
```

---

## 🎨 SAPUI5 Components to Use

### Primary Components

1. **sap.ui.table.TreeTable** - Main table structure
2. **sap.m.Panel** - Registry Overview section
3. **sap.m.ObjectStatus** - Status indicators
4. **sap.m.Token** - Input/Output parameter chips
5. **sap.m.Button** - Action buttons
6. **sap.m.Dialog** - Capability details popup
7. **sap.ui.layout.Grid** - Responsive layout
8. **sap.m.SearchField** - Filter search
9. **sap.m.IconTabBar** - Filter categories (future)

### Custom Components (Future)

1. **CapabilityCard.fragment.xml** - Reusable capability display
2. **AgentRegistrationDialog.fragment.xml** - Add agent dialog
3. **CapabilityTester.fragment.xml** - Test capability interface

---

## 🔒 Security & Permissions (Future)

### Role-Based Actions

```
Viewer:
  ├─ View agents and capabilities
  ├─ Expand/collapse details
  └─ Read-only access

Developer:
  ├─ All Viewer permissions
  ├─ Test capabilities
  ├─ View capability schemas
  └─ Access API documentation

Administrator:
  ├─ All Developer permissions
  ├─ Add/Remove agents
  ├─ Configure agent credentials
  ├─ Manage agent lifecycle
  └─ View audit logs
```

---

## 📈 Performance Optimizations

### 1. Lazy Loading

- Load only visible agents initially
- Load capability details on expand (on-demand)
- Virtual scrolling for 50+ agents

### 2. Caching Strategy

```
sessionStorage:
  ├─ Expansion states: "agent-{id}-expanded": true/false
  ├─ Filter preferences: "agent-filter": {...}
  └─ Sort order: "agent-sort": "name-asc"

localStorage:
  └─ User preferences: column visibility, row height
```

### 3. Progressive Enhancement

- Initial render: Agent list (no capabilities)
- On expand: Fetch capabilities if not cached
- Background: Pre-fetch next agent's capabilities

---

## ✅ Success Metrics

### User Experience Goals

- **Time to find capability**: < 5 seconds
- **Capability understanding**: 90% comprehension without docs
- **Agent registration**: < 2 minutes (future)
- **Mobile usability**: 100% feature parity on tablet

### Technical Metrics

- **Initial load**: < 1 second
- **Expand animation**: < 300ms
- **Search response**: < 100ms
- **Agent registration**: < 5 seconds (future)

---

## 🎯 Implementation Priority

### Phase 1: Core Tree Table (Immediate)

- [ ] Replace List with TreeTable
- [ ] Add expand/collapse functionality
- [ ] Display capability descriptions
- [ ] Add capability icons
- [ ] Implement hover states

### Phase 2: Enhanced Interactions (Next Sprint)

- [ ] Add filter panel
- [ ] Implement search functionality
- [ ] Add capability detail dialog
- [ ] Add responsive breakpoints
- [ ] Add keyboard navigation

### Phase 3: Dynamic Registration (Future)

- [ ] Add "Add Agent" button
- [ ] Create registration dialog
- [ ] Implement agent validation
- [ ] Add credential management
- [ ] Add audit logging

---

## 🎨 Visual Mockup Summary

**Before (Current):**

- Card-based layout
- Capabilities as simple tokens
- No descriptions
- Limited information density

**After (Proposed):**

- Tree table with expandable rows
- Rich capability cards with descriptions
- Input/Output parameter previews
- Action buttons for testing
- Better information architecture
- Scalable for future agent additions

---

## 📝 Design Rationale

### Why Tree Table over Cards?

1. **Scalability**: Handles 50+ agents efficiently
2. **Comparison**: Side-by-side agent comparison
3. **Density**: More information in less space
4. **Sorting**: Easy column-based sorting
5. **Filtering**: Standard table filtering patterns
6. **Enterprise UX**: Aligns with SAP Fiori standards

### Why Expandable Capabilities?

1. **Progressive Disclosure**: Show details on demand
2. **Reduced Clutter**: Hide complexity until needed
3. **User Control**: Users choose what to explore
4. **Mobile Friendly**: Collapsible sections work on mobile

### Why Input/Output Tags?

1. **Quick Reference**: See parameters at a glance
2. **API Understanding**: Know what to send/receive
3. **Integration Planning**: Assess integration effort
4. **Developer Experience**: Reduce documentation lookups

---

## 🎉 Expected Benefits

### For End Users

✓ Clearer understanding of agent capabilities  
✓ Faster capability discovery (< 5 seconds)  
✓ Better decision-making with descriptions  
✓ Easier agent comparison

### For Developers

✓ Self-service capability exploration  
✓ Reduced documentation dependency  
✓ Quick capability testing (future)  
✓ Clear API contracts visible

### For Administrators

✓ Easy agent lifecycle management  
✓ Clear system overview  
✓ Future-ready for dynamic registration  
✓ Audit-friendly design

---

## 🚀 Next Steps

1. **User Review** (You!): Review this design and provide feedback
2. **Approval**: Confirm design direction
3. **Implementation**: Code the UI changes in next sprint
4. **Testing**: Validate with real users
5. **Iteration**: Refine based on feedback

---

**Design Status**: ✅ Ready for Review  
**Estimated Implementation**: 2-3 days (Phase 1)  
**Designer**: AI Assistant  
**Reviewer**: User  
**Version**: 1.0.137

---

_This design follows SAP Fiori Design Guidelines, SAPUI5 best practices, and enterprise UX patterns. All visual elements are consistent with Fiori Horizon theme._
