# Payment Processing Frontend

Static frontend for demo MVP.

## Local Testing

```bash
cd frontend
python -m http.server 8080
```

Visit: http://localhost:8080

## Deploy to S3

```bash
aws s3 mb s3://payment-demo-frontend
aws s3 website s3://payment-demo-frontend --index-document index.html
aws s3 sync . s3://payment-demo-frontend --exclude "README.md"
aws s3api put-bucket-policy --bucket payment-demo-frontend --policy file://bucket-policy.json
```

Access: http://payment-demo-frontend.s3-website-us-east-1.amazonaws.com
