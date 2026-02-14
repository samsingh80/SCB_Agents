# Joule Native Integration Design - SAP Digital Assistant Web Client

**Date**: February 6, 2026  
**Version**: Future v1.0.158  
**Status**: 📋 DESIGN PHASE

## Overview

This design document outlines the proper SAP Joule integration using the **SAP Digital Assistant Web Client** approach, replacing the current placeholder popup implementation with a native, embedded Joule experience.

## Current State (v1.0.157)

### What We Have Now

- Custom button in header with AI icon
- Opens Joule documentation in popup window (placeholder)
- Basic click handler with toast notification
- No actual Joule functionality

### Limitations

- Not using official SAP Joule Web Client
- No embedded assistant experience
- No context passing to Joule
- Placeholder URL instead of real Joule tenant

## Proposed Design (v1.0.158)

### Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     SAPUI5 Application                       │
│  ┌────────────────────────────────────────────────────────┐ │
│  │              Home.view.xml (Header)                    │ │
│  │  ┌──────────┐                                          │ │
│  │  │ Joule    │ ← Custom trigger button (optional)      │ │
│  │  │ Button   │                                          │ │
│  │  └──────────┘                                          │ │
│  └────────────────────────────────────────────────────────┘ │
│                           ↓                                  │
│  ┌────────────────────────────────────────────────────────┐ │
│  │         Component.js (Initialization)                  │ │
│  │  • Load Joule Web Client script                        │ │
│  │  • Configure tenant URL                                │ │
│  │  • Set assistant name                                  │ │
│  │  • Initialize Web Client Bridge                        │ │
│  └────────────────────────────────────────────────────────┘ │
│                           ↓                                  │
│  ┌────────────────────────────────────────────────────────┐ │
│  │          Joule Helper Module (utils/JouleHelper.js)    │ │
│  │  • Dynamic script injection                            │ │
│  │  • Configuration management                            │ │
│  │  • Theme synchronization                               │ │
│  │  • Context passing                                     │ │
│  │  • API wrapper methods                                 │ │
│  └────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────┘
                            ↓
        ┌───────────────────────────────────────┐
        │   SAP Joule Web Client (Embedded)     │
        │  • Native launcher button (DEFAULT)   │
        │  • Chat interface overlay             │
        │  • Context-aware responses            │
        │  • SAP Horizon theme                  │
        └───────────────────────────────────────┘
                            ↓
        ┌───────────────────────────────────────┐
        │      Your Joule Tenant (BTP)          │
        │  • Assistant configuration            │
        │  • Skills and capabilities            │
        │  • User context and sessions          │
        └───────────────────────────────────────┘
```

## Implementation Approach

### Option 1: Native Joule Launcher (Recommended)

**Use the built-in Joule launcher instead of custom button**

#### Advantages

✅ SAP-standard experience across all applications  
✅ Consistent positioning and behavior  
✅ Automatic theme synchronization  
✅ Built-in accessibility features  
✅ Auto-updates with Joule improvements

#### Configuration

```javascript
data-expander-type="DEFAULT"
```

This creates the standard Joule floating button that users recognize from other SAP applications.

---

### Option 2: Custom Button + Embedded Joule (Alternative)

**Keep our custom header button but trigger native Joule**

#### Advantages

✅ Consistent with our header design  
✅ Better UI control and positioning  
✅ Can hide default launcher  
✅ Programmatic control over Joule

#### Configuration

```javascript
data-expander-type="CUSTOM"
```

Then use our button to call:

```javascript
sap.das.webclient.show();
```

---

## Detailed Implementation Plan

### Phase 1: Configuration Setup

#### 1.1 Joule Tenant Configuration

**Required Information:**

- **Joule Tenant URL**: `<your_das_tenant_URL>` (e.g., `https://your-tenant.joule.sap`)
- **Assistant Name**: The bot name deployed in your Joule tenant (e.g., `DocumentAnalysisAssistant`)
- **Theme**: `sap_horizon` (matches our SAPUI5 app)

**Action Items:**

- [ ] Obtain Joule tenant URL from SAP BTP admin
- [ ] Get assistant name from Joule configuration
- [ ] Verify assistant is deployed and accessible
- [ ] Test assistant access from browser

#### 1.2 Configuration File

Create `earningsai-ui/webapp/config/joule-config.json`:

```json
{
  "enabled": true,
  "tenantUrl": "${JOULE_TENANT_URL}",
  "assistantName": "DocumentAnalysisAssistant",
  "expanderType": "DEFAULT",
  "theme": "sap_horizon",
  "expanderPreferences": {
    "onboardingMessage": "Hello! I'm your AI assistant. How can I help you today?",
    "expanderTitle": "Ask Joule",
    "expanderLogo": "CUX_Avatar.svg",
    "theme": "sap_horizon"
  }
}
```

### Phase 2: Core Implementation

#### 2.1 Create Joule Helper Module

**File**: `earningsai-ui/webapp/utils/JouleHelper.js`

```javascript
sap.ui.define(["sap/base/Log"], function (Log) {
  "use strict";

  return {
    /**
     * Initialize Joule Web Client
     * @param {object} config - Joule configuration
     */
    initialize: function (config) {
      if (!config.enabled) {
        Log.info("Joule integration is disabled");
        return Promise.resolve();
      }

      return new Promise((resolve, reject) => {
        try {
          // Set up Web Client Bridge
          window.sapdas = window.sapdas || {};
          window.sapdas.webclientBridge = window.sapdas.webclientBridge || {};

          // Implement bridge for context passing
          window.sapdas.webclientBridge = {
            getContext: this._getApplicationContext.bind(this),
            onMessage: this._handleJouleMessage.bind(this),
          };

          // Prepare script attributes
          const scriptUrl = `${config.tenantUrl}/resources/public/webclient/bootstrap.js`;
          const expanderPrefs = this._encodePreferences(
            config.expanderPreferences,
          );

          // Create script element
          const script = document.createElement("script");
          script.setAttribute("src", scriptUrl);
          script.setAttribute("data-bot-name", config.assistantName);
          script.setAttribute("data-expander-type", config.expanderType);
          script.setAttribute("data-expander-preferences", expanderPrefs);

          // Handle script load
          script.onload = () => {
            Log.info("Joule Web Client loaded successfully");

            // Initialize with theme
            if (window.sap && window.sap.das && window.sap.das.webclient) {
              window.sap.das.webclient.setTheme(config.theme);
            }

            resolve();
          };

          script.onerror = (error) => {
            Log.error("Failed to load Joule Web Client", error);
            reject(error);
          };

          // Append to document
          document.head.appendChild(script);
        } catch (error) {
          Log.error("Error initializing Joule", error);
          reject(error);
        }
      });
    },

    /**
     * Get current application context to pass to Joule
     */
    _getApplicationContext: function () {
      return {
        application: "Document Analysis Agent",
        version: "1.0.158",
        currentPage: this._getCurrentPage(),
        userRole: this._getUserRole(),
        documentContext: this._getDocumentContext(),
      };
    },

    /**
     * Handle messages from Joule
     */
    _handleJouleMessage: function (message) {
      Log.info("Message from Joule", message);
      // Handle specific Joule actions (e.g., navigate, open document, etc.)
    },

    /**
     * Encode expander preferences to base64
     */
    _encodePreferences: function (prefs) {
      const json = JSON.stringify(prefs);
      return btoa(json);
    },

    /**
     * Get current page/view name
     */
    _getCurrentPage: function () {
      // Implementation to get current route/view
      const hash = window.location.hash;
      return hash.split("/")[1] || "home";
    },

    /**
     * Get user role information
     */
    _getUserRole: function () {
      // Get from user model or session
      return "user"; // Placeholder
    },

    /**
     * Get current document context if on document page
     */
    _getDocumentContext: function () {
      // Get current document information if available
      return null;
    },

    /**
     * Show Joule programmatically (for custom button)
     */
    show: function () {
      if (window.sap && window.sap.das && window.sap.das.webclient) {
        window.sap.das.webclient.show();
      } else {
        Log.warning("Joule Web Client not initialized");
      }
    },

    /**
     * Hide Joule programmatically
     */
    hide: function () {
      if (window.sap && window.sap.das && window.sap.das.webclient) {
        window.sap.das.webclient.hide();
      }
    },

    /**
     * Send context update to Joule
     */
    updateContext: function (context) {
      if (window.sap && window.sap.das && window.sap.das.webclient) {
        window.sap.das.webclient.updateContext(context);
      }
    },
  };
});
```

#### 2.2 Update Component.js

**File**: `earningsai-ui/webapp/Component.js`

Add initialization in the `init` method:

```javascript
// Add to dependencies
"earningsai/utils/JouleHelper",
"sap/ui/model/json/JSONModel"

// In init method, after parent init:
init: function() {
    // Call parent init
    UIComponent.prototype.init.apply(this, arguments);

    // ... existing initialization code ...

    // Initialize Joule
    this._initializeJoule();
},

_initializeJoule: function() {
    // Load Joule configuration
    const jouleConfigModel = new JSONModel("config/joule-config.json");

    jouleConfigModel.attachRequestCompleted(() => {
        const config = jouleConfigModel.getData();

        // Replace environment variable if needed
        if (config.tenantUrl && config.tenantUrl.includes("${")) {
            config.tenantUrl = this._resolveEnvVariable(config.tenantUrl);
        }

        // Initialize Joule Helper
        JouleHelper.initialize(config).then(() => {
            Log.info("Joule initialized successfully");
        }).catch((error) => {
            Log.error("Failed to initialize Joule", error);
        });
    });
}
```

#### 2.3 Update Home Controller (Option 2 - Custom Button)

**File**: `earningsai-ui/webapp/controller/Home.controller.js`

If keeping custom button:

```javascript
// Update onJoulePress handler
onJoulePress: function() {
    // Use Joule Helper to show
    JouleHelper.show();
},

// Add context update when navigating
onAfterRendering: function() {
    // Update Joule with current page context
    JouleHelper.updateContext({
        page: "home",
        availableActions: ["upload", "chat", "search"]
    });
}
```

### Phase 3: Environment Configuration

#### 3.1 Environment Variables

Add to deployment configuration:

```yaml
# mta.yaml
modules:
  - name: earningsai-ui
    parameters:
      environment:
        JOULE_TENANT_URL: "https://your-joule-tenant.cfapps.sap.hana.ondemand.com"
```

Or use destination service for dynamic configuration.

#### 3.2 Content Security Policy

Update `xs-app.json` to allow Joule scripts:

```json
{
  "contentSecurityPolicy": {
    "script-src": [
      "'self'",
      "https://your-joule-tenant.cfapps.sap.hana.ondemand.com"
    ],
    "frame-src": [
      "'self'",
      "https://your-joule-tenant.cfapps.sap.hana.ondemand.com"
    ]
  }
}
```

### Phase 4: Enhanced Features

#### 4.1 Context-Aware Responses

Pass document context when user is viewing a document:

```javascript
// When document is opened
onDocumentOpen: function(documentId) {
    JouleHelper.updateContext({
        page: "document",
        documentId: documentId,
        documentType: "PDF",
        availableActions: ["summarize", "extract", "analyze"]
    });
}
```

#### 4.2 Joule-Triggered Actions

Implement bridge methods for Joule to trigger app actions:

```javascript
window.sapdas.webclientBridge = {
  // Joule can call these methods
  navigateToDocument: function (documentId) {
    // Navigate to document in app
  },

  startAnalysis: function (documentId, analysisType) {
    // Trigger document analysis
  },

  searchDocuments: function (query) {
    // Perform search
  },
};
```

## Implementation Options Comparison

### Option 1: Native Launcher (Recommended)

| Aspect              | Details                                       |
| ------------------- | --------------------------------------------- |
| **UI**              | Standard Joule floating button (bottom-right) |
| **Code Changes**    | Minimal - just script injection               |
| **User Experience** | Familiar SAP standard experience              |
| **Maintenance**     | Low - managed by SAP                          |
| **Customization**   | Limited to preferences object                 |
| **Best For**        | Standard deployments, quick integration       |

**Implementation Effort**: 🟢 Low (2-3 hours)

### Option 2: Custom Button + Native Joule

| Aspect              | Details                                      |
| ------------------- | -------------------------------------------- |
| **UI**              | Keep header button, hide default launcher    |
| **Code Changes**    | Moderate - custom trigger logic              |
| **User Experience** | Custom, matches our design                   |
| **Maintenance**     | Medium - manage button + Joule               |
| **Customization**   | Full control over trigger                    |
| **Best For**        | Custom UX requirements, specific positioning |

**Implementation Effort**: 🟡 Medium (4-6 hours)

## File Structure

```
earningsai-ui/webapp/
├── Component.js                    # Initialize Joule
├── config/
│   └── joule-config.json          # Joule configuration
├── utils/
│   └── JouleHelper.js             # Joule integration helper
├── controller/
│   └── Home.controller.js         # Optional: Custom button handler
└── view/
    └── Home.view.xml              # Optional: Keep custom button
```

## Deployment Strategy

### Version 1.0.158 Deployment

**Changes Required:**

1. Create `utils/JouleHelper.js`
2. Create `config/joule-config.json`
3. Update `Component.js` to initialize Joule
4. Update `xs-app.json` CSP settings
5. Configure environment variables
6. **Decision**: Remove custom button OR wire to `JouleHelper.show()`

**Testing Checklist:**

- [ ] Joule launcher appears (native OR custom trigger works)
- [ ] Clicking launcher opens Joule chat overlay
- [ ] Theme matches application (sap_horizon)
- [ ] Assistant responds to queries
- [ ] Context is passed correctly
- [ ] No console errors
- [ ] CSP allows Joule scripts
- [ ] Works across all browsers

## Configuration Required From SAP BTP Admin

Before implementation, obtain:

1. **Joule Tenant URL** (Required)
   - Example: `https://tenant123.joule.cfapps.sap.hana.ondemand.com`
2. **Assistant Name** (Required)
   - The name of your deployed assistant/bot
   - Example: `DocumentAnalysisAssistant`

3. **Authentication** (If Required)
   - OAuth tokens
   - API keys
   - Service binding information

4. **Skills Configuration**
   - What Joule can do in your context
   - Custom skills deployed
   - API endpoints for actions

## Benefits of Native Integration

### User Experience

✅ Familiar SAP Joule experience  
✅ Consistent across SAP applications  
✅ Built-in accessibility  
✅ Mobile-responsive  
✅ Multi-language support

### Technical

✅ Automatic updates from SAP  
✅ No custom maintenance  
✅ Built-in error handling  
✅ Performance optimized  
✅ Security compliance

### Business

✅ Faster time to market  
✅ Lower development cost  
✅ SAP support included  
✅ Future-proof integration  
✅ Standard compliance

## Recommendation

**Proceed with Option 1 (Native Launcher)** for the following reasons:

1. **Fastest Implementation**: 2-3 hours vs 4-6 hours
2. **SAP Standard**: Familiar to all SAP users
3. **Lowest Maintenance**: Fully managed by SAP
4. **Best Practice**: Recommended by SAP
5. **Future-Proof**: Auto-updates with Joule improvements

**Keep the custom button as optional** - it can coexist with native launcher:

- Native launcher: Primary Joule access
- Custom button: Quick shortcut (optional, calls `JouleHelper.show()`)

## Next Steps

1. **Obtain Configuration** (Required before coding)
   - Get Joule tenant URL from BTP admin
   - Get assistant name from Joule configuration
   - Verify access and permissions

2. **Design Review** (This document)
   - Review proposed architecture
   - Choose Option 1 or Option 2
   - Approve file structure and approach

3. **Implementation** (After approval)
   - Create JouleHelper module
   - Add configuration file
   - Update Component.js
   - Update CSP settings
   - Test integration

4. **Deployment** (v1.0.158)
   - Build and deploy changes
   - Verify Joule functionality
   - User acceptance testing
   - Production rollout

---

**Status**: 📋 Awaiting configuration details and design approval  
**Estimated Effort**: 2-3 hours (Option 1) or 4-6 hours (Option 2)  
**Dependencies**: Joule tenant URL, Assistant name, BTP access
