#!/usr/bin/env python3
"""
Test script for the HTTP MCP Server

This script tests the MCP server endpoints to ensure they work correctly
before deployment to BTP and integration with Joule Studio.
"""

import requests
import json
import base64
import os
import sys
from typing import Dict, Any

class MCPServerTester:
    """Test class for HTTP MCP Server"""
    
    def __init__(self, base_url: str = "http://localhost:8081", auth_token: str = None):
        self.base_url = base_url.rstrip('/')
        self.auth_token = auth_token
        self.session = requests.Session()
        
        if auth_token:
            self.session.headers.update({
                'Authorization': f'Bearer {auth_token}'
            })
    
    def test_server_info(self) -> bool:
        """Test the server info endpoint"""
        try:
            response = self.session.get(f"{self.base_url}/mcp/info")
            if response.status_code == 200:
                info = response.json()
                print(f"✅ Server Info: {info.get('name')} v{info.get('version')}")
                return True
            else:
                print(f"❌ Server Info failed: {response.status_code}")
                return False
        except Exception as e:
            print(f"❌ Server Info error: {str(e)}")
            return False
    
    def test_list_tools(self) -> bool:
        """Test the list tools endpoint"""
        try:
            response = self.session.get(f"{self.base_url}/mcp/tools")
            if response.status_code == 200:
                tools = response.json().get('tools', [])
                print(f"✅ Found {len(tools)} tools:")
                for tool in tools:
                    print(f"   - {tool.get('name')}: {tool.get('description')}")
                return True
            else:
                print(f"❌ List Tools failed: {response.status_code}")
                return False
        except Exception as e:
            print(f"❌ List Tools error: {str(e)}")
            return False
    
    def test_health_check_tool(self) -> bool:
        """Test the health check tool"""
        try:
            payload = {"arguments": {}}
            response = self.session.post(
                f"{self.base_url}/mcp/tools/health_check",
                json=payload,
                headers={'Content-Type': 'application/json'}
            )
            
            if response.status_code == 200:
                result = response.json()
                print("✅ Health Check tool executed successfully")
                content = result.get('content', [])
                if content:
                    print(f"   Result: {content[0].get('text', '')[:100]}...")
                return True
            else:
                print(f"❌ Health Check tool failed: {response.status_code}")
                print(f"   Response: {response.text}")
                return False
        except Exception as e:
            print(f"❌ Health Check tool error: {str(e)}")
            return False
    
    def test_chat_query_tool(self) -> bool:
        """Test the chat query tool"""
        try:
            payload = {
                "arguments": {
                    "message": "Hello, this is a test query"
                }
            }
            response = self.session.post(
                f"{self.base_url}/mcp/tools/chat_query",
                json=payload,
                headers={'Content-Type': 'application/json'}
            )
            
            if response.status_code == 200:
                result = response.json()
                print("✅ Chat Query tool executed successfully")
                content = result.get('content', [])
                if content:
                    print(f"   Result: {content[0].get('text', '')[:100]}...")
                return True
            else:
                print(f"❌ Chat Query tool failed: {response.status_code}")
                print(f"   Response: {response.text}")
                return False
        except Exception as e:
            print(f"❌ Chat Query tool error: {str(e)}")
            return False
    
    def test_list_resources(self) -> bool:
        """Test the list resources endpoint"""
        try:
            response = self.session.get(f"{self.base_url}/mcp/resources")
            if response.status_code == 200:
                resources = response.json().get('resources', [])
                print(f"✅ Found {len(resources)} resources:")
                for resource in resources:
                    print(f"   - {resource.get('uri')}: {resource.get('name')}")
                return True
            else:
                print(f"❌ List Resources failed: {response.status_code}")
                return False
        except Exception as e:
            print(f"❌ List Resources error: {str(e)}")
            return False
    
    def test_upload_document_tool(self) -> bool:
        """Test the upload document tool with a sample file"""
        try:
            # Create a simple test document
            test_content = "This is a test document for MCP server testing."
            encoded_content = base64.b64encode(test_content.encode()).decode()
            
            payload = {
                "arguments": {
                    "filename": "test_document.txt",
                    "content": encoded_content,
                    "file_type": "txt",
                    "overwrite": True
                }
            }
            
            response = self.session.post(
                f"{self.base_url}/mcp/tools/upload_document",
                json=payload,
                headers={'Content-Type': 'application/json'}
            )
            
            if response.status_code == 200:
                result = response.json()
                print("✅ Upload Document tool executed successfully")
                content = result.get('content', [])
                if content:
                    print(f"   Result: {content[0].get('text', '')[:100]}...")
                return True
            else:
                print(f"❌ Upload Document tool failed: {response.status_code}")
                print(f"   Response: {response.text}")
                return False
        except Exception as e:
            print(f"❌ Upload Document tool error: {str(e)}")
            return False
    
    def run_all_tests(self) -> Dict[str, bool]:
        """Run all tests and return results"""
        print("🧪 Starting MCP Server Tests")
        print("=" * 50)
        
        tests = {
            "Server Info": self.test_server_info,
            "List Tools": self.test_list_tools,
            "Health Check Tool": self.test_health_check_tool,
            "Chat Query Tool": self.test_chat_query_tool,
            "List Resources": self.test_list_resources,
            "Upload Document Tool": self.test_upload_document_tool
        }
        
        results = {}
        for test_name, test_func in tests.items():
            print(f"\n🔍 Testing: {test_name}")
            results[test_name] = test_func()
        
        print("\n" + "=" * 50)
        print("📊 Test Results Summary:")
        
        passed = sum(1 for result in results.values() if result)
        total = len(results)
        
        for test_name, result in results.items():
            status = "✅ PASS" if result else "❌ FAIL"
            print(f"   {test_name}: {status}")
        
        print(f"\n🎯 Overall: {passed}/{total} tests passed")
        
        if passed == total:
            print("🎉 All tests passed! MCP server is ready for deployment.")
        else:
            print("⚠️  Some tests failed. Please check the server configuration.")
        
        return results

def main():
    """Main test function"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Test HTTP MCP Server')
    parser.add_argument('--url', default='http://localhost:8081', 
                       help='Base URL of the MCP server (default: http://localhost:8081)')
    parser.add_argument('--token', help='Authentication token (optional)')
    parser.add_argument('--test', help='Run specific test only')
    
    args = parser.parse_args()
    
    tester = MCPServerTester(args.url, args.token)
    
    if args.test:
        # Run specific test
        test_methods = {
            'info': tester.test_server_info,
            'tools': tester.test_list_tools,
            'health': tester.test_health_check_tool,
            'chat': tester.test_chat_query_tool,
            'resources': tester.test_list_resources,
            'upload': tester.test_upload_document_tool
        }
        
        if args.test in test_methods:
            print(f"🧪 Running specific test: {args.test}")
            result = test_methods[args.test]()
            sys.exit(0 if result else 1)
        else:
            print(f"❌ Unknown test: {args.test}")
            print(f"Available tests: {', '.join(test_methods.keys())}")
            sys.exit(1)
    else:
        # Run all tests
        results = tester.run_all_tests()
        all_passed = all(results.values())
        sys.exit(0 if all_passed else 1)

if __name__ == "__main__":
    main()
