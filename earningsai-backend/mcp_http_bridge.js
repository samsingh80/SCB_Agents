#!/usr/bin/env node
/**
 * HTTP Bridge for MCP Server
 * 
 * This bridge connects Claude Desktop (stdio MCP client) to your HTTP MCP server on BTP.
 * It translates stdio MCP protocol to HTTP requests.
 */

const { Server } = require('@modelcontextprotocol/sdk/server/index.js');
const { StdioServerTransport } = require('@modelcontextprotocol/sdk/server/stdio.js');
const {
  CallToolRequestSchema,
  ListToolsRequestSchema,
  ListResourcesRequestSchema,
  ReadResourceRequestSchema,
} = require('@modelcontextprotocol/sdk/types.js');
const axios = require('axios');

class HTTPMCPBridge {
  constructor() {
    this.server = new Server(
      {
        name: 'earnings-analysis-bridge',
        version: '1.0.0',
      },
      {
        capabilities: {
          tools: {},
          resources: {},
        },
      }
    );

    this.mcpServerUrl = process.env.MCP_SERVER_URL || 'http://localhost:8081';
    this.setupHandlers();
  }

  setupHandlers() {
    // List tools handler
    this.server.setRequestHandler(ListToolsRequestSchema, async () => {
      try {
        const response = await axios.get(`${this.mcpServerUrl}/mcp/tools`);
        return {
          tools: response.data.tools || []
        };
      } catch (error) {
        console.error('Error listing tools:', error.message);
        return { tools: [] };
      }
    });

    // Call tool handler
    this.server.setRequestHandler(CallToolRequestSchema, async (request) => {
      try {
        const { name, arguments: args } = request.params;
        
        const response = await axios.post(
          `${this.mcpServerUrl}/mcp/tools/${name}`,
          { arguments: args },
          {
            headers: {
              'Content-Type': 'application/json'
            }
          }
        );

        return {
          content: response.data.content || [
            {
              type: 'text',
              text: JSON.stringify(response.data, null, 2)
            }
          ]
        };
      } catch (error) {
        console.error(`Error calling tool ${request.params.name}:`, error.message);
        return {
          content: [
            {
              type: 'text',
              text: `Error: ${error.message}`
            }
          ]
        };
      }
    });

    // List resources handler
    this.server.setRequestHandler(ListResourcesRequestSchema, async () => {
      try {
        const response = await axios.get(`${this.mcpServerUrl}/mcp/resources`);
        return {
          resources: response.data.resources || []
        };
      } catch (error) {
        console.error('Error listing resources:', error.message);
        return { resources: [] };
      }
    });

    // Read resource handler
    this.server.setRequestHandler(ReadResourceRequestSchema, async (request) => {
      try {
        const { uri } = request.params;
        const encodedUri = encodeURIComponent(uri.replace('://', '/'));
        
        const response = await axios.get(`${this.mcpServerUrl}/mcp/resources/${encodedUri}`);
        
        return {
          contents: [
            {
              uri: uri,
              mimeType: 'application/json',
              text: JSON.stringify(response.data.content, null, 2)
            }
          ]
        };
      } catch (error) {
        console.error(`Error reading resource ${request.params.uri}:`, error.message);
        return {
          contents: [
            {
              uri: request.params.uri,
              mimeType: 'text/plain',
              text: `Error: ${error.message}`
            }
          ]
        };
      }
    });
  }

  async run() {
    const transport = new StdioServerTransport();
    await this.server.connect(transport);
    console.error('MCP HTTP Bridge started');
  }
}

// Start the bridge
const bridge = new HTTPMCPBridge();
bridge.run().catch(console.error);
