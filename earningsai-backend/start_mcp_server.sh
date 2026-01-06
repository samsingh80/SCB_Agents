#!/bin/bash

# Earnings Analysis MCP Server Startup Script
# This script sets up the environment and starts the MCP server

set -e

# Get the directory where this script is located
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

echo "Starting Earnings Analysis MCP Server..."
echo "Script directory: $SCRIPT_DIR"
echo "Project root: $PROJECT_ROOT"

# Set environment variables
export LOCALPATH="$PROJECT_ROOT"
export PYTHONPATH="$SCRIPT_DIR:$PYTHONPATH"

# Change to the scripts directory
cd "$SCRIPT_DIR"

# Check if virtual environment exists
if [ -d "venv" ]; then
    echo "Activating virtual environment..."
    source venv/bin/activate
elif [ -d "../venv" ]; then
    echo "Activating virtual environment..."
    source ../venv/bin/activate
else
    echo "No virtual environment found. Using system Python."
fi

# Check if requirements are installed
echo "Checking dependencies..."
python -c "import mcp, anyio" 2>/dev/null || {
    echo "Installing required dependencies..."
    pip install -r requirements.txt
}

# Start the MCP server
echo "Starting MCP server..."
python start_mcp_server.py

echo "MCP server stopped."
