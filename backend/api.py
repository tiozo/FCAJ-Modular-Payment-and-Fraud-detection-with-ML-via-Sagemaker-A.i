from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from temporalio.client import Client
from workflow import PaymentSagaWorkflow
from pymongo import MongoClient
import uuid
import os
from datetime import datetime

app = FastAPI(title="Payment Processing API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class PaymentRequest(BaseModel):
    amount: float
    user_id: str
    payee_id: str
    timestamp: str = None

@app.post("/payment")
async def process_payment(request: PaymentRequest):
    temporal_host = os.getenv("TEMPORAL_HOST", "localhost")
    client = await Client.connect(f"{temporal_host}:7233")
    
    trace_id = str(uuid.uuid4())
    
    payload = {
        "trace_id": trace_id,
        "amount": request.amount,
        "user_id": request.user_id,
        "payee_id": request.payee_id,
        "timestamp": request.timestamp or (datetime.utcnow().isoformat() + "Z")
    }
    
    result = await client.execute_workflow(
        PaymentSagaWorkflow.run,
        payload,
        id=f"payment-workflow-{trace_id}",
        task_queue="payment-queue"
    )
    
    return {
        "trace_id": trace_id,
        "transaction_id": result.get("transaction_id"),
        "final_status": result["final_status"],
        "ai_decision": result.get("ai_result", {}).get("decision"),
        "risk_level": result.get("ai_result", {}).get("risk_level"),
        "combined_score": result.get("ai_result", {}).get("combined_score"),
        "error": result.get("error")
    }

@app.get("/stats")
async def get_stats():
    mongo_host = os.getenv("MONGO_HOST", "localhost")
    mongo_client = MongoClient(f"mongodb://{mongo_host}:27017/")
    db = mongo_client["payment_db"]
    collection = db["transactions"]
    
    total = collection.count_documents({})
    success = collection.count_documents({"final_status": "SUCCESS"})
    
    pipeline = [
        {"$match": {"processing_time_ms": {"$exists": True, "$ne": None}}},
        {"$group": {"_id": None, "avg_time": {"$avg": "$processing_time_ms"}}}
    ]
    result = list(collection.aggregate(pipeline))
    avg_time = int(result[0]["avg_time"]) if result and result[0].get("avg_time") else 0
    
    return {
        "total": total,
        "success_rate": round((success / total * 100) if total > 0 else 0, 2),
        "avg_time": avg_time
    }

@app.get("/health")
async def health():
    return {"status": "healthy"}