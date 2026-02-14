# Joule UI Integration Guide - v1.0.165

## ✅ Current Status

**Backend Integration**: ✅ COMPLETE (v1.0.164)

- Synchronous responses working
- HTML stripping fixed
- User confirmed: "good job.. the joule integration finally worked and I can see data from joule"

**UI Integration**: 🔄 READY FOR CONFIGURATION

- Official SAP DAS Web Client implementation created
- 80/20 split layout designed (80% app, 20% Joule sidebar)
- Responsive design for desktop/tablet/mobile
- File ready: `index_with_joule.html`

---

## 📋 Configuration Checklist

### Step 1: Get Required Information from BTP Cockpit

You need to obtain two pieces of information:

#### 1.1 DAS Tenant URL

**Where to find:**

1. Log into SAP BTP Cockpit
2. Navigate to your subaccount
3. Go to **Subscriptions** or **Instances and Subscriptions**
4. Find your **Joule** or **Digital Assistant Service (DAS)** subscription
5. Look for the application URL

**Format should be:**

```
https://[tenant-id].joule.cfapps.[region].hana.ondemand.com
```

**Examples:**

- `https://abc123-das.cfapps.eu10.hana.ondemand.com`
- `https://xyz789-joule.cfapps.us10.hana.ondemand.com`

#### 1.2 Assistant/Bot Name

**Where to find:**

1. Go to Joule administration interface
2. Navigate to your deployed assistants
3. Copy the exact name of your assistant (case-sensitive)

**Example:**

- `EarningsAI_Assistant`
- `FinSight_Bot`

---

## 🔧 Step 2: Update Configuration

Once you have the above information, update `index_with_joule.html`:

**Find this section (lines ~217-225):**

```javascript
const das_props = {
  url: "<YOUR_DAS_TENANT_URL>/resources/public/webclient/bootstrap.js",
  botname: "<YOUR_ASSISTANT_NAME>",
};
```

**Replace with your actual values:**

```javascript
const das_props = {
  url: "https://your-tenant-id.joule.cfapps.eu10.hana.ondemand.com/resources/public/webclient/bootstrap.js",
  botname: "EarningsAI_Assistant",
};
```

---

## 🚀 Step 3: Deploy to BTP

### Option A: Replace Existing index.html

```bash
# Navigate to UI directory
cd ../scb_pa_final/SCB_Agents/earningsai-approuter/resources/earningsai-ui

# Backup original
cp index.html index.html.backup

# Replace with Joule-enabled version
cp index_with_joule.html index.html

# Commit changes
git add .
git commit -m "feat: Add Joule UI integration with 80/20 split layout"
```

### Option B: Create New Deployment Script

Create `deploy_v1.0.165.sh`:

```bash
#!/bin/bash

VERSION="1.0.165"
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")

echo "=========================================="
echo "Deploying EarningsAI v${VERSION}"
echo "Joule UI Integration - 80/20 Split Layout"
echo "=========================================="

# Update version
echo "${VERSION}" > earningsai-backend/version.txt

# Replace index.html with Joule version
cp earningsai-approuter/resources/earningsai-ui/index_with_joule.html \
   earningsai-approuter/resources/earningsai-ui/index.html

# Build MTA
mbt build -t ./

# Deploy to BTP
cf deploy earningsai_${VERSION}.mtar

echo "✅ Deployment complete - v${VERSION}"
```

---

## 🎨 UI Features Implemented

### Desktop Layout (Default)

- **80%**: Main EarningsAI application (left)
- **20%**: Joule chat sidebar (right)
- Minimum sidebar width: 320px
- Resizable and collapsible

### Responsive Breakpoints

#### Tablet (1024px - 1280px)

- **75/25** split (1280px)
- **70/30** split (1024px)
- Minimum sidebar: 280px

#### Mobile Portrait (768px)

- Stacked layout
- Main app: 60% height (top)
- Joule: 40% height (bottom)

#### Mobile Landscape (<600px)

- Joule as slide-over panel
- Floating toggle button (bottom-right)
- Full-screen overlay when opened
- Swipe-to-close gesture support

---

## 🔍 Testing Checklist

After deployment, verify:

### ✅ Basic Functionality

- [ ] Application loads successfully
- [ ] Joule sidebar appears on the right (20%)
- [ ] Main app content displays in 80% area
- [ ] No console errors in browser DevTools

### ✅ Joule Integration

- [ ] "Initializing Joule..." message appears
- [ ] Joule Web Client loads successfully
- [ ] Chat interface is responsive
- [ ] Messages send/receive correctly
- [ ] Backend API calls work (v1.0.164)

### ✅ Responsive Design

- [ ] Desktop: 80/20 split works
- [ ] Tablet: Layout adjusts appropriately
- [ ] Mobile: Stacked/slide-over works
- [ ] Toggle button appears on mobile

### ✅ Theme & Styling

- [ ] SAP Horizon theme applied
- [ ] Colors match application
- [ ] Borders and shadows display correctly
- [ ] Loading spinner shows during initialization

---

## 🐛 Troubleshooting

### Issue: "Failed to load Joule Web Client script"

**Causes:**

- Incorrect DAS tenant URL
- Network/CORS issues
- Missing Joule subscription

**Solutions:**

1. Verify DAS tenant URL in BTP Cockpit
2. Check network tab in DevTools for 404/403 errors
3. Ensure Joule subscription is active
4. Verify CORS configuration allows your app domain

### Issue: "Joule API not available"

**Causes:**

- Incorrect assistant name
- Script loaded but API not initialized
- Timing issue

**Solutions:**

1. Verify assistant name (case-sensitive)
2. Check browser console for `sap.das.webclient` object
3. Increase timeout in script (currently 500ms)
4. Verify `data-bot-name` attribute matches exactly

### Issue: Layout broken on mobile

**Causes:**

- CSS conflicts with SAPUI5
- Viewport meta tag issues

**Solutions:**

1. Check for CSS specificity conflicts
2. Use browser DevTools responsive mode to debug
3. Verify viewport meta tag is present
4. Check for !important rules overriding layout

---

## 📊 Implementation Details

### Official SAP Method Used

✅ **DAS Web Client Bridge API** (per SAP documentation)

**Key Components:**

1. `window.sapdas.webclientBridge` - Container integration API
2. `data-bot-name` - Assistant identifier
3. `data-expander-type="CUSTOM"` - Custom sidebar mode
4. `sap.das.webclient.show()` - Display Web Client
5. `sap.das.webclient.setTheme()` - Theme synchronization

### Architecture

```
┌────────────────────────────────────────────────────────┐
│  SAPUI5 Application (index.html)                       │
│  ┌──────────────────────┬──────────────────────────┐  │
│  │                      │                          │  │
│  │  Main App (80%)      │  Joule Sidebar (20%)    │  │
│  │  ┌────────────────┐  │  ┌────────────────────┐ │  │
│  │  │ Component      │  │  │ Header: 💬 Joule   │ │  │
│  │  │ - Home         │  │  ├────────────────────┤ │  │
│  │  │ - Chat         │  │  │                    │ │  │
│  │  │ - Documents    │  │  │ #joule-chat-       │ │  │
│  │  │ - Agents       │  │  │  container         │ │  │
│  │  │ - Settings     │  │  │                    │ │  │
│  │  │                │  │  │ [DAS Web Client]   │ │  │
│  │  └────────────────┘  │  │                    │ │  │
│  └──────────────────────┴──┴────────────────────┘ │  │
└────────────────────────────────────────────────────────┘
          ▲                           ▲
          │                           │
          │                           │
    SAPUI5 Framework        SAP DAS Web Client
    (sap-ui-core.js)        (bootstrap.js)
```

---

## 📝 Next Steps

### For User:

1. **Get Configuration Values** (5 min)
   - DAS tenant URL from BTP Cockpit
   - Assistant name from Joule admin

2. **Update Configuration** (2 min)
   - Edit `index_with_joule.html`
   - Replace placeholders with actual values

3. **Deploy** (10-15 min)
   - Run deployment script
   - Or manually replace index.html and deploy MTA

4. **Test** (5-10 min)
   - Verify layout
   - Test Joule functionality
   - Check responsive behavior

### Total Time Estimate: ~30 minutes

---

## 🎯 Success Criteria

✅ **Deployment successful when:**

1. Application loads with 80/20 split layout
2. Joule chat appears in right sidebar
3. Both app and Joule are fully functional
4. Responsive design works on all devices
5. No console errors or warnings
6. Backend API integration still works (v1.0.164)

---

## 📞 Support

**If you encounter issues:**

1. Check browser console for errors
2. Verify network tab for failed requests
3. Confirm DAS tenant URL and assistant name
4. Review this guide's troubleshooting section
5. Provide console logs for debugging

---

## 🔄 Version History

- **v1.0.164**: Backend Joule integration complete (HTML stripping fix)
- **v1.0.165**: UI integration with 80/20 split layout (CURRENT)
- **v1.0.166**: (Planned) Production deployment and optimization

---

**Status**: ⏳ Awaiting user configuration values (DAS tenant URL + assistant name)

**Next Action**: User provides configuration, then deploy v1.0.165
