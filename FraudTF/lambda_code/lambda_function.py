import json
import boto3
import os
from datetime import datetime
import uuid

sagemaker_runtime = boto3.client('sagemaker-runtime')
s3_client = boto3.client('s3')

def lambda_handler(event, context):
    try:
        # Parse input data
        if 'body' in event:
            input_data = json.loads(event['body'])
        else:
            input_data = event
        
        MODEL_A_ENDPOINT = os.environ.get('MODEL_A_ENDPOINT')
        MODEL_B_ENDPOINT = os.environ.get('MODEL_B_ENDPOINT')
        RESULT_BUCKET = os.environ.get('RESULT_BUCKET')
        
        # Extract features for models
        features = input_data.get('features', [])
        
        # Autoencoder expects 13 features
        ae_features = features[:13] if len(features) >= 13 else features + [0] * (13 - len(features))
        ae_csv = ','.join(map(str, ae_features))
        
        # XGBoost expects 15 features  
        xgb_features = features[:15] if len(features) >= 15 else features + [0] * (15 - len(features))
        xgb_csv = ','.join(map(str, xgb_features))
        
        # Invoke Model A (Autoencoder) with timeout handling
        try:
            response_a = sagemaker_runtime.invoke_endpoint(
                EndpointName=MODEL_A_ENDPOINT,
                ContentType='text/csv',
                Body=ae_csv
            )
            prediction_a = json.loads(response_a['Body'].read().decode())
            # Extract first score from scores array
            if 'scores' in prediction_a and len(prediction_a['scores']) > 0:
                prediction_a = {'score': prediction_a['scores'][0]}
            else:
                prediction_a = {'score': 0}
        except Exception as e:
            print(f"Model A error: {str(e)}")
            prediction_a = {'error': 'Model A unavailable', 'score': 0}
        
        # Invoke Model B (XGBoost)
        try:
            response_b = sagemaker_runtime.invoke_endpoint(
                EndpointName=MODEL_B_ENDPOINT,
                ContentType='text/csv',
                Body=xgb_csv
            )
            prediction_b = float(response_b['Body'].read().decode().strip())
        except Exception as e:
            print(f"Model B error: {str(e)}")
            prediction_b = 0
        
        # Optimized ensemble: 80% XGBoost, 20% Autoencoder (Best F1=0.8381)
        score_a = prediction_a.get('score', 0) if isinstance(prediction_a, dict) else 0
        score_b = prediction_b if isinstance(prediction_b, (int, float)) else 0
        
        # Normalize autoencoder score based on training data statistics
        ae_normalized = min(max((score_a - 7.0) / 1000.0, 0), 1)
        
        # Optimized weighted ensemble
        weighted_score = 0.8 * score_b + 0.2 * ae_normalized
        
        # Amount-based risk adjustment (exponential penalty for large amounts)
        amount = input_data.get('amount', 0)
        if amount > 1000000:  # Over $1M - automatic high risk
            amount_penalty = 0.9
        elif amount > 100000:  # $100K-$1M
            amount_penalty = 0.5
        elif amount > 50000:  # $50K-$100K
            amount_penalty = 0.3
        elif amount > 10000:  # $10K-$50K
            amount_penalty = 0.15
        elif amount > 5000:  # $5K-$10K
            amount_penalty = 0.10
        elif amount > 1000:  # $1K-$5K
            amount_penalty = 0.05
        else:
            amount_penalty = 0
        
        adjusted_score = min(weighted_score + amount_penalty, 1.0)
        
        # Optimized threshold (0.7835) and risk categorization
        if adjusted_score > 0.7835:
            risk_level = "HIGH_RISK"
            decision = "BLOCK"
        elif adjusted_score > 0.5:
            risk_level = "MEDIUM_RISK"
            decision = "REVIEW"
        elif adjusted_score > 0.2:
            risk_level = "LOW_RISK"
            decision = "MONITOR"
        else:
            risk_level = "NORMAL"
            decision = "ALLOW"
        
        final_prediction = {
            'model_a_result': prediction_a,
            'model_b_result': prediction_b,
            'weighted_score': weighted_score,
            'amount_penalty': amount_penalty,
            'adjusted_score': adjusted_score,
            'risk_level': risk_level,
            'decision': decision,
            'f1_optimized': True,
            'ensemble_weights': {'xgb': 0.8, 'ae': 0.2},
            'threshold': 0.7835,
            'combined_score': adjusted_score,
            'timestamp': datetime.utcnow().isoformat()
        }
        
        # Fire-and-forget: Save result to S3
        result_data = {
            'input_data': input_data,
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
        
        # Return synchronous response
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