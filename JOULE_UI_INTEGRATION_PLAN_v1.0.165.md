# Joule UI Integration Plan - v1.0.165

**Date:** 2026-02-09  
**Time:** 6:37 AM IST  
**Version:** 1.0.165  
**Objective:** Embed Joule chat as overlay/sidebar in application UI

## Requirements

### User Request

- Split screen: 80/20 layout
- Main application: 80% (left side)
- Joule chat: 20% (right side as overlay/sidebar)
- Integrated experience (not separate applications)

### Reference Documentation

SAP Joule Integration Using Script:
https://help.sap.com/docs/joule/joule-development-guide-4b327297dce247fcb88a5f5bfeea97a1/integrating-joule-using-script?locale=en-US

---

## Integration Approach: Embedded Joule Chat

### Method 1: Script-Based Integration (Recommended)

Based on SAP documentation, Joule can be embedded using the Joule Chat Script.

**Key Components:**

1. Load Joule Chat script from SAP CDN
2. Configure Joule with your skill/API endpoint
3. Style the chat container for 20% width sidebar
4. Keep your main app at 80% width

### Architecture

```
┌─────────────────────────────────────────────────────────┐
│                Application Layout                        │
├──────────────────────────────────┬─────────────────────┤
│                                  │                      │
│   Main Application (80%)         │   Joule Chat (20%)   │
│   - Dashboard                    │   - Chat Interface   │
│   - Analytics                    │   - Context Aware    │
│   - Reports                      │   - Skill Invocation │
│   - Your existing UI             │   - Minimizable      │
│                                  │                      │
└──────────────────────────────────┴─────────────────────┘
```

---

## Implementation Plan

### Step 1: Identify Frontend Files

**Current Application Structure:**

```
../scb_pa_final/SCB_Agents/earningsai-backend/
  - server.py (Flask backend)
  - templates/ (if exists)
  - static/ (if exists)
```

**Need to locate:**

- Main HTML file (index.html or similar)
- CSS files
- JavaScript files
- Frontend framework (React, Vue, vanilla JS?)

### Step 2: Add Joule Chat Script

**Basic Integration Template:**

```html
<!DOCTYPE html>
<html>
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>FinSight Intelligence with Joule</title>
    <style>
      body {
        margin: 0;
        padding: 0;
        font-family: "SAP-72", Arial, sans-serif;
        display: flex;
        height: 100vh;
        overflow: hidden;
      }

      /* Main Application Area - 80% */
      #main-app {
        width: 80%;
        height: 100vh;
        overflow-y: auto;
        background: #f5f5f5;
        padding: 20px;
      }

      /* Joule Chat Sidebar - 20% */
      #joule-chat-container {
        width: 20%;
        height: 100vh;
        border-left: 1px solid #d9d9d9;
        background: white;
        position: relative;
        box-shadow: -2px 0 8px rgba(0, 0, 0, 0.1);
      }

      /* Responsive: Stack on smaller screens */
      @media (max-width: 1024px) {
        body {
          flex-direction: column;
        }
        #main-app {
          width: 100%;
          height: 70vh;
        }
        #joule-chat-container {
          width: 100%;
          height: 30vh;
          border-left: none;
          border-top: 1px solid #d9d9d9;
        }
      }

      /* Toggle Button for Mobile */
      #joule-toggle {
        display: none;
        position: fixed;
        bottom: 20px;
        right: 20px;
        z-index: 1000;
        background: #0a6ed1;
        color: white;
        border: none;
        border-radius: 50%;
        width: 56px;
        height: 56px;
        cursor: pointer;
        box-shadow: 0 2px 8px rgba(0, 0, 0, 0.3);
      }

      @media (max-width: 768px) {
        #joule-toggle {
          display: block;
        }
        #joule-chat-container {
          position: fixed;
          right: -100%;
          top: 0;
          width: 100%;
          height: 100vh;
          transition: right 0.3s ease;
          z-index: 999;
        }
        #joule-chat-container.visible {
          right: 0;
        }
        #main-app {
          width: 100%;
          height: 100vh;
        }
      }
    </style>
  </head>
  <body>
    <!-- Main Application Content (80%) -->
    <div id="main-app">
      <h1>FinSight Intelligence Dashboard</h1>
      <!-- Your existing application content goes here -->
      <div id="app-content">
        <!-- Dashboard, charts, reports, etc. -->
      </div>
    </div>

    <!-- Joule Chat Sidebar (20%) -->
    <div id="joule-chat-container">
      <!-- Joule chat will be rendered here by the script -->
    </div>

    <!-- Mobile Toggle Button -->
    <button id="joule-toggle" onclick="toggleJoule()">💬</button>

    <!-- Joule Chat Integration Script -->
    <script>
      // Configuration for Joule Chat
      window.jouleConfig = {
        containerId: "joule-chat-container",
        skillId: "your-skill-id", // Your registered skill ID
        apiEndpoint:
          "https://s4hanad-s-development-40qq74qu-dev-earningsai-backend.cfapps.us10.hana.ondemand.com/api/chat",
        theme: "light",
        position: "sidebar", // or 'overlay'
        width: "100%", // Container controlled by CSS
        height: "100%",
      };

      // Toggle function for mobile
      function toggleJoule() {
        const container = document.getElementById("joule-chat-container");
        container.classList.toggle("visible");
      }

      // Load Joule Chat Script (placeholder - replace with actual SAP CDN URL)
      // According to SAP docs, you'll get a specific script URL for your BTP subaccount
      // (function() {
      //     const script = document.createElement('script');
      //     script.src = 'https://[your-btp-domain]/joule-chat.js';
      //     script.async = true;
      //     document.body.appendChild(script);
      // })();
    </script>
  </body>
</html>
```

### Step 3: Configuration Steps

Based on SAP Joule documentation, you need:

1. **Register Your Application with Joule**
   - Go to SAP BTP Cockpit
   - Navigate to Joule Configuration
   - Register your skill (already done - your API endpoint is working)

2. **Get Joule Chat Script URL**
   - Each BTP subaccount has a unique Joule script URL
   - Format typically: `https://[subaccount].joule.cfapps.[region].hana.ondemand.com/chat.js`
   - Check your BTP cockpit for exact URL

3. **Configure Authentication**
   - Joule chat script handles OAuth automatically
   - Uses same XSUAA binding as your skill
   - No additional auth configuration needed (already working)

### Step 4: Integration Patterns

**Pattern A: Full Sidebar (Recommended)**

```
Main App (80%) | Joule Chat (20%)
Always visible, fixed layout
```

**Pattern B: Collapsible Sidebar**

```
Main App (100%) → Click → Main App (80%) | Joule Chat (20%)
Joule slides in from right
```

**Pattern C: Overlay Modal**

```
Main App (100%)
Joule appears as floating overlay when needed
```

---

## Technical Requirements

### Frontend Framework Detection

Need to identify your current frontend setup:

**Option 1: React Application**

```jsx
import JouleChat from "@sap/joule-chat-react";

function App() {
  return (
    <div style={{ display: "flex", height: "100vh" }}>
      <div style={{ width: "80%" }}>{/* Your app */}</div>
      <div style={{ width: "20%" }}>
        <JouleChat skillId="your-skill-id" apiEndpoint="your-api-endpoint" />
      </div>
    </div>
  );
}
```

**Option 2: Flask Templates (Jinja2)**

```html
{% extends "base.html" %} {% block content %}
<div class="app-container">
  <div class="main-content">
    <!-- Your content -->
  </div>
  <div class="joule-sidebar">
    <!-- Joule chat -->
  </div>
</div>
{% endblock %}
```

**Option 3: Vanilla JavaScript**

```javascript
// Dynamic integration
document.addEventListener("DOMContentLoaded", function () {
  // Load Joule chat into container
  const jouleContainer = document.getElementById("joule-chat-container");
  // Initialize Joule
});
```

---

## Implementation Steps

### Phase 1: Discovery

1. [ ] Locate frontend files in earningsai-backend
2. [ ] Identify framework (React/Vue/Flask templates/vanilla)
3. [ ] Find main HTML/template file
4. [ ] Check existing CSS/styling approach

### Phase 2: Layout Changes

1. [ ] Modify main layout to 80/20 split
2. [ ] Add Joule chat container div
3. [ ] Implement responsive design
4. [ ] Add mobile toggle button

### Phase 3: Joule Script Integration

1. [ ] Get Joule chat script URL from BTP
2. [ ] Add script tag to HTML
3. [ ] Configure window.jouleConfig
4. [ ] Test script loading

### Phase 4: Styling & UX

1. [ ] Match Joule chat theme to app design
2. [ ] Add transitions/animations
3. [ ] Implement collapsible sidebar (optional)
4. [ ] Test responsive behavior

### Phase 5: Testing

1. [ ] Test on desktop (1920x1080, 1440x900)
2. [ ] Test on tablet (1024x768)
3. [ ] Test on mobile (375x667)
4. [ ] Test Joule chat functionality
5. [ ] Test skill invocation from chat

---

## Next Actions

### Immediate Steps

1. **Find Frontend Files**

   ```bash
   # Look for HTML/template files
   find ../scb_pa_final/SCB_Agents/earningsai-backend -name "*.html"
   find ../scb_pa_final/SCB_Agents/earningsai-backend -name "index.*"

   # Check for static files
   ls -la ../scb_pa_final/SCB_Agents/earningsai-backend/static/
   ls -la ../scb_pa_final/SCB_Agents/earningsai-backend/templates/
   ```

2. **Get Joule Script URL**
   - Log into SAP BTP Cockpit
   - Navigate to: Instances and Subscriptions → Joule
   - Look for: Integration Scripts or Embedded Chat
   - Copy the script URL provided

3. **Check Application Structure**
   - Identify how the frontend is served
   - Flask render_template? Static files? SPA?
   - Determine where to inject Joule code

---

## Potential Challenges

### Challenge 1: Script Loading

**Issue:** Joule script may not load due to CSP policies  
**Solution:** Update Content-Security-Policy headers

### Challenge 2: Authentication

**Issue:** Chat script needs same OAuth context  
**Solution:** Ensure XSUAA binding is available to frontend

### Challenge 3: Skill Context

**Issue:** Joule needs to know which skill to use  
**Solution:** Configure skill ID in window.jouleConfig

### Challenge 4: Responsive Design

**Issue:** 20% width too narrow on mobile  
**Solution:** Implement responsive breakpoints (shown in CSS above)

---

## Expected Outcome

After implementation:

```
┌─────────────────────────────────────────────────────────┐
│  FinSight Intelligence Dashboard      [User] [Logout]   │
├──────────────────────────────────┬─────────────────────┤
│                                  │  💬 Joule Assistant  │
│  📊 Dashboard                    │ ────────────────────│
│  ├─ Revenue Metrics              │ User: Analyze Q3    │
│  ├─ Performance Charts           │      earnings       │
│  └─ Key Insights                 │                     │
│                                  │ Joule: Based on     │
│  📈 Analytics                    │       Q3 data...    │
│  ├─ Trend Analysis               │                     │
│  ├─ Comparisons                  │ User: Show revenue  │
│  └─ Forecasts                    │                     │
│                                  │ Joule: Revenue was  │
│  📄 Reports                      │       $1.2B...      │
│  ├─ Financial Reports            │                     │
│  ├─ Custom Reports               │ [Type message...]   │
│  └─ Export Options               │                     │
│                                  │                     │
└──────────────────────────────────┴─────────────────────┘
    80% Main Application              20% Joule Chat
```

---

## Documentation References

1. **SAP Joule Integration Guide**
   - https://help.sap.com/docs/joule/joule-development-guide-4b327297dce247fcb88a5f5bfeea97a1/integrating-joule-using-script

2. **SAP BTP XSUAA Documentation**
   - Authentication already working via your skill

3. **Joule Chat UI Guidelines**
   - Check SAP Design System (Fiori) for styling
   - Use SAP-72 font family
   - Follow SAP color scheme

---

## Conclusion

The integration approach is straightforward:

1. Find your frontend files
2. Modify layout to 80/20 split
3. Add Joule chat script from SAP BTP
4. Configure with your skill ID
5. Style and test

**Next Step:** Locate your frontend HTML/template files to begin implementation.

---

**Document created:** 2026-02-09 06:37 AM IST  
**Version:** 1.0.165  
**Status:** Planning Complete - Ready for Implementation
