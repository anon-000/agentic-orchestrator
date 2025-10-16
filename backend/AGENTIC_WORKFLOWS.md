# Agentic Workflow Implementation

This document describes the implementation of agentic workflows in the Agentic Orchestrator Platform, enabling dynamic, LLM-driven decision making within workflows.

## 🚀 Overview

The agentic workflow system extends the existing deterministic workflow engine to support:

- **Dynamic Decision Making**: LLMs can analyze context and decide next actions
- **Runtime Branching**: Workflows can branch to different paths based on LLM reasoning
- **Looping**: Agents can loop back to previous nodes with conditions
- **Context Memory**: Conversation history and previous decisions are maintained
- **Human-in-the-Loop**: Low confidence decisions can trigger human review
- **Hybrid Execution**: Mix deterministic and agentic nodes in the same workflow

## 🏗️ Architecture

### New Components

1. **Agentic Worker Service** (`services/agentic-worker/`)
   - Generic LLM-powered worker for dynamic decision making
   - Supports Ollama and other LLM providers
   - Structured output with confidence scoring
   - Context-aware reasoning

2. **Enhanced Orchestrator** (`services/orchestrator/src/core/enhanced_orchestrator.py`)
   - Extended to handle agentic execution modes
   - Dynamic branching and looping logic
   - Context memory management
   - Agentic decision processing

3. **API Extensions** (`services/api-dashboard/src/main.py`)
   - New endpoints for agentic workflow creation
   - Agentic node configuration
   - Context and decision monitoring

### Execution Modes

The orchestrator now supports three execution modes:

- **DAG**: Traditional deterministic workflows
- **AGENTIC**: Fully agentic workflows with LLM decision making
- **HYBRID**: Mix of deterministic and agentic nodes

## 🔧 Implementation Details

### Agentic Worker

The agentic worker (`services/agentic-worker/src/main.py`) provides:

```python
class AgentDecision(BaseModel):
    action: str  # continue, branch, loop, pause, complete, fail
    confidence: float  # 0.0-1.0
    reasoning: str  # Natural language explanation
    data: Dict[str, Any]  # Additional data
    next_nodes: Optional[List[str]]  # Specific nodes for branching
    should_loop: bool  # Whether to loop
    loop_condition: Optional[str]  # Loop condition
    human_review_required: bool  # Human review flag
```

### Orchestrator Extensions

Key enhancements to the orchestrator:

1. **Agentic Context Management**:
   ```python
   agentic_context = {
       "conversation_history": [],
       "previous_decisions": [],
       "current_node": str(node_id),
       "execution_path": [],
       "loop_count": 0,
       "max_loops": 10
   }
   ```

2. **Dynamic Execution Logic**:
   - Branch to specific nodes based on LLM output
   - Loop back with conditions
   - Human review for low confidence decisions
   - Context-aware decision making

3. **Event Handling**:
   - New `agentic.task.completed` event handler
   - Structured decision processing
   - Context updates and persistence

### API Extensions

New API endpoints for agentic workflows:

- `POST /workflows/hybrid` - Create hybrid workflows
- `POST /workflows/{id}/nodes/agentic` - Create agentic nodes
- `GET /workflows/{id}/agentic-context` - Get agentic context
- `POST /workflows/{id}/trigger-agentic` - Trigger agentic execution
- `GET /workflows/{id}/agentic-decisions` - Get decision history

## 📋 Usage Examples

### Creating a Hybrid Workflow

```python
# Create hybrid workflow
workflow_data = {
    "name": "Customer Support Processing",
    "description": "Hybrid workflow with AI classification",
    "execution_mode": "hybrid",
    "agentic_config": {
        "default_model": "qwen2:7b",
        "confidence_threshold": 0.7,
        "max_loops": 10
    }
}

response = await create_hybrid_workflow(workflow_data)
```

### Creating an Agentic Node

```python
# Create agentic node
agentic_config = {
    "instructions": "Analyze the support ticket and determine urgency and routing",
    "model": "qwen2:7b",
    "temperature": 0.3,
    "confidence_threshold": 0.7,
    "human_review_required": False
}

node_data = {
    "workflow_id": workflow_id,
    "name": "AI Ticket Classifier",
    "type": "agentic-worker",
    "config": agentic_config
}

response = await create_agentic_node(node_data)
```

### Triggering Agentic Execution

```python
# Trigger agentic workflow
trigger_data = {
    "workflow_id": workflow_id,
    "input": {
        "ticket_id": "TICKET-001",
        "customer_email": "customer@example.com",
        "ticket_content": "I need help with my billing",
        "priority": "medium"
    },
    "trigger_type": "manual"
}

response = await trigger_agentic_workflow(trigger_data)
```

## 🎯 Example Workflow: Customer Support

The example hybrid workflow (`scripts/seed_hybrid_workflow.sql`) demonstrates:

1. **Webhook Listener**: Receives support tickets
2. **AI Classifier**: Agentic node that analyzes ticket content
3. **Conditional Router**: Routes based on AI decisions
4. **Human Review**: For low confidence classifications
5. **Specialized Workers**: Email, API calls, escalations
6. **Completion**: Final processing step

### Workflow Flow

```
Receive Ticket → AI Classifier → Route Decision
                                    ↓
                    ┌─────────────────┼─────────────────┐
                    ↓                 ↓                 ↓
            Auto-Resolution    Human Review    Specialist Assignment
                    ↓                 ↓                 ↓
                    └─────────────────┼─────────────────┘
                                    ↓
                              Complete Processing
```

## 🔍 Observability

### Decision Logging

All agentic decisions are logged with:

- **Action**: What the agent decided to do
- **Confidence**: Confidence level (0.0-1.0)
- **Reasoning**: Natural language explanation
- **Context**: Input data and conversation history
- **Timestamp**: When the decision was made

### Context Tracking

The system maintains:

- **Conversation History**: All events and interactions
- **Previous Decisions**: Past agentic decisions
- **Execution Path**: Nodes visited in the workflow
- **Loop Count**: Number of loops to prevent infinite loops

### Monitoring

Monitor agentic workflows through:

- **API Dashboard**: `/workflows/{id}/agentic-decisions`
- **Logs**: `docker logs agentic-worker`
- **Database**: Event logs and node run data
- **Kafka Topics**: `agentic.task.requested` and `agentic.task.completed`

## 🚀 Getting Started

### 1. Start the Services

```bash
# Start all services including agentic-worker
docker-compose up -d

# Create Kafka topics
./scripts/create_kafka_topics.sh
```

### 2. Seed Example Workflow

```bash
# Run database migrations
docker-compose exec orchestrator alembic upgrade head

# Seed the hybrid workflow
psql -h localhost -U orchestrator -d orchestrator -f scripts/seed_hybrid_workflow.sql
```

### 3. Test the Workflow

```bash
# Run the test script
./scripts/test_hybrid_workflow.sh
```

### 4. Monitor Execution

```bash
# Watch agentic worker logs
docker logs -f agentic-worker

# Check workflow runs
curl http://localhost:8080/workflows/a1b2c3d4-e5f6-7890-abcd-ef1234567890/runs
```

## 🔧 Configuration

### Environment Variables

```bash
# Agentic Worker Configuration
OLLAMA_HOST=http://host.docker.internal:11434
OLLAMA_MODEL=qwen2:7b
CONSUME_TOPIC=agentic.task.requested
PRODUCE_TOPIC=agentic.task.completed
CONSUMER_GROUP=agentic-worker-group
```

### Node Configuration

```json
{
  "instructions": "Your specific instructions for the agent",
  "model": "qwen2:7b",
  "temperature": 0.7,
  "max_tokens": 1000,
  "confidence_threshold": 0.7,
  "human_review_required": false,
  "max_loops": 10
}
```

## 🎨 Advanced Features

### Dynamic Branching

Agents can specify exact nodes to execute next:

```python
decision = {
    "action": "branch",
    "next_nodes": ["node-id-1", "node-id-2"],
    "reasoning": "This requires both technical and billing teams"
}
```

### Looping

Agents can loop back with conditions:

```python
decision = {
    "action": "loop",
    "should_loop": True,
    "loop_condition": "Retry until customer responds",
    "reasoning": "Waiting for customer clarification"
}
```

### Human Review

Low confidence decisions trigger human review:

```python
decision = {
    "action": "pause",
    "human_review_required": True,
    "confidence": 0.4,
    "reasoning": "Unclear customer intent, needs human review"
}
```

## 🔮 Future Enhancements

- **Multi-Model Support**: Support for different LLM providers
- **Fine-Tuning**: Custom model training for specific domains
- **Advanced Context**: Vector embeddings for better context understanding
- **Collaborative Agents**: Multiple agents working together
- **Learning**: Agents that improve over time based on outcomes

## 📚 API Reference

### Agentic Workflow Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/workflows/hybrid` | Create hybrid workflow |
| POST | `/workflows/{id}/nodes/agentic` | Create agentic node |
| GET | `/workflows/{id}/agentic-context` | Get agentic context |
| POST | `/workflows/{id}/trigger-agentic` | Trigger agentic execution |
| GET | `/workflows/{id}/agentic-decisions` | Get decision history |

### Data Models

See `services/api-dashboard/src/main.py` for complete Pydantic models:

- `AgenticNodeConfig`
- `HybridWorkflowCreate`
- `AgentDecision`
- `AgentContext`

## 🐛 Troubleshooting

### Common Issues

1. **LLM Connection Issues**:
   ```bash
   # Check Ollama is running
   curl http://localhost:11434/api/tags
   ```

2. **Kafka Topic Issues**:
   ```bash
   # Create missing topics
   ./scripts/create_kafka_topics.sh
   ```

3. **Database Issues**:
   ```bash
   # Run migrations
   docker-compose exec orchestrator alembic upgrade head
   ```

### Debug Mode

Enable debug logging:

```bash
# Set log level
export LOG_LEVEL=DEBUG
docker-compose restart agentic-worker
```

## 📄 License

This implementation is part of the Agentic Orchestrator Platform and follows the same licensing terms.
