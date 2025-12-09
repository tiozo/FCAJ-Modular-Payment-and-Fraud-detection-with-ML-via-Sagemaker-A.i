# Payment Processing System - Saga Pattern with Temporal

Production-ready Python backend implementing the Saga Pattern for payment processing with AWS SageMaker fraud detection.  
This project is continueing to update a better version on the backend site.  

## Architecture

1. **Validator Service**: Schema and business rule validation
2. **Proposer Service**: Reserve funds (LWT)
3. **AI Fraud Check**: AWS SageMaker endpoint integration
4. **Executor Service**: Conditional commit/rollback based on AI decision
5. **Finalizer Service**: Notifications and audit logging

## Setup

```bash
pip install -r requirements.txt
```

## Prerequisites

- Docker
- K3s (lightweight Kubernetes)
- Python 3.9+ (for local development)

## Deployment Options

### Option 1: Docker Compose (Development)

```bash
docker-compose up -d
```

Wait for services to be ready (~60 seconds for ScyllaDB initialization), then trigger workflow:
```bash
docker exec -it payment-worker python trigger.py
```

### Option 2: K3s (Production-like)

```bash
# Deploy all services
chmod +x deploy.sh
./deploy.sh
```

Trigger workflow:
```bash
kubectl exec -it deployment/payment-worker -n payment-system -- python trigger.py
```

View logs:
```bash
kubectl logs -f -l app=payment-worker -n payment-system
```

Access Temporal UI: http://localhost:30080

### Option 3: Local Development

```bash
# Start dependencies
docker run --name scylla -p 9042:9042 -d scylladb/scylla
temporal server start-dev

# Install and run
pip install -r requirements.txt
python worker.py

# In another terminal
python trigger.py
```

## API Integration

- **Endpoint**: `https://nccc3qvuj9.execute-api.us-east-1.amazonaws.com/predict`
- **Method**: POST
- **Payload**: `{amount, user_id, payee_id, timestamp}`
- **Response**: `{decision, risk_level, combined_score, model_a_result}`

## Data Storage

### Logs (ScyllaDB)
All logs are structured JSON persisted to ScyllaDB:
- `timestamp`: UTC ISO format
- `level`: INFO/ERROR/WARN
- `service`: "payment-backend"
- `trace_id`: Correlation ID
- `step`: Activity name
- `message`: Description
- `extra_data`: Metrics and context

**Query Logs:**
```sql
SELECT * FROM temporal_logs.workflow_logs WHERE trace_id = '<trace_id>';
```

### Transaction Records (MongoDB)
Final transaction results are saved to MongoDB `payment_db.transactions` collection:
- `trace_id`, `transaction_id`, `amount`, `user_id`, `payee_id`
- `final_status`, `ai_decision`, `risk_level`, `combined_score`
- `timestamp`, `finalized_at`

**Query Transactions:**
```javascript
db.transactions.find({trace_id: "<trace_id>"})
```
