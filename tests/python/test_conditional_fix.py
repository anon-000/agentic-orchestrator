#!/usr/bin/env python3
"""
Test script to verify the conditional node fix
"""
import asyncio
import json
import uuid
from services.api_dashboard.src.db import create_workflow_connections, list_connections
from services.api_dashboard.src.state.db import AsyncSessionLocal
from services.api_dashboard.src.state.models import Node, NodeConnection

async def test_conditional_fix():
    """Test that node connections are created properly for conditional workflows"""
    
    # This would be your workflow ID from the database
    workflow_id = "your-workflow-id-here"  # Replace with actual workflow ID
    
    print(f"Testing conditional node fix for workflow: {workflow_id}")
    
    # Create connections
    await create_workflow_connections(workflow_id)
    
    # List connections to verify they were created
    connections = await list_connections(workflow_id)
    
    print(f"Created {len(connections)} connections:")
    for conn in connections:
        print(f"  - {conn['label']}: {conn['from_node']} -> {conn['to_node']}")
        print(f"    Condition: {conn['condition']}")
    
    # Check if we have connections from conditional node
    conditional_connections = [c for c in connections if c['condition'].get('type') == 'rule_match']
    print(f"\nFound {len(conditional_connections)} conditional connections")
    
    if conditional_connections:
        print("✅ Conditional connections created successfully!")
        return True
    else:
        print("❌ No conditional connections found")
        return False

if __name__ == "__main__":
    asyncio.run(test_conditional_fix())
