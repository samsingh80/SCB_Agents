#!/bin/bash

# Deployment Script for v1.0.175
# Fix: parse_message_send returns dictionary instead of tuple
# Date: 2026-02-09

set -e

echo "=================================="
echo "Deploying v1.0.175"
echo "=================================="
echo ""
echo "Changes in this version:"
echo "- Fixed parse_message_send() in joule_protocol.py to return dictionary instead of tuple"
echo "- This fixes TypeError: 'tuple indices must be integers or slices, not str'"
echo "- Changed return type from tuple[str, Optional[str], Optional[str]] to Dict[str, Any]"
echo "- Now returns: {'message': text, 'context_id': context_id, 'task_id': task_id}"
echo ""

# Build MTA
echo "Building MTA archive..."
mbt build

# Deploy
echo "Deploying to Cloud Foundry..."
cf deploy mta_archives/earningsai-platform_1.0.175.mtar

echo ""
echo "=================================="
echo "Deployment Complete!"
echo "=================================="
echo ""
echo "Verification steps:"
echo "1. Test Joule endpoint with Bruno:"
echo "   POST /joule/message/send"
echo "   Body: {"
echo "     \"jsonrpc\": \"2.0\","
echo "     \"method\": \"message/send\","
echo "     \"params\": {"
echo "       \"message\": {"
echo "         \"role\": \"user\","
echo "         \"content\": [{\"type\": \"text\", \"text\": \"Test message\"}]"
echo "       },"
echo "       \"contextId\": \"test-context-123\","
echo "       \"taskId\": null"
echo "     },"
echo "     \"id\": \"test-001\""
echo "   }"
echo ""
echo "2. Check logs: cf logs earningsai-backend --recent | grep -A 5 -B 5 'message'"
echo ""
echo "Expected: 200 OK with proper JSON-RPC response"