# GateKeeper Interactive Consent - UI Implementation Guide

## Overview

This document provides complete implementation details for the UI consent dialog that allows users to respond to copyright detection in uploaded documents.

## Backend Status: ✅ COMPLETE

All backend components are implemented and ready:

- ✅ ConsentManager for database operations
- ✅ GateKeeper agent with interactive consent flow
- ✅ API endpoint `/api/consent/respond`
- ✅ Capability router integration
- ✅ Progress streamer support for custom events

## UI Status: ⏳ PENDING IMPLEMENTATION

### Required UI Changes

#### 1. Document Upload Handler (`earningsai-ui/webapp/controller/Chat.controller.js`)

**Location**: Document upload event source handler (search for `eventSource.onmessage`)

**Add Event Type Handler**:

```javascript
// In the eventSource.onmessage handler, add case for user_consent_required
if (data.type === "user_consent_required") {
  // Show consent dialog
  this._showConsentDialog(data);
} else if (data.type === "user_consent_received") {
  // Show confirmation message
  this._addAgentMessage("✅ Response received, processing...", "System");
} else if (data.type === "user_consent_timeout") {
  // Show timeout message
  this._addAgentMessage("⏱️ " + data.message, "System");
}
```

#### 2. Consent Dialog Method

**Add to Chat.controller.js**:

```javascript
_showConsentDialog: function(data) {
    const oDialog = new sap.m.Dialog({
        title: "Copyright Detected - User Decision Required",
        type: sap.m.DialogType.Message,
        state: sap.ui.core.ValueState.Warning,
        content: [
            new sap.m.VBox({
                items: [
                    new sap.m.Text({
                        text: data.message || "Third-party copyright material detected in your document."
                    }).addStyleClass("sapUiSmallMarginBottom"),

                    new sap.m.Text({
                        text: "Please choose how to proceed:",
                        wrapping: true
                    }).addStyleClass("sapUiSmallMarginTop sapUiSmallMarginBottom"),

                    new sap.m.VBox({
                        items: data.options.map(function(option) {
                            return new sap.m.RadioButton({
                                text: option.label,
                                groupName: "consentChoice",
                                customData: [
                                    new sap.ui.core.CustomData({
                                        key: "value",
                                        value: option.value
                                    })
                                ]
                            });
                        })
                    }).addStyleClass("sapUiSmallMarginTop"),

                    new sap.m.TextArea({
                        id: "consentReasonInput",
                        placeholder: "Optional: Provide additional context for your decision",
                        rows: 3,
                        width: "100%"
                    }).addStyleClass("sapUiMediumMarginTop")
                ]
            })
        ],
        beginButton: new sap.m.Button({
            text: "Submit",
            type: sap.m.ButtonType.Emphasized,
            press: function() {
                // Get selected option
                const oSelectedButton = sap.ui.getCore().byId(oDialog.getId())
                    .getContent()[0].getItems()[2].getItems()
                    .find(function(item) {
                        return item.getSelected && item.getSelected();
                    });

                if (!oSelectedButton) {
                    sap.m.MessageToast.show("Please select an option");
                    return;
                }

                const userChoice = oSelectedButton.getCustomData()[0].getValue();
                const userReason = sap.ui.getCore().byId("consentReasonInput").getValue();

                // Send response to backend
                this._submitConsentResponse(data.consent_id, userChoice, userReason);

                oDialog.close();
            }.bind(this)
        }),
        endButton: new sap.m.Button({
            text: "Cancel (Reject Document)",
            press: function() {
                // Default to reject if user cancels
                this._submitConsentResponse(data.consent_id, "reject", "User cancelled");
                oDialog.close();
            }.bind(this)
        }),
        afterClose: function() {
            oDialog.destroy();
        }
    });

    // Set first option as selected by default
    setTimeout(function() {
        const oFirstButton = oDialog.getContent()[0].getItems()[2].getItems()[0];
        if (oFirstButton && oFirstButton.setSelected) {
            oFirstButton.setSelected(true);
        }
    }, 100);

    oDialog.open();
},

_submitConsentResponse: function(consentId, userChoice, userReason) {
    const that = this;

    // Show processing message
    this._addAgentMessage("📤 Submitting your response...", "System");

    // Call API endpoint
    jQuery.ajax({
        url: "/api/consent/respond",
        method: "POST",
        contentType: "application/json",
        data: JSON.stringify({
            consent_id: consentId,
            user_choice: userChoice,
            user_reason: userReason || ""
        }),
        success: function(response) {
            if (response.success) {
                that._addAgentMessage("✅ Response recorded successfully", "System");
            } else {
                that._addAgentMessage("❌ Failed to record response: " +
                    (response.error || "Unknown error"), "System");
            }
        },
        error: function(xhr, status, error) {
            that._addAgentMessage("❌ Error submitting response: " + error, "System");
        }
    });
}
```

#### 3. CSS Styling (Optional Enhancement)

**Add to appropriate CSS file**:

```css
/* Consent Dialog Styling */
.consentDialog .sapMDialogSection {
  padding: 1rem;
}

.consentDialog .sapMRb {
  margin: 0.5rem 0;
}

.consentDialog .sapMTextArea {
  margin-top: 1rem;
}
```

### Event Flow

1. **User uploads document** with copyrighted content
2. **GateKeeper detects copyright** and requires user consent
3. **Backend streams** `user_consent_required` event via SSE
4. **UI displays dialog** with options:
   - Use Local AI (Ollama) - privacy-preserving processing
   - I have rights to use this - proceed normally
   - Do not process - reject document
5. **User selects option** and optionally provides reason
6. **UI calls** `/api/consent/respond` endpoint
7. **Backend records response** in USER_CONSENTS table
8. **GateKeeper resumes** processing based on user choice
9. **UI receives** confirmation and continues workflow

### Database Schema (Already Created)

```sql
CREATE TABLE USER_CONSENTS (
    CONSENT_ID NVARCHAR(36) PRIMARY KEY,
    SESSION_ID NVARCHAR(100),
    USER_ID NVARCHAR(100),
    TASK_ID NVARCHAR(36),
    FILENAME NVARCHAR(500),
    CONSENT_TYPE NVARCHAR(50),
    USER_CHOICE NVARCHAR(50),
    USER_REASON NVARCHAR(2000),
    CREATED_AT TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    RESPONDED_AT TIMESTAMP,
    STATUS NVARCHAR(20) DEFAULT 'pending'
);
```

### Testing Scenarios

1. **Happy Path - Local Processing**:

   - Upload copyrighted document
   - Select "Use Local AI (Ollama)"
   - Verify document processed with Local AI

2. **Happy Path - User Has Rights**:

   - Upload copyrighted document
   - Select "I have rights to use this"
   - Verify document processed normally

3. **Rejection Path**:

   - Upload copyrighted document
   - Select "Do not process" or Cancel dialog
   - Verify document rejected

4. **Timeout Path**:
   - Upload copyrighted document
   - Wait 5 minutes without responding
   - Verify document auto-rejected with timeout message

### API Endpoints

#### POST /api/consent/respond

**Request**:

```json
{
  "consent_id": "uuid-here",
  "user_choice": "local_processing|approve_anyway|reject",
  "user_reason": "optional reason text"
}
```

**Response**:

```json
{
  "success": true,
  "message": "Response recorded"
}
```

### Next Steps for Developer

1. **Copy the dialog methods** into Chat.controller.js
2. **Add event type handlers** in the SSE message handler
3. **Test with a copyrighted document** (SAP logo, Microsoft document, etc.)
4. **Verify database records** are created in USER_CONSENTS table
5. **Check logs** for GateKeeper validation flow

### Code Locations

- **Backend Consent Endpoint**: `earningsai-backend/server.py` (line ~2681)
- **GateKeeper Integration**: `earningsai-backend/a2a/capability_router.py` (line ~290)
- **ConsentManager**: `earningsai-backend/agents/consent_manager.py`
- **UI Controller**: `earningsai-ui/webapp/controller/Chat.controller.js`

### Deployment Checklist

- [ ] UI dialog methods implemented
- [ ] Event handlers added for consent events
- [ ] CSS styling applied (optional)
- [ ] Testing completed with sample documents
- [ ] Database verified for consent records
- [ ] Version updated to 1.0.79
- [ ] Deployment documentation updated

## Architecture Diagram

```
┌─────────────┐         ┌──────────────┐         ┌─────────────┐
│   User UI   │ upload  │  Capability  │ detect  │ GateKeeper  │
│   (SAPUI5)  │────────▶│    Router    │────────▶│    Agent    │
└─────────────┘         └──────────────┘         └─────────────┘
       ▲                                                  │
       │                                                  │ copyright?
       │ SSE event                                        │
       │ user_consent_required                            ▼
       │                                          ┌───────────────┐
       │◀─────────────────────────────────────────│ Create Consent│
       │                                          │   in Database │
       │                                          └───────────────┘
       │
       │ Dialog shown                                     │
       │ User selects option                              │
       │                                                  │
       ▼                                                  ▼
┌─────────────┐  POST    ┌──────────────┐         ┌─────────────┐
│ Submit to   │─────────▶│  /api/consent│────────▶│ Record in   │
│ /api/consent│          │  /respond    │         │  Database   │
└─────────────┘          └──────────────┘         └─────────────┘
                                                          │
                                                          │
                                                          ▼
                                                   ┌─────────────┐
                                                   │ GateKeeper  │
                                                   │  Processes  │
                                                   │   Choice    │
                                                   └─────────────┘
```

## Additional Notes

- The consent flow is **asynchronous** - GateKeeper waits for user response
- **Timeout is 5 minutes** (300 seconds) - after which document is auto-rejected
- **All decisions are audited** in the USER_CONSENTS table
- **Local AI integration** is ready for privacy-preserving processing
- **The agent is truly autonomous** - it makes the decision to ask the user and waits for response

## Support

For questions or issues:

1. Check backend logs: `earningsai-backend/logs/`
2. Verify database: Check USER_CONSENTS table
3. Test API endpoint: Use Postman or curl to test `/api/consent/respond`
