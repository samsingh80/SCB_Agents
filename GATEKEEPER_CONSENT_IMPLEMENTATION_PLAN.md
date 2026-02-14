# GateKeeper Interactive Consent - Complete Implementation Plan

## Implementation Checklist

- [ ] **Step 1**: Add API endpoint `/api/consent/respond`
- [ ] **Step 2**: Find where GateKeeper is called in upload workflow
- [ ] **Step 3**: Update GateKeeper call with new parameters
- [ ] **Step 4**: Implement UI consent dialog in Chat controller
- [ ] **Step 5**: Update version to 1.0.79
- [ ] **Step 6**: Test and deploy

## Step 1: API Endpoint Implementation

**File**: `earningsai-backend/server.py`

**Location**: Add after `/api/generate-embeddings` endpoint

**Code to add**:

```python
@app.route('/api/consent/respond', methods=['POST'])
@require_auth
def consent_respond():
    """
    Record user's consent response for copyright-protected documents

    Request body:
    {
        "consent_id": "uuid",
        "user_choice": "local_processing|approve_anyway|reject",
        "user_reason": "optional reason"
    }
    """
    try:
        data = request.json
        consent_id = data.get('consent_id')
        user_choice = data.get('user_choice')
        user_reason = data.get('user_reason', '')

        if not consent_id or not user_choice:
            return jsonify({
                "success": False,
                "error": "Missing required fields: consent_id and user_choice"
            }), 400

        # Get DB connection
        from db_connection import get_db_connection
        db_conn = get_db_connection()

        # Record response
        from agents.consent_manager import ConsentManager
        consent_mgr = ConsentManager(db_conn)
        success = consent_mgr.record_user_response(
            consent_id, user_choice, user_reason
        )

        if success:
            logger.info(f"✓ Consent response recorded: {consent_id} - {user_choice}")
            return jsonify({
                "success": True,
                "message": "Consent response recorded successfully"
            })
        else:
            logger.error(f"❌ Failed to record consent response: {consent_id}")
            return jsonify({
                "success": False,
                "error": "Failed to record consent response"
            }), 500

    except Exception as e:
        logger.error(f"❌ Error in consent_respond: {str(e)}", exc_info=True)
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500
```

## Step 2 & 3: Update Upload Workflow

**Files to check**:

1. `/api/approved-file-upload` endpoint in `server.py`
2. Look for where `GateKeeperAgent` is instantiated and called

**What to find**:

```python
# Current call (somewhere in upload workflow)
result = gatekeeper_agent.validate_document(
    file_path=file_path,
    filename=filename,
    file_type=file_type
)
```

**What to add**:

```python
# Need to create progress callback
from progress_streamer import ProgressStreamer

# Get session info
session_id = get_session_id_from_request()  # or similar
user_id = g.user.get('user_id', 'unknown')  # from auth context
task_id = str(uuid.uuid4())  # generate task ID

# Create progress callback
def stream_progress(progress_data):
    """Stream progress updates to UI"""
    try:
        streamer = ProgressStreamer()
        streamer.send_progress(session_id, progress_data)
    except Exception as e:
        logger.error(f"Error streaming progress: {e}")

# Updated call with all parameters
result = gatekeeper_agent.validate_document(
    file_path=file_path,
    filename=filename,
    file_type=file_type,
    session_id=session_id,
    user_id=user_id,
    task_id=task_id,
    progress_callback=stream_progress,
    db_connection=db_conn
)
```

## Step 4: UI Consent Dialog

**File**: `earningsai-ui/webapp/controller/Chat.controller.js`

**Where to add**: In the progress stream handler (where it processes progress messages)

**Code to add**:

### 4.1: Add consent dialog property

```javascript
// In controller properties
_consentDialog: null,
```

### 4.2: Handle consent required message

```javascript
// In progress message handler (existing function that processes SSE messages)
_handleProgressMessage: function(progressData) {
    // ... existing code ...

    // NEW: Handle consent required
    if (progressData.type === "user_consent_required") {
        this._showConsentDialog(progressData);
        return;
    }

    // NEW: Handle consent received
    if (progressData.type === "user_consent_received") {
        if (this._consentDialog) {
            this._consentDialog.close();
            this._consentDialog = null;
        }
        // Show success message
        sap.m.MessageToast.show("Processing with your selected option...");
        return;
    }

    // NEW: Handle consent timeout
    if (progressData.type === "user_consent_timeout") {
        if (this._consentDialog) {
            this._consentDialog.close();
            this._consentDialog = null;
        }
        sap.m.MessageBox.error(progressData.message || "Consent request timed out");
        return;
    }

    // ... rest of existing code ...
}
```

### 4.3: Create consent dialog

```javascript
_showConsentDialog: function(consentData) {
    var that = this;

    // Close existing dialog if any
    if (this._consentDialog) {
        this._consentDialog.close();
    }

    // Create copyright info display
    var copyrightInfo = new sap.m.VBox({
        items: [
            new sap.m.Label({
                text: "Copyright Holder:",
                design: "Bold"
            }),
            new sap.m.Text({
                text: consentData.copyright_info.holder || "Unknown"
            }),
            new sap.m.Label({
                text: "License:",
                design: "Bold"
            }).addStyleClass("sapUiTinyMarginTop"),
            new sap.m.Text({
                text: consentData.copyright_info.license || "Unknown"
            })
        ]
    }).addStyleClass("sapUiSmallMarginTop sapUiSmallMarginBottom");

    // Create option buttons
    var optionButtons = consentData.options.map(function(option) {
        var buttonType = option.recommended ? "Emphasized" : "Default";
        var icon = "";

        if (option.value === "local_processing") {
            icon = "sap-icon://locked";
        } else if (option.value === "approve_anyway") {
            icon = "sap-icon://accept";
        } else if (option.value === "reject") {
            icon = "sap-icon://decline";
        }

        return new sap.m.Button({
            text: option.label,
            icon: icon,
            type: buttonType,
            width: "100%",
            press: function() {
                that._submitConsent(consentData.consent_id, option.value);
            }
        }).addStyleClass("sapUiTinyMarginTop");
    });

    // Create dialog
    this._consentDialog = new sap.m.Dialog({
        title: "Copyright Detected - User Decision Required",
        type: "Message",
        content: [
            new sap.m.VBox({
                items: [
                    new sap.m.MessageStrip({
                        text: consentData.message,
                        type: "Warning",
                        showIcon: true
                    }),
                    copyrightInfo,
                    new sap.m.Label({
                        text: "How would you like to proceed?",
                        design: "Bold"
                    }),
                    new sap.m.VBox({
                        items: optionButtons
                    }).addStyleClass("sapUiSmallMarginTop")
                ]
            }).addStyleClass("sapUiContentPadding")
        ],
        contentWidth: "400px",
        escapeHandler: function(oPromise) {
            // Prevent closing with ESC - user must make a choice
            oPromise.reject();
        }
    });

    this._consentDialog.open();
},

_submitConsent: function(consentId, userChoice) {
    var that = this;

    // Show processing message
    sap.m.MessageToast.show("Submitting your choice...");

    // Submit to backend
    fetch("/api/consent/respond", {
        method: "POST",
        headers: {
            "Content-Type": "application/json"
        },
        body: JSON.stringify({
            consent_id: consentId,
            user_choice: userChoice,
            user_reason: ""
        })
    })
    .then(function(response) {
        return response.json();
    })
    .then(function(data) {
        if (data.success) {
            sap.m.MessageToast.show("Choice recorded. Processing...");
            // Dialog will be closed by consent_received message
        } else {
            sap.m.MessageBox.error("Failed to record your choice: " + (data.error || "Unknown error"));
            if (that._consentDialog) {
                that._consentDialog.close();
                that._consentDialog = null;
            }
        }
    })
    .catch(function(error) {
        sap.m.MessageBox.error("Error submitting consent: " + error.message);
        if (that._consentDialog) {
            that._consentDialog.close();
            that._consentDialog = null;
        }
    });
}
```

## Step 5: Version Update

**File**: `earningsai-backend/version.txt`

Update to: `1.0.79`

## Step 6: Testing Checklist

### Backend Testing

- [ ] API endpoint responds correctly to POST requests
- [ ] Consent manager records responses in database
- [ ] GateKeeper receives new parameters correctly
- [ ] Progress callback streams messages

### UI Testing

- [ ] Consent dialog appears when copyright detected
- [ ] All three options (Local AI, Proceed, Reject) work
- [ ] Dialog closes after submission
- [ ] Success/error messages appear appropriately

### End-to-End Testing

- [ ] Upload document with SAP copyright
- [ ] Verify dialog appears with copyright info
- [ ] Select "Use Local AI" option
- [ ] Verify Local AI agent is triggered
- [ ] Verify consent recorded in USER_CONSENTS table

### Timeout Testing

- [ ] Upload document, wait 5 minutes without responding
- [ ] Verify timeout message appears
- [ ] Verify document rejected automatically

## Deployment

1. Commit changes
2. Update version to 1.0.79
3. Build MTA
4. Deploy to BTP
5. Test in production

## Rollback Plan

If issues occur:

1. Revert GateKeeper changes (remove new parameters)
2. Remove API endpoint
3. Remove UI dialog code
4. Redeploy previous version

## Success Criteria

- ✅ User receives interactive prompt when copyright detected
- ✅ User can choose between 3 options
- ✅ Local AI option routes to Local AI agent
- ✅ Approve option continues normal processing
- ✅ Reject option cancels processing
- ✅ Timeout automatically rejects after 5 minutes
- ✅ All decisions auditable in database

## Notes

- The implementation maintains backward compatibility
- If parameters are missing, agent falls back to old behavior
- UI gracefully handles missing consent messages
- Database table already exists from consent_manager implementation
