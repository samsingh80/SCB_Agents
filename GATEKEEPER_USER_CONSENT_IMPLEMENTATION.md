# GateKeeper User Consent Interactive Flow Implementation

## Overview

Implementing an autonomous, interactive consent flow where the GateKeeper agent proactively asks users for input when copyright is detected, then waits for and processes their response.

## Current vs Desired Behavior

### Current (Passive)

```
1. GateKeeper detects copyright
2. Returns validation result with user_options
3. Waits for backend to handle user interaction
4. ❌ Not truly agentic - relies on external orchestration
```

### Desired (Interactive/Agentic)

```
1. GateKeeper detects copyright
2. ✅ Agent itself creates consent request in DB
3. ✅ Agent sends interactive prompt to user via progress stream
4. ✅ Agent waits for user response (polling consent table)
5. ✅ Agent processes user choice and proceeds
6. Agent continues with appropriate workflow
```

## Architecture

### Components

1. **GateKeeper Agent** (`gatekeeper_agent.py`)

   - Creates consent requests
   - Sends interactive prompts
   - Waits for user responses
   - Processes user decisions

2. **Consent Manager** (`consent_manager.py`)

   - Already exists - manages consent database
   - Modified to support real-time polling

3. **Progress Streamer** (`progress_streamer.py`)

   - Stream interactive prompts to UI
   - New message type: `user_consent_required`

4. **UI Chat Controller** (`Chat.controller.js`)

   - Display consent dialog
   - Capture user choice
   - Submit response to backend

5. **Backend API** (`server.py`)
   - New endpoint: `/api/consent/respond`
   - Records user response in consent table

## Implementation Steps

### Phase 1: Interactive GateKeeper Agent

- Modify `validate_document` to create consent requests
- Add consent waiting logic with timeout
- Stream interactive prompts to UI

### Phase 2: UI Consent Dialog

- Add consent dialog component
- Display copyright information
- Capture user choice (local AI vs proceed vs reject)

### Phase 3: Response Endpoint

- Create `/api/consent/respond` endpoint
- Update consent table with user choice
- Trigger workflow continuation

### Phase 4: Workflow Integration

- Update document upload flow
- Handle consent responses
- Route to appropriate agent (Local AI or normal flow)

## Database Schema (Already Exists)

```sql
TABLE "USER_CONSENTS" (
    "CONSENT_ID" NVARCHAR(36) PRIMARY KEY,
    "TASK_ID" NVARCHAR(36),
    "SESSION_ID" NVARCHAR(50),
    "USER_ID" NVARCHAR(100),
    "FILENAME" NVARCHAR(255),
    "COPYRIGHT_INFO" NCLOB,
    "VALIDATION_RESULT" NCLOB,
    "CONSENT_STATUS" NVARCHAR(20), -- 'pending', 'approved', 'approved_local', 'rejected'
    "USER_CHOICE" NVARCHAR(50),
    "USER_REASON" NVARCHAR(500),
    "CREATED_AT" TIMESTAMP,
    "RESPONDED_AT" TIMESTAMP,
    "EXPIRES_AT" TIMESTAMP
)
```

## Progress Stream Message Format

```json
{
  "type": "user_consent_required",
  "stage": "gatekeeper",
  "status": "waiting_for_user",
  "consent_id": "uuid-here",
  "message": "Copyright detected. How would you like to proceed?",
  "copyright_info": {
    "holder": "SAP SE",
    "license": "All Rights Reserved"
  },
  "options": [
    {
      "value": "local_processing",
      "label": "Use Local AI (Ollama)",
      "description": "Process with on-premise models (copyright-safe)",
      "recommended": true
    },
    {
      "value": "approve_anyway",
      "label": "Proceed Anyway",
      "description": "I have rights to use this content"
    },
    {
      "value": "reject",
      "label": "Cancel",
      "description": "Do not process this document"
    }
  ],
  "timeout_seconds": 300
}
```

## API Endpoints

### New: POST `/api/consent/respond`

```json
Request:
{
  "consent_id": "uuid",
  "user_choice": "local_processing",
  "user_reason": "Optional reason",
  "user_id": "session_user_id"
}

Response:
{
  "success": true,
  "message": "Response recorded"
}
```

## Benefits

1. **Truly Agentic**: GateKeeper acts autonomously, making decisions and interacting with users
2. **User-Centric**: Clear, interactive prompts with multiple options
3. **Copyright-Safe**: Offers local AI processing as safe alternative
4. **Auditable**: All consent decisions tracked in database
5. **Non-Blocking**: Uses polling instead of blocking workflow
6. **Timeout Handling**: Graceful handling of non-responsive users

## Success Criteria

- [ ] GateKeeper creates consent requests automatically
- [ ] Interactive prompts streamed to UI in real-time
- [ ] UI displays consent dialog with options
- [ ] User can select option and submit
- [ ] Backend records response and notifies GateKeeper
- [ ] GateKeeper processes response and continues workflow
- [ ] Local AI agent triggered for `local_processing` choice
- [ ] All decisions auditable in consent table
- [ ] Timeout handling (5 minutes default)

## Timeline

- **Phase 1** (30 min): Interactive GateKeeper Agent
- **Phase 2** (45 min): UI Consent Dialog
- **Phase 3** (20 min): Response Endpoint
- **Phase 4** (25 min): Workflow Integration
- **Testing** (20 min): End-to-end testing

**Total**: ~2.5 hours
