# Load Testing

## Run Load Test

### From Host Machine:
```bash
cd test
python load_test.py
```

### From Docker Container (Recommended):
```bash
docker exec payment-worker python test/load_test.py
```

Note: Running from host requires cassandra-driver with C extensions. Use Docker instead.

## Test Configuration

- **Total Requests**: 10,000
- **Batch Size**: 100 (concurrent requests per batch)
- **Workflow Queue**: payment-queue

## Verify Results

### Check MongoDB Transaction Count:
```bash
docker exec mongodb mongosh payment_db --eval "db.transactions.countDocuments({})"
```

### Check ScyllaDB Log Count:
```bash
docker exec scylla cqlsh -e "SELECT COUNT(*) FROM temporal_logs.workflow_logs;"
```

### Sample Transactions:
```bash
docker exec mongodb mongosh payment_db --eval "db.transactions.find().limit(10).pretty()"
```
