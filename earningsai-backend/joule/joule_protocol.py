"""
JSON-RPC 2.0 Protocol Handler for Joule A2A Integration

Handles validation, parsing, and formatting of JSON-RPC requests/responses
according to the A2A protocol v0.3.0 specification.
"""

from typing import Dict, Any, Optional, List, Union
import json
from pydantic import ValidationError
from logger_setup import get_logger
from .joule_models import (
    JouleRequest,
    JouleResponse,
    JouleErrorResponse,
    JouleResult,
    Message,
    ContentItem,
    ContextData,
    JSONRPCError,
    JSONRPCErrorData,
    JSONRPCErrorCodes
)

logger = get_logger()


class JSONRPCHandler:
    """
    Handles JSON-RPC 2.0 protocol operations for Joule integration.

    Provides validation, parsing, and formatting of requests and responses
    according to the A2A protocol specification.
    """

    @staticmethod
    def validate_request(data: Dict[str, Any]) -> tuple[bool, Optional[str], Optional[JouleRequest]]:
        """
        Validate incoming JSON-RPC request.

        Args:
            data: Raw request data dictionary

        Returns:
            Tuple of (is_valid, error_message, parsed_request)
        """
        try:
            # Parse and validate using Pydantic
            request = JouleRequest(**data)
            logger.info(
                f"✓ Valid JSON-RPC request: id={request.id}, method={request.method}")
            return True, None, request

        except ValidationError as e:
            error_msg = f"Invalid request: {str(e)}"
            logger.error(f"✗ Request validation failed: {error_msg}")
            return False, error_msg, None

        except Exception as e:
            error_msg = f"Request parsing error: {str(e)}"
            logger.error(f"✗ Request parsing failed: {error_msg}")
            return False, error_msg, None

    @staticmethod
    def parse_message_send(request: JouleRequest) -> Dict[str, Any]:
        """
        Parse message/send method parameters.

        Args:
            request: Validated JouleRequest object

        Returns:
            Dictionary with keys: message, context_id, task_id
        """
        try:
            # Extract text from message content
            text = request.params.message.get_text()
            context_id = request.params.contextId
            task_id = request.params.taskId

            logger.info(
                f"📨 Parsed message: text_len={len(text)}, "
                f"contextId={context_id}, taskId={task_id}"
            )

            return {
                "message": text,
                "context_id": context_id,
                "task_id": task_id
            }

        except Exception as e:
            logger.error(f"✗ Failed to parse message/send params: {str(e)}")
            raise

    @staticmethod
    def format_success_response(
        content_items: List[ContentItem],
        context_data: Optional[ContextData],
        request_id: Union[str, int, None]
    ) -> Dict[str, Any]:
        """
        Format successful response in JSON-RPC format.

        Args:
            content_items: List of content items (text, etc.)
            context_data: Optional context data
            request_id: Original request ID

        Returns:
            JSON-RPC success response dictionary
        """
        try:
            # Create response message from content items
            response_message = Message(
                role="assistant",
                content=content_items
            )

            # Extract context_id and task_id from context_data or use defaults
            context_id = context_data.contextId if context_data else "default"
            task_id = context_data.taskId if context_data else "default"

            # Create result object
            result = JouleResult(
                message=response_message,
                contextId=context_id,
                taskId=task_id
            )

            # Create response
            response = JouleResponse(
                jsonrpc="2.0",
                result=result,
                id=request_id
            )

            # Calculate total text length for logging
            total_text_len = sum(len(item.text) for item in content_items)

            logger.info(
                f"✓ Success response formatted: id={request_id}, "
                f"content_items={len(content_items)}, total_text_len={total_text_len}, "
                f"contextId={context_id}, taskId={task_id}"
            )

            return response.model_dump()

        except Exception as e:
            logger.error(f"✗ Failed to format success response: {str(e)}")
            raise

    @staticmethod
    def format_error_response(
        code: int,
        message: str,
        request_id: Optional[int] = None,
        details: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Format error response in JSON-RPC format.

        Args:
            code: JSON-RPC error code
            message: Error message
            request_id: Original request ID (None for parse errors)
            details: Additional error details

        Returns:
            JSON-RPC error response dictionary
        """
        try:
            # Create error data if details provided
            error_data = None
            if details:
                error_data = JSONRPCErrorData(details=details)

            # Create error object
            error = JSONRPCError(
                code=code,
                message=message,
                data=error_data
            )

            # Create error response
            response = JouleErrorResponse(
                jsonrpc="2.0",
                error=error,
                id=request_id
            )

            logger.warning(
                f"⚠️  Error response formatted: code={code}, message={message}, "
                f"id={request_id}"
            )

            return response.model_dump(exclude_none=True)

        except Exception as e:
            logger.error(f"✗ Failed to format error response: {str(e)}")
            # Fallback to minimal error response
            return {
                "jsonrpc": "2.0",
                "error": {
                    "code": JSONRPCErrorCodes.INTERNAL_ERROR,
                    "message": "Internal error formatting error response"
                },
                "id": request_id
            }

    @staticmethod
    def validate_json_rpc_structure(data: Dict[str, Any]) -> tuple[bool, Optional[str]]:
        """
        Validate basic JSON-RPC structure before Pydantic parsing.

        This provides better error messages for common issues.

        Args:
            data: Raw request data

        Returns:
            Tuple of (is_valid, error_message)
        """
        # Check jsonrpc field
        if "jsonrpc" not in data:
            return False, "Missing 'jsonrpc' field"

        if data["jsonrpc"] != "2.0":
            return False, f"Invalid jsonrpc version: {data['jsonrpc']}, expected '2.0'"

        # Check method field
        if "method" not in data:
            return False, "Missing 'method' field"

        if data["method"] != "message/send":
            return False, f"Unsupported method: {data['method']}, only 'message/send' is supported"

        # Check params field
        if "params" not in data:
            return False, "Missing 'params' field"

        # Check id field
        if "id" not in data:
            return False, "Missing 'id' field"

        return True, None

    @staticmethod
    def get_error_code_for_exception(exception: Exception) -> int:
        """
        Map Python exceptions to JSON-RPC error codes.

        Args:
            exception: Python exception

        Returns:
            JSON-RPC error code
        """
        if isinstance(exception, ValidationError):
            return JSONRPCErrorCodes.INVALID_PARAMS
        elif isinstance(exception, TimeoutError):
            return JSONRPCErrorCodes.TIMEOUT_ERROR
        elif isinstance(exception, json.JSONDecodeError):
            return JSONRPCErrorCodes.PARSE_ERROR
        elif isinstance(exception, ValueError):
            return JSONRPCErrorCodes.VALIDATION_ERROR
        else:
            return JSONRPCErrorCodes.INTERNAL_ERROR

    @staticmethod
    def create_parse_error(request_id: Optional[int] = None) -> Dict[str, Any]:
        """
        Create a parse error response (when JSON is invalid).

        Args:
            request_id: Request ID if available

        Returns:
            JSON-RPC parse error response
        """
        return JSONRPCHandler.format_error_response(
            code=JSONRPCErrorCodes.PARSE_ERROR,
            message="Parse error: Invalid JSON",
            request_id=request_id,
            details="The request body contains invalid JSON"
        )

    @staticmethod
    def create_invalid_request_error(
        request_id: Optional[int] = None,
        details: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Create an invalid request error response.

        Args:
            request_id: Request ID if available
            details: Additional error details

        Returns:
            JSON-RPC invalid request error response
        """
        return JSONRPCHandler.format_error_response(
            code=JSONRPCErrorCodes.INVALID_REQUEST,
            message="Invalid Request",
            request_id=request_id,
            details=details or "The JSON-RPC request object is invalid"
        )

    @staticmethod
    def create_method_not_found_error(
        method: str,
        request_id: int
    ) -> Dict[str, Any]:
        """
        Create a method not found error response.

        Args:
            method: Method name that was not found
            request_id: Request ID

        Returns:
            JSON-RPC method not found error response
        """
        return JSONRPCHandler.format_error_response(
            code=JSONRPCErrorCodes.METHOD_NOT_FOUND,
            message="Method not found",
            request_id=request_id,
            details=f"Method '{method}' is not supported. Only 'message/send' is available."
        )

    @staticmethod
    def create_invalid_params_error(
        request_id: int,
        details: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Create an invalid params error response.

        Args:
            request_id: Request ID
            details: Additional error details

        Returns:
            JSON-RPC invalid params error response
        """
        return JSONRPCHandler.format_error_response(
            code=JSONRPCErrorCodes.INVALID_PARAMS,
            message="Invalid params",
            request_id=request_id,
            details=details or "Method parameters are invalid"
        )

    @staticmethod
    def create_internal_error(
        request_id: int,
        details: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Create an internal error response.

        Args:
            request_id: Request ID
            details: Additional error details

        Returns:
            JSON-RPC internal error response
        """
        return JSONRPCHandler.format_error_response(
            code=JSONRPCErrorCodes.INTERNAL_ERROR,
            message="Internal error",
            request_id=request_id,
            details=details or "An internal error occurred during processing"
        )

    @staticmethod
    def create_timeout_error(
        request_id: int,
        timeout_seconds: int = 55
    ) -> Dict[str, Any]:
        """
        Create a timeout error response.

        Args:
            request_id: Request ID
            timeout_seconds: Timeout duration

        Returns:
            JSON-RPC timeout error response
        """
        return JSONRPCHandler.format_error_response(
            code=JSONRPCErrorCodes.TIMEOUT_ERROR,
            message="Processing timeout",
            request_id=request_id,
            details=f"Query processing exceeded {timeout_seconds} second timeout"
        )

    @staticmethod
    def create_context_not_found_error(
        request_id: int,
        context_id: str
    ) -> Dict[str, Any]:
        """
        Create a context not found error response.

        Args:
            request_id: Request ID
            context_id: Context ID that was not found

        Returns:
            JSON-RPC context not found error response
        """
        return JSONRPCHandler.format_error_response(
            code=JSONRPCErrorCodes.CONTEXT_NOT_FOUND,
            message="Context not found",
            request_id=request_id,
            details=f"Context ID '{context_id}' not found or expired"
        )
