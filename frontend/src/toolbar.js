// toolbar.js - Clean horizontal toolbar

import { 
  DraggableNode, 
  ToolbarDivider, 
  SearchInput 
} from './components/Toolbar';

export const PipelineToolbar = () => {
  return (
    <>
      {/* Search functionality */}
      <SearchInput placeholder="Search nodes..." />
      
      <ToolbarDivider />
      
      {/* Backend Supported Node Types */}
      <DraggableNode 
        type='agentic-worker' 
        label='Agentic Worker' 
        icon='🤖'
        category='agentic'
        description='AI agent for autonomous task execution'
      />
      <DraggableNode 
        type='email-worker' 
        label='Email Worker' 
        icon='📧'
        category='email'
        description='Send emails and email processing'
      />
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
      <DraggableNode 
        type='scheduler-worker' 
        label='Scheduler Worker' 
        icon='⏰'
        category='scheduler'
        description='Schedule and delay task execution'
      />
      <DraggableNode 
        type='human-task' 
        label='Human Task' 
        icon='👤'
        category='human'
        description='Human-in-the-loop task requiring manual input'
      />
    </>
  );
};