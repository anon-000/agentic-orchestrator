// Dashboard.js - Dashboard page component

import React from 'react';
import { useNavigate } from 'react-router-dom';
import { WorkflowDashboard } from './components/WorkflowDashboard';

export const Dashboard = () => {
  const navigate = useNavigate();

  const handleOpenWorkflow = (workflowId) => {
    navigate(`/workflow/${workflowId}`);
  };

  return <WorkflowDashboard onOpenWorkflow={handleOpenWorkflow} />;
};
