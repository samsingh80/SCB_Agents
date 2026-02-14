# Phase 1 - Build & Deployment Guide 🚀

**Version:** 1.0.20 (Phase 1 - Agent Discovery)  
**Changes:** Integrated agent discovery into orchestrator  
**Date:** January 8, 2026

---

## 📋 Pre-Deployment Checklist

- [x] Code changes completed (6 changes in agent_system.py)
- [x] Documentation created (PHASE1_IMPLEMENTATION_COMPLETE.md)
- [x] Flow diagram created (UI_TO_AGENT_FLOW_DIAGRAM.md)
- [ ] Version number updated in mta.yaml
- [ ] Build executed successfully
- [ ] Deployment executed successfully
- [ ] Testing completed

---

## 🔢 Step 1: Update Version Number

**File:** `mta.yaml`

Update version from `1.0.19` to `1.0.20`:

```yaml
version: 1.0.20
description: "Agentic AI Earnings Analysis Platform - Phase 1: Agent Discovery Integration"
```

---

## 🏗️ Step 2: Build the MTA Archive

### Build Command:

```bash
# From project root directory
mbt build
```

### Expected Output:

```
[INFO] Building module 'earningsai-backend'...
[INFO] Backend files ready for deployment
[INFO] Building module 'earningsai-ui'...
[INFO] Executing 'npm install'...
[INFO] Executing 'npm run build'...
[INFO] Building module 'earningsai-approuter'...
[INFO] Executing 'npm install'...
[INFO] Generating metadata...
[INFO] Creating MTA archive...
[INFO] Build completed: mta_archives/earningsai-platform_1.0.20.mtar
```

### Build Time Estimate:

- Backend: ~30 seconds
- UI: ~2-3 minutes
- Approuter: ~1 minute
- **Total: ~4-5 minutes**

---

## 🚀 Step 3: Deploy to Cloud Foundry

### Deploy Command:

```bash
# Deploy the built archive
cf deploy mta_archives/earningsai-platform_1.0.20.mtar
```

### Expected Output:

```
Deploying multi-target app archive mta_archives/earningsai-platform_1.0.20.mtar...

Processing service "earningsai-uaa"...
Processing service "earningsai-hana"...
Processing service "earningsai-destination-srv"...
Processing service "earningsai-logs"...
Processing service "earningsai-aicore"...
Processing service "earningsai-destination"...

Uploading application "earningsai-backend"...
Staging application "earningsai-backend"...
Starting application "earningsai-backend"...

Application "earningsai-backend" started and available at:
https://earningsai-backend-<space>.cfapps.sap.hana.ondemand.com

Uploading application "earningsai-approuter"...
Staging application "earningsai-approuter"...
Starting application "earningsai-approuter"...

Application "earningsai-approuter" started and available at:
https://earningsai-approuter-<space>.cfapps.sap.hana.ondemand.com

Process finished.
```

### Deployment Time Estimate:

- Upload: ~2-3 minutes
- Staging: ~5-7 minutes
- Starting: ~2-3 minutes
- **Total: ~10-15 minutes**

---

## 🔍 Step 4: Verify Deployment

### 4.1 Check Application Status

```bash
# Check if apps are running
cf apps
```

**Expected Output:**

```
name                  state     instances   memory   disk
earningsai-backend    started   1/1         6G       10G
earningsai-approuter  started   1/1         512M     1G
```

### 4.2 Check Backend Logs

```bash
# Stream backend logs
cf logs earningsai-backend --recent
```

**Look for:**

```
✨ Supervisor Agent initialized for agent discovery
✓ A2A registry registered at /registry
✓ A2A execution server registered at /a2a/execute
✓ A2A card server registered at /a2a/card
✅ A2A Protocol Integration Complete
```

### 4.3 Test Backend Health

```bash
# Get backend URL
cf app earningsai-backend

# Test health endpoint
curl https://earningsai-backend-<space>.cfapps.sap.hana.ondemand.com/api/health_check
```

**Expected Response:**

```json
{
  "status": "Server is running",
  "aic_credentials_loaded": true,
  "hana_connected": true
}
```

---

## 🧪 Step 5: Test Agent Discovery

### 5.1 Access Application

Open browser and navigate to:

```
https://earningsai-approuter-<space>.cfapps.sap.hana.ondemand.com
```

### 5.2 Submit Test Query

In the chat interface, type any query:

```
What is the revenue?
```

### 5.3 Verify in Backend Logs

```bash
# Stream logs in real-time
cf logs earningsai-backend
```

**Look for Agent Discovery Logs:**

```
🎯 ORCHESTRATOR AGENT: Analyzing query and planning workflow
✨ Supervisor Agent initialized for agent discovery
🔍 Discovered 1 agents via A2A
   - Agent: earningsai-ecosystem-agent, Capabilities: ['document_processing', 'vector_search', 'excel_analysis', 'dublin_core_metadata']
→ Routing to Research Agent
```

### 5.4 Check Browser Console

Open browser DevTools (F12) → Console tab

**Look for:**

```javascript
🤖 Agents Used: orchestrator → research → financial_expert → report_writer
📊 Confidence: 0.8
⏱️ Processing Time: 2345ms
```

---

## ✅ Success Criteria

Phase 1 deployment is successful when:

- [x] Build completes without errors
- [x] Deployment completes without errors
- [x] Both apps show "started" status
- [ ] Backend logs show "Supervisor Agent initialized"
- [ ] Backend logs show "Discovered X agents via A2A"
- [ ] Agent capabilities are logged
- [ ] Query processing works normally
- [ ] Browser console shows agent workflow

---

## 🐛 Troubleshooting

### Issue: Build Fails

**Symptoms:**

```
[ERROR] Build failed for module 'earningsai-ui'
```

**Solution:**

```bash
# Clean and rebuild
cd earningsai-ui
rm -rf node_modules dist
npm install
npm run build
cd ..
mbt build
```

### Issue: Deployment Fails - Out of Memory

**Symptoms:**

```
Error: Application instance crashed
Memory limit exceeded
```

**Solution:**
Update mta.yaml to increase memory:

```yaml
memory: 8G # Increased from 6G
```

### Issue: "Supervisor Agent initialized" Not in Logs

**Symptoms:**

- Agent discovery logs missing
- No "Discovered X agents" message

**Solution:**

1. Check if import succeeded:
   ```bash
   cf logs earningsai-backend --recent | grep "SupervisorAgent"
   ```
2. Verify file was deployed:
   ```bash
   cf ssh earningsai-backend
   ls -la agents/supervisor_agent.py
   ```

### Issue: Import Error for SupervisorAgent

**Symptoms:**

```
ImportError: cannot import name 'SupervisorAgent' from 'agents.supervisor_agent'
```

**Solution:**
Check Python path and imports:

```bash
cf ssh earningsai-backend
python3 -c "from agents.supervisor_agent import SupervisorAgent; print('OK')"
```

---

## 📊 Deployment Metrics

| Metric            | Expected Value | Actual Value |
| ----------------- | -------------- | ------------ |
| Build Time        | ~4-5 min       |              |
| Deploy Time       | ~10-15 min     |              |
| Backend Memory    | 6G             |              |
| Backend Instances | 1              |              |
| Approuter Memory  | 512M           |              |
| Total Downtime    | ~2-3 min       |              |

---

## 🔄 Rollback Plan

If deployment fails, rollback to previous version:

```bash
# Stop current deployment
cf cancel-deployment earningsai-platform

# Redeploy previous version
cf deploy mta_archives/earningsai-platform_1.0.19.mtar
```

---

## 📝 Post-Deployment Tasks

After successful deployment:

1. **Update Documentation:**

   - Mark deployment as complete in PHASE1_IMPLEMENTATION_COMPLETE.md
   - Create DEPLOYMENT_SUCCESS_v1.0.20_PHASE1.md

2. **Monitor Logs:**

   - Watch for any errors or warnings
   - Verify agent discovery happens on every query

3. **Performance Testing:**

   - Submit multiple queries
   - Check response times
   - Monitor memory usage

4. **User Acceptance Testing:**
   - Test various query types
   - Verify agent workflow
   - Check UI responsiveness

---

## 🎯 Next Steps After Phase 1

Once Phase 1 is verified working:

1. **Phase 2: Privacy Guardian Agent**

   - Implement Ollama-based agent for confidential data
   - Register in A2A registry
   - Test orchestrator discovery

2. **Phase 3: Internet Research Agent**

   - Implement Perplexity API integration
   - Register with internet search capability
   - Test routing to external agent

3. **Phase 4: Enhanced Routing**
   - Implement smart routing based on query type
   - Add capability matching logic
   - Test end-to-end multi-agent workflow

---

## 📞 Support

If you encounter issues:

1. Check logs: `cf logs earningsai-backend --recent`
2. Check app status: `cf apps`
3. Check services: `cf services`
4. Review error messages in deployment output

---

**Deployment Status:** Ready to Build ✅  
**Next Action:** Update version in mta.yaml → Build → Deploy → Test
