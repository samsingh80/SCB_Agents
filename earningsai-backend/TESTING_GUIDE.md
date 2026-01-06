# Testing the Agentic System - Deployment Guide

## 🚀 Deployed Applications

**Approuter (Main Entry Point):**
```
https://s4hanad-s-development-40qq74qu-dev-earningsai-approuter.cfapps.us10.hana.ondemand.com
```

**Backend:**
```
https://s4hanad-s-development-40qq74qu-dev-earningsai-backend.cfapps.us10.hana.ondemand.com
```

---

## 🧪 Testing Methods

### Method 1: Test Through Web UI (Recommended)

1. **Open the Application:**
   - Navigate to: `https://s4hanad-s-development-40qq74qu-dev-earningsai-approuter.cfapps.us10.hana.ondemand.com`
   - Login with your SAP credentials

2. **Test Traditional Endpoint:**
   - The UI currently uses the traditional `/api/chat` endpoint
   - Ask a question like: "How did Salesforce perform in Q1 2025?"
   - Observe the response (no agent metadata visible)

3. **Test Agentic Endpoint:**
   - We need to update the UI to use `/api/chat/agentic` instead
   - Or use Method 2 below to test via API

### Method 2: Test via Browser Developer Tools

1. **Login to the UI:**
   - Open `https://s4hanad-s-development-40qq74qu-dev-earningsai-approuter.cfapps.us10.hana.ondemand.com`
   - Login with your credentials

2. **Open Browser DevTools:**
   - Press F12 or right-click → Inspect
   - Go to the "Console" tab

3. **Test Traditional Endpoint:**
   ```javascript
   fetch('/api/chat', {
     method: 'POST',
     headers: {
       'Content-Type': 'application/json',
       'X-CSRF-Token': 'Fetch'  // May be required
     },
     body: JSON.stringify({
       message: 'How did Salesforce perform in Q1 2025?'
     })
   })
   .then(res => res.json())
   .then(data => console.log('Traditional Response:', data))
   .catch(err => console.error('Error:', err));
   ```

4. **Test Agentic Endpoint:**
   ```javascript
   fetch('/api/chat/agentic', {
     method: 'POST',
     headers: {
       'Content-Type': 'application/json',
       'X-CSRF-Token': 'Fetch'  // May be required
     },
     body: JSON.stringify({
       message: 'How did Salesforce perform in Q1 2025?'
     })
   })
   .then(res => res.json())
   .then(data => {
     console.log('Agentic Response:', data);
     console.log('Agents Used:', data.metadata?.agents_used);
     console.log('Confidence:', data.metadata?.confidence_score);
     console.log('Processing Time:', data.metadata?.processing_time_ms, 'ms');
   })
   .catch(err => console.error('Error:', err));
   ```

### Method 3: Test via Postman/Insomnia

1. **Get Authentication Token:**
   - Login to the UI first
   - Open Browser DevTools → Network tab
   - Make a request and copy the Cookie header

2. **Configure Postman:**
   - Method: POST
   - URL: `https://s4hanad-s-development-40qq74qu-dev-earningsai-approuter.cfapps.us10.hana.ondemand.com/api/chat/agentic`
   - Headers:
     - `Content-Type: application/json`
     - `Cookie: [paste copied cookie]`
   - Body (raw JSON):
     ```json
     {
       "message": "How did Salesforce perform in Q1 2025?"
     }
     ```

3. **Send Request:**
   - Click Send
   - Review the response metadata

---

## 📊 Expected Response Formats

### Traditional Endpoint Response (`/api/chat`)
```json
{
  "result": "Salesforce Q1 2025 performance analysis...",
  "processing_time": 12340
}
```

### Agentic Endpoint Response (`/api/chat/agentic`)
```json
{
  "result": "Executive Summary: Salesforce demonstrated strong...",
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

## 🔍 What to Look For in Agentic Response

### Key Indicators of Agentic Behavior:

1. **Agent Collaboration:**
   - Check `metadata.agents_used` array
   - Should show: `orchestrator → research → financial_expert → report_writer → critic`

2. **Quality Assurance:**
   - `metadata.confidence_score`: 0.0 - 1.0 range
   - Higher score = better data quality

3. **Source Attribution:**
   - `metadata.sources`: Array of data sources consulted
   - Shows which vector stores were searched

4. **Processing Metadata:**
   - `metadata.processing_time_ms`: Total agent processing time
   - `metadata.analysis_types`: Detected query intent

5. **Error Handling:**
   - `metadata.error`: Any errors during agent execution

---

## 🆚 Comparing Responses

| Aspect | Traditional (`/api/chat`) | Agentic (`/api/chat/agentic`) |
|--------|---------------------------|-------------------------------|
| **Response Format** | Plain text result | Structured HTML with sections |
| **Metadata** | Minimal (processing time) | Rich (agents, confidence, sources) |
| **Quality Control** | None | Critic agent reviews output |
| **Financial Validation** | None | Financial Expert validates metrics |
| **Transparency** | Black box | Full agent activity log |
| **Decision Making** | Hardcoded logic | Autonomous agent choices |

---

## 🎯 Testing Checklist

- [ ] Access application via Approuter URL
- [ ] Login successfully
- [ ] Test traditional endpoint (`/api/chat`)
- [ ] Test agentic endpoint (`/api/chat/agentic`)
- [ ] Verify `metadata.agents_used` contains all 5 agents
- [ ] Check confidence score is present
- [ ] Verify sources are attributed
- [ ] Compare response quality between endpoints
- [ ] Test with different queries (financial, trends, quotes)

---

## 🔧 Troubleshooting

### Issue: 401 Unauthorized
- **Solution:** Ensure you're accessing through Approuter URL
- **Solution:** Login to the UI first to establish session

### Issue: 500 Internal Server Error
- **Solution:** Check CF logs: `cf logs earningsai-backend --recent`
- **Solution:** Verify HANA connection and vector stores

### Issue: Timeout
- **Solution:** Increase timeout in request (agents take longer than traditional)
- **Solution:** Check agent workflow logs for bottlenecks

---

## 📝 Next Steps

### Update Frontend to Use Agentic Endpoint

Modify the Chat.controller.js to call `/api/chat/agentic` instead of `/api/chat`:

```javascript
// Before
const response = await fetch('/api/chat', {
  method: 'POST',
  body: JSON.stringify({ message: userInput })
});

// After
const response = await fetch('/api/chat/agentic', {
  method: 'POST',
  body: JSON.stringify({ message: userInput })
});

// Parse metadata and display to user
const data = await response.json();
console.log('Agents used:', data.metadata.agents_used);
console.log('Confidence:', data.metadata.confidence_score);

// Update UI to show agent activity
this.updateAgentStatus(data.metadata);
```

### Display Agent Metadata in Context Panel

Show in the right-hand context panel:
- Agents used in workflow
- Confidence score
- Source documents
- Processing time
- Analysis types detected

---

## 🎉 Success Criteria

The agentic system is working correctly if:

✅ All 5 agents execute in sequence
✅ Metadata includes confidence scores
✅ Sources are properly attributed
✅ Financial Expert validates metrics
✅ Critic reviews output quality
✅ Response includes structured HTML
✅ Processing time is reasonable (<30 seconds)

---

**Built with LangGraph for True Agentic AI** 🤖
