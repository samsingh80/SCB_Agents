# Joule UI Simplification - v1.0.168

## Problem Identified

User feedback: "I think u can remove the joule side bar itself.. because I see joule loaded behind that anyways"

**Root Cause**: The custom sidebar wrapper (header + container divs) created in v1.0.167 was unnecessary and constraining Joule's native UI. The purple Joule interface visible in the screenshot WAS the actual Joule web client trying to render, but it was being constrained by our custom wrapper.

## Solution Implemented

### Removed Components

1. ❌ Custom `#joule-chat-sidebar` div with header
2. ❌ Custom `#joule-chat-header` with title and close button
3. ❌ Custom `#joule-chat-container` with loading spinner
4. ❌ Complex JavaScript initialization logic

### Simplified to Single Container

```html
<!-- JOULE CONTAINER (20%) - Joule renders its own UI here -->
<div id="joule-container"></div>
```

### Key Changes

#### 1. Clean HTML Structure

```html
<div id="app-layout-container">
  <!-- SAPUI5 Application (80%) -->
  <div id="app-content-wrapper">
    <div data-sap-ui-component...></div>
  </div>

  <!-- JOULE CONTAINER (20%) -->
  <div id="joule-container"></div>
</div>
```

#### 2. Official SAP Script Tag Integration

```html
<script
  src="https://joule-skills-dev.us10.sapdas.cloud.sap/resources/public/webclient/bootstrap.js"
  data-bot-name="da_ecosystem"
  data-expander-type="CUSTOM"
  data-expander-preferences="..."
></script>
```

#### 3. Minimal Web Client Bridge Configuration

```javascript
window.sapdas.webclientBridge = {
  getContainerId: function () {
    return "joule-container";
  },
  hideExpander: function () {
    return true;
  },
  getTheme: function () {
    return "sap_horizon";
  },
};
```

## Benefits

1. **Native UI**: Joule renders its full native interface without constraints
2. **Simpler Code**: Reduced from ~400 lines to ~200 lines
3. **Better Performance**: Fewer DOM elements, no custom rendering logic
4. **Official Pattern**: Uses SAP's recommended integration method
5. **Maintainable**: Less custom code = less to maintain

## Layout Preserved

- ✅ 80/20 split maintained (app 80%, Joule 20%)
- ✅ Responsive breakpoints for tablet/mobile
- ✅ Flex layout for proper sizing
- ✅ Min/max width constraints for Joule container

## Deployment Details

**Version**: 1.0.168  
**Date**: February 9, 2026  
**Build Status**: In Progress  
**Deployment Status**: Pending

## Testing Checklist

After deployment:

- [ ] Clear browser cache completely
- [ ] Open application URL
- [ ] Verify tiles visible on left (80%)
- [ ] Verify Joule purple UI on right (20%)
- [ ] Verify Joule is functional (can chat)
- [ ] Test on desktop (1920x1080)
- [ ] Test on tablet (768px)
- [ ] Test on mobile (600px)

## Expected Result

The purple Joule interface seen in the screenshot should now display properly with full functionality in the right 20% of the screen, alongside the application tiles on the left 80%.
