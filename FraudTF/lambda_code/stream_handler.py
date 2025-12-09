import json
import boto3
import base64
import os
from datetime import datetime
import uuid

s3_client = boto3.client('s3')
RESULT_BUCKET = os.environ['RESULT_BUCKET']

def lambda_handler(event, context):
    try:
        processed_records = []
        
        for record in event['Records']:
            # Decode Kinesis data
            payload = base64.b64decode(record['kinesis']['data'])
            data = json.loads(payload.decode('utf-8'))
            
            # Process and clean data
            processed_data = {
                'original_data': data,
                'processed_timestamp': datetime.utcnow().isoformat(),
                'kinesis_sequence_number': record['kinesis']['sequenceNumber'],
                'kinesis_partition_key': record['kinesis']['partitionKey'],
                'record_id': str(uuid.uuid4())
            }
            
            # Add any data cleaning/processing logic here
            if 'sensor_data' in data:
                processed_data['cleaned_sensor_data'] = {
                    'temperature': data['sensor_data'].get('temperature', 0),
                    'humidity': data['sensor_data'].get('humidity', 0),
                    'pressure': data['sensor_data'].get('pressure', 0)
                }
            
            processed_records.append(processed_data)
        
        # Batch write to S3
        if processed_records:
            batch_data = {
                'batch_id': str(uuid.uuid4()),
                'batch_timestamp': datetime.utcnow().isoformat(),
                'record_count': len(processed_records),
                'records': processed_records
            }
            
            s3_key = f"stream_data/{datetime.utcnow().strftime('%Y/%m/%d/%H')}/{batch_data['batch_id']}.json"
            
            s3_client.put_object(
                Bucket=RESULT_BUCKET,
                Key=s3_key,
                Body=json.dumps(batch_data),
                ContentType='application/json'
            )
            
            print(f"Successfully processed {len(processed_records)} records")
        
        return {
            'statusCode': 200,
            'body': json.dumps(f'Successfully processed {len(processed_records)} records')
        }
        
    except Exception as e:
        print(f"Error processing Kinesis records: {str(e)}")
        return {
            'statusCode': 500,
            'body': json.dumps(f'Error: {str(e)}')
        }