#!/usr/bin/env node
/**
 * Test script to verify UUID generation works correctly
 */

// Generate UUID v4 (same function as in store.js)
const generateUUID = () => {
  return 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, function(c) {
    const r = Math.random() * 16 | 0;
    const v = c === 'x' ? r : (r & 0x3 | 0x8);
    return v.toString(16);
  });
};

// Test UUID generation
console.log('🧪 Testing UUID Generation');
console.log('=' * 40);

const testUUIDs = [];
for (let i = 0; i < 5; i++) {
  const uuid = generateUUID();
  testUUIDs.push(uuid);
  console.log(`Generated UUID ${i + 1}: ${uuid}`);
}

// Validate UUID format
const uuidRegex = /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;

console.log('\n✅ UUID Validation:');
testUUIDs.forEach((uuid, index) => {
  const isValid = uuidRegex.test(uuid);
  console.log(`UUID ${index + 1}: ${isValid ? '✅ Valid' : '❌ Invalid'} (${uuid})`);
});

// Test with API call simulation
console.log('\n🔗 Testing API Call Simulation:');
const mockWorkflowData = {
  "name": "test workflow",
  "description": "testing UUID generation",
  "status": "draft",
  "nodes": [
    {
      "id": generateUUID(),
      "type": "agentic-worker",
      "name": "Test Node 1",
      "config": {
        "prompt": "test prompt"
      },
      "position": {"x": 100, "y": 100}
    },
    {
      "id": generateUUID(),
      "type": "human-task",
      "name": "Test Node 2",
      "config": {
        "task_title": "test task"
      },
      "position": {"x": 300, "y": 100}
    }
  ],
  "connections": [
    {
      "from_node": testUUIDs[0],
      "to_node": testUUIDs[1],
      "label": "test connection"
    }
  ]
};

console.log('Mock workflow data with proper UUIDs:');
console.log(JSON.stringify(mockWorkflowData, null, 2));

console.log('\n✨ UUID generation test completed!');
console.log('The frontend should now generate proper UUIDs for node IDs.');
