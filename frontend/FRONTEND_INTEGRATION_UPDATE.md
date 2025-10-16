# Frontend Integration Update

## Overview

The frontend has been updated to work with the new workflow save API structure. The key change is separating workflow creation from node/connection saving into two distinct API calls.

## Changes Made

### 1. **WorkflowBuilder.js** - Main Workflow Builder Component

#### Updated Functions:

**New Function: `saveWorkflowNodesAndConnections(workflowId)`**
- Replaces the old `updateWorkflow()` function
- Uses the new `POST /workflows/{workflow_id}/save` endpoint
- Sends nodes and connections data to the backend

**Updated Function: `handleSave()`**
- **Step 1**: If no workflow exists, create one using `POST /workflows`
- **Step 2**: If workflow exists, save nodes/connections using `POST /workflows/{id}/save`
- Provides detailed feedback about what was created/updated

#### Before vs After:

**Before:**
```javascript
// Single API call that handled everything
await updateWorkflow(currentWorkflowId);
```

**After:**
```javascript
if (!currentWorkflowId) {
  // Step 1: Create workflow
  currentWorkflowId = await createWorkflow();
} else {
  // Step 2: Save nodes and connections
  const result = await saveWorkflowNodesAndConnections(currentWorkflowId);
}
```

### 2. **submit.js** - Submit/Execute Component

#### Updated Functions:

**Updated Function: `createWorkflow()`**
- Now only creates the workflow metadata (name, description, status)
- No longer includes nodes and connections

**New Function: `saveWorkflowNodesAndConnections(workflowId)`**
- Handles saving nodes and connections to existing workflow
- Uses the new save endpoint

**Updated Function: `handleSubmit()`**
- **Step 1**: Create workflow if not exists
- **Step 2**: Save nodes and connections to workflow
- **Step 3**: Publish workflow if not published
- **Step 4**: Trigger workflow execution

#### Before vs After:

**Before:**
```javascript
// Step 1: Create workflow with nodes/connections
currentWorkflowId = await createWorkflow();
// Step 2: Publish
await publishWorkflow(currentWorkflowId);
// Step 3: Trigger
await triggerWorkflow(currentWorkflowId);
```

**After:**
```javascript
// Step 1: Create workflow (metadata only)
currentWorkflowId = await createWorkflow();
// Step 2: Save nodes and connections
await saveWorkflowNodesAndConnections(currentWorkflowId);
// Step 3: Publish
await publishWorkflow(currentWorkflowId);
// Step 4: Trigger
await triggerWorkflow(currentWorkflowId);
```

## API Endpoints Used

### 1. **Create Workflow**
```
POST /workflows
```
- **Purpose**: Create new workflow with metadata only
- **Body**: `{name, description, status}`
- **Response**: `{workflow_id}`

### 2. **Save Nodes and Connections**
```
POST /workflows/{workflow_id}/save
```
- **Purpose**: Save/update nodes and connections for existing workflow
- **Body**: `{name, description, status, nodes[], connections[]}`
- **Response**: `{workflow_id, nodes_created, nodes_updated, connections_created, connections_updated, message}`

### 3. **Publish Workflow**
```
POST /workflows/{workflow_id}/publish
```
- **Purpose**: Publish workflow for execution
- **Response**: `{status}`

### 4. **Trigger Workflow**
```
POST /workflows/{workflow_id}/trigger
```
- **Purpose**: Start workflow execution
- **Body**: `{input, trigger_type, external_ref}`
- **Response**: `{status, workflow_id}`

## User Experience Changes

### Save Button Behavior

**New Workflow (no workflow_id):**
1. User clicks "Save" button
2. Creates new workflow
3. Navigates to `/workflow/{workflow_id}` URL
4. Shows success message: "Workflow created successfully! You can now save nodes and connections."

**Existing Workflow (has workflow_id):**
1. User clicks "Save" button
2. Saves nodes and connections to existing workflow
3. Shows detailed success message with statistics:
   ```
   Workflow saved successfully! ✅
   
   Workflow ID: abc-123
   Nodes created: 2
   Nodes updated: 1
   Connections created: 1
   Connections updated: 0
   
   Workflow saved successfully. Created 2 nodes, updated 1 nodes, created 1 connections, updated 0 connections.
   ```

### Submit/Execute Button Behavior

**Complete Workflow:**
1. User clicks "Submit" button
2. Creates workflow (if needed)
3. Saves nodes and connections
4. Publishes workflow (if needed)
5. Triggers execution
6. Shows execution results

## Error Handling

The frontend now provides better error messages:

- **Workflow not found**: Clear error when trying to save to non-existent workflow
- **API connection errors**: Helpful messages about service availability
- **Validation errors**: Specific error messages from backend

## Testing

Use the provided test script to verify the integration:

```bash
python test_frontend_integration.py
```

This script tests:
1. Complete frontend workflow (create → save → publish → trigger)
2. Save-only scenario (existing workflow)
3. Error handling

## Benefits

1. **Clearer Separation**: Workflow creation vs. content saving
2. **Better Error Handling**: More specific error messages
3. **Detailed Feedback**: Users see exactly what was created/updated
4. **Consistent API**: Follows RESTful conventions
5. **Upsert Support**: Handles existing nodes/connections intelligently

## Migration Notes

- **No Breaking Changes**: Existing workflows continue to work
- **Backward Compatible**: Old workflows can still be loaded and edited
- **Improved UX**: Better user feedback and error messages
- **API Consistency**: Clearer separation of concerns

## Frontend Files Modified

1. **`frontend/src/WorkflowBuilder.js`**
   - Updated `handleSave()` function
   - Added `saveWorkflowNodesAndConnections()` function
   - Improved error handling and user feedback

2. **`frontend/src/submit.js`**
   - Updated `createWorkflow()` function
   - Added `saveWorkflowNodesAndConnections()` function
   - Updated `handleSubmit()` workflow

3. **`test_frontend_integration.py`** (new)
   - Comprehensive test suite for frontend integration
   - Tests both create and save scenarios

The frontend is now fully integrated with the new API structure and provides a better user experience with clearer feedback and error handling.
