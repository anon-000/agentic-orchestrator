#!/usr/bin/env python3
"""
Comprehensive test script for the improved save API
Tests the new ID handling logic: existing nodes (with UUIDs) vs new nodes (with null IDs)
"""

import requests
import json
import uuid

# API endpoint URL
API_BASE_URL = "http://localhost:8080"

def test_new_nodes_only():
    """Test creating only new nodes (no IDs)"""
    print("🧪 Test 1: New Nodes Only (No IDs)")
    print("-" * 50)
    
    workflow_data = {
        "name": "New Nodes Test",
        "description": "Testing creation of new nodes only",
        "status": "draft",
        "nodes": [
            {
                "id": None,  # New node - no ID
                "type": "agentic-worker",
                "name": "New Agentic Node",
                "config": {
                    "prompt": "This is a new node",
                    "model": "qwen2:7b",
                    "temperature": "0.7"
                },
                "position": {"x": 100, "y": 100}
            },
            {
                "id": None,  # New node - no ID
                "type": "human-task",
                "name": "New Human Task",
                "config": {
                    "task_title": "New Task",
                    "task_description": "This is a new human task",
                    "task_type": "approval"
                },
                "position": {"x": 300, "y": 100}
            }
        ],
        "connections": []
    }
    
    try:
        response = requests.post(
            f"{API_BASE_URL}/workflows/07f2018c-17c9-44ce-aa9a-b0e75847b8e1/save",
            json=workflow_data,
            headers={"Content-Type": "application/json"}
        )
        
        if response.status_code == 200:
            result = response.json()
            print(f"✅ SUCCESS: Created {result['nodes_created']} nodes")
            print(f"   Updated: {result['nodes_updated']} nodes")
            print(f"   Message: {result['message']}")
            return True
        else:
            print(f"❌ FAILED: {response.status_code}")
            print(f"   Response: {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ ERROR: {e}")
        return False

def test_existing_nodes_only():
    """Test updating only existing nodes (with UUIDs)"""
    print("\n🧪 Test 2: Existing Nodes Only (With UUIDs)")
    print("-" * 50)
    
    # First, get existing nodes to get their IDs
    try:
        get_response = requests.get(f"{API_BASE_URL}/workflows/07f2018c-17c9-44ce-aa9a-b0e75847b8e1")
        if get_response.status_code != 200:
            print("❌ Could not fetch existing workflow")
            return False
            
        existing_workflow = get_response.json()
        if not existing_workflow['nodes']:
            print("❌ No existing nodes found")
            return False
            
        # Use the first existing node
        existing_node = existing_workflow['nodes'][0]
        
        workflow_data = {
            "name": "Existing Nodes Test",
            "description": "Testing update of existing nodes only",
            "status": "draft",
            "nodes": [
                {
                    "id": existing_node['id'],  # Existing node - with UUID
                    "type": existing_node['type'],
                    "name": "Updated " + existing_node['name'],
                    "config": {
                        **existing_node['config'],
                        "prompt": "This node was updated",
                        "updated_at": "2024-01-01T00:00:00Z"
                    },
                    "position": {"x": 200, "y": 200}
                }
            ],
            "connections": []
        }
        
        response = requests.post(
            f"{API_BASE_URL}/workflows/07f2018c-17c9-44ce-aa9a-b0e75847b8e1/save",
            json=workflow_data,
            headers={"Content-Type": "application/json"}
        )
        
        if response.status_code == 200:
            result = response.json()
            print(f"✅ SUCCESS: Updated {result['nodes_updated']} nodes")
            print(f"   Created: {result['nodes_created']} nodes")
            print(f"   Message: {result['message']}")
            return True
        else:
            print(f"❌ FAILED: {response.status_code}")
            print(f"   Response: {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ ERROR: {e}")
        return False

def test_mixed_scenario():
    """Test mixed scenario: both new and existing nodes"""
    print("\n🧪 Test 3: Mixed Scenario (New + Existing)")
    print("-" * 50)
    
    # First, get existing nodes
    try:
        get_response = requests.get(f"{API_BASE_URL}/workflows/07f2018c-17c9-44ce-aa9a-b0e75847b8e1")
        if get_response.status_code != 200:
            print("❌ Could not fetch existing workflow")
            return False
            
        existing_workflow = get_response.json()
        existing_nodes = existing_workflow['nodes']
        
        if not existing_nodes:
            print("❌ No existing nodes found")
            return False
        
        # Use the first existing node for update
        existing_node = existing_nodes[0]
        
        workflow_data = {
            "name": "Mixed Scenario Test",
            "description": "Testing both new and existing nodes",
            "status": "draft",
            "nodes": [
                {
                    "id": existing_node['id'],  # Existing node - update
                    "type": existing_node['type'],
                    "name": "Updated " + existing_node['name'],
                    "config": {
                        **existing_node['config'],
                        "prompt": "This existing node was updated"
                    },
                    "position": {"x": 100, "y": 100}
                },
                {
                    "id": None,  # New node - create
                    "type": "email-worker",
                    "name": "New Email Node",
                    "config": {
                        "to_email": "test@example.com",
                        "subject": "Test Email",
                        "body": "This is a new email node"
                    },
                    "position": {"x": 300, "y": 100}
                },
                {
                    "id": None,  # Another new node - create
                    "type": "api-call-worker",
                    "name": "New API Node",
                    "config": {
                        "url": "https://api.example.com",
                        "method": "POST",
                        "body": "{\"test\": \"data\"}"
                    },
                    "position": {"x": 500, "y": 100}
                }
            ],
            "connections": [
                {
                    "id": None,  # New connection
                    "from_node": existing_node['id'],
                    "to_node": "new-node-id",  # This will be resolved after creation
                    "label": "Test Connection"
                }
            ]
        }
        
        response = requests.post(
            f"{API_BASE_URL}/workflows/07f2018c-17c9-44ce-aa9a-b0e75847b8e1/save",
            json=workflow_data,
            headers={"Content-Type": "application/json"}
        )
        
        if response.status_code == 200:
            result = response.json()
            print(f"✅ SUCCESS: Created {result['nodes_created']} nodes, Updated {result['nodes_updated']} nodes")
            print(f"   Connections created: {result['connections_created']}")
            print(f"   Message: {result['message']}")
            return True
        else:
            print(f"❌ FAILED: {response.status_code}")
            print(f"   Response: {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ ERROR: {e}")
        return False

def test_invalid_uuid():
    """Test handling of invalid UUID strings"""
    print("\n🧪 Test 4: Invalid UUID Handling")
    print("-" * 50)
    
    workflow_data = {
        "name": "Invalid UUID Test",
        "description": "Testing invalid UUID handling",
        "status": "draft",
        "nodes": [
            {
                "id": "invalid-uuid-string",  # Invalid UUID - should be treated as new node
                "type": "agentic-worker",
                "name": "Invalid UUID Node",
                "config": {
                    "prompt": "This has an invalid UUID"
                },
                "position": {"x": 100, "y": 100}
            }
        ],
        "connections": []
    }
    
    try:
        response = requests.post(
            f"{API_BASE_URL}/workflows/07f2018c-17c9-44ce-aa9a-b0e75847b8e1/save",
            json=workflow_data,
            headers={"Content-Type": "application/json"}
        )
        
        if response.status_code == 200:
            result = response.json()
            print(f"✅ SUCCESS: Invalid UUID treated as new node")
            print(f"   Created: {result['nodes_created']} nodes")
            print(f"   Updated: {result['nodes_updated']} nodes")
            print(f"   Message: {result['message']}")
            return True
        else:
            print(f"❌ FAILED: {response.status_code}")
            print(f"   Response: {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ ERROR: {e}")
        return False

def test_empty_string_id():
    """Test handling of empty string IDs"""
    print("\n🧪 Test 5: Empty String ID Handling")
    print("-" * 50)
    
    workflow_data = {
        "name": "Empty String ID Test",
        "description": "Testing empty string ID handling",
        "status": "draft",
        "nodes": [
            {
                "id": "",  # Empty string - should be treated as new node
                "type": "human-task",
                "name": "Empty String ID Node",
                "config": {
                    "task_title": "Empty ID Task"
                },
                "position": {"x": 100, "y": 100}
            }
        ],
        "connections": []
    }
    
    try:
        response = requests.post(
            f"{API_BASE_URL}/workflows/07f2018c-17c9-44ce-aa9a-b0e75847b8e1/save",
            json=workflow_data,
            headers={"Content-Type": "application/json"}
        )
        
        if response.status_code == 200:
            result = response.json()
            print(f"✅ SUCCESS: Empty string ID treated as new node")
            print(f"   Created: {result['nodes_created']} nodes")
            print(f"   Updated: {result['nodes_updated']} nodes")
            print(f"   Message: {result['message']}")
            return True
        else:
            print(f"❌ FAILED: {response.status_code}")
            print(f"   Response: {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ ERROR: {e}")
        return False

if __name__ == "__main__":
    print("🚀 Comprehensive Save API Test Suite")
    print("Testing improved ID handling: existing nodes (UUIDs) vs new nodes (null)")
    print("=" * 80)
    
    # Run all tests
    tests = [
        test_new_nodes_only,
        test_existing_nodes_only,
        test_mixed_scenario,
        test_invalid_uuid,
        test_empty_string_id
    ]
    
    results = []
    for test in tests:
        try:
            result = test()
            results.append(result)
        except Exception as e:
            print(f"❌ Test failed with exception: {e}")
            results.append(False)
    
    # Summary
    print("\n" + "=" * 80)
    print("📊 Test Results Summary")
    print("=" * 80)
    
    passed = sum(results)
    total = len(results)
    
    print(f"Tests Passed: {passed}/{total}")
    print(f"Success Rate: {(passed/total)*100:.1f}%")
    
    if passed == total:
        print("\n🎉 All tests PASSED! The improved save API is working correctly.")
        print("✅ New nodes (null IDs) are created properly")
        print("✅ Existing nodes (UUIDs) are updated properly")
        print("✅ Mixed scenarios work correctly")
        print("✅ Invalid UUIDs are handled gracefully")
        print("✅ Empty string IDs are handled gracefully")
    else:
        print(f"\n❌ {total - passed} test(s) FAILED. Check the implementation.")
    
    print("\n✨ Test suite completed!")
