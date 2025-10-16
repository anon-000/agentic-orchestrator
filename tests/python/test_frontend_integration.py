#!/usr/bin/env python3
"""
Frontend Integration Test Script
This script tests the updated frontend API calls to ensure they work with the new save endpoint.
"""

import requests
import json
import time

# API endpoint URL (adjust based on your setup)
API_BASE_URL = "http://localhost:8080"  # Frontend API Dashboard port

def test_frontend_integration():
    """Test the complete frontend workflow: create -> save -> publish -> trigger"""
    
    print("🚀 Testing Frontend Integration with New Save API")
    print("=" * 60)
    
    workflow_id = None
    
    try:
        # Step 1: Create workflow (like frontend does)
        print("\n1. Creating workflow (Step 1 - Frontend Create)...")
        workflow_data = {
            "name": "Frontend Test Workflow",
            "description": "Testing frontend integration",
            "status": "draft"
        }
        
        response = requests.post(
            f"{API_BASE_URL}/workflows",
            json=workflow_data,
            headers={"Content-Type": "application/json"}
        )
        
        if response.status_code == 200:
            result = response.json()
            workflow_id = result['workflow_id']
            print(f"✅ Workflow created: {workflow_id}")
        else:
            print(f"❌ Error creating workflow: {response.status_code}")
            print(f"Response: {response.text}")
            return False
        
        # Step 2: Save nodes and connections (like frontend does)
        print("\n2. Saving nodes and connections (Step 2 - Frontend Save)...")
        
        # Sample nodes and connections that frontend would send
        save_data = {
            "name": "Frontend Test Workflow",
            "description": "Testing frontend integration",
            "status": "draft",
            "nodes": [
                {
                    "id": "input-node-1",
                    "type": "input",
                    "name": "Input Data",
                    "config": {
                        "inputName": "user_data",
                        "inputType": "json"
                    },
                    "position": {"x": 100, "y": 100}
                },
                {
                    "id": "agentic-worker-1",
                    "type": "agentic-worker",
                    "name": "Process Data",
                    "config": {
                        "prompt": "Process the input data",
                        "model": "qwen2:7b",
                        "temperature": "0.7"
                    },
                    "position": {"x": 300, "y": 100}
                },
                {
                    "id": "output-node-1",
                    "type": "output",
                    "name": "Output Result",
                    "config": {
                        "outputName": "processed_data",
                        "outputType": "json"
                    },
                    "position": {"x": 500, "y": 100}
                }
            ],
            "connections": [
                {
                    "from_node": "input-node-1",
                    "to_node": "agentic-worker-1",
                    "from_handle": "output",
                    "to_handle": "input"
                },
                {
                    "from_node": "agentic-worker-1",
                    "to_node": "output-node-1",
                    "from_handle": "output",
                    "to_handle": "input"
                }
            ]
        }
        
        response = requests.post(
            f"{API_BASE_URL}/workflows/{workflow_id}/save",
            json=save_data,
            headers={"Content-Type": "application/json"}
        )
        
        if response.status_code == 200:
            result = response.json()
            print(f"✅ Nodes and connections saved successfully!")
            print(f"   Nodes created: {result['nodes_created']}")
            print(f"   Nodes updated: {result['nodes_updated']}")
            print(f"   Connections created: {result['connections_created']}")
            print(f"   Connections updated: {result['connections_updated']}")
            print(f"   Message: {result['message']}")
        else:
            print(f"❌ Error saving nodes/connections: {response.status_code}")
            print(f"Response: {response.text}")
            return False
        
        # Step 3: Verify workflow was saved correctly
        print("\n3. Verifying saved workflow...")
        
        response = requests.get(f"{API_BASE_URL}/workflows/{workflow_id}")
        
        if response.status_code == 200:
            workflow = response.json()
            print(f"✅ Workflow retrieved successfully!")
            print(f"   Name: {workflow['name']}")
            print(f"   Status: {workflow['status']}")
            print(f"   Nodes: {len(workflow['nodes'])}")
            print(f"   Connections: {len(workflow['connections'])}")
            
            # Verify nodes
            print("\n   Nodes:")
            for node in workflow['nodes']:
                print(f"     - {node['name']} ({node['type']}) at ({node['position']['x']}, {node['position']['y']})")
            
            # Verify connections
            print("\n   Connections:")
            for conn in workflow['connections']:
                print(f"     - {conn['from_node']} -> {conn['to_node']}")
                
        else:
            print(f"❌ Error retrieving workflow: {response.status_code}")
            print(f"Response: {response.text}")
            return False
        
        # Step 4: Test publish workflow (like frontend does)
        print("\n4. Publishing workflow (Step 3 - Frontend Publish)...")
        
        response = requests.post(
            f"{API_BASE_URL}/workflows/{workflow_id}/publish",
            headers={"Content-Type": "application/json"}
        )
        
        if response.status_code == 200:
            result = response.json()
            print(f"✅ Workflow published successfully!")
            print(f"   Status: {result.get('status', 'published')}")
        else:
            print(f"❌ Error publishing workflow: {response.status_code}")
            print(f"Response: {response.text}")
            return False
        
        # Step 5: Test trigger workflow (like frontend does)
        print("\n5. Triggering workflow (Step 4 - Frontend Trigger)...")
        
        trigger_data = {
            "input": {"test_data": "frontend integration test"},
            "trigger_type": "manual",
            "external_ref": f"frontend-test-{int(time.time())}"
        }
        
        response = requests.post(
            f"{API_BASE_URL}/workflows/{workflow_id}/trigger",
            json=trigger_data,
            headers={"Content-Type": "application/json"}
        )
        
        if response.status_code == 200:
            result = response.json()
            print(f"✅ Workflow triggered successfully!")
            print(f"   Status: {result.get('status', 'triggered')}")
            print(f"   Workflow ID: {result.get('workflow_id', workflow_id)}")
        else:
            print(f"❌ Error triggering workflow: {response.status_code}")
            print(f"Response: {response.text}")
            return False
        
        print(f"\n🎉 Frontend Integration Test PASSED!")
        print(f"   Workflow ID: {workflow_id}")
        print(f"   All steps completed successfully")
        return True
        
    except requests.exceptions.ConnectionError:
        print("❌ Connection error: Make sure the API Dashboard service is running on port 8080")
        return False
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        return False

def test_save_only_scenario():
    """Test the save-only scenario (when workflow already exists)"""
    
    print("\n" + "=" * 60)
    print("🔄 Testing Save-Only Scenario (Existing Workflow)")
    print("=" * 60)
    
    try:
        # First create a workflow
        workflow_data = {
            "name": "Existing Workflow Test",
            "description": "Testing save-only scenario",
            "status": "draft"
        }
        
        response = requests.post(
            f"{API_BASE_URL}/workflows",
            json=workflow_data,
            headers={"Content-Type": "application/json"}
        )
        
        if response.status_code != 200:
            print(f"❌ Error creating workflow for save test: {response.status_code}")
            return False
        
        workflow_id = response.json()['workflow_id']
        print(f"✅ Created workflow for save test: {workflow_id}")
        
        # Now test saving nodes and connections to existing workflow
        save_data = {
            "name": "Updated Existing Workflow",
            "description": "Updated description",
            "status": "draft",
            "nodes": [
                {
                    "id": "existing-node-1",
                    "type": "agentic-worker",
                    "name": "Updated Node",
                    "config": {
                        "prompt": "Updated prompt",
                        "model": "qwen2:7b",
                        "temperature": "0.8"
                    },
                    "position": {"x": 200, "y": 200}
                }
            ],
            "connections": []
        }
        
        response = requests.post(
            f"{API_BASE_URL}/workflows/{workflow_id}/save",
            json=save_data,
            headers={"Content-Type": "application/json"}
        )
        
        if response.status_code == 200:
            result = response.json()
            print(f"✅ Save-only scenario PASSED!")
            print(f"   Nodes created: {result['nodes_created']}")
            print(f"   Nodes updated: {result['nodes_updated']}")
            print(f"   Message: {result['message']}")
            return True
        else:
            print(f"❌ Error in save-only scenario: {response.status_code}")
            print(f"Response: {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ Unexpected error in save-only test: {e}")
        return False

if __name__ == "__main__":
    print("🧪 Frontend Integration Test Suite")
    print("This tests the updated frontend API calls")
    print("Make sure API Dashboard service is running on port 8080")
    print()
    
    # Test 1: Complete frontend workflow
    success1 = test_frontend_integration()
    
    # Test 2: Save-only scenario
    success2 = test_save_only_scenario()
    
    print("\n" + "=" * 60)
    print("📊 Test Results Summary")
    print("=" * 60)
    print(f"Complete Workflow Test: {'✅ PASSED' if success1 else '❌ FAILED'}")
    print(f"Save-Only Scenario Test: {'✅ PASSED' if success2 else '❌ FAILED'}")
    
    if success1 and success2:
        print("\n🎉 All Frontend Integration Tests PASSED!")
        print("The frontend is ready to use the new save API!")
    else:
        print("\n❌ Some tests failed. Check the API Dashboard service.")
    
    print("\n✨ Test completed!")
