#!/usr/bin/env python3
"""
Startup script for the Earnings Analysis MCP Server

This script provides a convenient way to start the MCP server with proper
environment setup and error handling.
"""

import os
import sys
import logging
import asyncio
from pathlib import Path

# Add the current directory to Python path
current_dir = Path(__file__).parent
sys.path.insert(0, str(current_dir))

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("mcp_server_startup")

def check_environment():
    """Check if required environment variables are set"""
    required_vars = ['VCAP_SERVICES']
    missing_vars = []
    
    for var in required_vars:
        if not os.getenv(var):
            missing_vars.append(var)
    
    if missing_vars:
        logger.warning(f"Missing environment variables: {missing_vars}")
        logger.info("The server may not function properly without proper VCAP_SERVICES configuration")
    
    return len(missing_vars) == 0

def check_dependencies():
    """Check if required dependencies are available"""
    try:
        import mcp
        import anyio
        logger.info("MCP dependencies are available")
        return True
    except ImportError as e:
        logger.error(f"Missing required dependency: {e}")
        logger.error("Please install dependencies with: pip install -r requirements.txt")
        return False

async def main():
    """Main startup function"""
    logger.info("Starting Earnings Analysis MCP Server...")
    
    # Check environment and dependencies
    if not check_dependencies():
        sys.exit(1)
    
    env_ok = check_environment()
    if not env_ok:
        logger.warning("Environment check failed, but continuing anyway...")
    
    try:
        # Import and run the MCP server
        from mcp_server import main as mcp_main
        await mcp_main()
    except KeyboardInterrupt:
        logger.info("Server shutdown requested")
    except Exception as e:
        logger.error(f"Error starting MCP server: {str(e)}")
        raise

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Server stopped by user")
    except Exception as e:
        logger.error(f"Fatal error: {str(e)}")
        sys.exit(1)
