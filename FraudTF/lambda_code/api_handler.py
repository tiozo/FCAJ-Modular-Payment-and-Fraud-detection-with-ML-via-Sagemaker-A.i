import json
import boto3
import os
from datetime import datetime
import uuid
import numpy as np

sagemaker_runtime = boto3.client('sagemaker-runtime')
s3_client = boto3.client('s3')

MODEL_A_ENDPOINT = os.environ['MODEL_A_ENDPOINT']  # Autoencoder
MODEL_B_ENDPOINT = os.environ['MODEL_B_ENDPOINT']  # XGBoost
RESULT_BUCKET = os.environ['RESULT_BUCKET']

def aggregate_features(raw_data):
    """Transform raw transaction data into ML features matching notebook format"""
    
    # Extract raw fields
    amount = float(raw_data.get('amount', 0))
    timestamp = datetime.fromisoformat(raw_data.get('timestamp', datetime.utcnow().isoformat()))
    user_id = raw_data.get('user_id', '')
    payee_id = raw_data.get('payee_id', '')
    
    # Time-based features
    hour_of_day = timestamp.hour
    day_of_week = timestamp.weekday()
    
    # Amount features (simplified - in production, use historical stats)
    amt_scaled = min(amount / 1000.0, 10.0)
    amtzscore = (amount - 100) / 200  # Mock z-score normalization
    
    # Mock aggregated features (replace with real DB queries)
    time_since_last_tx = 3600  # seconds
    distance_from_last_tx = 0.0
    num_tx_last_24h = 5
    total_amt_last_1h = amount * 0.3
    num_tx_last_6h = 2
    num_tx_last_12h = 3
    num_tx_last_18h = 4
    avg_amt_last_5_tx = amount * 0.8
    is_new_payee = 1 if payee_id not in ['known_1', 'known_2'] else 0
    payee_id_encoded = hash(payee_id) % 1000
    distinct_payee_count_24h = 3
    
    # XGBoost features (15 features)
    xgb_features = [
        time_since_last_tx,
        distance_from_last_tx,
        num_tx_last_24h,
        total_amt_last_1h,
        num_tx_last_6h,
        num_tx_last_12h,
        num_tx_last_18h,
        hour_of_day,
        day_of_week,
        avg_amt_last_5_tx,
        amt_scaled,
        amtzscore,
        is_new_payee,
        payee_id_encoded,
        distinct_payee_count_24h
    ]
    
    # Autoencoder features (13 features - excludes is_new_payee, payee_id_encoded)
    ae_features = [
        time_since_last_tx,
        distance_from_last_tx,
        num_tx_last_24h,
        total_amt_last_1h,
        num_tx_last_6h,
        num_tx_last_12h,
        num_tx_last_18h,
        hour_of_day,
        day_of_week,
        avg_amt_last_5_tx,
        amt_scaled,
        amtzscore,
        distinct_payee_count_24h
    ]
    
    return {
        'xgb_features': xgb_features,
        'ae_features': ae_features
    }

def lambda_handler(event, context):
    try:
        # Parse input data
        if 'body' in event:
            input_data = json.loads(event['body'])
        else:
            input_data = event
        
        # Transform raw data to features
        features = aggregate_features(input_data)
        
        # Invoke XGBoost (expects CSV format)
        xgb_csv = ','.join(map(str, features['xgb_features']))
        response_b = sagemaker_runtime.invoke_endpoint(
            EndpointName=MODEL_B_ENDPOINT,
            ContentType='text/csv',
            Body=xgb_csv
        )
        xgb_score = float(response_b['Body'].read().decode().strip())
        
        # Invoke Autoencoder (expects JSON format)
        response_a = sagemaker_runtime.invoke_endpoint(
            EndpointName=MODEL_A_ENDPOINT,
            ContentType='application/json',
            Body=json.dumps(features['ae_features'])
        )
        ae_result = json.loads(response_a['Body'].read().decode())
        ae_score = ae_result.get('scores', [0])[0] if isinstance(ae_result.get('scores'), list) else ae_result.get('score', 0)
        
        # Ensemble prediction (using best weights from notebook: XGB=0.8, AE=0.2)
        ensemble_score = 0.8 * xgb_score + 0.2 * ae_score
        is_fraud = ensemble_score > 0.7835  # Best threshold from notebook
        
        final_prediction = {
            'xgb_score': xgb_score,
            'ae_score': ae_score,
            'ensemble_score': ensemble_score,
            'is_fraud': is_fraud,
            'confidence': ensemble_score,
            'timestamp': datetime.utcnow().isoformat()
        }
        
        # Save to S3
        result_data = {
            'input_data': input_data,
            'features': features,
            'prediction': final_prediction,
            'request_id': str(uuid.uuid4()),
            'timestamp': datetime.utcnow().isoformat()
        }
        
        s3_key = f"predictions/{datetime.utcnow().strftime('%Y/%m/%d')}/{result_data['request_id']}.json"
        
        try:
            s3_client.put_object(
                Bucket=RESULT_BUCKET,
                Key=s3_key,
                Body=json.dumps(result_data),
                ContentType='application/json'
            )
        except Exception as s3_error:
            print(f"S3 write error: {str(s3_error)}")
        
        return {
            'statusCode': 200,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*'
            },
            'body': json.dumps(final_prediction)
        }
        
    except Exception as e:
        print(f"Error: {str(e)}")
        return {
            'statusCode': 500,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*'
            },
            'body': json.dumps({'error': str(e)})
        }