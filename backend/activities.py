import time
import os
from typing import Dict, Any
from datetime import datetime
import requests
from temporalio import activity
from db import get_logger
from pymongo import MongoClient

def log(level: str, service: str, trace_id: str, step: str, message: str, extra_data: Dict = None):
    get_logger().write_log(level, service, trace_id, step, message, extra_data)

@activity.defn
async def validate_request(payload: Dict[str, Any]) -> Dict[str, Any]:
    trace_id = payload.get("trace_id")
    log("INFO", "payment-backend", trace_id, "VALIDATOR", "Starting validation")
    
    time.sleep(0.1)
    
    required = ["amount", "user_id", "payee_id", "timestamp"]
    for field in required:
        if field not in payload:
            log("ERROR", "payment-backend", trace_id, "VALIDATOR", f"Missing field: {field}")
            raise ValueError(f"Missing required field: {field}")
    
    if payload["amount"] <= 0:
        log("ERROR", "payment-backend", trace_id, "VALIDATOR", "Invalid amount")
        raise ValueError("Amount must be positive")
    
    log("INFO", "payment-backend", trace_id, "VALIDATOR", "Validation successful")
    return {"status": "validated"}

@activity.defn
async def reserve_funds(payload: Dict[str, Any]) -> Dict[str, Any]:
    trace_id = payload.get("trace_id")
    log("INFO", "payment-backend", trace_id, "PROPOSER", "Reserving funds", {"amount": payload["amount"]})
    
    time.sleep(0.2)
    
    reservation_id = f"RES-{int(time.time() * 1000)}"
    log("INFO", "payment-backend", trace_id, "PROPOSER", "Funds reserved", {"reservation_id": reservation_id})
    
    return {"reservation_id": reservation_id, "status": "reserved"}

@activity.defn
async def check_fraud_sagemaker(payload: Dict[str, Any]) -> Dict[str, Any]:
    trace_id = payload.get("trace_id")
    log("INFO", "payment-backend", trace_id, "AI_CHECK", "Calling SageMaker endpoint")
    
    start_time = time.time()
    
    api_payload = {
        "amount": payload["amount"],
        "user_id": payload["user_id"],
        "payee_id": payload["payee_id"],
        "timestamp": payload["timestamp"]
    }
    
    try:
        sagemaker_endpoint = os.getenv("SAGEMAKER_ENDPOINT", "https://gfxo4genle.execute-api.us-east-1.amazonaws.com/predict")
        response = requests.post(
            sagemaker_endpoint,
            json=api_payload,
            timeout=10
        )
        response.raise_for_status()
        result = response.json()
        
        latency = time.time() - start_time
        
        log("INFO", "payment-backend", trace_id, "AI_CHECK", "SageMaker response received", {
            "decision": result.get("decision"),
            "risk_level": result.get("risk_level"),
            "combined_score": result.get("combined_score"),
            "model_a_score": result.get("model_a_result", {}).get("score"),
            "latency_ms": round(latency * 1000, 2)
        })
        
        return result
        
    except requests.exceptions.RequestException as e:
        log("ERROR", "payment-backend", trace_id, "AI_CHECK", f"API call failed: {str(e)}")
        raise

@activity.defn
async def commit_ledger(payload: Dict[str, Any]) -> Dict[str, Any]:
    trace_id = payload.get("trace_id")
    reservation_id = payload.get("reservation_id")
    
    log("INFO", "payment-backend", trace_id, "EXECUTOR_COMMIT", "Committing transaction", {
        "reservation_id": reservation_id,
        "amount": payload["amount"]
    })
    
    time.sleep(0.15)
    
    transaction_id = f"TXN-{int(time.time() * 1000)}"
    
    log("INFO", "payment-backend", trace_id, "EXECUTOR_COMMIT", "Transaction committed", {
        "transaction_id": transaction_id
    })
    
    return {"transaction_id": transaction_id, "status": "committed"}

@activity.defn
async def rollback_funds(payload: Dict[str, Any]) -> Dict[str, Any]:
    trace_id = payload.get("trace_id")
    reservation_id = payload.get("reservation_id")
    reason = payload.get("reason", "Unknown")
    
    log("INFO", "payment-backend", trace_id, "EXECUTOR_ROLLBACK", "Rolling back reservation", {
        "reservation_id": reservation_id,
        "reason": reason
    })
    
    time.sleep(0.1)
    
    log("INFO", "payment-backend", trace_id, "EXECUTOR_ROLLBACK", "Rollback completed")
    
    return {"status": "rolled_back", "reason": reason}

@activity.defn
async def finalize_notification(payload: Dict[str, Any]) -> Dict[str, Any]:
    trace_id = payload.get("trace_id")
    final_status = payload.get("final_status")
    
    log("INFO", "payment-backend", trace_id, "FINALIZER", "Finalizing payment", {
        "final_status": final_status,
        "transaction_id": payload.get("transaction_id"),
        "ai_decision": payload.get("ai_decision"),
        "risk_level": payload.get("risk_level"),
        "combined_score": payload.get("combined_score")
    })
    
    try:
        mongo_host = os.getenv("MONGO_HOST", "localhost")
        client = MongoClient(f"mongodb://{mongo_host}:27017/", serverSelectionTimeoutMS=5000)
        db = client["payment_db"]
        collection = db["transactions"]
        
        start_time = datetime.fromisoformat(payload.get("timestamp").replace("Z", "+00:00"))
        end_time = datetime.utcnow()
        processing_time_ms = int((end_time - start_time).total_seconds() * 1000)
        
        transaction_record = {
            "trace_id": trace_id,
            "transaction_id": payload.get("transaction_id"),
            "amount": payload.get("amount"),
            "user_id": payload.get("user_id"),
            "payee_id": payload.get("payee_id"),
            "final_status": final_status,
            "ai_decision": payload.get("ai_decision"),
            "risk_level": payload.get("risk_level"),
            "combined_score": payload.get("combined_score"),
            "timestamp": payload.get("timestamp"),
            "finalized_at": datetime.utcnow().isoformat() + "Z",
            "processing_time_ms": processing_time_ms
        }
        
        result = collection.insert_one(transaction_record)
        client.close()
        
        log("INFO", "payment-backend", trace_id, "FINALIZER", "Transaction saved to MongoDB", {
            "collection": "transactions",
            "document_id": str(result.inserted_id)
        })
    except Exception as e:
        log("ERROR", "payment-backend", trace_id, "FINALIZER", f"MongoDB save failed: {str(e)}")
    
    return {"status": "finalized", "final_status": final_status}
