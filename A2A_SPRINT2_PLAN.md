# A2A Sprint 2: Server Capabilities Integration - Implementation Plan

## Sprint Overview

**Sprint**: 2 of 6
**Focus**: Integrate A2A server with real agent system
**Duration**: 5-7 days
**Status**: 🔄 IN PROGRESS
**Risk Level**: Medium (integration with existing code)

---

## Sprint Goals

1. ✅ Replace mock responses in `route_to_capability()` with real agent calls
2. ✅ Integrate A2A server with supervisor_agent.py
3. ✅ Connect to actual document processing, vector search, excel analysis capabilities
4. ✅ Add proper async task queue (design for future implementation)
5. ✅ Create protocol.py utilities
6. ✅ Register A2A routes in main server.py
7. ✅ Add comprehensive error handling
8. ✅ Create integration tests

---

## Current State Analysis

### What We Have (Sprint 1)

✅ **A2A Infrastructure**:

- `a2a/agent_card.json` - 4 capabilities defined
- `a2a/card_server.py` - Discovery endpoints working
- `a2a/a2a_server.py` - Request handler with mock responses
- `a2a/auth.py` - Authentication system
- `a2a/test_a2a_integration.py` - All tests passing

✅ **Existing Agent System**:

- `agents/supervisor_agent.py` - Query classification and workflow orchestration
- `agents/document_processing_agent.py` - Document processing capabilities
- `agents/embedding_agent.py` - Vector embeddings
- Working v1.0.15 production system

### What Needs Integration

🔄 **Integration Points**:

1. **route_to_capability()** in `a2a_server.py`:

   - Currently returns mock responses
   - Needs to call actual agents via supervisor

2. **Supervisor Agent**:

   - Currently works with internal workflow only
   - Needs A2A entry point for external requests

3. **Capability Handlers**:
   - Document processing → `document_processing_agent.py`
   - Vector search → RAG system + embedding_agent
   - Excel analysis → `coda_analyzer.py` + `excel_query_processor.py`
   - Dublin Core metadata → `Dublin_Core/dublin_core.py`

---

## Implementation Tasks

### Task 1: Create A2A-Supervisor Bridge

**File**: `earningsai-backend/a2a/capability_router.py` (NEW)

**Purpose**: Bridge between A2A protocol and internal agent system

**Implementation**:

```python
"""
Capability Router

Routes A2A capability requests to internal agent system.
Translates between A2A protocol format and internal agent state format.
"""

from typing import Dict, Any
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agents.supervisor_agent import SupervisorAgent
from agents.state import ConversationState
from logger_setup import get_logger

logger = get_logger()

class CapabilityRouter:
    """Routes A2A capability requests to internal agents."""

    def __init__(self):
        self.supervisor = SupervisorAgent()
        logger.info("CapabilityRouter initialized")

    def route_capability(self, capability: str, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """
        Route capability request to appropriate handler.

        Args:
            capability: Capability name from A2A request
            parameters: Parameters from A2A request

        Returns:
            Result dictionary in A2A format
        """
        try:
            if capability == 'document_processing':
                return self._handle_document_processing(parameters)

            elif capability == 'vector_search':
                return self._handle_vector_search(parameters)

            elif capability == 'excel_analysis':
                return self._handle_excel_analysis(parameters)

            elif capability == 'dublin_core_metadata':
                return self._handle_dublin_core(parameters)

            else:
                raise ValueError(f"Unknown capability: {capability}")

        except Exception as e:
            logger.error(f"Error routing capability {capability}: {e}", exc_info=True)
            return {
                'status': 'error',
                'error': str(e),
                'message': f"Failed to execute {capability}"
            }

    def _handle_document_processing(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Handle document_processing capability."""
        # TODO: Integrate with document_processing_agent
        pass

    def _handle_vector_search(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Handle vector_search capability."""
        # TODO: Integrate with RAG system
        pass

    def _handle_excel_analysis(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Handle excel_analysis capability."""
        # TODO: Integrate with coda_analyzer
        pass

    def _handle_dublin_core(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Handle dublin_core_metadata capability."""
        # TODO: Integrate with Dublin_Core system
        pass
```

**Status**: Template created, needs implementation

---

### Task 2: Update a2a_server.py to Use Router

**File**: `earningsai-backend/a2a/a2a_server.py` (MODIFY)

**Changes Needed**:

1. Import CapabilityRouter
2. Replace `route_to_capability()` mock responses
3. Add proper error handling

**Implementation**:

```python
# Add import at top
from a2a.capability_router import CapabilityRouter

# Create router instance
_capability_router = CapabilityRouter()

# Replace route_to_capability() function:
def route_to_capability(capability, parameters):
    """
    Route A2A request to appropriate internal capability handler.

    Args:
        capability: Capability name
        parameters: Parameters for the capability

    Returns:
        dict: Result from capability execution
    """
    logger.info(f"Routing to capability: {capability}")

    try:
        # Use capability router to handle request
        result = _capability_router.route_capability(capability, parameters)
        return result

    except Exception as e:
        logger.error(f"Error in route_to_capability: {e}", exc_info=True)
        return {
            'status': 'error',
            'error': str(e),
            'message': f"Failed to execute capability: {capability}"
        }
```

---

### Task 3: Implement Document Processing Handler

**File**: `earningsai-backend/a2a/capability_router.py` (MODIFY)

**Implementation**:

```python
def _handle_document_processing(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
    """
    Handle document_processing capability.

    Expected parameters:
    - document_url: str (URL or path to document)
    - document_type: str (pdf, excel, text, image)
    - processing_options: dict (optional)
    """
    try:
        from agents.document_processing_agent import DocumentProcessingAgent

        doc_agent = DocumentProcessingAgent()

        # Create state for document processing
        state = ConversationState(
            user_query=f"Process document: {parameters.get('document_url')}",
            uploaded_documents=[],
            intermediate_results={},
            agent_decisions=[],
            workflow_plan=[],
            next_agent='document_agent',
            current_agent='a2a_router',
            workflow_status='processing',
            user_id='a2a_external',
            session_id=str(uuid.uuid4())
        )

        # TODO: Call document processing agent
        # result_state = doc_agent.process_document(state, parameters)

        # For now, return structured response
        return {
            'status': 'success',
            'message': 'Document processing capability - integration pending',
            'document_url': parameters.get('document_url'),
            'document_type': parameters.get('document_type')
        }

    except Exception as e:
        logger.error(f"Document processing error: {e}", exc_info=True)
        return {
            'status': 'error',
            'error': str(e)
        }
```

---

### Task 4: Implement Vector Search Handler

**File**: `earningsai-backend/a2a/capability_router.py` (MODIFY)

**Implementation**:

```python
def _handle_vector_search(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
    """
    Handle vector_search capability.

    Expected parameters:
    - query: str (search query)
    - top_k: int (number of results, default 10)
    - filters: dict (optional filters)
    """
    try:
        from query_processor import QueryProcessor

        query_processor = QueryProcessor()

        query = parameters.get('query', '')
        top_k = parameters.get('top_k', 10)
        filters = parameters.get('filters', {})

        # Execute vector search
        results = query_processor.search_documents(
            query=query,
            top_k=top_k
        )

        # Format results for A2A
        formatted_results = []
        for result in results:
            formatted_results.append({
                'chunk_text': result.get('text', ''),
                'similarity_score': result.get('score', 0.0),
                'metadata': result.get('metadata', {})
            })

        return {
            'status': 'success',
            'results': formatted_results,
            'query': query,
            'total_results': len(formatted_results),
            'message': 'Vector search completed'
        }

    except Exception as e:
        logger.error(f"Vector search error: {e}", exc_info=True)
        return {
            'status': 'error',
            'error': str(e)
        }
```

---

### Task 5: Implement Excel Analysis Handler

**File**: `earningsai-backend/a2a/capability_router.py` (MODIFY)

**Implementation**:

```python
def _handle_excel_analysis(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
    """
    Handle excel_analysis capability.

    Expected parameters:
    - excel_url: str (URL or path to Excel file)
    - analysis_type: str (optional)
    - query: str (analysis query)
    """
    try:
        from excel_query_processor import ExcelQueryProcessor

        excel_processor = ExcelQueryProcessor()

        excel_url = parameters.get('excel_url', '')
        query = parameters.get('query', '')

        # TODO: Download file if URL provided
        # For now, assume local file path

        # Execute excel analysis
        analysis_result = excel_processor.process_query(
            file_path=excel_url,
            query=query
        )

        return {
            'status': 'success',
            'analysis_result': analysis_result.get('response', ''),
            'query': query,
            'message': 'Excel analysis completed'
        }

    except Exception as e:
        logger.error(f"Excel analysis error: {e}", exc_info=True)
        return {
            'status': 'error',
            'error': str(e)
        }
```

---

### Task 6: Implement Dublin Core Handler

**File**: `earningsai-backend/a2a/capability_router.py` (MODIFY)

**Implementation**:

```python
def _handle_dublin_core(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
    """
    Handle dublin_core_metadata capability.

    Expected parameters:
    - document_url: str (URL or path to document)
    - document_type: str (optional)
    """
    try:
        from Dublin_Core.dublin_core import DublinCoreExtractor

        extractor = DublinCoreExtractor()

        document_url = parameters.get('document_url', '')

        # Extract metadata
        metadata = extractor.extract_metadata(document_url)

        return {
            'status': 'success',
            'metadata': metadata,
            'document_url': document_url,
            'message': 'Metadata extracted successfully'
        }

    except Exception as e:
        logger.error(f"Dublin Core extraction error: {e}", exc_info=True)
        return {
            'status': 'error',
            'error': str(e)
        }
```

---

### Task 7: Create Protocol Utilities

**File**: `earningsai-backend/a2a/protocol.py` (NEW)

**Purpose**: Utilities for A2A protocol handling

**Implementation**:

```python
"""
A2A Protocol Utilities

Helper functions for A2A protocol compliance and data transformation.
"""

import jsonschema
from typing import Dict, Any, Tuple
from logger_setup import get_logger

logger = get_logger()


def validate_capability_request(capability: str, parameters: Dict[str, Any],
                                 agent_card: Dict) -> Tuple[bool, str]:
    """
    Validate A2A capability request against agent card schema.

    Args:
        capability: Capability name
        parameters: Request parameters
        agent_card: Agent card with capability definitions

    Returns:
        Tuple of (is_valid, error_message)
    """
    try:
        # Find capability in agent card
        capabilities = agent_card.get('agentCard', {}).get('capabilities', [])
        capability_def = None

        for cap in capabilities:
            if cap.get('name') == capability:
                capability_def = cap
                break

        if not capability_def:
            return False, f"Unknown capability: {capability}"

        # Get input schema
        input_schema = capability_def.get('input_schema')
        if not input_schema:
            return True, None  # No schema to validate against

        # Validate parameters against schema
        jsonschema.validate(instance=parameters, schema=input_schema)

        return True, None

    except jsonschema.ValidationError as e:
        logger.error(f"Schema validation error: {e}")
        return False, f"Invalid parameters: {e.message}"

    except Exception as e:
        logger.error(f"Validation error: {e}", exc_info=True)
        return False, str(e)


def format_a2a_response(status: str, data: Dict[str, Any],
                        capability: str) -> Dict[str, Any]:
    """
    Format response in A2A protocol format.

    Args:
        status: Response status (success, error)
        data: Response data
        capability: Capability name

    Returns:
        Formatted A2A response
    """
    response = {
        'status': status,
        'capability': capability,
        'timestamp': datetime.utcnow().isoformat()
    }

    if status == 'success':
        response['result'] = data
    elif status == 'error':
        response['error'] = data

    return response


def convert_internal_to_a2a_format(internal_result: Dict,
                                   capability: str) -> Dict[str, Any]:
    """
    Convert internal agent result format to A2A protocol format.

    Args:
        internal_result: Result from internal agent
        capability: Capability name

    Returns:
        A2A formatted result
    """
    # Map internal formats to A2A formats per capability
    # This ensures consistency in external API responses

    if capability == 'vector_search':
        # Internal format → A2A format
        return {
            'status': 'success',
            'results': internal_result.get('results', []),
            'query_time_ms': internal_result.get('execution_time', 0)
        }

    # Add mappings for other capabilities
    return internal_result
```

---

### Task 8: Register A2A Routes in Main Server

**File**: `earningsai-backend/server.py` (MODIFY)

**Changes**:

1. Import A2A blueprints
2. Register A2A routes
3. Add A2A configuration

**Implementation**:

```python
# Add imports
from a2a.card_server import card_bp
from a2a.a2a_server import a2a_bp

# Register blueprints (add to existing blueprint registrations)
app.register_blueprint(card_bp)
app.register_blueprint(a2a_bp)

logger.info("A2A server routes registered")
```

---

### Task 9: Add Comprehensive Error Handling

**Updates Needed**:

1. **a2a_server.py**: Add try-catch blocks for all operations
2. **capability_router.py**: Handle agent failures gracefully
3. **protocol.py**: Add error formatting utilities

**Error Response Format**:

```json
{
  "status": "error",
  "error": {
    "code": "CAPABILITY_EXECUTION_FAILED",
    "message": "Failed to execute vector_search",
    "details": "Connection timeout to vector database",
    "timestamp": "2026-01-06T..."
  },
  "task_id": "uuid",
  "capability": "vector_search"
}
```

---

### Task 10: Create Integration Tests

**File**: `earningsai-backend/a2a/test_a2a_real_integration.py` (NEW)

**Test Cases**:

1. Test document processing with real agent
2. Test vector search with real embeddings
3. Test excel analysis with sample file
4. Test Dublin Core with sample document
5. Test error handling for each capability
6. Test async vs sync execution
7. Test authentication with valid/invalid tokens

---

## Implementation Order

### Day 1-2: Foundation

- [x] Create capability_router.py skeleton
- [ ] Update a2a_server.py to use router
- [ ] Create protocol.py utilities
- [ ] Test basic routing (mock responses)

### Day 3-4: Capability Integration

- [ ] Implement vector_search handler
- [ ] Implement excel_analysis handler
- [ ] Implement dublin_core_metadata handler
- [ ] Test each capability individually

### Day 5: Document Processing

- [ ] Implement document_processing handler
- [ ] Handle file uploads/downloads
- [ ] Test document processing flow

### Day 6: Server Integration

- [ ] Register routes in server.py
- [ ] Add error handling
- [ ] Test all endpoints together

### Day 7: Testing & Documentation

- [ ] Create integration tests
- [ ] Update documentation
- [ ] Performance testing
- [ ] Commit Sprint 2

---

## Success Criteria

- [ ] All 4 capabilities connected to real agents
- [ ] Mock responses removed from a2a_server.py
- [ ] A2A routes registered in main server
- [ ] Comprehensive error handling added
- [ ] Integration tests passing
- [ ] Documentation updated
- [ ] No breaking changes to v1.0.15

---

## Risk Mitigation

1. **Integration Risk**: Test each capability separately before combining
2. **Performance Risk**: Monitor execution times, add timeouts
3. **Error Handling**: Ensure failures don't crash main server
4. **Rollback Plan**: Keep feature flag to disable A2A if issues arise

---

## Next Actions

1. **Create capability_router.py** with skeleton implementation
2. **Update a2a_server.py** to use router
3. **Begin capability integration** (start with vector_search)
4. **Test incrementally** after each integration

---

**Document Created**: 2026-01-06
**Sprint**: 2 of 6
**Status**: Ready to implement
**Estimated Completion**: 5-7 days
