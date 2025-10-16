#!/usr/bin/env python3
"""
Test script for the new workflow save API endpoint.
This demonstrates how to save workflow nodes and connections.
"""

import requests
import json

# API endpoint URL (adjust based on your setup)
API_BASE_URL = "http://localhost:8000"  # Default FastAPI port

def create_test_workflow():
    """Create a test workflow first (using existing create endpoint)"""
    
    workflow_data = {
        "name": "Test Workflow",
        "description": "Created for testing save API",
        "status": "draft"
    }
    
    try:
        response = requests.post(
            f"{API_BASE_URL}/workflows",
            json=workflow_data,
            headers={"Content-Type": "application/json"}
        )
        
        if response.status_code == 200:
            result = response.json()
            print(f"✅ Test workflow created with ID: {result['workflow_id']}")
            return result['workflow_id']
        else:
            print(f"❌ Error creating test workflow: {response.status_code}")
            print(f"Response: {response.text}")
            return None
            
    except Exception as e:
        print(f"❌ Unexpected error creating workflow: {e}")
        return None

def test_save_workflow(workflow_id):
    """Test saving nodes and connections to an existing workflow"""
    
    # Sample workflow data matching the user's example
    workflow_data = {
        "name": "hello",
        "description": "Updated from VectorShift Pipeline Builder",
        "status": "draft",
        "nodes": [
            {
                "id": "agentic-worker-1",
                "type": "agentic-worker",
                "name": "Analyze the input data and provide insights.",
                "config": {
                    "id": "agentic-worker-1",
                    "nodeType": "agentic-worker",
                    "prompt": "Analyze the input data and provide insights.",
                    "model": "qwen2:7b",
                    "temperature": "0.7"
                },
                "position": {
                    "x": 169.05042016806723,
                    "y": 205.9663865546219
                }
            },
            {
                "id": "human-task-1",
                "type": "human-task",
                "name": "human-task",
                "config": {
                    "id": "human-task-1",
                    "nodeType": "human-task",
                    "task_title": "",
                    "task_description": "",
                    "task_type": "approval",
                    "instructions": "",
                    "timeout_hours": "24"
                },
                "position": {
                    "x": 603.2268907563025,
                    "y": 216.13445378151263
                }
            }
        ],
        "connections": []
    }
    
    try:
        # Make the API call with workflow_id in the path
        response = requests.post(
            f"{API_BASE_URL}/workflows/{workflow_id}/save",
            json=workflow_data,
            headers={"Content-Type": "application/json"}
        )
        
        if response.status_code == 200:
            result = response.json()
            print("✅ Workflow saved successfully!")
            print(f"Workflow ID: {result['workflow_id']}")
            print(f"Nodes created: {result['nodes_created']}")
            print(f"Nodes updated: {result['nodes_updated']}")
            print(f"Connections created: {result['connections_created']}")
            print(f"Connections updated: {result['connections_updated']}")
            print(f"Message: {result['message']}")
            return True
        else:
            print(f"❌ Error: {response.status_code}")
            print(f"Response: {response.text}")
            return False
            
    except requests.exceptions.ConnectionError:
        print("❌ Connection error: Make sure the API server is running")
        return False
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        return False

def test_update_workflow(workflow_id):
    """Test updating an existing workflow"""
    
    # Updated workflow data with new nodes and connections
    updated_data = {
        "name": "hello",
        "description": "Updated workflow with connections",
        "status": "draft",
        "nodes": [
            {
                "id": "agentic-worker-1",  # Existing node - will be updated
                "type": "agentic-worker",
                "name": "Updated analysis node",
                "config": {
                    "id": "agentic-worker-1",
                    "nodeType": "agentic-worker",
                    "prompt": "Updated prompt for analysis",
                    "model": "qwen2:7b",
                    "temperature": "0.8"
                },
                "position": {
                    "x": 200,
                    "y": 200
                }
            },
            {
                "id": "human-task-1",  # Existing node - will be updated
                "type": "human-task",
                "name": "Updated human task",
                "config": {
                    "id": "human-task-1",
                    "nodeType": "human-task",
                    "task_title": "Review Analysis",
                    "task_description": "Review the analysis results",
                    "task_type": "approval",
                    "instructions": "Please review the analysis",
                    "timeout_hours": "48"
                },
                "position": {
                    "x": 600,
                    "y": 200
                }
            },
            {
                # New node - will be created
                "type": "email-worker",
                "name": "Send notification email",
                "config": {
                    "nodeType": "email-worker",
                    "subject": "Analysis Complete",
                    "template": "analysis_complete"
                },
                "position": {
                    "x": 400,
                    "y": 400
                }
            }
        ],
        "connections": [
            {
                "from_node": "agentic-worker-1",
                "to_node": "human-task-1",
                "label": "Analysis to Review"
            },
            {
                "from_node": "human-task-1",
                "to_node": "email-worker-1",  # This will be the ID of the new email node
                "label": "Approved to Email"
            }
        ]
    }
    
    try:
        # Make the API call with workflow_id in the path
        response = requests.post(
            f"{API_BASE_URL}/workflows/{workflow_id}/save",
            json=updated_data,
            headers={"Content-Type": "application/json"}
        )
        
        if response.status_code == 200:
            result = response.json()
            print("\n✅ Workflow updated successfully!")
            print(f"Workflow ID: {result['workflow_id']}")
            print(f"Nodes created: {result['nodes_created']}")
            print(f"Nodes updated: {result['nodes_updated']}")
            print(f"Connections created: {result['connections_created']}")
            print(f"Connections updated: {result['connections_updated']}")
            print(f"Message: {result['message']}")
        else:
            print(f"❌ Error: {response.status_code}")
            print(f"Response: {response.text}")
            
    except Exception as e:
        print(f"❌ Unexpected error: {e}")

def test_get_workflow(workflow_id):
    """Test retrieving the saved workflow"""
    
    try:
        response = requests.get(f"{API_BASE_URL}/workflows/{workflow_id}")
        
        if response.status_code == 200:
            workflow = response.json()
            print(f"\n📋 Retrieved workflow: {workflow['name']}")
            print(f"Description: {workflow['description']}")
            print(f"Status: {workflow['status']}")
            print(f"Nodes: {len(workflow['nodes'])}")
            print(f"Connections: {len(workflow['connections'])}")
            
            print("\nNodes:")
            for node in workflow['nodes']:
                print(f"  - {node['name']} ({node['type']}) at ({node['position']['x']}, {node['position']['y']})")
            
            print("\nConnections:")
            for conn in workflow['connections']:
                print(f"  - {conn['from_node']} -> {conn['to_node']} ({conn.get('label', 'No label')})")
                
        else:
            print(f"❌ Error retrieving workflow: {response.status_code}")
            print(f"Response: {response.text}")
            
    except Exception as e:
        print(f"❌ Unexpected error: {e}")

if __name__ == "__main__":
    print("🚀 Testing Workflow Save API")
    print("=" * 50)
    
    # Step 1: Create a test workflow first
    print("\n1. Creating test workflow...")
    workflow_id = create_test_workflow()
    
    if workflow_id:
        # Test 2: Save nodes and connections to existing workflow
        print("\n2. Testing workflow save...")
        test_save_workflow(workflow_id)
        
        # Test 3: Update existing workflow
        print("\n3. Testing workflow update...")
        test_update_workflow(workflow_id)
        
        # Test 4: Retrieve workflow
        print("\n4. Testing workflow retrieval...")
        test_get_workflow(workflow_id)
    
    print("\n✨ Test completed!")
