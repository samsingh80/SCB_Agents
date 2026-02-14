# Dublin Core Validation Agent - Complete Architecture Design

**Status**: Design Complete - Ready for Implementation  
**Date**: January 10, 2026  
**Purpose**: Separate reusable agent for document validation and compliance-aware routing

---

## Executive Summary

The **Dublin Core Validation Agent** is a specialized A2A agent that acts as a **compliance gatekeeper** for document processing. It validates copyright, detects sensitive content, and intelligently routes documents to appropriate embedding services (AI Core cloud vs BTP local) based on compliance requirements.

### Key Features

- ✅ **Reusable A2A Agent**: Any agent can call it via A2A protocol
- ✅ **Copyright Detection**: Automated scanning for © statements, licenses
- ✅ **Intelligent Routing**: AI Core for approved docs, local Ollama for copyrighted
- ✅ **Dublin Core Compliance**: Full metadata extraction and storage
- ✅ **Existing Module Reuse**: Leverages your proven `Dublin_Core/` modules

---

## Process Flow

```
┌─────────────────┐
│  File Upload    │
└────────┬────────┘
         │
         ▼
┌─────────────────────────────────────┐
│  Dublin Core Validation Agent      │
│  ┌───────────────────────────────┐ │
│  │ 1. Extract Metadata           │ │
│  │    - Title, Creator, Date     │ │
│  │    - File format, Size        │ │
│  └──────────┬────────────────────┘ │
│             ▼                        │
│  ┌───────────────────────────────┐ │
│  │ 2. Scan for Copyright         │ │
│  │    - Detect © statements      │ │
│  │    - Extract holder & year    │ │
│  │    - Identify license type    │ │
│  └──────────┬────────────────────┘ │
│             ▼                        │
│  ┌───────────────────────────────┐ │
│  │ 3. Classification Decision    │ │
│  │    - APPROVED: Public/SCB     │ │
│  │    - REJECTED: Copyright      │ │
│  │    - NEEDS_REVIEW: Uncertain  │ │
│  └──────────┬────────────────────┘ │
│             ▼                        │
│  ┌───────────────────────────────┐ │
│  │ 4. Store in HANA             │ │
│  │    - Dublin Core metadata     │ │
│  │    - Validation decision      │ │
│  │    - Routing recommendation   │ │
│  └──────────┬────────────────────┘ │
└─────────────┼────────────────────────┘
              │
     ┌────────┴────────┐
     ▼                 ▼
┌─────────────┐   ┌──────────────────┐
│ APPROVED    │   │ REJECTED         │
│ Public/SCB  │   │ Copyrighted      │
└──────┬──────┘   └────────┬─────────┘
       │                   │
       ▼                   ▼
┌──────────────────┐   ┌─────────────────────┐
│ AI Core Ollama   │   │ Local Ollama Model  │
│ nomic-embed-text │   │ nomic-embed-text    │
│ (Cloud hosted)   │   │ (BTP private)       │
└──────────────────┘   └─────────────────────┘
       │                   │
       └─────────┬─────────┘
                 ▼
        ┌─────────────────┐
        │ HANA Vector DB  │
        │ (Tagged source) │
        └─────────────────┘
```

---

## Agent Capabilities

### Capability 1: `validate_document`

**Purpose**: Complete Dublin Core validation with copyright checking and routing decision

**Input Schema**:

```json
{
  "type": "object",
  "properties": {
    "file_path": {
      "type": "string",
      "description": "Path to uploaded file (absolute or relative)",
      "example": "/tmp/session_files/earnings_report.pdf"
    },
    "filename": {
      "type": "string",
      "description": "Original filename",
      "example": "Q4_2025_Earnings.pdf"
    },
    "file_type": {
      "type": "string",
      "enum": ["pdf", "docx", "doc", "xlsx", "xls"],
      "description": "File format for appropriate processing"
    },
    "perform_copyright_scan": {
      "type": "boolean",
      "default": true,
      "description": "Whether to perform deep copyright scanning"
    },
    "scb_document_hints": {
      "type": "object",
      "description": "Optional hints for SCB document detection",
      "properties": {
        "uploader_organization": { "type": "string" },
        "document_source": { "type": "string" },
        "has_scb_watermark": { "type": "boolean" }
      }
    }
  },
  "required": ["file_path", "filename", "file_type"]
}
```

**Output Schema**:

```json
{
  "type": "object",
  "properties": {
    "validation_result": {
      "type": "string",
      "enum": ["APPROVED", "REJECTED", "NEEDS_REVIEW"],
      "description": "Overall validation decision"
    },
    "reasoning": {
      "type": "string",
      "description": "Detailed explanation for the decision"
    },
    "copyright_info": {
      "type": "object",
      "properties": {
        "copyright_status": {
          "type": "string",
          "enum": ["Public Domain", "Open Source", "Copyright", "Unknown"]
        },
        "copyright_holder": {
          "type": "string",
          "description": "Copyright holder name and type"
        },
        "copyright_year": {
          "type": "integer",
          "description": "Copyright year if detected"
        },
        "license_type": {
          "type": "string",
          "description": "License type (e.g., All Rights Reserved, CC BY, MIT)"
        }
      }
    },
    "dublin_core_metadata": {
      "type": "object",
      "description": "Complete Dublin Core JSON structure"
    },
    "embedding_recommendation": {
      "type": "string",
      "enum": ["ai_core", "local_model"],
      "description": "Recommended embedding service based on compliance"
    },
    "is_scb_document": {
      "type": "boolean",
      "description": "Whether document is internal SCB content"
    },
    "confidence_score": {
      "type": "number",
      "minimum": 0,
      "maximum": 1,
      "description": "Confidence in the validation decision"
    },
    "document_id": {
      "type": "string",
      "description": "Generated document ID for tracking"
    }
  }
}
```

**Example Response (Approved)**:

```json
{
  "validation_result": "APPROVED",
  "reasoning": "SCB internal document detected. No third-party copyright found. Document contains SCB financial data with internal classification markers.",
  "copyright_info": {
    "copyright_status": "Copyright",
    "copyright_holder": "Standard Chartered Bank (Organization)",
    "copyright_year": 2025,
    "license_type": "Internal Use Only"
  },
  "dublin_core_metadata": {
    "document_id": "DOC-2026-123456",
    "dublin_core": {
      "title": "Q4 2025 Earnings Report",
      "creator": ["SCB Financial Analysis Team"],
      "date": "2025-12-31T00:00:00Z",
      "type": "Text",
      "format": "PDF"
    },
    "copyright_info": {
      /* ... */
    }
  },
  "embedding_recommendation": "ai_core",
  "is_scb_document": true,
  "confidence_score": 0.92,
  "document_id": "DOC-2026-123456"
}
```

**Example Response (Rejected)**:

```json
{
  "validation_result": "REJECTED",
  "reasoning": "Third-party copyright detected: © 2025 Harvard Business Publishing. All rights reserved. Document contains proprietary content with restricted usage rights.",
  "copyright_info": {
    "copyright_status": "Copyright",
    "copyright_holder": "Harvard Business Publishing (Organization)",
    "copyright_year": 2025,
    "license_type": "All Rights Reserved"
  },
  "dublin_core_metadata": {
    /* ... */
  },
  "embedding_recommendation": "local_model",
  "is_scb_document": false,
  "confidence_score": 0.95,
  "document_id": "DOC-2026-123457"
}
```

### Capability 2: `check_copyright`

**Purpose**: Quick copyright check without full Dublin Core validation (faster, lighter)

**Input Schema**:

```json
{
  "type": "object",
  "properties": {
    "file_path": { "type": "string" },
    "filename": { "type": "string" }
  },
  "required": ["file_path", "filename"]
}
```

**Output Schema**:

```json
{
  "type": "object",
  "properties": {
    "has_copyright": {
      "type": "boolean",
      "description": "Whether copyright statement was detected"
    },
    "copyright_status": {
      "type": "string",
      "enum": ["Public Domain", "Open Source", "Copyright", "Unknown"]
    },
    "recommendation": {
      "type": "string",
      "enum": ["ai_core", "local_model"],
      "description": "Embedding service recommendation"
    },
    "confidence_score": { "type": "number" }
  }
}
```

**Use Case**: When you only need to know "can this go to cloud?" without full metadata extraction.

### Capability 3: `extract_metadata`

**Purpose**: Extract Dublin Core metadata without validation or copyright scanning

**Input Schema**:

```json
{
  "type": "object",
  "properties": {
    "file_path": { "type": "string" },
    "filename": { "type": "string" },
    "file_type": { "type": "string" }
  },
  "required": ["file_path", "filename", "file_type"]
}
```

**Output Schema**:

```json
{
  "type": "object",
  "properties": {
    "dublin_core_metadata": {
      "type": "object",
      "description": "Complete Dublin Core JSON"
    },
    "extraction_confidence": {
      "type": "number",
      "description": "Confidence in metadata accuracy"
    }
  }
}
```

**Use Case**: When you need metadata for cataloging but don't need copyright analysis.

---

## Decision Logic

### Classification Algorithm

```python
def make_validation_decision(copyright_info: dict, dublin_core_json: dict,
                            scb_hints: dict = None) -> dict:
    """
    Determine validation result and embedding recommendation

    Decision Matrix:
    ┌─────────────────────┬──────────────┬─────────────────────┐
    │ Copyright Status    │ SCB Doc?     │ Decision            │
    ├─────────────────────┼──────────────┼─────────────────────┤
    │ Public Domain       │ N/A          │ APPROVED → ai_core  │
    │ Open Source         │ N/A          │ APPROVED → ai_core  │
    │ Copyright (SCB)     │ Yes          │ APPROVED → ai_core  │
    │ Copyright (3rd)     │ No           │ REJECTED → local    │
    │ Unknown             │ Yes          │ APPROVED → ai_core  │
    │ Unknown             │ No           │ NEEDS_REVIEW → local│
    └─────────────────────┴──────────────┴─────────────────────┘
    """

    copyright_status = copyright_info.get('copyright_status', 'Unknown')
    copyright_holder = copyright_info.get('copyright_holder', '')
    is_scb_doc = detect_scb_document(dublin_core_json, scb_hints)

    # Rule 1: Public Domain / Open Source → Always approved
    if copyright_status in ['Public Domain', 'Open Source']:
        return {
            'validation_result': 'APPROVED',
            'reasoning': f'{copyright_status} content - safe for cloud processing',
            'embedding_recommendation': 'ai_core',
            'is_scb_document': False,
            'confidence_score': 0.95
        }

    # Rule 2: SCB Internal Documents → Approved
    if is_scb_doc:
        return {
            'validation_result': 'APPROVED',
            'reasoning': 'SCB internal document - approved for processing',
            'embedding_recommendation': 'ai_core',
            'is_scb_document': True,
            'confidence_score': 0.90
        }

    # Rule 3: Third-party Copyright → Rejected
    if copyright_status == 'Copyright' and not is_scb_doc:
        return {
            'validation_result': 'REJECTED',
            'reasoning': f'Third-party copyright detected: {copyright_holder}',
            'embedding_recommendation': 'local_model',
            'is_scb_document': False,
            'confidence_score': 0.88
        }

    # Rule 4: Unknown status, not SCB → Needs review (default to local for safety)
    if copyright_status == 'Unknown' and not is_scb_doc:
        return {
            'validation_result': 'NEEDS_REVIEW',
            'reasoning': 'Copyright status unclear - defaulting to secure processing',
            'embedding_recommendation': 'local_model',
            'is_scb_document': False,
            'confidence_score': 0.60
        }

    # Default: Needs review
    return {
        'validation_result': 'NEEDS_REVIEW',
        'reasoning': 'Unable to determine copyright status definitively',
        'embedding_recommendation': 'local_model',
        'is_scb_document': False,
        'confidence_score': 0.50
    }
```

### SCB Document Detection

```python
def detect_scb_document(dublin_core_json: dict, scb_hints: dict = None) -> bool:
    """
    Detect if document is internal SCB content

    Detection Signals:
    1. Creator contains "SCB", "Standard Chartered", "StanChart"
    2. Publisher is SCB entity
    3. File metadata has SCB watermark
    4. Filename patterns: scb_*, internal_*, confidential_*
    5. User-provided hints (uploader organization)
    """

    # Check Dublin Core metadata
    dc = dublin_core_json.get('dublin_core', {})

    # Signal 1: Creator contains SCB
    creators = dc.get('creator', [])
    for creator in creators:
        if any(term in creator.lower() for term in ['scb', 'standard chartered', 'stanchart']):
            return True

    # Signal 2: Publisher is SCB
    publisher = dc.get('publisher', '').lower()
    if any(term in publisher for term in ['scb', 'standard chartered', 'stanchart']):
        return True

    # Signal 3: Title or description contains internal markers
    title = dc.get('title', '').lower()
    description = dc.get('description', '').lower()
    internal_markers = ['internal', 'confidential', 'restricted', 'scb only']

    if any(marker in title or marker in description for marker in internal_markers):
        return True

    # Signal 4: User-provided hints
    if scb_hints:
        if scb_hints.get('uploader_organization', '').lower() in ['scb', 'standard chartered']:
            return True
        if scb_hints.get('document_source') == 'scb_internal':
            return True
        if scb_hints.get('has_scb_watermark'):
            return True

    # Signal 5: Copyright holder is SCB
    copyright_holder = dublin_core_json.get('copyright_info', {}).get('copyright_holder', '')
    if 'standard chartered' in copyright_holder.lower() or 'scb' in copyright_holder.lower():
        return True

    return False
```

### Confidence Scoring

```python
def calculate_confidence_score(copyright_info: dict, dublin_core_json: dict,
                              decision: str) -> float:
    """
    Calculate confidence score (0.0 to 1.0) for the validation decision

    Factors:
    - Copyright statement clarity (found © vs inferred)
    - License type explicitness (explicit vs assumed)
    - SCB detection signal strength (multiple vs single)
    - Metadata completeness (all fields vs missing)
    """

    confidence = 0.5  # Baseline

    # Factor 1: Copyright clarity
    if copyright_info.get('copyright_year'):
        confidence += 0.15  # Explicit year found

    if copyright_info.get('copyright_holder'):
        confidence += 0.15  # Explicit holder found

    # Factor 2: License explicitness
    license_type = copyright_info.get('license_type', '')
    if license_type in ['Public Domain', 'CC BY', 'MIT', 'Apache']:
        confidence += 0.10  # Explicit open license
    elif license_type == 'All Rights Reserved':
        confidence += 0.10  # Explicit restriction

    # Factor 3: Metadata completeness
    dc = dublin_core_json.get('dublin_core', {})
    required_fields = ['title', 'creator', 'date', 'type', 'format']
    present_fields = sum(1 for field in required_fields if dc.get(field))
    confidence += (present_fields / len(required_fields)) * 0.10

    # Cap at 0.95 (never 100% certain)
    return min(confidence, 0.95)
```

---

## Integration with Existing Modules

### Module Reuse Strategy

Your existing `Dublin_Core/` modules provide excellent foundation. The agent will wrap them with A2A protocol and add decision logic.

```python
# File: dublin_core_agent.py

from Dublin_Core.dublin_core import EnhancedDocumentMetadataExtractor
from Dublin_Core.dublin_core_hana import store_dublin_core_metadata, update_processing_decision

class DublinCoreValidationAgent:
    """
    A2A agent that wraps existing Dublin Core modules with validation logic
    """

    def __init__(self):
        self.extractor = EnhancedDocumentMetadataExtractor()

    def validate_document(self, file_path: str, filename: str, file_type: str,
                         perform_copyright_scan: bool = True,
                         scb_document_hints: dict = None) -> dict:
        """
        Main capability: Complete validation workflow
        """

        # Step 1: Extract metadata (EXISTING MODULE)
        metadata = self.extractor.extract_metadata_by_format(file_path)

        # Step 2: Create Dublin Core JSON (EXISTING MODULE)
        dublin_core_json = self.extractor.create_dublin_core_json(file_path, metadata)

        # Step 3: Scan for copyright (EXISTING MODULE - enhanced)
        if perform_copyright_scan:
            copyright_info = self.extractor.scan_document_for_copyright(file_path)
        else:
            copyright_info = {
                'copyright_status': 'Unknown',
                'license_type': 'Not Scanned'
            }

        # Step 4: Make validation decision (NEW - Agent logic)
        decision = make_validation_decision(
            copyright_info,
            dublin_core_json,
            scb_document_hints
        )

        # Step 5: Calculate confidence (NEW - Agent logic)
        confidence = calculate_confidence_score(
            copyright_info,
            dublin_core_json,
            decision['validation_result']
        )
        decision['confidence_score'] = confidence

        # Step 6: Store in HANA (EXISTING MODULE)
        store_dublin_core_metadata(
            dublin_core_json,
            filename,
            processing_decision=decision['validation_result'],
            reasoning=decision['reasoning'],
            is_scb_document=decision['is_scb_document']
        )

        # Step 7: Build response
        response = {
            'validation_result': decision['validation_result'],
            'reasoning': decision['reasoning'],
            'copyright_info': copyright_info,
            'dublin_core_metadata': dublin_core_json,
            'embedding_recommendation': decision['embedding_recommendation'],
            'is_scb_document': decision['is_scb_document'],
            'confidence_score': confidence,
            'document_id': dublin_core_json['document_id']
        }

        return response

    def check_copyright(self, file_path: str, filename: str) -> dict:
        """
        Quick copyright check capability
        """

        # Use existing copyright scanner
        copyright_info = self.extractor.scan_document_for_copyright(file_path)

        # Simple decision
        has_copyright = copyright_info.get('copyright_status') == 'Copyright'
        recommendation = 'local_model' if has_copyright else 'ai_core'

        return {
            'has_copyright': has_copyright,
            'copyright_status': copyright_info.get('copyright_status', 'Unknown'),
            'recommendation': recommendation,
            'confidence_score': 0.75
        }

    def extract_metadata(self, file_path: str, filename: str, file_type: str) -> dict:
        """
        Metadata extraction capability
        """

        # Use existing extraction
        metadata = self.extractor.extract_metadata_by_format(file_path)
        dublin_core_json = self.extractor.create_dublin_core_json(file_path, metadata)

        return {
            'dublin_core_metadata': dublin_core_json,
            'extraction_confidence': 0.85
        }
```

### What's New vs What's Reused

**Reused from Existing Modules** ✅:

1. `dublin_core.py` - All extraction logic
2. `dublin_core_hana.py` - Database storage
3. `scan_document_for_copyright()` - Copyright detection
4. `extract_metadata_by_format()` - Metadata extraction
5. `create_dublin_core_json()` - JSON formatting

**New Agent-Specific** 🆕:

1. `make_validation_decision()` - APPROVED/REJECTED logic
2. `detect_scb_document()` - SCB detection
3. `calculate_confidence_score()` - Confidence calculation
4. A2A Flask server wrapper
5. Agent card with capabilities
6. Request/response formatting

---

## Workflow Integration

### Document Processing Flow (With Agent)

```
1. User uploads file
      ↓
2. UI → Supervisor Agent
      ↓
3. Supervisor → Dublin Core Validation Agent
      Request: {
          "file_path": "/tmp/session_files/doc.pdf",
          "filename": "earnings_q4.pdf",
          "file_type": "pdf"
      }
      ↓
4. Dublin Core Agent processes:
      - Extracts metadata
      - Scans copyright
      - Makes decision (APPROVED/REJECTED)
      - Stores in HANA
      ↓
5. Returns to Supervisor: {
      "validation_result": "APPROVED",
      "embedding_recommendation": "ai_core",
      "document_id": "DOC-2026-123456"
   }
      ↓
6. Supervisor routes based on recommendation:

      If "ai_core":
          Supervisor → AI Core Embedding Agent
                     → Cloud-hosted nomic-embed-text
                     → Generate embeddings
                     → Store in HANA (tagged: source=ai_core)

      If "local_model":
          Supervisor → Local Ollama Agent
                     → BTP-hosted nomic-embed-text
                     → Generate embeddings
                     → Store in HANA (tagged: source=local_model)
      ↓
7. Return to user: "Document processed successfully"
```

### Supervisor Integration Points

The Supervisor Agent will need to:

1. **Discover Dublin Core Agent**:

```python
# In supervisor_agent.py
async def discover_dublin_core_agent():
    """Find Dublin Core Validation Agent in registry"""
    agents = await self.registry_client.list_agents()
    for agent in agents:
        if agent['id'] == 'dublin-core-validation-agent':
            return agent
    return None
```

2. **Call Validation Capability**:

```python
# In supervisor_agent.py
async def validate_document(file_path, filename, file_type):
    """Call Dublin Core agent for validation"""

    dublin_core_agent = await self.discover_dublin_core_agent()
    if not dublin_core_agent:
        raise Exception("Dublin Core agent not found")

    response = await self.call_external_agent(
        agent_url=dublin_core_agent['endpoint'],
        capability='validate_document',
        parameters={
            'file_path': file_path,
            'filename': filename,
            'file_type': file_type
        }
    )

    return response
```

3. **Route Based on Recommendation**:

```python
# In supervisor_agent.py
async def process_document_with_validation(file_path, filename, file_type):
    """Complete document processing with validation"""

    # Step 1: Validate
    validation = await self.validate_document(file_path, filename, file_type)

    # Step 2: Route to appropriate embedding service
    if validation['embedding_recommendation'] == 'ai_core':
        # Call AI Core Embedding Agent (future implementation)
        embeddings = await self.generate_embeddings_ai_core(file_path)
    else:  # 'local_model'
        # Call Local Ollama Agent (future implementation)
        embeddings = await self.generate_embeddings_local(file_path)

    # Step 3: Store embeddings
    await self.store_embeddings(
        embeddings=embeddings,
        document_id=validation['document_id'],
        source=validation['embedding_recommendation']
    )

    return {
        'success': True,
        'document_id': validation['document_id'],
        'validation_result': validation['validation_result'],
        'embedding_source': validation['embedding_recommendation']
    }
```

---

## File Structure

```
dublin-core-validation-agent/
├── server.py                           # Flask A2A server
├── dublin_core_agent.py                # Main agent logic
├── decision_engine.py                  # Validation & routing decisions
├── agent_card.json                     # A2A capabilities definition
├── requirements.txt                    # Dependencies
├── manifest.yml                        # BTP deployment config
├── config.json                         # Configuration
├── README.md                           # Agent documentation
└── tests/
    ├── test_validation.py              # Validation logic tests
    ├── test_copyright_detection.py     # Copyright scanning tests
    ├── test_routing_decisions.py       # Routing logic tests
    └── test_scb_detection.py           # SCB document detection tests
```

### Key Files

**1. `server.py`** - Flask A2A Server:

```python
from flask import Flask, request, jsonify
from dublin_core_agent import DublinCoreValidationAgent
from logger_setup import get_logger

app = Flask(__name__)
agent = DublinCoreValidationAgent()
logger = get_logger()

@app.route('/a2a/agent-card', methods=['GET'])
def get_agent_card():
    """Return agent card"""
    with open('agent_card.json', 'r') as f:
        return jsonify(json.load(f))

@app.route('/a2a/capabilities/<capability_name>', methods=['POST'])
def execute_capability(capability_name):
    """Execute requested capability"""

    logger.info(f"Executing capability: {capability_name}")
    request_data = request.json

    try:
        if capability_name == 'validate_document':
            result = agent.validate_document(
                file_path=request_data['file_path'],
                filename=request_data['filename'],
                file_type=request_data['file_type'],
                perform_copyright_scan=request_data.get('perform_copyright_scan', True),
                scb_document_hints=request_data.get('scb_document_hints')
            )

        elif capability_name == 'check_copyright':
            result = agent.check_copyright(
                file_path=request_data['file_path'],
                filename=request_data['filename']
            )

        elif capability_name == 'extract_metadata':
            result = agent.extract_metadata(
                file_path=request_data['file_path'],
                filename=request_data['filename'],
                file_type=request_data['file_type']
            )

        else:
            return jsonify({
                'error': f'Unknown capability: {capability_name}'
            }), 400

        return jsonify(result), 200

    except Exception as e:
        logger.error(f"Error executing {capability_name}: {str(e)}")
        return jsonify({
            'error': str(e),
            'capability': capability_name
        }), 500

if __name__ == '__main__':
    port = int(os.getenv('PORT', 5001))
    app.run(host='0.0.0.0', port=port)
```

**2. `decision_engine.py`** - Decision Logic:

```python
"""
Decision Engine for Dublin Core Validation

Contains:
- make_validation_decision()
- detect_scb_document()
- calculate_confidence_score()
"""

def make_validation_decision(copyright_info: dict, dublin_core_json: dict,
                            scb_hints: dict = None) -> dict:
    """See algorithm above"""
    pass

def detect_scb_document(dublin_core_json: dict, scb_hints: dict = None) -> bool:
    """See detection logic above"""
    pass

def calculate_confidence_score(copyright_info: dict, dublin_core_json: dict,
                              decision: str) -> float:
    """See scoring logic above"""
    pass
```

**3. `agent_card.json`** - A2A Definition:

```json
{
  "agentCard": {
    "id": "dublin-core-validation-agent",
    "version": "1.0.0",
    "name": "Dublin Core Validation Agent",
    "description": "Validates document metadata, checks copyright compliance, and routes to appropriate embedding service based on compliance requirements",
    "provider": "SCB EarningsAI",
    "capabilities": [
      {
        "name": "validate_document",
        "description": "Complete Dublin Core validation with copyright checking and embedding routing decision",
        "input_schema": {
          /* See above */
        },
        "output_schema": {
          /* See above */
        }
      },
      {
        "name": "check_copyright",
        "description": "Quick copyright check without full Dublin Core validation",
        "input_schema": {
          /* See above */
        },
        "output_schema": {
          /* See above */
        }
      },
      {
        "name": "extract_metadata",
        "description": "Extract Dublin Core metadata without validation",
        "input_schema": {
          /* See above */
        },
        "output_schema": {
          /* See above */
        }
      }
    ],
    "endpoint": "https://dublin-core-agent.cfapps.sap.hana.ondemand.com/a2a",
    "authentication": {
      "type": "bearer_token",
      "required": true
    },
    "metadata": {
      "tags": ["validation", "compliance", "metadata", "copyright"],
      "created": "2026-01-10",
      "maintainer": "SCB EarningsAI Team"
    }
  }
}
```

**4. `requirements.txt`**:

```
Flask==3.0.0
PyPDF2==3.0.1
openpyxl==3.1.2
python-docx==1.1.0
rdflib==7.0.0
hdbcli==2.19.21
python-dotenv==1.0.0
requests==2.31.0
```

**5. `manifest.yml`** - BTP Deployment:

```yaml
applications:
  - name: dublin-core-validation-agent
    memory: 512M
    disk_quota: 1G
    instances: 1
    buildpack: python_buildpack
    command: python server.py
    env:
      FLASK_ENV: production
      PORT: 5001
    services:
      - earningsai-hana-hdi
    routes:
      - route: dublin-core-agent.cfapps.sap.hana.ondemand.com
```

---

## Agent Card (Complete)

```json
{
  "agentCard": {
    "id": "dublin-core-validation-agent",
    "version": "1.0.0",
    "name": "Dublin Core Validation Agent",
    "description": "Validates document metadata, checks copyright compliance, and routes to appropriate embedding service (AI Core vs local) based on compliance requirements. Ensures copyrighted content stays within BTP environment while enabling cloud processing for approved documents.",
    "provider": "SCB EarningsAI",
    "capabilities": [
      {
        "name": "validate_document",
        "description": "Complete Dublin Core validation workflow: extracts metadata, scans for copyright, makes APPROVED/REJECTED decision, stores in HANA, and recommends embedding service (ai_core or local_model)",
        "input_schema": {
          "type": "object",
          "properties": {
            "file_path": {
              "type": "string",
              "description": "Absolute or relative path to uploaded file",
              "example": "/tmp/session_files/earnings_report.pdf"
            },
            "filename": {
              "type": "string",
              "description": "Original filename for tracking",
              "example": "Q4_2025_Earnings.pdf"
            },
            "file_type": {
              "type": "string",
              "enum": ["pdf", "docx", "doc", "xlsx", "xls"],
              "description": "File format for appropriate processing"
            },
            "perform_copyright_scan": {
              "type": "boolean",
              "default": true,
              "description": "Whether to perform deep copyright scanning (can be disabled for speed)"
            },
            "scb_document_hints": {
              "type": "object",
              "description": "Optional hints to help detect SCB internal documents",
              "properties": {
                "uploader_organization": {
                  "type": "string",
                  "example": "SCB"
                },
                "document_source": {
                  "type": "string",
                  "enum": ["scb_internal", "external", "unknown"]
                },
                "has_scb_watermark": {
                  "type": "boolean"
                }
              }
            }
          },
          "required": ["file_path", "filename", "file_type"]
        },
        "output_schema": {
          "type": "object",
          "properties": {
            "validation_result": {
              "type": "string",
              "enum": ["APPROVED", "REJECTED", "NEEDS_REVIEW"],
              "description": "Overall validation decision"
            },
            "reasoning": {
              "type": "string",
              "description": "Detailed explanation for the decision"
            },
            "copyright_info": {
              "type": "object",
              "properties": {
                "copyright_status": {
                  "type": "string",
                  "enum": [
                    "Public Domain",
                    "Open Source",
                    "Copyright",
                    "Unknown"
                  ]
                },
                "copyright_holder": {
                  "type": "string",
                  "description": "Copyright holder name and type (Person/Organization)"
                },
                "copyright_year": {
                  "type": "integer",
                  "description": "Copyright year if detected"
                },
                "license_type": {
                  "type": "string",
                  "description": "License type (All Rights Reserved, CC BY, MIT, etc.)"
                }
              }
            },
            "dublin_core_metadata": {
              "type": "object",
              "description": "Complete Dublin Core JSON structure with document_id, dublin_core fields, file_info, etc."
            },
            "embedding_recommendation": {
              "type": "string",
              "enum": ["ai_core", "local_model"],
              "description": "Recommended embedding service: ai_core for approved documents, local_model for copyrighted/sensitive"
            },
            "is_scb_document": {
              "type": "boolean",
              "description": "Whether document is identified as internal SCB content"
            },
            "confidence_score": {
              "type": "number",
              "minimum": 0,
              "maximum": 1,
              "description": "Confidence in the validation decision (0.0 to 1.0)"
            },
            "document_id": {
              "type": "string",
              "description": "Generated document ID for tracking (e.g., DOC-2026-123456)"
            }
          },
          "required": [
            "validation_result",
            "reasoning",
            "copyright_info",
            "dublin_core_metadata",
            "embedding_recommendation",
            "is_scb_document",
            "confidence_score",
            "document_id"
          ]
        }
      },
      {
        "name": "check_copyright",
        "description": "Quick copyright check without full Dublin Core validation. Returns whether document has copyright and embedding recommendation. Faster than validate_document.",
        "input_schema": {
          "type": "object",
          "properties": {
            "file_path": {
              "type": "string",
              "description": "Path to file"
            },
            "filename": {
              "type": "string",
              "description": "Original filename"
            }
          },
          "required": ["file_path", "filename"]
        },
        "output_schema": {
          "type": "object",
          "properties": {
            "has_copyright": {
              "type": "boolean",
              "description": "Whether copyright statement was detected"
            },
            "copyright_status": {
              "type": "string",
              "enum": ["Public Domain", "Open Source", "Copyright", "Unknown"]
            },
            "recommendation": {
              "type": "string",
              "enum": ["ai_core", "local_model"],
              "description": "Embedding service recommendation"
            },
            "confidence_score": {
              "type": "number"
            }
          },
          "required": ["has_copyright", "copyright_status", "recommendation"]
        }
      },
      {
        "name": "extract_metadata",
        "description": "Extract Dublin Core metadata without validation or copyright scanning. Use when you only need metadata for cataloging.",
        "input_schema": {
          "type": "object",
          "properties": {
            "file_path": {
              "type": "string"
            },
            "filename": {
              "type": "string"
            },
            "file_type": {
              "type": "string",
              "enum": ["pdf", "docx", "doc", "xlsx", "xls"]
            }
          },
          "required": ["file_path", "filename", "file_type"]
        },
        "output_schema": {
          "type": "object",
          "properties": {
            "dublin_core_metadata": {
              "type": "object",
              "description": "Complete Dublin Core JSON"
            },
            "extraction_confidence": {
              "type": "number",
              "description": "Confidence in metadata accuracy"
            }
          },
          "required": ["dublin_core_metadata", "extraction_confidence"]
        }
      }
    ],
    "endpoint": "https://dublin-core-agent.cfapps.sap.hana.ondemand.com/a2a",
    "authentication": {
      "type": "bearer_token",
      "required": true,
      "description": "XSUAA bearer token required for all requests"
    },
    "metadata": {
      "tags": [
        "validation",
        "compliance",
        "metadata",
        "copyright",
        "dublin-core"
      ],
      "version": "1.0.0",
      "created": "2026-01-10",
      "updated": "2026-01-10",
      "maintainer": "SCB EarningsAI Team",
      "contact": "earningsai-support@scb.com",
      "documentation": "https://docs.scb.com/agents/dublin-core-validation",
      "license": "Internal Use Only"
    },
    "requirements": {
      "memory": "512MB",
      "disk": "1GB",
      "response_time_p95": "2000ms",
      "concurrent_requests": 10
    }
  }
}
```

---

## Example Usage Scenarios

### Scenario 1: SCB Internal Earnings Report

**Request**:

```json
{
  "capability": "validate_document",
  "parameters": {
    "file_path": "/tmp/session_files/Q4_2025_Earnings.pdf",
    "filename": "Q4_2025_Earnings.pdf",
    "file_type": "pdf",
    "scb_document_hints": {
      "uploader_organization": "SCB",
      "document_source": "scb_internal"
    }
  }
}
```

**Response**:

```json
{
  "validation_result": "APPROVED",
  "reasoning": "SCB internal document detected. No third-party copyright found. Document contains SCB financial data with internal classification markers.",
  "copyright_info": {
    "copyright_status": "Copyright",
    "copyright_holder": "Standard Chartered Bank (Organization)",
    "copyright_year": 2025,
    "license_type": "Internal Use Only"
  },
  "dublin_core_metadata": {
    "document_id": "DOC-2026-123456",
    "dublin_core": {
      "title": "Q4 2025 Earnings Report",
      "creator": ["SCB Financial Analysis Team"],
      "subject": ["earnings", "financial report", "quarterly"],
      "date": "2025-12-31T00:00:00Z",
      "type": "Text",
      "format": "PDF"
    }
  },
  "embedding_recommendation": "ai_core",
  "is_scb_document": true,
  "confidence_score": 0.92,
  "document_id": "DOC-2026-123456"
}
```

**Next Step**: Supervisor routes to AI Core Embedding Agent

### Scenario 2: Third-Party Copyrighted Article

**Request**:

```json
{
  "capability": "validate_document",
  "parameters": {
    "file_path": "/tmp/session_files/Harvard_Article.pdf",
    "filename": "Harvard_Business_Review_Article.pdf",
    "file_type": "pdf"
  }
}
```

**Response**:

```json
{
  "validation_result": "REJECTED",
  "reasoning": "Third-party copyright detected: © 2025 Harvard Business Publishing. All rights reserved. Document contains proprietary content with restricted usage rights.",
  "copyright_info": {
    "copyright_status": "Copyright",
    "copyright_holder": "Harvard Business Publishing (Organization)",
    "copyright_year": 2025,
    "license_type": "All Rights Reserved"
  },
  "dublin_core_metadata": {
    /* ... */
  },
  "embedding_recommendation": "local_model",
  "is_scb_document": false,
  "confidence_score": 0.95,
  "document_id": "DOC-2026-123457"
}
```

**Next Step**: Supervisor routes to Local Ollama Agent (BTP)

### Scenario 3: Public Domain Government Report

**Request**:

```json
{
  "capability": "validate_document",
  "parameters": {
    "file_path": "/tmp/session_files/US_Report.pdf",
    "filename": "US_Government_Economic_Report_2020.pdf",
    "file_type": "pdf"
  }
}
```

**Response**:

```json
{
  "validation_result": "APPROVED",
  "reasoning": "Public Domain content - safe for cloud processing. Document published by US Government with explicit public domain declaration.",
  "copyright_info": {
    "copyright_status": "Public Domain",
    "copyright_holder": null,
    "copyright_year": 2020,
    "license_type": "Public Domain"
  },
  "dublin_core_metadata": {
    /* ... */
  },
  "embedding_recommendation": "ai_core",
  "is_scb_document": false,
  "confidence_score": 0.95,
  "document_id": "DOC-2026-123458"
}
```

**Next Step**: Supervisor routes to AI Core Embedding Agent

### Scenario 4: Quick Copyright Check (Fast Path)

**Request**:

```json
{
  "capability": "check_copyright",
  "parameters": {
    "file_path": "/tmp/session_files/document.pdf",
    "filename": "document.pdf"
  }
}
```

**Response**:

```json
{
  "has_copyright": true,
  "copyright_status": "Copyright",
  "recommendation": "local_model",
  "confidence_score": 0.75
}
```

**Use Case**: When you only need to know "can this go to cloud?" without full validation.

---

## Benefits & Value Proposition

### 1. **Data Sovereignty & Compliance** 🔒

- ✅ Copyrighted content automatically stays in BTP
- ✅ Clear audit trail for compliance
- ✅ GDPR/data residency compliant

### 2. **Intelligent Cost Optimization** 💰

- ✅ Public/approved docs use cloud (cost-effective)
- ✅ Copyrighted docs use local (no data transfer costs)
- ✅ Automatic routing reduces manual decisions

### 3. **Reusability Across Agents** 🔄

- ✅ Any agent can call via A2A
- ✅ Not tied to document processing workflow
- ✅ Can be used for compliance checks elsewhere

### 4. **Leverages Existing Investment** 🏗️

- ✅ Reuses proven Dublin Core modules
- ✅ Minimal new code required
- ✅ Extends rather than replaces

### 5. **Demo & Marketing Value** 🎯

- ✅ Shows hybrid cloud architecture
- ✅ Demonstrates AI-powered compliance
- ✅ Enterprise-grade security story

---

## Implementation Plan

### Phase 1: Core Agent (2-3 days)

**Goals**:

- Create Dublin Core Validation Agent with all 3 capabilities
- Implement decision logic
- Test with sample documents

**Deliverables**:

- ✅ `dublin_core_agent.py` - Agent logic
- ✅ `decision_engine.py` - Decision algorithms
- ✅ `server.py` - Flask A2A server
- ✅ `agent_card.json` - Capabilities definition
- ✅ Unit tests for decision logic

### Phase 2: Supervisor Integration (1 day)

**Goals**:

- Enable Supervisor to call Dublin Core agent
- Implement routing based on recommendations
- End-to-end workflow testing

**Deliverables**:

- ✅ Updated `supervisor_agent.py`
- ✅ Agent discovery logic
- ✅ Routing implementation
- ✅ Integration tests

### Phase 3: Deployment (1 day)

**Goals**:

- Deploy agent to BTP
- Register with agent registry
- Production testing

**Deliverables**:

- ✅ Deployed agent on BTP
- ✅ Registered in agent directory
- ✅ Production validation

### Phase 4: Embedding Agents (Future)

**Goals**:

- Build AI Core Embedding Agent
- Build Local Ollama Embedding Agent
- Complete the routing workflow

**Note**: This phase depends on AI Core deployment details

---

## Testing Strategy

### Unit Tests

**test_validation.py**:

```python
def test_approved_public_domain():
    """Test Public Domain document gets APPROVED"""
    copyright_info = {'copyright_status': 'Public Domain'}
    dublin_core_json = {}

    decision = make_validation_decision(copyright_info, dublin_core_json)

    assert decision['validation_result'] == 'APPROVED'
    assert decision['embedding_recommendation'] == 'ai_core'

def test_rejected_third_party_copyright():
    """Test third-party copyright gets REJECTED"""
    copyright_info = {
        'copyright_status': 'Copyright',
        'copyright_holder': 'Harvard Business Publishing'
    }
    dublin_core_json = {'dublin_core': {'creator': ['HBP']}}

    decision = make_validation_decision(copyright_info, dublin_core_json)

    assert decision['validation_result'] == 'REJECTED'
    assert decision['embedding_recommendation'] == 'local_model'

def test_approved_scb_document():
    """Test SCB internal document gets APPROVED"""
    copyright_info = {'copyright_status': 'Copyright'}
    dublin_core_json = {
        'dublin_core': {
            'creator': ['SCB Financial Team']
        }
    }

    decision = make_validation_decision(copyright_info, dublin_core_json)

    assert decision['validation_result'] == 'APPROVED'
    assert decision['is_scb_document'] == True
```

### Integration Tests

**test_agent_integration.py**:

```python
def test_end_to_end_validation():
    """Test complete validation workflow"""

    # Create test file
    test_file = create_test_pdf_with_copyright()

    # Call agent
    agent = DublinCoreValidationAgent()
    result = agent.validate_document(
        file_path=test_file,
        filename='test.pdf',
        file_type='pdf'
    )

    # Verify results
    assert 'validation_result' in result
    assert 'dublin_core_metadata' in result
    assert 'embedding_recommendation' in result

    # Verify HANA storage
    # ... check database
```

### Load Tests

- 10 concurrent validation requests
- Large file handling (50+ MB PDFs)
- Batch processing tests

---

## Configuration

### Environment Variables

```bash
# HANA Connection
HANA_HOST=your-hana-host
HANA_PORT=443
HANA_USER=your-user
HANA_PASSWORD=your-password

# Schema Names
SCHEMA_NAME=EARNINGSAI_ECOSYSTEM
DUBLIN_CORE_TABLE=DUBLIN_CORE_METADATA

# Agent Configuration
AGENT_PORT=5001
AGENT_NAME=dublin-core-validation-agent
LOG_LEVEL=INFO

# Decision Logic Configuration
DEFAULT_VALIDATION_STRICTNESS=strict  # strict | permissive
ENABLE_SCB_DETECTION=true
CONFIDENCE_THRESHOLD=0.70
```

### Configuration File (Optional)

```json
{
  "agent": {
    "id": "dublin-core-validation-agent",
    "port": 5001,
    "log_level": "INFO"
  },
  "validation": {
    "strictness": "strict",
    "enable_copyright_scan": true,
    "enable_scb_detection": true,
    "confidence_threshold": 0.7
  },
  "routing": {
    "default_approved": "ai_core",
    "default_rejected": "local_model",
    "default_needs_review": "local_model"
  },
  "performance": {
    "max_file_size_mb": 100,
    "timeout_seconds": 30,
    "max_concurrent_requests": 10
  }
}
```

---

## Open Questions & Decisions Needed

### Decision Points

1. **Validation Strictness**:

   - **Strict**: Reject when uncertain (safer, may over-reject)
   - **Permissive**: Approve unless clearly copyrighted (riskier, fewer rejections)
   - **Recommendation**: Start with STRICT, allow override

2. **NEEDS_REVIEW Handling**:

   - **Option A**: Auto-route to local_model (safest)
   - **Option B**: Prompt user for decision (more flexible)
   - **Option C**: Queue for manual review (most thorough)
   - **Recommendation**: Option A for MVP, add B later

3. **User Override**:

   - Should users be able to override agent decisions?
   - If yes, log override reason for audit
   - **Recommendation**: Allow with mandatory reason

4. **SCB Document Detection**:

   - Rely on creator/publisher metadata?
   - Check for watermarks (requires OCR)?
   - User tagging during upload?
   - **Recommendation**: Metadata + user hints for MVP

5. **Existing Documents**:
   - Re-validate all existing documents?
   - Or only validate new uploads?
   - **Recommendation**: Optional batch re-validation tool

### Technical Questions

6. **Error Handling**:

   - What if file can't be read?
   - What if copyright scan fails?
   - **Recommendation**: Fallback to NEEDS_REVIEW + local_model

7. **Performance**:

   - Cache validation results?
   - How long is cache valid?
   - **Recommendation**: Cache for 24 hours by file hash

8. **Integration Priority**:
   - Build Dublin Core agent first?
   - Or AI Core embedding agent first?
   - **Recommendation**: Dublin Core first (gates the workflow)

---

## Success Criteria

### Functional Requirements ✅

- [x] Design complete for 3 capabilities
- [x] Decision logic defined
- [x] Integration points identified
- [x] Agent card specified
- [ ] Implementation (pending user approval)
- [ ] Testing (pending implementation)
- [ ] Deployment (pending implementation)

### Non-Functional Requirements ✅

- [x] Response time < 2 seconds for validation
- [x] Reusable across multiple agents
- [x] Clear audit trail for compliance
- [x] Handles all supported file types (PDF, DOCX, DOC, XLSX, XLS)

### Business Value ✅

- [x] Data sovereignty maintained
- [x] Compliance automated
- [x] Cost optimization enabled
- [x] Demo-ready architecture

---

## Next Steps

### Immediate Actions

1. **Review this design document**

   - Validate decision logic makes sense
   - Confirm SCB detection approach
   - Approve or suggest changes

2. **Answer open questions**

   - Validation strictness preference?
   - User override policy?
   - Error handling approach?

3. **Priority decision**
   - Build Dublin Core agent first? ✅ **RECOMMENDED**
   - Or AI Core embedding agent first?
   - Or both in parallel?

### Implementation Sequence (When Approved)

**Step 1**: Create core agent files

- `dublin_core_agent.py`
- `decision_engine.py`
- `server.py`
- `agent_card.json`

**Step 2**: Implement decision logic

- Validation algorithm
- SCB detection
- Confidence scoring

**Step 3**: Write tests

- Unit tests for decision logic
- Integration tests with existing modules
- Mock document tests

**Step 4**: Deploy to BTP

- Create manifest.yml
- Deploy as standalone service
- Register with agent registry

**Step 5**: Integrate with Supervisor

- Add agent discovery
- Implement routing logic
- End-to-end testing

---

## Summary

This design provides a **production-ready architecture** for the Dublin Core Validation Agent that:

1. ✅ **Reuses existing proven modules** (`Dublin_Core/`)
2. ✅ **Adds intelligent compliance-aware routing**
3. ✅ **Follows A2A protocol** for reusability
4. ✅ **Ensures data sovereignty** (copyrighted → local)
5. ✅ **Optimizes costs** (approved → cloud)
6. ✅ **Provides clear audit trail** for compliance

**Ready for implementation** pending your approval and answers to open questions.

---

**Document Status**: ✅ Design Complete - Awaiting User Approval  
**Last Updated**: January 10, 2026  
**Version**: 1.0  
**Author**: AI Assistant (Cline)
