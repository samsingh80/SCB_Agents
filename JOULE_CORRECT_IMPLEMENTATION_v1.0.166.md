# Joule Correct Implementation - Official SAP Method - v1.0.166

**Date:** 2026-02-09  
**Time:** 6:44 AM IST  
**Version:** 1.0.166  
**Based On:** Official SAP Joule Documentation

## Key Differences from My Previous Implementation

### What I Got Wrong

❌ **My approach**: Custom `window.jouleConfig` object and custom script URL  
✅ **SAP's approach**: Use `data-*` attributes on script tag pointing to Digital Assistant (DAS) tenant

❌ **My approach**: Custom container with manual initialization  
✅ **SAP's approach**: Built-in launcher with `data-expander-type="DEFAULT"` or `"CUSTOM"`

## Official SAP Joule Integration Method

### Key Parameters

| Parameter                   | Purpose                                                       | Example                                                         |
| --------------------------- | ------------------------------------------------------------- | --------------------------------------------------------------- |
| `src`                       | Points to Web Client Bootstrap in Joule tenant                | `<your_das_tenant_URL>/resources/public/webclient/bootstrap.js` |
| `data-bot-name`             | Name of assistant deployed in Joule tenant                    | `"YourAssistantName"`                                           |
| `data-expander-type`        | `DEFAULT` for built-in launcher, `CUSTOM` for your own button | `"CUSTOM"` (for sidebar integration)                            |
| `data-expander-preferences` | Base64 encoded style preferences                              | See below                                                       |

### Important Note

**For our 80/20 sidebar integration, we should use:**

- `data-expander-type="CUSTOM"` (we're providing our own UI/container)
- Manual control via `sap.das.webclient` API

---

## Corrected Implementation for 80/20 Layout

### Step 1: Update index.html with Official SAP Method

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

      /* Chat Container - Joule will render here */
      #joule-chat-container {
        flex: 1;
        overflow: hidden;
        position: relative;
      }

      /* Hide the default Joule launcher since we're using sidebar */
      .das-webclient-expander {
        display: none !important;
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
          border: none;
          cursor: pointer;
        }
        #joule-toggle-btn {
          display: none;
        }
        @media (max-width: 600px) {
          #joule-toggle-btn {
            display: block;
          }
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
          style="background: transparent; border: none; cursor: pointer; padding: 8px;"
        >
          ✕
        </button>
      </div>
      <div id="joule-chat-container">
        <div class="joule-loading">Initializing Joule...</div>
      </div>
    </div>

    <!-- Mobile Toggle Button -->
    <button id="joule-toggle-btn" onclick="toggleJoule()">💬</button>

    <!-- JOULE INTEGRATION: Official SAP DAS Web Client Script -->
    <script>
      // Initialize Web Client Bridge for custom integration
      window.sapdas = window.sapdas || {};
      window.sapdas.webclientBridge = window.sapdas.webclientBridge || {};

      // Bridge implementation for embedding in custom container
      window.sapdas.webclientBridge = {
        // Custom container for Joule
        getContainerId: function () {
          return "joule-chat-container";
        },

        // Hide default expander since we're using sidebar
        hideExpander: function () {
          return true;
        },

        // Theme configuration
        getTheme: function () {
          return "sap_horizon";
        },
      };

      // Toggle function for mobile
      function toggleJoule() {
        const sidebar = document.getElementById("joule-chat-sidebar");
        sidebar.classList.toggle("visible");
      }

      // Load Joule Web Client using official SAP method
      (function () {
        // DAS Tenant properties - REPLACE WITH YOUR VALUES
        const das_props = {
          url: "<YOUR_DAS_TENANT_URL>/resources/public/webclient/bootstrap.js", // e.g., https://your-tenant.joule.cfapps.us10.hana.ondemand.com/resources/public/webclient/bootstrap.js
          botname: "<YOUR_ASSISTANT_NAME>", // Name of your Joule assistant
        };

        // Create and add the script with official SAP attributes
        const wc_script = document.createElement("script");

        wc_script.setAttribute("src", das_props.url);
        wc_script.setAttribute("data-bot-name", das_props.botname);
        wc_script.setAttribute("data-expander-type", "CUSTOM"); // Using custom container
        // Optional: Add expander preferences if needed
        // wc_script.setAttribute('data-expander-preferences', 'BASE64_ENCODED_STRING');

        wc_script.onload = () => {
          console.log("✅ Joule Web Client loaded successfully");

          // Use the official Web Client API
          if (window.sap && window.sap.das && window.sap.das.webclient) {
            // Set theme to match SAPUI5
            sap.das.webclient.setTheme("sap_horizon");

            // Show the Web Client in our custom container
            sap.das.webclient.show();

            // Remove loading message
            const container = document.getElementById("joule-chat-container");
            const loading = container.querySelector(".joule-loading");
            if (loading) {
              loading.remove();
            }

            console.log("✅ Joule initialized in sidebar");
          } else {
            console.error("❌ Joule Web Client API not available");
            document.getElementById("joule-chat-container").innerHTML =
              '<div class="joule-loading">Failed to initialize Joule</div>';
          }
        };

        wc_script.onerror = () => {
          console.error("❌ Failed to load Joule Web Client");
          document.getElementById("joule-chat-container").innerHTML =
            '<div class="joule-loading">Failed to load Joule. Check configuration.</div>';
        };

        document.head.appendChild(wc_script);
      })();
    </script>
  </body>
</html>
```

---

## Configuration Steps

### Step 1: Get Your DAS Tenant URL

**From SAP BTP Cockpit:**

1. Navigate to your BTP subaccount
2. Go to **Services → Instances and Subscriptions**
3. Find **Joule** service
4. Click on the subscription/instance
5. Look for the **Tenant URL** or **Application URL**
6. Format: `https://[your-tenant].joule.cfapps.[region].hana.ondemand.com`

### Step 2: Get Your Assistant Name

**From Joule Configuration:**

1. Access Joule administration
2. Navigate to **Assistants** or **Bots**
3. Find your deployed assistant
4. Copy the **Assistant Name** (exact name, case-sensitive)
5. This is what you use in `data-bot-name`

### Step 3: Update the Script

Replace these placeholders in the code:

```javascript
const das_props = {
  url: "https://YOUR-TENANT.joule.cfapps.us10.hana.ondemand.com/resources/public/webclient/bootstrap.js",
  botname: "YourAssistantName",
};
```

### Step 4: Optional - Customize Expander Preferences

If you want to customize the appearance (though we're using CUSTOM mode), you can encode preferences:

**Example preferences object:**

```json
{
  "onboardingMessage": "Come speak to me!",
  "expanderTitle": "",
  "expanderLogo": "CUX_Avatar.svg",
  "theme": "sap_horizon"
}
```

**Encode to Base64:**

```javascript
const prefs = btoa(JSON.stringify(prefsObject));
wc_script.setAttribute("data-expander-preferences", prefs);
```

---

## Web Client Bridge API

The official SAP Web Client Bridge interface:

```javascript
window.sapdas.webclientBridge = {
  // Return ID of container element where chat should render
  getContainerId: function () {
    return "joule-chat-container";
  },

  // Hide the default floating launcher button
  hideExpander: function () {
    return true;
  },

  // Set theme
  getTheme: function () {
    return "sap_horizon";
  },

  // Optional: Custom styling
  getCustomStyles: function () {
    return {
      // Add custom CSS if needed
    };
  },

  // Optional: Event handlers
  onReady: function () {
    console.log("Joule ready");
  },

  onError: function (error) {
    console.error("Joule error:", error);
  },
};
```

---

## Official Web Client API Methods

Once loaded, you can use:

```javascript
// Show the chat interface
sap.das.webclient.show();

// Hide the chat interface
sap.das.webclient.hide();

// Set theme
sap.das.webclient.setTheme("sap_horizon");

// Send a message programmatically
sap.das.webclient.sendMessage("Your message here");

// Check if loaded
if (window.sap && window.sap.das && window.sap.das.webclient) {
  // Joule is available
}
```

---

## Key Differences Summary

| Aspect             | My Previous Approach      | Official SAP Method                     |
| ------------------ | ------------------------- | --------------------------------------- |
| **Script Source**  | Custom joule-chat.js URL  | DAS tenant bootstrap.js                 |
| **Configuration**  | window.jouleConfig object | data-\* attributes on script tag        |
| **Container**      | Custom HTML               | Web Client Bridge with getContainerId() |
| **Initialization** | Manual                    | Automatic with Bridge                   |
| **API**            | Custom                    | sap.das.webclient.\*                    |
| **Launcher**       | Custom button             | Built-in or CUSTOM mode                 |

---

## Testing Checklist

- [ ] Replace `<YOUR_DAS_TENANT_URL>` with actual tenant URL
- [ ] Replace `<YOUR_ASSISTANT_NAME>` with actual assistant name
- [ ] Backup current index.html
- [ ] Update index.html with new implementation
- [ ] Test locally
- [ ] Verify Joule loads in sidebar
- [ ] Test responsive behavior
- [ ] Deploy to BTP
- [ ] Verify in production

---

## Troubleshooting

### Issue: "Failed to load Joule Web Client"

**Check:**

1. DAS tenant URL is correct
2. Assistant name is exact match (case-sensitive)
3. Network can reach DAS tenant
4. CORS/CSP headers allow DAS domain

### Issue: Joule loads but not in sidebar

**Check:**

1. `getContainerId()` returns correct element ID
2. Container element exists in DOM
3. `hideExpander()` returns true
4. No conflicting CSS hiding the container

### Issue: Authentication errors

**Check:**

1. XSUAA binding is correct
2. User has access to Joule
3. Assistant is deployed and accessible
4. BTP roles are configured

---

## Next Steps

1. Get your DAS tenant URL from BTP
2. Get your assistant name from Joule configuration
3. Update index.html with these values
4. Test locally
5. Deploy and verify

---

**Document created:** 2026-02-09 06:44 AM IST  
**Version:** 1.0.166  
**Status:** Corrected based on Official SAP Documentation  
**Priority:** HIGH - Ready for implementation with official method
