"""
A2A Integration Test

Tests the complete A2A foundation to ensure all components work together.
Run this to verify A2A is ready before proceeding to Sprint 2.

Usage:
    cd SCB_Agents/earningsai-backend
    python3 -m a2a.test_a2a_integration
"""

import sys
import os

# Set development mode BEFORE importing A2A modules
os.environ['A2A_DEV_MODE'] = 'true'
os.environ['A2A_AUTH_REQUIRED'] = 'false'

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from flask import Flask
import json

# Import A2A components
from a2a.card_server import register_card_routes
from a2a.a2a_server import register_a2a_routes

def run_integration_tests():
    """Run comprehensive integration tests for A2A foundation."""
    
    print("\n" + "="*70)
    print("A2A INTEGRATION TEST SUITE")
    print("="*70)
    print("\nTesting A2A foundation components working together...\n")
    
    # Create Flask app
    app = Flask(__name__)
    
    # Register A2A routes
    try:
        register_card_routes(app)
        register_a2a_routes(app)
        print("✅ A2A routes registered successfully")
    except Exception as e:
        print(f"❌ Failed to register routes: {e}")
        return False
    
    # Test with Flask test client
    with app.test_client() as client:
        test_results = []
        
        # TEST 1: Agent Card Discovery
        print("\n" + "-"*70)
        print("TEST 1: Agent Card Discovery")
        print("-"*70)
        try:
            response = client.get('/a2a/card')
            if response.status_code == 200:
                data = response.get_json()
                agent_id = data.get('agentCard', {}).get('id')
                capabilities = data.get('agentCard', {}).get('capabilities', [])
                
                print(f"✅ GET /a2a/card - Status: {response.status_code}")
                print(f"   Agent ID: {agent_id}")
                print(f"   Capabilities: {len(capabilities)}")
                for cap in capabilities:
                    print(f"      - {cap['name']}")
                test_results.append(('Agent Card Discovery', True))
            else:
                print(f"❌ GET /a2a/card - Status: {response.status_code}")
                test_results.append(('Agent Card Discovery', False))
        except Exception as e:
            print(f"❌ Agent Card Discovery failed: {e}")
            test_results.append(('Agent Card Discovery', False))
        
        # TEST 2: Capability Details
        print("\n" + "-"*70)
        print("TEST 2: Capability Details Retrieval")
        print("-"*70)
        try:
            response = client.get('/a2a/card/capability/vector_search')
            if response.status_code == 200:
                data = response.get_json()
                capability = data.get('capability', {})
                
                print(f"✅ GET /a2a/card/capability/vector_search - Status: {response.status_code}")
                print(f"   Capability: {capability.get('name')}")
                print(f"   Description: {capability.get('description')[:60]}...")
                print(f"   Has Input Schema: {bool(capability.get('input_schema'))}")
                print(f"   Has Output Schema: {bool(capability.get('output_schema'))}")
                test_results.append(('Capability Details', True))
            else:
                print(f"❌ Capability Details - Status: {response.status_code}")
                test_results.append(('Capability Details', False))
        except Exception as e:
            print(f"❌ Capability Details failed: {e}")
            test_results.append(('Capability Details', False))
        
        # TEST 3: Health Check
        print("\n" + "-"*70)
        print("TEST 3: Health Check")
        print("-"*70)
        try:
            response = client.get('/a2a/health')
            if response.status_code == 200:
                data = response.get_json()
                
                print(f"✅ GET /a2a/health - Status: {response.status_code}")
                print(f"   Agent Status: {data.get('status')}")
                print(f"   Available: {data.get('available')}")
                print(f"   Version: {data.get('version')}")
                test_results.append(('Health Check', True))
            else:
                print(f"❌ Health Check - Status: {response.status_code}")
                test_results.append(('Health Check', False))
        except Exception as e:
            print(f"❌ Health Check failed: {e}")
            test_results.append(('Health Check', False))
        
        # TEST 4: Execute Capability (Sync)
        print("\n" + "-"*70)
        print("TEST 4: Execute Capability (Synchronous)")
        print("-"*70)
        try:
            request_data = {
                'capability': 'vector_search',
                'parameters': {
                    'query': 'test earnings data',
                    'top_k': 5
                },
                'async': False
            }
            response = client.post('/a2a/execute',
                json=request_data,
                content_type='application/json'
            )
            
            if response.status_code == 200:
                data = response.get_json()
                
                print(f"✅ POST /a2a/execute (sync) - Status: {response.status_code}")
                print(f"   Task ID: {data.get('task_id')}")
                print(f"   Task Status: {data.get('status')}")
                print(f"   Result Available: {bool(data.get('result'))}")
                if data.get('result'):
                    result = data['result']
                    print(f"   Result Status: {result.get('status')}")
                    print(f"   Results Count: {len(result.get('results', []))}")
                test_results.append(('Execute Sync', True))
                task_id = data.get('task_id')
            else:
                print(f"❌ Execute Sync - Status: {response.status_code}")
                test_results.append(('Execute Sync', False))
                task_id = None
        except Exception as e:
            print(f"❌ Execute Sync failed: {e}")
            test_results.append(('Execute Sync', False))
            task_id = None
        
        # TEST 5: Execute Capability (Async)
        print("\n" + "-"*70)
        print("TEST 5: Execute Capability (Asynchronous)")
        print("-"*70)
        try:
            request_data = {
                'capability': 'document_processing',
                'parameters': {
                    'document_url': 'https://example.com/test.pdf',
                    'document_type': 'pdf'
                },
                'async': True
            }
            response = client.post('/a2a/execute',
                json=request_data,
                content_type='application/json'
            )
            
            if response.status_code == 202:
                data = response.get_json()
                
                print(f"✅ POST /a2a/execute (async) - Status: {response.status_code}")
                print(f"   Task ID: {data.get('task_id')}")
                print(f"   Task Status: {data.get('status')}")
                print(f"   Status URL: {data.get('status_url')}")
                test_results.append(('Execute Async', True))
                async_task_id = data.get('task_id')
            else:
                print(f"❌ Execute Async - Status: {response.status_code}")
                test_results.append(('Execute Async', False))
                async_task_id = None
        except Exception as e:
            print(f"❌ Execute Async failed: {e}")
            test_results.append(('Execute Async', False))
            async_task_id = None
        
        # TEST 6: Task Status Check
        if task_id:
            print("\n" + "-"*70)
            print("TEST 6: Task Status Check")
            print("-"*70)
            try:
                response = client.get(f'/a2a/status/{task_id}')
                
                if response.status_code == 200:
                    data = response.get_json()
                    
                    print(f"✅ GET /a2a/status/{task_id} - Status: {response.status_code}")
                    print(f"   Task Status: {data.get('status')}")
                    print(f"   Capability: {data.get('capability')}")
                    print(f"   Has Result: {data.get('has_result')}")
                    test_results.append(('Task Status', True))
                else:
                    print(f"❌ Task Status - Status: {response.status_code}")
                    test_results.append(('Task Status', False))
            except Exception as e:
                print(f"❌ Task Status failed: {e}")
                test_results.append(('Task Status', False))
        
        # TEST 7: Task Result Retrieval
        if task_id:
            print("\n" + "-"*70)
            print("TEST 7: Task Result Retrieval")
            print("-"*70)
            try:
                response = client.get(f'/a2a/result/{task_id}')
                
                if response.status_code == 200:
                    data = response.get_json()
                    
                    print(f"✅ GET /a2a/result/{task_id} - Status: {response.status_code}")
                    print(f"   Task Status: {data.get('status')}")
                    print(f"   Result Available: {bool(data.get('result'))}")
                    test_results.append(('Task Result', True))
                else:
                    print(f"❌ Task Result - Status: {response.status_code}")
                    test_results.append(('Task Result', False))
            except Exception as e:
                print(f"❌ Task Result failed: {e}")
                test_results.append(('Task Result', False))
        
        # TEST 8: All Capabilities Test
        print("\n" + "-"*70)
        print("TEST 8: All Capabilities")
        print("-"*70)
        all_capabilities = [
            'document_processing',
            'vector_search',
            'excel_analysis',
            'dublin_core_metadata'
        ]
        
        capabilities_tested = 0
        for capability in all_capabilities:
            try:
                request_data = {
                    'capability': capability,
                    'parameters': {},
                    'async': False
                }
                response = client.post('/a2a/execute',
                    json=request_data,
                    content_type='application/json'
                )
                
                if response.status_code == 200:
                    print(f"   ✅ {capability} - Working")
                    capabilities_tested += 1
                else:
                    print(f"   ❌ {capability} - Failed ({response.status_code})")
            except Exception as e:
                print(f"   ❌ {capability} - Error: {e}")
        
        print(f"\n   Capabilities Working: {capabilities_tested}/{len(all_capabilities)}")
        test_results.append(('All Capabilities', capabilities_tested == len(all_capabilities)))
    
    # Summary
    print("\n" + "="*70)
    print("TEST SUMMARY")
    print("="*70)
    
    passed = sum(1 for _, result in test_results if result)
    total = len(test_results)
    
    for test_name, result in test_results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status} - {test_name}")
    
    print(f"\nTotal: {passed}/{total} tests passed")
    
    if passed == total:
        print("\n" + "="*70)
        print("🎉 ALL TESTS PASSED - A2A FOUNDATION IS READY!")
        print("="*70)
        print("\n✅ You can proceed to Sprint 2: Integration with real agents")
        print("\nNext Steps:")
        print("1. Integrate a2a_server.py with supervisor_agent.py")
        print("2. Replace mock responses with real capability handlers")
        print("3. Register A2A routes in main server.py")
        print("4. Add environment variables for production")
        print("\n")
        return True
    else:
        print("\n" + "="*70)
        print("⚠️  SOME TESTS FAILED - REVIEW BEFORE PROCEEDING")
        print("="*70)
        print("\n")
        return False


if __name__ == '__main__':
    success = run_integration_tests()
    sys.exit(0 if success else 1)
