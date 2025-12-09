# AWS Infrastructure Deployment Guide

## Architecture Overview

This Terraform configuration implements a complete AWS infrastructure for AI/ML fraud detection with the following flow: **(Still in developement)**

### 1. Public User Flow (Steps 1-3, 9)
- **CloudFront + S3**: Static web content delivery with caching
- **WAF**: Security layer blocking common attacks
- **API Gateway**: Entry point for API requests

### 2. On-Premise Integration Flow (Steps 4-6, 8)
- **Site-to-Site VPN**: Encrypted tunnel from on-premise to AWS
- **VPC**: Private network with subnets
- **VPC PrivateLink**: Secure access to API Gateway and SageMaker without public internet

### 3. Data Processing & ML Flow (Steps 10, 12-15)
- **Lambda Functions**: API handler and stream processor
- **SageMaker Endpoints**: XGBoost and Autoencoder models for real-time inference
- **Kinesis Firehose**: Asynchronous data streaming to data lake
- **S3 Data Lake**: Long-term storage in Parquet format
- **Glue Catalog**: Metadata for analytics
- **QuickSight**: Dashboard and reporting

## Prerequisites

1. AWS CLI configured with appropriate credentials
2. Terraform >= 1.0 installed
3. On-premise VPN device configuration details

## Configuration

Update `variables.tf` or create `terraform.tfvars`:

```hcl
aws_region         = "us-east-1"
project_name       = "fraud-detection"
onprem_public_ip   = "YOUR_ONPREM_PUBLIC_IP"
onprem_cidr        = "YOUR_ONPREM_CIDR"
quicksight_user    = "YOUR_QUICKSIGHT_USERNAME"
```

## Deployment Steps

### 1. Initialize Terraform
```bash
cd FraudTF
terraform init
```

### 2. Review Plan
```bash
terraform plan
```

### 3. Deploy Infrastructure
```bash
terraform apply
```

### 4. Upload Static Web Content
```bash
aws s3 sync ../frontend/ s3://$(terraform output -raw static_web_bucket)/
```

### 5. Upload ML Models
```bash
aws s3 cp ../xgboost/model.tar.gz s3://$(terraform output -raw model_bucket)/xgboost/
aws s3 cp ../autoencoder-model/model.tar.gz s3://$(terraform output -raw model_bucket)/autoencoder/
```

### 6. Configure On-Premise VPN
Use the VPN configuration from outputs:
```bash
terraform output vpn_tunnel1_address
terraform output vpn_tunnel2_address
```

Download VPN configuration:
```bash
aws ec2 describe-vpn-connections --vpn-connection-ids $(terraform output -raw vpn_connection_id)
```

### 7. Create QuickSight Manifest
Create `manifest.json` in the results bucket:
```json
{
  "fileLocations": [
    {
      "URIPrefixes": [
        "s3://YOUR_RESULTS_BUCKET/data-lake/"
      ]
    }
  ],
  "globalUploadSettings": {
    "format": "PARQUET"
  }
}
```

## Testing

### Test Public API
```bash
curl -X POST https://$(terraform output -raw api_gateway_url)/predict \
  -H "Content-Type: application/json" \
  -d '{"transaction_id": "test123", "amount": 100.50, "features": [...]}'
```

### Test from On-Premise (via VPN)
```bash
# From on-premise network after VPN is established
curl -X POST https://PRIVATE_API_ENDPOINT/predict \
  -H "Content-Type: application/json" \
  -d '{"transaction_id": "test456", "amount": 250.00, "features": [...]}'
```

## Architecture Components

| Component | Purpose | Flow Step |
|-----------|---------|-----------|
| CloudFront | CDN for static content | 2 |
| WAF | Security filtering | 3 |
| VPN Gateway | On-premise connectivity | 5 |
| VPC PrivateLink | Private API access | 4, 8 |
| API Gateway | API entry point | 9 |
| Lambda | Request handling | 15 |
| SageMaker | ML inference | 10 |
| Kinesis Firehose | Data streaming | 12 |
| S3 Data Lake | Long-term storage | 13 |
| QuickSight | Analytics dashboard | 14 |

## Security Features

- WAF with rate limiting and AWS managed rules
- VPC with private subnets
- Encrypted VPN tunnel
- S3 bucket encryption at rest
- Private API access via VPC endpoints
- CloudFront HTTPS enforcement

## Monitoring

- CloudWatch Logs for API Gateway, Lambda, and Firehose
- WAF metrics in CloudWatch
- VPN tunnel status monitoring
- SageMaker endpoint metrics

## Cost Optimization

- CloudFront caching reduces origin requests
- Kinesis Firehose batching reduces S3 PUT costs
- S3 lifecycle policies for data archival (add as needed)
- Right-sized Lambda memory and timeout

## Cleanup

```bash
terraform destroy
```

Note: Manually delete S3 bucket contents before destroying if versioning is enabled.
