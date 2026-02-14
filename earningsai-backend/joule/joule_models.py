"""
Pydantic Models for Joule A2A Integration (JSON-RPC 0.3.0)

These models provide validation for Joule requests and responses
following the A2A protocol specification.
"""

from pydantic import BaseModel, Field, validator
from typing import List, Optional, Literal, Dict, Any, Union
from datetime import datetime


class ContentItem(BaseModel):
    """
    Content item in a message.
    Currently only supports text content.
    """
    type: Literal["text"] = Field(...,
                                  description="Content type (only 'text' supported)")
    text: str = Field(..., description="Text content of the message")

    class Config:
        json_schema_extra = {
            "example": {
                "type": "text",
                "text": "What is HDFC Bank's Q3 2024 revenue?"
            }
        }


class Message(BaseModel):
    """
    Message object containing role and content.
    """
    role: Literal["user", "assistant"] = Field(..., description="Message role")
    content: List[ContentItem] = Field(...,
                                       description="Message content items")

    @validator('content')
    def validate_content_not_empty(cls, v):
        if not v:
            raise ValueError("Content list cannot be empty")
        return v

    def get_text(self) -> str:
        """Extract combined text from all content items."""
        return " ".join([item.text for item in self.content])

    class Config:
        json_schema_extra = {
            "example": {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": "What is HDFC Bank's Q3 2024 revenue?"
                    }
                ]
            }
        }


class MessageSendParams(BaseModel):
    """
    Parameters for the message/send method.
    """
    message: Message = Field(..., description="The message to send")
    contextId: Optional[str] = Field(
        None, description="Context ID for multi-turn conversations")
    taskId: Optional[str] = Field(
        None, description="Task ID for tracking agent execution")

    class Config:
        json_schema_extra = {
            "example": {
                "message": {
                    "role": "user",
                    "content": [{"type": "text", "text": "Analyze HDFC Bank"}]
                },
                "contextId": "ctx_abc123",
                "taskId": "task_xyz789"
            }
        }


class JouleRequest(BaseModel):
    """
    JSON-RPC 2.0 request from Joule.
    """
    jsonrpc: Literal["2.0"] = Field(...,
                                    description="JSON-RPC version (must be '2.0')")
    method: Literal["message/send"] = Field(...,
                                            description="Method name (only 'message/send' supported)")
    params: MessageSendParams = Field(..., description="Method parameters")
    id: Union[str, int, None] = Field(
        ..., description="Request ID for matching responses (string, number, or null per JSON-RPC 2.0)")

    class Config:
        json_schema_extra = {
            "example": {
                "jsonrpc": "2.0",
                "method": "message/send",
                "params": {
                    "message": {
                        "role": "user",
                        "content": [{"type": "text", "text": "What is HDFC revenue?"}]
                    }
                },
                "id": 1
            }
        }


class JouleResult(BaseModel):
    """
    Result object for successful responses.
    """
    message: Message = Field(..., description="Response message")
    contextId: str = Field(..., description="Context ID for session tracking")
    taskId: str = Field(..., description="Task ID for execution tracking")

    class Config:
        json_schema_extra = {
            "example": {
                "message": {
                    "role": "assistant",
                    "content": [{"type": "text", "text": "HDFC Q3 revenue: ₹45,000 Cr"}]
                },
                "contextId": "session_hdfc_001",
                "taskId": "task_analysis_001"
            }
        }


class JouleResponse(BaseModel):
    """
    JSON-RPC 2.0 success response to Joule.
    """
    jsonrpc: Literal["2.0"] = Field("2.0", description="JSON-RPC version")
    result: JouleResult = Field(..., description="Result object")
    id: Union[str, int,
              None] = Field(..., description="Request ID (matches request)")

    class Config:
        json_schema_extra = {
            "example": {
                "jsonrpc": "2.0",
                "result": {
                    "message": {
                        "role": "assistant",
                        "content": [{"type": "text", "text": "Response text"}]
                    },
                    "contextId": "ctx_123",
                    "taskId": "task_456"
                },
                "id": 1
            }
        }


class JSONRPCErrorData(BaseModel):
    """
    Additional error data.
    """
    details: Optional[str] = Field(
        None, description="Detailed error information")
    timestamp: str = Field(default_factory=lambda: datetime.utcnow(
    ).isoformat(), description="Error timestamp")


class JSONRPCError(BaseModel):
    """
    JSON-RPC error object.
    """
    code: int = Field(..., description="Error code")
    message: str = Field(..., description="Error message")
    data: Optional[JSONRPCErrorData] = Field(
        None, description="Additional error data")

    class Config:
        json_schema_extra = {
            "example": {
                "code": -32603,
                "message": "Internal error",
                "data": {
                    "details": "Query processing failed",
                    "timestamp": "2024-02-09T14:30:00Z"
                }
            }
        }


class JouleErrorResponse(BaseModel):
    """
    JSON-RPC 2.0 error response to Joule.
    """
    jsonrpc: Literal["2.0"] = Field("2.0", description="JSON-RPC version")
    error: JSONRPCError = Field(..., description="Error object")
    id: Union[str, int, None] = Field(
        None, description="Request ID (null for parse errors)")

    class Config:
        json_schema_extra = {
            "example": {
                "jsonrpc": "2.0",
                "error": {
                    "code": -32603,
                    "message": "Internal error",
                    "data": {"details": "Processing timeout"}
                },
                "id": 1
            }
        }


# JSON-RPC Error Codes (as per specification)
class JSONRPCErrorCodes:
    """Standard JSON-RPC 2.0 error codes."""
    PARSE_ERROR = -32700  # Invalid JSON
    INVALID_REQUEST = -32600  # Invalid request object
    METHOD_NOT_FOUND = -32601  # Method does not exist
    INVALID_PARAMS = -32602  # Invalid method parameters
    INTERNAL_ERROR = -32603  # Internal JSON-RPC error

    # Custom application errors (range: -32000 to -32099)
    TIMEOUT_ERROR = -32000  # Processing timeout
    CONTEXT_NOT_FOUND = -32001  # Context ID not found
    VALIDATION_ERROR = -32002  # Parameter validation failed


# Context storage model (internal use)
class ContextData(BaseModel):
    """
    Internal model for context storage.
    """
    contextId: str
    taskId: str
    session_id: str
    created_at: datetime
    last_accessed: datetime
    conversation_history: List[Dict[str, Any]] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)

    class Config:
        json_schema_extra = {
            "example": {
                "contextId": "ctx_abc123",
                "taskId": "task_xyz789",
                "session_id": "session_hdfc_001",
                "created_at": "2024-02-09T14:30:00Z",
                "last_accessed": "2024-02-09T14:35:00Z",
                "conversation_history": [
                    {"role": "user", "content": "What is HDFC revenue?"},
                    {"role": "assistant", "content": "₹45,000 Cr"}
                ],
                "metadata": {}
            }
        }
