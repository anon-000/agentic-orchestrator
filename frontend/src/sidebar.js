// SidebarToolbar.js - Left sidebar with organized node categories

import React from 'react';
import { 
  DraggableNode, 
  SearchInput 
} from './components/Toolbar';
import { 
  Sidebar,
  SidebarHeader,
  SidebarContent,
  NodeCategory
} from './components/Layout';

export const SidebarToolbar = () => {
  return (
    <Sidebar>
      <SidebarHeader>
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <span style={{ fontSize: '16px' }}>🧩</span>
          <span>Node Library</span>
        </div>
      </SidebarHeader>
      
      <SidebarContent>
        {/* Search */}
        <div style={{ marginBottom: '24px' }}>
          <SearchInput placeholder="Search nodes..." />
        </div>

        {/* AI & Automation */}
        <NodeCategory title="AI & Automation">
          <DraggableNode 
            type='agentic-worker' 
            label='Agentic Worker' 
            icon='🤖'
            category='agentic'
            description='AI agent for autonomous task execution'
          />
          <DraggableNode 
            type='human-task' 
            label='Human Task' 
            icon='👤'
            category='human'
            description='Human-in-the-loop task requiring manual input'
          />
        </NodeCategory>

        {/* Communication */}
        <NodeCategory title="Communication">
          <DraggableNode 
            type='email-worker' 
            label='Email Worker' 
            icon='📧'
            category='email'
            description='Send emails and email processing'
          />
        </NodeCategory>

        {/* Integration */}
        <NodeCategory title="Integration">
          <DraggableNode 
            type='api-call-worker' 
            label='API Call Worker' 
            icon='🌐'
            category='api'
            description='HTTP API calls and integrations'
          />
          <DraggableNode 
            type='webhook-listener' 
            label='Webhook Listener' 
            icon='🪝'
            category='webhook'
            description='Receive webhook events and triggers'
          />
        </NodeCategory>

        {/* Scheduling */}
        <NodeCategory title="Scheduling">
          <DraggableNode 
            type='scheduler-worker' 
            label='Scheduler Worker' 
            icon='⏰'
            category='scheduler'
            description='Schedule and delay task execution'
          />
        </NodeCategory>
      </SidebarContent>
    </Sidebar>
  );
};
