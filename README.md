# Agentic Orchestrator Platform

**Think n8n, but reimagined for agentic, event-driven workflows.**

A scalable orchestration platform that bridges the gap between deterministic workflows and non-deterministic agentic systems. Built for modern multi-agent environments where actions and reasoning emerge dynamically rather than following fixed DAGs.

## 🚀 Key Features

### Core Capabilities
- **Event-Driven Architecture**: All orchestration, communication, and recovery are event-triggered
- **DAG & Non-DAG Support**: Handles both structured flow control and adaptive, agent-driven behavior
- **Stateful Execution**: Persistent, replayable state management across long-running workflows
- **Human-in-the-Loop**: Seamless human review and intervention at any stage
- **Fault Tolerance**: Robust error handling, recovery, and replay mechanisms
- **Complete Observability**: Full execution history, state snapshots, and event logging

### Node Types
- **Agentic Worker**: LLM-powered reasoning and decision making
- **Email Worker**: Email sending and management
- **API Call Worker**: Generic HTTP API integrations
- **Webhook Listener**: External trigger endpoints
- **Scheduler Worker**: Cron jobs, delays, and time-based tasks
- **Human Task**: Human review and approval workflows

### Workflow Management
- **Visual Orchestration**: Drag-and-drop workflow builder (frontend coming soon)
- **Template System**: Reusable workflow templates
- **Version Control**: Workflow versioning and rollback
- **Real-time Monitoring**: Live execution tracking and debugging

## 🏗️ Architecture

### Services
- **Orchestrator**: Core workflow execution engine
- **API Dashboard**: REST API for workflow management
- **Agent Runtime**: LLM-powered reasoning service
- **Email Worker**: Email processing service
- **API Call Worker**: HTTP API integration service
- **Webhook Listener**: External webhook handling service
- **Scheduler Worker**: Time-based task execution service
- **CRM Worker**: CRM integration service

### Infrastructure
- **Kafka**: Event streaming and message queuing
- **PostgreSQL**: Persistent state storage
- **Redis**: Caching and session management
- **MinIO**: Object storage for large payloads

## 🚀 Quick Start

### Prerequisites
- Docker and Docker Compose
- Python 3.11+
- Ollama (for local LLM) or OpenAI API key

### Installation

1. **Clone the repository**
```bash
git clone <repository-url>
cd agentic-orchestrator
```

2. **Set up environment variables**
```bash
cp .env.example .env
# Edit .env with your configuration
```

3. **Start the platform**
```bash
docker-compose up -d
```

4. **Run database migrations**
```bash
docker-compose exec orchestrator alembic upgrade head
```

5. **Create Kafka topics**
```bash
./scripts/create_kafka_topics.sh
```

### Services URLs
- **API Dashboard**: http://localhost:8080
- **Webhook Listener**: http://localhost:8082
- **Orchestrator**: http://localhost:8000
- **Database Admin**: http://localhost:8081 (Adminer)

## 📚 API Documentation

### Workflow Management

#### Create Workflow
```bash
curl -X POST http://localhost:8080/workflows \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Customer Onboarding",
    "description": "Automated customer onboarding workflow",
    "tags": ["onboarding", "automation"],
    "variables": {
      "customer_email": "string",
      "company_name": "string"
    }
  }'
```

#### Add Node to Workflow
```bash
curl -X POST http://localhost:8080/workflows/{workflow_id}/nodes \
  -H "Content-Type: application/json" \
  -d '{
    "type": "agentic-worker",
    "name": "Analyze Customer Intent",
    "description": "Analyze customer inquiry using LLM",
    "config": {
      "prompt_template": "Analyze this customer inquiry: {customer_message}",
      "model": "gpt-4"
    },
    "inputs": {
      "customer_message": "string"
    },
    "outputs": {
      "intent": "string",
      "confidence": "number",
      "next_action": "string"
    }
  }'
```

#### Create Connection Between Nodes
```bash
curl -X POST http://localhost:8080/workflows/{workflow_id}/connections \
  -H "Content-Type: application/json" \
  -d '{
    "from_node": "node_id_1",
    "to_node": "node_id_2",
    "condition": {
      "type": "expression",
      "expression": "output.confidence > 0.8"
    },
    "label": "High Confidence Path"
  }'
```

#### Trigger Workflow
```bash
curl -X POST http://localhost:8080/workflows/{workflow_id}/trigger \
  -H "Content-Type: application/json" \
  -d '{
    "input_data": {
      "customer_email": "john@example.com",
      "company_name": "Acme Corp"
    },
    "trigger_type": "manual",
    "external_ref": "lead-123"
  }'
```

### Human-in-the-Loop Tasks

#### Get Pending Tasks
```bash
curl http://localhost:8080/human-tasks
```

#### Complete Human Task
```bash
curl -X POST http://localhost:8080/human-tasks/{task_id}/complete \
  -H "Content-Type: application/json" \
  -d '{
    "response": {
      "approved": true,
      "notes": "Customer looks qualified",
      "next_action": "schedule_demo"
    },
    "notes": "Additional context for the workflow"
  }'
```

### Webhook Integration

#### Register Webhook Endpoint
```bash
curl -X POST http://localhost:8080/webhooks \
  -H "Content-Type: application/json" \
  -d '{
    "workflow_id": "workflow-uuid",
    "endpoint_path": "github-webhook",
    "method": "POST",
    "auth_config": {
      "type": "bearer",
      "token": "your-secret-token"
    }
  }'
```

#### Trigger via Webhook
```bash
curl -X POST http://localhost:8082/webhook/github-webhook \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer your-secret-token" \
  -d '{
    "action": "opened",
    "pull_request": {
      "title": "New feature",
      "user": {"login": "developer"}
    }
  }'
```

## 🔧 Configuration

### Environment Variables

```bash
# Database
DATABASE_URL=postgresql+asyncpg://orchestrator:orchestrator@postgres:5432/orchestrator

# Kafka
KAFKA_BOOTSTRAP_SERVERS=kafka:9092

# Redis
REDIS_URL=redis://redis:6379/0

# Email (for email worker)
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your-email@gmail.com
SMTP_PASS=your-app-password
FROM_EMAIL=your-email@gmail.com

# LLM (for agent runtime)
OLLAMA_HOST=http://host.docker.internal:11434
OLLAMA_MODEL=qwen2:7b
# OR
OPENAI_API_KEY=your-openai-key
```

### Node Configuration Examples

#### Agentic Worker Node
```json
{
  "type": "agentic-worker",
  "config": {
    "prompt_template": "Analyze this data: {input_data}",
    "model": "gpt-4",
    "temperature": 0.7,
    "max_tokens": 1000,
    "system_prompt": "You are a helpful assistant"
  },
  "inputs": {
    "input_data": "string"
  },
  "outputs": {
    "analysis": "string",
    "confidence": "number",
    "recommendations": "array"
  }
}
```

#### API Call Worker Node
```json
{
  "type": "api-call-worker",
  "config": {
    "url": "https://api.example.com/webhook",
    "method": "POST",
    "headers": {
      "Authorization": "Bearer {api_token}",
      "Content-Type": "application/json"
    },
    "timeout": 30
  },
  "inputs": {
    "api_token": "string",
    "payload": "object"
  },
  "outputs": {
    "response": "object",
    "status_code": "number"
  }
}
```

#### Scheduler Worker Node
```json
{
  "type": "scheduler-worker",
  "config": {
    "task_type": "cron_job",
    "cron_expression": "0 9 * * MON-FRI",
    "job_name": "daily-report"
  },
  "inputs": {
    "report_data": "object"
  },
  "outputs": {
    "scheduled_at": "string",
    "next_run": "string"
  }
}
```

## 🔄 Workflow Execution Flow

1. **Trigger**: Workflow is triggered via API, webhook, or schedule
2. **State Creation**: Initial state and run record created
3. **Node Execution**: Nodes execute based on DAG or agentic decisions
4. **Event Processing**: Each step emits events for observability
5. **Human Tasks**: When needed, workflow pauses for human input
6. **State Persistence**: Complete state saved for recovery
7. **Completion**: Final state and results stored

## 🛠️ Development

### Adding New Node Types

1. **Create Worker Service**
```python
# services/my-worker/src/main.py
class MyWorker:
    async def handle_message(self, msg_value: bytes):
        # Process task
        result = await self.execute_task(payload)
        # Emit completion event
        await self.producer.send_and_wait(topic, result)
```

2. **Add to Docker Compose**
```yaml
my-worker:
  build: ./services/my-worker
  environment:
    - KAFKA_BOOTSTRAP_SERVERS=kafka:9092
    - CONSUME_TOPIC=task.requested
    - PRODUCE_TOPIC=task.completed
```

3. **Update Orchestrator**
```python
# Add node type handling in orchestrator.py
if node.type == "my-worker":
    await self._enqueue_task_node(session, run, node, payload)
```

### Database Migrations

```bash
# Create new migration
docker-compose exec orchestrator alembic revision --autogenerate -m "description"

# Apply migrations
docker-compose exec orchestrator alembic upgrade head

# Rollback
docker-compose exec orchestrator alembic downgrade -1
```

## 📊 Monitoring & Observability

### Execution History
- Complete event log for each workflow run
- Node-level execution details
- Performance metrics and timing
- Error tracking and stack traces

### State Snapshots
- Automatic state snapshots at key points
- Manual snapshot creation for debugging
- State restoration for replay functionality

### Metrics
- Workflow execution times
- Node success/failure rates
- Human task completion times
- System resource usage

## 🔒 Security

### Authentication
- API key authentication for external access
- Webhook signature verification
- Database connection encryption

### Authorization
- Role-based access control (coming soon)
- Workflow-level permissions
- Audit logging for all operations

## 🚀 Deployment

### Production Considerations
- Use managed Kafka (Confluent Cloud, AWS MSK)
- Use managed PostgreSQL (AWS RDS, Google Cloud SQL)
- Implement proper logging and monitoring
- Set up health checks and alerting
- Configure backup and disaster recovery

### Scaling
- Horizontal scaling of worker services
- Kafka partitioning for high throughput
- Database read replicas for API performance
- Redis clustering for session management


### Visuals ( In Progress )
- Workflow details 
<img width="1470" height="956" alt="agentic-orchestrator" src="https://github.com/user-attachments/assets/6033bd28-5c97-48a0-a97a-faa2508555af" />

- Workflows
<img width="1466" height="956" alt="agentic-orchestrator_2" src="https://github.com/user-attachments/assets/0f9a52d2-3fe2-4b55-b7a4-90b9f15cb488" />


## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🆘 Support

- **Documentation**: [Wiki](link-to-wiki)
- **Issues**: [GitHub Issues](link-to-issues)
- **Discussions**: [GitHub Discussions](link-to-discussions)
- **Discord**: [Community Server](link-to-discord)

## 🗺️ Roadmap

### Phase 1 (Current)
- ✅ Core orchestration engine
- ✅ Basic node types
- ✅ Human-in-the-loop support
- ✅ API management

### Phase 2 (Partially done)
- 🔄 Visual workflow builder
- 🔄 Advanced error handling
- 🔄 Workflow templates marketplace
- 🔄 Real-time collaboration

### Phase 3 (Future)
- 📋 Multi-tenant support
- 📋 Advanced analytics
- 📋 AI-powered optimization
- 📋 Enterprise features
