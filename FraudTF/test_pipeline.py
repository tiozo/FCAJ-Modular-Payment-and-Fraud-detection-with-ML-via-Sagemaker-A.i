import requests
import json
import boto3
import subprocess
from datetime import datetime, timezone

def get_terraform_outputs():
    """Get outputs from Terraform"""
    outputs = {}
    for key in ['predict_endpoint_url', 'kinesis_stream_name', 'result_bucket_name']:
        result = subprocess.run(['terraform', 'output', '-raw', key], 
                              capture_output=True, text=True)
        outputs[key] = result.stdout.strip()
    return outputs

def test_api_endpoint(api_url):
    """Test API Gateway endpoint"""
    print("\n=== Testing API Endpoint ===")
    
    test_data = {
        "amount": 150.00,
        "user_id": "user_123",
        "payee_id": "merchant_456",
        "timestamp": datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')
    }
    
    print(f"Sending request to: {api_url}")
    print(f"Payload: {json.dumps(test_data, indent=2)}")
    
    try:
        response = requests.post(api_url, json=test_data, timeout=30)
        print(f"Status Code: {response.status_code}")
        print(f"Response: {response.text}")
        return response.status_code == 200
    except Exception as e:
        print(f"Error: {e}")
        return False

def test_kinesis_stream(stream_name):
    """Test Kinesis stream"""
    print("\n=== Testing Kinesis Stream ===")
    
    kinesis = boto3.client('kinesis')
    
    test_data = {
        "transaction_data": {
            "amount": 200.00,
            "user_id": "user_789",
            "payee_id": "merchant_999",
            "timestamp": datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')
        }
    }
    
    print(f"Sending data to stream: {stream_name}")
    print(f"Data: {json.dumps(test_data, indent=2)}")
    
    try:
        response = kinesis.put_record(
            StreamName=stream_name,
            Data=json.dumps(test_data),
            PartitionKey="test_partition"
        )
        print(f"Shard ID: {response['ShardId']}")
        print(f"Sequence Number: {response['SequenceNumber']}")
        return response['ResponseMetadata']['HTTPStatusCode'] == 200
    except Exception as e:
        print(f"Error: {e}")
        return False

def test_s3_results(bucket_name):
    """Check S3 results bucket"""
    print("\n=== Checking S3 Results ===")
    
    s3 = boto3.client('s3')
    
    try:
        response = s3.list_objects_v2(Bucket=bucket_name, MaxKeys=5)
        
        if 'Contents' in response:
            print(f"Found {len(response['Contents'])} objects:")
            for obj in response['Contents']:
                print(f"  - {obj['Key']} ({obj['Size']} bytes)")
        else:
            print("No objects found yet (this is normal for new deployments)")
        
        return True
    except Exception as e:
        print(f"Error: {e}")
        return False

def main():
    print("=== Fraud Detection Pipeline Test ===")
    
    # Get Terraform outputs
    outputs = get_terraform_outputs()
    
    # Run tests
    results = {
        "API Endpoint": test_api_endpoint(outputs['predict_endpoint_url']),
        "Kinesis Stream": test_kinesis_stream(outputs['kinesis_stream_name']),
        "S3 Results": test_s3_results(outputs['result_bucket_name'])
    }
    
    # Summary
    print("\n=== Test Summary ===")
    for test, passed in results.items():
        status = "✓ PASSED" if passed else "✗ FAILED"
        print(f"{test}: {status}")
    
    all_passed = all(results.values())
    print(f"\nOverall: {'✓ ALL TESTS PASSED' if all_passed else '✗ SOME TESTS FAILED'}")
    
    return 0 if all_passed else 1

if __name__ == "__main__":
    exit(main())
