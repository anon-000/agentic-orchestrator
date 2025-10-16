# Workflow Save API Documentation

## Overview

The Workflow Save API provides a comprehensive endpoint for saving workflow nodes and connections to existing workflows. It includes intelligent upsert functionality that handles existing nodes and connections appropriately.

## Endpoint

```
POST /workflows/{workflow_id}/save
```

## Features

- **Existing Workflow Only**: Only works with existing workflows (workflow_id required)
- **Upsert Support**: Automatically handles existing nodes and connections
- **Comprehensive Response**: Detailed information about what was created/updated
- **Frontend Integration**: Designed for drag-and-drop workflow builders

## Request Format

### Headers
```
Content-Type: application/json
```

### Path Parameters
- `workflow_id` (required): The ID of the existing workflow to update.

### Request Body

```json
{
  "name": "string",
  "description": "string (optional)",
  "status": "string (default: 'draft')",
  "nodes": [
    {
      "id": "string (optional - if provided, will update existing or create with this ID)",
      "type": "string (required)",
      "name": "string (required)",
      "config": "object (optional)",
      "position": {
        "x": "number",
        "y": "number"
      }
    }
  ],
  "connections": [
    {
      "id": "string (optional - if provided, will update existing or create with this ID)",
      "from_node": "string (node ID)",
      "to_node": "string (node ID)",
      "condition": "object (optional)",
      "label": "string (optional)"
    }
  ]
}
```

## Response Format

```json
{
  "workflow_id": "string",
  "nodes_created": "number",
  "nodes_updated": "number",
  "connections_created": "number",
  "connections_updated": "number",
  "message": "string"
}
```

## Usage Examples

### 1. Save Nodes and Connections to Existing Workflow

```bash
curl -X POST "http://localhost:8000/workflows/your-workflow-id/save" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Updated Workflow",
    "description": "Updated description",
    "status": "draft",
    "nodes": [
      {
        "id": "existing-node-id",
        "type": "agentic-worker",
        "name": "Updated Node Name",
        "config": {
          "prompt": "Updated prompt",
          "model": "qwen2:7b",
          "temperature": "0.8"
        },
        "position": {"x": 150, "y": 150}
      }
    ],
    "connections": [
      {
        "from_node": "node-1",
        "to_node": "node-2",
        "label": "Data Flow"
      }
    ]
  }'
```

## Frontend Integration

### JavaScript Example

```javascript
async function saveWorkflow(workflowData, workflowId) {
  const url = `/workflows/${workflowId}/save`;
    
  try {
    const response = await fetch(url, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(workflowData)
    });
    
    if (response.ok) {
      const result = await response.json();
      console.log('Workflow saved:', result);
      return result;
    } else {
      throw new Error(`HTTP error! status: ${response.status}`);
    }
  } catch (error) {
    console.error('Error saving workflow:', error);
    throw error;
  }
}

// Usage in your drag-and-drop workflow builder
function onSaveButtonClick() {
  if (!currentWorkflowId) {
    showErrorMessage('No workflow selected. Please create or load a workflow first.');
    return;
  }
  
  const workflowData = {
    name: "My Workflow",
    description: "Created from frontend",
    status: "draft",
    nodes: getNodesFromCanvas(), // Your function to get nodes
    connections: getConnectionsFromCanvas() // Your function to get connections
  };
  
  saveWorkflow(workflowData, currentWorkflowId)
    .then(result => {
      // Update UI with success message
      showSuccessMessage(result.message);
    })
    .catch(error => {
      // Handle error
      showErrorMessage('Failed to save workflow');
    });
}
```

### React Example

```jsx
import React, { useState } from 'react';

function WorkflowBuilder() {
  const [workflowId, setWorkflowId] = useState(null);
  const [nodes, setNodes] = useState([]);
  const [connections, setConnections] = useState([]);
  const [isSaving, setIsSaving] = useState(false);

  const saveWorkflow = async () => {
    setIsSaving(true);
    
    const workflowData = {
      name: "My Workflow",
      description: "Built with React",
      status: "draft",
      nodes: nodes,
      connections: connections
    };

    try {
        const url = `/api/workflows/${workflowId}/save`;
        
      const response = await fetch(url, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(workflowData)
      });

      if (response.ok) {
        const result = await response.json();
        alert(`Workflow saved! ${result.message}`);
      } else {
        throw new Error('Failed to save workflow');
      }
    } catch (error) {
      console.error('Error:', error);
      alert('Failed to save workflow');
    } finally {
      setIsSaving(false);
    }
  };

  return (
    <div>
      {/* Your workflow builder UI */}
      <button 
        onClick={saveWorkflow} 
        disabled={isSaving}
      >
        {isSaving ? 'Saving...' : 'Save Workflow'}
      </button>
    </div>
  );
}
```

## Node Types Supported

The API supports all standard node types:

- `agentic-worker`: AI-powered processing nodes
- `email-worker`: Email sending nodes
- `api-call-worker`: External API integration nodes
- `webhook-listener`: Webhook receiving nodes
- `scheduler-worker`: Scheduled task nodes
- `human-task`: Human-in-the-loop task nodes

## Connection Types

Connections support:

- **Basic Connections**: Simple from_node to to_node relationships
- **Conditional Connections**: With condition objects for routing logic
- **Labeled Connections**: With descriptive labels for UI display

## Error Handling

The API returns appropriate HTTP status codes:

- `200`: Success
- `400`: Bad Request (invalid data)
- `404`: Workflow not found (when updating)
- `500`: Internal server error

## Database Behavior

### Nodes
- If `id` is provided and node exists: **Update** existing node
- If `id` is provided and node doesn't exist: **Create** new node with provided ID
- If `id` is not provided: **Create** new node with generated ID

### Connections
- If `id` is provided and connection exists: **Update** existing connection
- If `id` is provided and connection doesn't exist: **Create** new connection with provided ID
- If `id` is not provided: **Create** new connection with generated ID

### Workflows
- **Update** existing workflow (workflow_id is required in the path)

## Testing

Use the provided test script to verify the API functionality:

```bash
python test_save_workflow_api.py
```

This script demonstrates:
1. Creating a test workflow first
2. Saving nodes and connections to the existing workflow
3. Updating the workflow with new nodes and connections
4. Retrieving workflow details

## Best Practices

1. **Ensure workflow exists** before calling the save API (workflow_id is required)
2. **Always provide node IDs** when updating existing workflows to ensure proper upsert behavior
3. **Use meaningful names** for nodes and connections to improve workflow readability
4. **Include position data** for proper UI rendering
5. **Handle errors gracefully** in your frontend application
6. **Validate data** before sending to the API

## Migration from Existing APIs

If you're migrating from individual node/connection creation APIs:

**Before (multiple API calls):**
```javascript
// Create workflow first
const workflow = await createWorkflow(workflowData);

// Create each node individually
for (const node of nodes) {
  await createNode(workflow.id, node);
}

// Create each connection individually
for (const connection of connections) {
  await createConnection(workflow.id, connection);
}
```

**After (single API call):**
```javascript
// First create workflow
const workflow = await createWorkflow(workflowData);

// Then save nodes and connections in one call
const result = await saveWorkflow({
  ...workflowData,
  nodes: nodes,
  connections: connections
}, workflow.id);
```

This new API significantly reduces the number of network requests and provides better consistency guarantees.
