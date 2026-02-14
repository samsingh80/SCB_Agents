# GateKeeper Agent - Implementation Plan

**Agent Name**: GateKeeper Agent (formerly Dublin Core Validation Agent)
**Status**: Implementation Ready
**Date**: January 10, 2026
**Priority**: Build First (Ollama agents wait)

---

## User Decisions - Finalized ✅

1. **Validation Strictness**: PERMISSIVE - Approve unless clearly copyrighted
2. **NEEDS_REVIEW Handling**: PROMPT USER - Let user decide
3. **User Override**: YES - Allow manual override with reason
4. **Pattern Detection**: GENERIC - Not restricted to SCB, any pattern
5. **Error Handling**: INFORM USER - Let user decide to proceed
6. **Performance Cache**: 24 hours by file hash (recommended)
7. **Existing Documents**: NO - Don't re-validate historical
8. **Build Priority**: GateKeeper Agent FIRST, Ollama later

---

## Architecture

### Current System

```
Document Processing Agent (existing)
```

### Target System After Implementation

```
Document Processing Agent ←→ GateKeeper Agent (new)
```

### Future System (After Ollama)

```
Document Processing Agent ←→ GateKeeper Agent ←→ Ollama Embedding Agents
```

---

## Implementation Steps

### Phase 1: Core GateKeeper Agent (Day 1)

**Goal**: Standalone A2A agent with validation capabilities

**Files to Create**:

1. `earningsai-backend/agents/gatekeeper/`

   - `__init__.py`
   - `gatekeeper_agent.py` - Main agent logic
   - `decision_engine.py` - Validation & routing decisions
   - `pattern_detector.py` - Generic pattern detection
   - `agent_card.json` - A2A capabilities

2. `earningsai-backend/agents/gatekeeper/server.py`
   - Flask A2A server

**Logic Updates**:

- **Permissive Mode**: Default to APPROVED unless clear copyright
- **Prompt User on NEEDS_REVIEW**: Return decision for user confirmation
- **User Override**: Accept override_decision parameter
- **Generic Pattern Detection**: Configurable patterns (not just SCB)

### Phase 2: Integration Testing (Day 1)

**Goal**: Ensure GateKeeper works with existing Document Processing Agent

**Tests**:

1. Unit tests for decision logic
2. Integration with Dublin Core modules
3. A2A protocol compliance
4. User prompt scenarios
5. Override functionality

### Phase 3: Supervisor Integration (Day 2)

**Goal**: Enable Supervisor to call GateKeeper and handle user prompts

**Updates**:

1. `supervisor_agent.py` - Add GateKeeper discovery & calling
2. Handle NEEDS_REVIEW with user prompt
3. Support override decisions
4. Workflow orchestration

### Phase 4: Validation & Testing (Day 2)

**Goal**: Ensure all existing functionalities remain intact

**Validation**:

1. Document upload workflow still works
2. Embedding generation still works
3. Chat queries still work
4. UI interactions still work
5. GateKeeper decisions are logged

---

## Agent Card - GateKeeper Agent

```json
{
  "agentCard": {
    "id": "gatekeeper-agent",
    "version": "1.0.0",
    "name": "GateKeeper Agent",
    "description": "Validates document metadata, checks copyright compliance, and routes to appropriate processing paths. Supports user prompts and manual overrides. Designed for extensibility with configurable pattern detection.",
    "provider": "SCB EarningsAI",
    "capabilities": [
      {
        "name": "validate_document",
        "description": "Complete validation workflow with user prompt support for uncertain cases"
      },
      {
        "name": "check_copyright",
        "description": "Quick copyright check"
      },
      {
        "name": "override_decision",
        "description": "Allow user to override agent decision with reason"
      }
    ],
    "endpoint": "/agents/gatekeeper/a2a"
  }
}
```

---

## Configuration - Permissive Mode

```json
{
  "gatekeeper": {
    "mode": "permissive",
    "prompt_user_on_needs_review": true,
    "allow_user_override": true,
    "cache_ttl_hours": 24,
    "pattern_detection": {
      "enabled": true,
      "patterns": {
        "internal_markers": ["internal", "confidential", "restricted"],
        "copyright_indicators": ["©", "copyright", "all rights reserved"],
        "open_source": ["public domain", "cc by", "mit license", "apache"]
      }
    }
  }
}
```

---

## Decision Logic - Permissive Mode

```python
def make_validation_decision_permissive(copyright_info: dict, metadata: dict) -> dict:
    """
    Permissive mode: Approve unless clearly copyrighted

    Rules:
    1. Public Domain / Open Source → APPROVED
    2. No copyright detected → APPROVED
    3. Clear third-party copyright → NEEDS_REVIEW (prompt user)
    4. Uncertain → NEEDS_REVIEW (prompt user)
    """

    copyright_status = copyright_info.get('copyright_status', 'Unknown')

    # Rule 1: Public Domain / Open Source
    if copyright_status in ['Public Domain', 'Open Source']:
        return {
            'validation_result': 'APPROVED',
            'reasoning': f'{copyright_status} - safe for processing',
            'requires_user_prompt': False
        }

    # Rule 2: No copyright detected
    if copyright_status == 'Unknown' or not copyright_info.get('copyright_holder'):
        return {
            'validation_result': 'APPROVED',
            'reasoning': 'No copyright detected - proceeding with permissive mode',
            'requires_user_prompt': False
        }

    # Rule 3: Clear third-party copyright
    if copyright_status == 'Copyright':
        return {
            'validation_result': 'NEEDS_REVIEW',
            'reasoning': f'Third-party copyright detected: {copyright_info.get("copyright_holder")}',
            'requires_user_prompt': True,
            'user_options': ['approve_anyway', 'reject', 'local_processing']
        }

    # Default: Needs review
    return {
        'validation_result': 'NEEDS_REVIEW',
        'reasoning': 'Uncertain status - user decision required',
        'requires_user_prompt': True,
        'user_options': ['approve', 'reject']
    }
```

---

## User Prompt Flow

```
1. GateKeeper returns NEEDS_REVIEW
      ↓
2. Supervisor receives result with requires_user_prompt=true
      ↓
3. Supervisor returns to UI with user_options
      ↓
4. UI displays prompt: "Copyright detected. Proceed? [Approve] [Reject] [Use Local]"
      ↓
5. User selects option
      ↓
6. UI sends override to GateKeeper
      ↓
7. GateKeeper logs override and processes with user decision
```

---

## File Structure

```
earningsai-backend/agents/gatekeeper/
├── __init__.py
├── gatekeeper_agent.py           # Main agent logic
├── decision_engine.py             # Permissive validation logic
├── pattern_detector.py            # Generic pattern detection
├── user_prompt_handler.py         # User interaction handling
├── override_manager.py            # Override tracking & logging
├── agent_card.json                # A2A capabilities
├── config.json                    # Configuration
└── tests/
    ├── test_permissive_mode.py
    ├── test_user_prompts.py
    ├── test_overrides.py
    └── test_pattern_detection.py
```

---

## Success Criteria

### Functional

- [x] GateKeeper agent created as separate A2A service
- [ ] Permissive mode validation works correctly
- [ ] User prompts triggered on NEEDS_REVIEW
- [ ] User overrides logged and respected
- [ ] Generic pattern detection (not just SCB)
- [ ] Integration with existing Document Processing Agent
- [ ] All existing functionalities intact

### Non-Functional

- [ ] Response time < 2 seconds
- [ ] Clear audit trail for overrides
- [ ] Extensible for future patterns
- [ ] Well-tested (>80% coverage)

---

## Testing Strategy

### Unit Tests

1. Permissive mode logic
2. Pattern detection (generic)
3. User prompt scenarios
4. Override validation

### Integration Tests

1. Document Processing Agent → GateKeeper
2. Supervisor → GateKeeper
3. User prompt flow end-to-end
4. Override flow end-to-end

### Regression Tests

1. Document upload still works
2. Embedding generation still works
3. Chat functionality still works
4. UI interactions still work

---

## Implementation Timeline

**Day 1 Morning** (4 hours):

- Create GateKeeper agent structure
- Implement decision_engine.py (permissive mode)
- Implement pattern_detector.py (generic)
- Create agent_card.json

**Day 1 Afternoon** (4 hours):

- Implement user_prompt_handler.py
- Implement override_manager.py
- Write unit tests
- Test standalone agent

**Day 2 Morning** (4 hours):

- Integrate with Supervisor
- Implement user prompt flow
- Integration testing

**Day 2 Afternoon** (4 hours):

- End-to-end testing
- Regression testing
- Documentation
- Deployment preparation

---

## Next Steps

1. ✅ Create agent directory structure
2. ✅ Implement core agent files
3. ✅ Write tests
4. ✅ Integrate with existing system
5. ✅ Validate all functionalities
6. ✅ Deploy

**Status**: Ready to start implementation

**Note**: Ollama embedding agents will be built AFTER GateKeeper is complete and validated.
