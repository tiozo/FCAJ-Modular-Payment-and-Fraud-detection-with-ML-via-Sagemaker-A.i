# Fraud Detection AI/ML Pipeline

Serverless fraud detection system using XGBoost + Autoencoder ensemble on AWS with Terraform.

## Architecture

**Synchronous API Flow:**
- API Gateway → Lambda → SageMaker Endpoints → Response
- Real-time fraud scoring with ensemble prediction
- Results saved to S3 asynchronously

**Asynchronous Stream Flow:**
- Kinesis Data Stream → Lambda → Data Processing → S3
- Batch processing for analytics

**Components:**
- 2 SageMaker Endpoints (XGBoost + Autoencoder)
- 2 Lambda Functions (API + Stream handlers)
- API Gateway HTTP API
- Kinesis Data Stream
- S3 Buckets (models + results)
- IAM roles with least privilege

## Quick Start

### 1. Deploy Infrastructure
```bash
# Configure AWS credentials
aws configure

# Initialize and deploy
terraform init
terraform apply
```

### 2. Upload Models
```bash
# Get bucket name
$MODEL_BUCKET = terraform output -raw model_bucket_name

# Upload your trained models
aws s3 cp autoencoder/model.tar.gz s3://$MODEL_BUCKET/autoencoder/
aws s3 cp xgboost/model.tar.gz s3://$MODEL_BUCKET/xgboost/
```

### 3. Get API Endpoint
```bash
# Get the API URL
API_URL=$(terraform output -raw predict_endpoint_url)
echo "API Endpoint: $API_URL"
```

## API Usage

### Fraud Detection Endpoint
**URL:** `POST /predict`

**Input:**
```json
{
  "amount": 150.00,
  "user_id": "user_123",
  "payee_id": "merchant_456",
  "timestamp": "2024-01-01T12:00:00Z"
}
```

**Output:**
```json
{
  "xgb_score": 0.85,
  "ae_score": 0.12,
  "ensemble_score": 0.704,
  "is_fraud": false,
  "confidence": 0.704,
  "timestamp": "2024-01-01T12:00:00Z"
}
```

### Test API
```bash
curl -X POST $API_URL \
  -H "Content-Type: application/json" \
  -d '{
    "amount": 150.00,
    "user_id": "user_123",
    "payee_id": "merchant_456",
    "timestamp": "2024-01-01T12:00:00Z"
  }'
```

## Feature Engineering

The system automatically transforms raw transaction data into ML features:

**XGBoost Features (15):**
- Time-based: `hour_of_day`, `day_of_week`, `time_since_last_tx`
- Amount-based: `amt_scaled`, `amtzscore`, `avg_amt_last_5_tx`
- Velocity: `num_tx_last_6h`, `num_tx_last_12h`, `num_tx_last_18h`, `num_tx_last_24h`
- Behavioral: `is_new_payee`, `payee_id_encoded`, `distinct_payee_count_24h`
- Spatial: `distance_from_last_tx`
- Recent activity: `total_amt_last_1h`

**Autoencoder Features (13):**
Same as XGBoost minus `is_new_payee` and `payee_id_encoded`

## Ensemble Model

**Optimized Configuration:**

- XGBoost Weight: 0.8
- Autoencoder Weight: 0.2  
- Decision Threshold: 0.7835
- F1 Score: 0.8381  

(Refer to the autoencoder.ipynb to view.)
## Stream Processing

### Send Data to Kinesis
```bash
STREAM_NAME=$(terraform output -raw kinesis_stream_name)

aws kinesis put-record \
  --stream-name $STREAM_NAME \
  --partition-key "sensor1" \
  --data '{"transaction_data": {"amount": 100, "user_id": "user_456"}}'
```

## Monitoring

**CloudWatch Logs:**
- `/aws/lambda/fraud-api-handler`
- `/aws/lambda/fraud-stream-handler`

**S3 Results:**
- Predictions: `s3://results-bucket/predictions/YYYY/MM/DD/`
- Stream data: `s3://results-bucket/stream-data/YYYY/MM/DD/`

## Configuration

**Environment Variables:**
```bash
# Set in terraform.tfvars
aws_region = "us-east-1"
project_name = "fraud-detection"
model_a_data_url = "s3://your-bucket/autoencoder/model.tar.gz"
model_b_data_url = "s3://your-bucket/xgboost/model.tar.gz"
```

## Security

- IAM roles with minimal permissions
- S3 buckets encrypted at rest
- API Gateway with CORS enabled
- VPC endpoints for private communication

## Cleanup

```bash
terraform destroy
```

## Outputs

After deployment, get these values:
```bash
terraform output predict_endpoint_url    # API URL
terraform output model_bucket_name       # S3 model bucket
terraform output result_bucket_name      # S3 results bucket
terraform output kinesis_stream_name     # Kinesis stream
```

## Cost Optimization

- Lambda: Pay per request
- SageMaker: ml.m5.xlarge instances (scale to zero when not used)
- S3: Standard storage with lifecycle policies
- API Gateway: Pay per API call

Estimated cost: $50-200/month depending on usage.