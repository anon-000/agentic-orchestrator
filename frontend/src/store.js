// store.js

import { create } from "zustand";
import {
    addEdge,
    applyNodeChanges,
    applyEdgeChanges,
    MarkerType,
  } from 'reactflow';

// Generate UUID v4
const generateUUID = () => {
  return 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, function(c) {
    const r = Math.random() * 16 | 0;
    const v = c === 'x' ? r : (r & 0x3 | 0x8);
    return v.toString(16);
  });
};

export const useStore = create((set, get) => ({
    nodes: [],
    edges: [],
    getNodeID: (type) => {
        // For new nodes, don't generate an ID - let the backend create it
        // Return null to indicate this is a new node
        return null;
    },
    addNode: (node) => {
        set({
            nodes: [...get().nodes, node]
        });
    },
    onNodesChange: (changes) => {
      set({
        nodes: applyNodeChanges(changes, get().nodes),
      });
    },
    onEdgesChange: (changes) => {
      set({
        edges: applyEdgeChanges(changes, get().edges),
      });
    },
    onConnect: (connection) => {
      set({
        edges: addEdge({...connection, type: 'smoothstep', animated: true, markerEnd: {type: MarkerType.Arrow, height: '20px', width: '20px'}}, get().edges),
      });
    },
    updateNodeField: (nodeId, fieldName, fieldValue) => {
      set({
        nodes: get().nodes.map((node) => {
          if (node.id === nodeId) {
            node.data = { ...node.data, [fieldName]: fieldValue };
          }
  
          return node;
        }),
      });
    },
    clearWorkflow: () => {
      set({
        nodes: [],
        edges: []
      });
    },
    loadWorkflow: (backendNodes, backendConnections) => {
      console.log('Store loadWorkflow called with:', { backendNodes, backendConnections });
      
      // Convert backend format to frontend format
      const frontendNodes = backendNodes.map(node => ({
        id: node.id,
        type: node.type,
        position: node.position,
        data: {
          ...node.config,
          id: node.id, // Include the backend ID in the data
          nodeType: node.type
        }
      }));

      const frontendEdges = backendConnections.map(conn => ({
        id: conn.id,
        source: conn.from_node,
        target: conn.to_node,
        sourceHandle: `${conn.from_node}-output`,
        targetHandle: `${conn.to_node}-input`,
        type: 'smoothstep',
        animated: true,
        markerEnd: {type: 'arrowclosed', height: '20px', width: '20px'},
        label: conn.label || ''
      }));

      console.log('Store setting nodes and edges:', { frontendNodes, frontendEdges });

      set({
        nodes: frontendNodes,
        edges: frontendEdges
      });
    },
  }));
