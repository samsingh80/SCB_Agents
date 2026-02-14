# Joule UI Integration Implementation - SAPUI5/Fiori - v1.0.165

**Date:** 2026-02-09  
**Time:** 6:39 AM IST  
**Version:** 1.0.165  
**Application Type:** SAPUI5/Fiori with AppRouter

## Current Application Structure

### Discovered Architecture

```
earningsai-approuter/          (AppRouter - routing & authentication)
├── xs-app.json               (Route configuration)
├── package.json
└── resources/
    └── earningsai-ui/        (SAPUI5/Fiori application)
        ├── index.html        (Bootstrap file)
        ├── manifest.json     (App descriptor)
        ├── Component.js      (Main component)
        └── view/
            ├── App.view.xml  (Root view - Shell + App)
            ├── Home.view.xml
            ├── Chat.view.xml
            ├── Documents.view.xml
            └── ...
```

### Current App.view.xml Structure

```xml
<mvc:View
    controllerName="com.earningsai.controller.App"
    xmlns:mvc="sap.ui.core.mvc"
    xmlns="sap.m"
    displayBlock="true">

    <Shell id="shell">
        <App id="app" class="earningsAIApp">
            <!-- Pages will be loaded here by the router -->
        </App>
    </Shell>
</mvc:View>
```

**Key Findings:**

- **Framework:** SAPUI5 1.120.2
- **Theme:** sap_horizon
- **Routing:** sap.m.routing.Router with 6 routes
- **Layout:** Shell → App (pages loaded by router)

---

## Implementation Approach for SAPUI5

### Option 1: Modify index.html (Recommended - Quickest)

Add Joule chat script directly to `index.html` as a sidebar overlay.

**Advantages:**

- Fast implementation
- No SAPUI5 control changes needed
- Works with existing routing
- Pure CSS/JavaScript solution

**Implementation:**

#### Step 1: Update index.html

**File:** `../scb_pa_final/SCB_Agents/earningsai-approuter/resources/earningsai-ui/index.html`

```html
<!DOCTYPE html>
<html>
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <meta http-equiv="X-UA-Compatible" content="IE=edge" />

    <title>EarningsAI - Agentic Platform</title>

    <script
      id="sap-ui-bootstrap"
      src="https://ui5.sap.com/1.120.2/resources/sap-ui-core.js"
      data-sap-ui-theme="sap_horizon"
      data-sap-ui-resourceroots='{
            "com.earningsai": "./"
        }'
      data-sap-ui-oninit="module:sap/ui/core/ComponentSupport"
      data-sap-ui-compatVersion="edge"
      data-sap-ui-async="true"
      data-sap-ui-frameOptions="trusted"
      data-sap-ui-libs="sap.m,sap.ui.layout,sap.f,sap.uxap,sap.suite.ui.microchart"
    ></script>

    <link rel="stylesheet" type="text/css" href="css/style.css" />

    <!-- JOULE INTEGRATION: Custom Styles for 80/20 Layout -->
    <style>
      /* Main Layout Container */
      body.sapUiBody {
        display: flex;
        height: 100vh;
        overflow: hidden;
        margin: 0;
        padding: 0;
      }

      /* Main Application Area - 80% */
      #content {
        width: 80%;
        height: 100vh;
        overflow-y: auto;
        position: relative;
      }

      /* Joule Chat Sidebar - 20% */
      #joule-chat-sidebar {
        width: 20%;
        min-width: 300px;
        height: 100vh;
        border-left: 1px solid #d9d9d9;
        background: #ffffff;
        position: relative;
        box-shadow: -2px 0 8px rgba(0, 0, 0, 0.1);
        display: flex;
        flex-direction: column;
        z-index: 1000;
      }

      /* Joule Header */
      #joule-chat-header {
        padding: 16px;
        border-bottom: 1px solid #d9d9d9;
        background: #f5f5f5;
        display: flex;
        align-items: center;
        justify-content: space-between;
      }

      #joule-chat-header h2 {
        margin: 0;
        font-size: 16px;
        font-weight: 600;
        color: #32363a;
        font-family: "SAP-72", "72", Arial, sans-serif;
      }

      /* Toggle Button */
      #joule-toggle-btn {
        background: transparent;
        border: none;
        cursor: pointer;
        padding: 8px;
        display: none;
      }

      /* Chat Container */
      #joule-chat-container {
        flex: 1;
        overflow: hidden;
        position: relative;
      }

      /* Responsive Design */
      @media (max-width: 1280px) {
        #content {
          width: 75%;
        }
        #joule-chat-sidebar {
          width: 25%;
        }
      }

      @media (max-width: 1024px) {
        #content {
          width: 70%;
        }
        #joule-chat-sidebar {
          width: 30%;
        }
      }

      @media (max-width: 768px) {
        body.sapUiBody {
          flex-direction: column;
        }
        #content {
          width: 100%;
          height: 65vh;
        }
        #joule-chat-sidebar {
          width: 100%;
          height: 35vh;
          border-left: none;
          border-top: 1px solid #d9d9d9;
          min-width: unset;
        }
      }

      @media (max-width: 600px) {
        #joule-chat-sidebar {
          position: fixed;
          right: -100%;
          top: 0;
          width: 100%;
          height: 100vh;
          transition: right 0.3s ease;
          z-index: 9999;
        }
        #joule-chat-sidebar.visible {
          right: 0;
        }
        #joule-toggle-btn {
          display: block;
          position: fixed;
          bottom: 20px;
          right: 20px;
          background: #0a6ed1;
          color: white;
          border-radius: 50%;
          width: 56px;
          height: 56px;
          font-size: 24px;
          z-index: 9998;
          box-shadow: 0 2px 8px rgba(0, 0, 0, 0.3);
        }
      }

      /* Loading State */
      .joule-loading {
        display: flex;
        align-items: center;
        justify-content: center;
        height: 100%;
        color: #6a6d70;
        font-family: "SAP-72", "72", Arial, sans-serif;
      }
    </style>
  </head>
  <body class="sapUiBody sapUiSizeCompact" id="content">
    <div
      data-sap-ui-component
      data-name="com.earningsai"
      data-id="container"
      data-settings='{"id":"earningsai"}'
    ></div>

    <!-- JOULE INTEGRATION: Chat Sidebar -->
    <div id="joule-chat-sidebar">
      <div id="joule-chat-header">
        <h2>💬 Joule Assistant</h2>
        <button
          id="joule-minimize-btn"
          onclick="toggleJoule()"
          title="Minimize"
        >
          ✕
        </button>
      </div>
      <div id="joule-chat-container">
        <div class="joule-loading">Loading Joule...</div>
      </div>
    </div>

    <!-- Mobile Toggle Button -->
    <button id="joule-toggle-btn" onclick="toggleJoule()">💬</button>

    <!-- JOULE INTEGRATION: Script and Configuration -->
    <script>
      // Joule Configuration
      window.jouleConfig = {
        containerId: "joule-chat-container",
        skillId: "YOUR_SKILL_ID", // Replace with actual skill ID from BTP
        apiEndpoint:
          "https://s4hanad-s-development-40qq74qu-dev-earningsai-backend.cfapps.us10.hana.ondemand.com/api/chat",
        theme: "sap_horizon",
        position: "embedded",
        width: "100%",
        height: "100%",
      };

      // Toggle function for mobile
      function toggleJoule() {
        const sidebar = document.getElementById("joule-chat-sidebar");
        sidebar.classList.toggle("visible");
      }

      // Load Joule Chat Script
      // TODO: Replace with actual Joule script URL from your BTP subaccount
      // (function() {
      //     const script = document.createElement('script');
      //     script.src = 'https://[YOUR-BTP-SUBACCOUNT].joule.cfapps.[REGION].hana.ondemand.com/joule-chat.js';
      //     script.async = true;
      //     script.onload = function() {
      //         console.log('Joule chat loaded successfully');
      //     };
      //     script.onerror = function() {
      //         document.getElementById('joule-chat-container').innerHTML =
      //             '<div class="joule-loading">Failed to load Joule. Please check configuration.</div>';
      //     };
      //     document.body.appendChild(script);
      // })();

      // For testing without Joule script (remove this once you have the script URL)
      document.getElementById("joule-chat-container").innerHTML =
        '<div class="joule-loading">Joule integration ready. Add script URL to activate.</div>';
    </script>
  </body>
</html>
```

#### Step 2: Update CSS (Optional - Enhanced Styling)

**File:** `../scb_pa_final/SCB_Agents/earningsai-approuter/resources/earningsai-ui/css/style.css`

Add Joule-specific styles:

```css
/* Joule Chat Integration Styles */

/* Joule Chat Messages */
.joule-message {
  margin: 12px 16px;
  padding: 12px;
  border-radius: 8px;
  font-family: "SAP-72", "72", Arial, sans-serif;
  font-size: 14px;
  line-height: 1.5;
}

.joule-message.user {
  background: #e3f2fd;
  margin-left: auto;
  margin-right: 16px;
  max-width: 80%;
  text-align: right;
}

.joule-message.assistant {
  background: #f5f5f5;
  margin-right: auto;
  margin-left: 16px;
  max-width: 85%;
}

/* Joule Input Area */
.joule-input-container {
  padding: 16px;
  border-top: 1px solid #d9d9d9;
  background: #ffffff;
}

/* Joule Branding */
.joule-powered-by {
  font-size: 11px;
  color: #6a6d70;
  text-align: center;
  padding: 8px;
  font-family: "SAP-72", "72", Arial, sans-serif;
}

/* Joule Avatar */
.joule-avatar {
  width: 32px;
  height: 32px;
  border-radius: 50%;
  background: #0a6ed1;
  color: white;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  font-size: 16px;
  margin-right: 8px;
}

/* Joule Loading Animation */
@keyframes joule-pulse {
  0%,
  100% {
    opacity: 1;
  }
  50% {
    opacity: 0.5;
  }
}

.joule-loading {
  animation: joule-pulse 1.5s ease-in-out infinite;
}

/* Joule Minimized State */
#joule-chat-sidebar.minimized {
  width: 48px;
  min-width: 48px;
}

#joule-chat-sidebar.minimized #joule-chat-header h2,
#joule-chat-sidebar.minimized #joule-chat-container {
  display: none;
}
```

---

### Option 2: SAPUI5 FlexBox Layout (More Integrated)

Modify `App.view.xml` to use SAPUI5's FlexBox for responsive layout.

**File:** `../scb_pa_final/SCB_Agents/earningsai-approuter/resources/earningsai-ui/view/App.view.xml`

```xml
<mvc:View
    controllerName="com.earningsai.controller.App"
    xmlns:mvc="sap.ui.core.mvc"
    xmlns="sap.m"
    xmlns:l="sap.ui.layout"
    displayBlock="true">

    <Shell id="shell">
        <l:FixFlex class="earningsAIAppLayout">
            <!-- Main Application Area (80%) -->
            <l:flexContent>
                <App id="app" class="earningsAIApp">
                    <!-- Pages will be loaded here by the router -->
                </App>
            </l:flexContent>

            <!-- Joule Chat Sidebar (20%) -->
            <l:fixContent>
                <l:VerticalLayout
                    id="jouleSidebar"
                    class="jouleChatSidebar"
                    width="20%">

                    <!-- Header -->
                    <Bar class="jouleChatHeader">
                        <contentMiddle>
                            <Title text="💬 Joule Assistant" level="H5"/>
                        </contentMiddle>
                        <contentRight>
                            <Button
                                icon="sap-icon://decline"
                                type="Transparent"
                                press="onToggleJoule"/>
                        </contentRight>
                    </Bar>

                    <!-- Chat Container -->
                    <HTML
                        id="jouleChatContainer"
                        content="&lt;div id='joule-chat-container' style='height:100%; width:100%;'&gt;&lt;div class='joule-loading'&gt;Loading Joule...&lt;/div&gt;&lt;/div&gt;"/>

                </l:VerticalLayout>
            </l:fixContent>
        </l:FixFlex>
    </Shell>
</mvc:View>
```

**Controller Update:**

**File:** `../scb_pa_final/SCB_Agents/earningsai-approuter/resources/earningsai-ui/controller/App.controller.js`

```javascript
sap.ui.define(["sap/ui/core/mvc/Controller"], function (Controller) {
  "use strict";

  return Controller.extend("com.earningsai.controller.App", {
    onInit: function () {
      // Initialize Joule chat
      this._initializeJoule();
    },

    _initializeJoule: function () {
      // Joule configuration
      window.jouleConfig = {
        containerId: "joule-chat-container",
        skillId: "YOUR_SKILL_ID",
        apiEndpoint:
          "https://s4hanad-s-development-40qq74qu-dev-earningsai-backend.cfapps.us10.hana.ondemand.com/api/chat",
        theme: "sap_horizon",
        position: "embedded",
        width: "100%",
        height: "100%",
      };

      // Load Joule script
      // TODO: Replace with actual script URL
      /*
            var script = document.createElement('script');
            script.src = 'https://[YOUR-BTP-SUBACCOUNT].joule.cfapps.[REGION].hana.ondemand.com/joule-chat.js';
            script.async = true;
            document.body.appendChild(script);
            */
    },

    onToggleJoule: function () {
      var sidebar = this.byId("jouleSidebar");
      sidebar.setVisible(!sidebar.getVisible());
    },
  });
});
```

---

## Implementation Steps

### Phase 1: Basic Integration (Recommended Start)

1. **Backup Current Files**

   ```bash
   cd ../scb_pa_final/SCB_Agents/earningsai-approuter/resources/earningsai-ui
   cp index.html index.html.backup
   cp css/style.css css/style.css.backup
   ```

2. **Update index.html**
   - Replace with Option 1 implementation above
   - Keep existing SAPUI5 bootstrap
   - Add Joule sidebar HTML
   - Add Joule styles

3. **Get Joule Script URL**
   - Log into SAP BTP Cockpit
   - Navigate to: **Subscriptions → Joule**
   - Look for: **Integration** or **Embedded Chat**
   - Copy the script URL provided
   - Format: `https://[subaccount].joule.cfapps.[region].hana.ondemand.com/joule-chat.js`

4. **Configure Script**

   ```javascript
   // Replace placeholder with actual URL
   script.src = "https://your-actual-joule-script-url.js";
   ```

5. **Update Configuration**
   ```javascript
   window.jouleConfig = {
     containerId: "joule-chat-container",
     skillId: "YOUR_ACTUAL_SKILL_ID", // From BTP Joule configuration
     apiEndpoint:
       "https://s4hanad-s-development-40qq74qu-dev-earningsai-backend.cfapps.us10.hana.ondemand.com/api/chat",
     theme: "sap_horizon",
     position: "embedded",
     width: "100%",
     height: "100%",
   };
   ```

### Phase 2: Testing

1. **Local Testing**

   ```bash
   cd ../scb_pa_final/SCB_Agents/earningsai-approuter
   npm install
   npm start
   ```

2. **Open Browser**

   ```
   http://localhost:5000
   ```

3. **Verify Layout**
   - Main app should be 80% width
   - Joule sidebar should be 20% width
   - Responsive behavior on resize

4. **Test Joule Chat**
   - Once script URL is configured
   - Try sending a message
   - Verify skill is invoked
   - Check data display

### Phase 3: Deployment

1. **Build Application**

   ```bash
   cd ../scb_pa_final/SCB_Agents
   npm run build
   ```

2. **Deploy to BTP**

   ```bash
   cf push
   ```

3. **Verify in Production**
   - Access deployed URL
   - Test Joule integration
   - Verify OAuth works
   - Check responsive design

---

## Configuration Checklist

### Required Information from BTP

- [ ] Joule script URL
- [ ] Skill ID (from Joule configuration)
- [ ] XSUAA client ID (already configured)
- [ ] API endpoint (already configured)

### Files to Modify

- [ ] `index.html` - Add Joule sidebar and styles
- [ ] `css/style.css` - Add Joule-specific styles (optional)
- [ ] Update version in `manifest.json` to 1.0.165

### Testing Checklist

- [ ] Desktop view (1920x1080): 80/20 split works
- [ ] Tablet view (1024x768): Responsive layout works
- [ ] Mobile view (375x667): Stacked/toggle layout works
- [ ] Joule chat loads successfully
- [ ] Messages can be sent
- [ ] Skill is invoked correctly
- [ ] Responses are displayed
- [ ] OAuth authentication works

---

## Expected Result

```
┌──────────────────────────────────────────────────────────────────┐
│  EarningsAI - Agentic Platform           [User] [Settings] ▼    │
├────────────────────────────────┬─────────────────────────────────┤
│                                │  💬 Joule Assistant         ✕   │
│  📊 Dashboard                  │ ─────────────────────────────── │
│  • Revenue Metrics             │                                 │
│  • Key Performance Indicators  │ User: Analyze Q3 earnings       │
│  • Recent Activity             │                                 │
│                                │ Joule: Based on Q3 2024 data,   │
│  📈 Quick Actions              │       revenue increased by 12%  │
│  • New Analysis                │       YoY to $1.2B...          │
│  • Upload Documents            │                                 │
│  • View Reports                │ User: Show key drivers          │
│                                │                                 │
│  📄 Recent Analyses            │ Joule: Key revenue drivers:     │
│  1. Q3 2024 Earnings           │       • Cloud services: +18%    │
│  2. Market Trends              │       • Product sales: +8%      │
│  3. Competitor Analysis        │       • Subscriptions: +15%     │
│                                │                                 │
│  [View all analyses →]         │ [Type your message here...]     │
│                                │                                 │
└────────────────────────────────┴─────────────────────────────────┘
        80% Main Application            20% Joule Chat
```

---

## Troubleshooting

### Issue: Joule Script Not Loading

**Symptoms:** "Loading Joule..." message persists

**Solutions:**

1. Check script URL is correct
2. Verify CSP headers allow script domain
3. Check browser console for errors
4. Ensure CORS is configured

### Issue: Authentication Fails

**Symptoms:** 401 errors in network tab

**Solutions:**

1. Verify XSUAA binding is correct
2. Check OAuth scope includes uaa.resource
3. Ensure skill is registered in BTP
4. Test backend endpoint directly

### Issue: Layout Breaks on Mobile

**Symptoms:** Sidebar overlaps content

**Solutions:**

1. Clear browser cache
2. Check CSS media queries
3. Verify responsive breakpoints
4. Test in device emulator

### Issue: Skill Not Invoked

**Symptoms:** Joule responds but doesn't use your skill

**Solutions:**

1. Verify skillId in configuration
2. Check skill registration in BTP Joule
3. Ensure API endpoint is accessible
4. Test skill with Bruno/Postman

---

## Next Steps

1. **Get Joule Script URL** from BTP Cockpit
2. **Update index.html** with Option 1 implementation
3. **Configure skillId** and script URL
4. **Test locally** before deploying
5. **Deploy to BTP** and verify production

---

## Additional Resources

### SAP Documentation

- [Joule Integration Guide](https://help.sap.com/docs/joule/joule-development-guide-4b327297dce247fcb88a5f5bfeea97a1/integrating-joule-using-script)
- [SAPUI5 SDK](https://sapui5.hana.ondemand.com/)
- [SAP Fiori Design Guidelines](https://experience.sap.com/fiori-design/)

### Your Documentation

- `JOULE_INTEGRATION_SUCCESS_v1.0.164.md` - Backend integration details
- `JOULE_SKILL_REQUEST_FORMAT.md` - API request/response format
- `manifest.json` - App configuration

---

**Document created:** 2026-02-09 06:39 AM IST  
**Version:** 1.0.165  
**Status:** Ready for Implementation  
**Next Action:** Get Joule script URL from BTP and update index.html
