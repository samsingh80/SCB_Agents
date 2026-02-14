# Joule Official Documentation Verification - v1.0.165

**Date:** 2026-02-09  
**Time:** 6:42 AM IST  
**Version:** 1.0.165  
**Document Link:** https://help.sap.com/docs/joule/joule-development-guide-4b327297dce247fcb88a5f5bfeea97a1/integrating-joule-using-script?locale=en-US

## Important Note

You've correctly pointed out that I should verify against the official SAP Joule documentation. The page is a dynamically rendered Vue.js application, so I cannot directly scrape its content programmatically.

## Action Required

**Please review the official SAP documentation at the link above and verify:**

### Key Information Needed from Official Docs

1. **Script Loading Method**
   - What is the exact script tag format?
   - What is the CDN URL pattern?
   - Are there specific script attributes required?

2. **Configuration Object**
   - What properties are supported in the config object?
   - What is the exact naming convention?
   - Are there required vs optional properties?

3. **Container Requirements**
   - What HTML structure is needed for the container?
   - Are there specific CSS classes required?
   - What are the sizing/positioning requirements?

4. **Authentication**
   - How does the script handle OAuth/XSUAA?
   - Are there specific headers or tokens needed?
   - How does it integrate with existing BTP authentication?

5. **Skill Configuration**
   - How is the skill ID specified?
   - How is the API endpoint configured?
   - Are there callback URL requirements?

## Potential Adjustments Needed

Based on what the official documentation states, we may need to adjust:

### Current Implementation (May Need Updates)

```javascript
// Current approach in my implementation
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
```

**Questions to verify:**

- Is `jouleConfig` the correct global variable name?
- Are these the correct property names?
- Are there additional required properties?
- Is the initialization automatic or do we need to call a function?

### Script Loading (May Need Updates)

```html
<!-- Current approach -->
<script src="https://[subaccount].joule.cfapps.[region].hana.ondemand.com/joule-chat.js"></script>
```

**Questions to verify:**

- Is this the correct URL pattern?
- Are there required query parameters?
- Should it be loaded with `async` or `defer`?
- Are there specific `type` attributes needed?

## Recommended Next Steps

1. **Access the Documentation**
   - Log into SAP Help Portal if authentication is required
   - Read the "Integrating Joule Using Script" guide thoroughly
   - Look for code examples and configuration samples

2. **Compare with My Implementation**
   - Check if the HTML structure I provided matches SAP's recommendation
   - Verify the configuration object properties
   - Confirm the script loading approach

3. **Update Implementation if Needed**
   - I can update the implementation guide based on what you find
   - We can adjust the HTML, CSS, and JavaScript accordingly
   - We can add any missing configuration or setup steps

4. **Key Sections to Look For in Docs**
   - Prerequisites
   - Script Integration Steps
   - Configuration Options
   - Authentication Setup
   - Container Requirements
   - Example Code
   - Troubleshooting

## What to Share with Me

After reviewing the official documentation, please share:

1. **Script Tag Format**: The exact HTML for loading the Joule script
2. **Configuration Example**: Any sample configuration object from the docs
3. **Container Requirements**: Any specific HTML structure requirements
4. **Authentication Notes**: How authentication should be handled
5. **Any Warnings or Important Notes**: Critical information from the docs

## Current Implementation Status

My current implementation is based on:

- General best practices for embedding chat widgets
- SAP Fiori/UI5 design patterns
- Your requirement for 80/20 split screen layout
- Responsive design principles

**However**, it should be verified and adjusted based on the official SAP Joule documentation to ensure:

- Correct script loading
- Proper configuration format
- Correct authentication flow
- Compliance with SAP's recommended approach

## Alternative: SAP Community

If the documentation is unclear, you might also check:

- SAP Community forums for Joule integration examples
- SAP Support Portal for implementation guides
- SAP Discovery Center for reference architectures
- Contact SAP Support for specific integration guidance

---

**Action Item:** Please review the official SAP documentation and let me know:

1. What the actual script integration approach is
2. Any discrepancies with my current implementation
3. Any additional configuration or setup requirements

I'll then update the implementation guide to match the official SAP approach exactly.

---

**Document created:** 2026-02-09 06:42 AM IST  
**Version:** 1.0.165  
**Status:** Awaiting Official Documentation Review  
**Priority:** HIGH - Need to verify before implementation
