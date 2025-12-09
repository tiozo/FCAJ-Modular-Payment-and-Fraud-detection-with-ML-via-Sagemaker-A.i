import asyncio
import uuid
import os
from datetime import datetime
from temporalio.client import Client
from workflow import PaymentSagaWorkflow

async def main():
    temporal_host = os.getenv("TEMPORAL_HOST", "localhost")
    client = await Client.connect(f"{temporal_host}:7233")
    
    trace_id = str(uuid.uuid4())
    
    payload = {
        "trace_id": trace_id,
        "amount": 150.75,
        "user_id": "user_12345",
        "payee_id": "merchant_67890",
        "timestamp": datetime.utcnow().isoformat() + "Z"
    }
    
    print(f"Triggering workflow with trace_id: {trace_id}")
    print(f"Payload: {payload}")
    
    result = await client.execute_workflow(
        PaymentSagaWorkflow.run,
        payload,
        id=f"payment-workflow-{trace_id}",
        task_queue="payment-queue"
    )
    
    print(f"\nWorkflow Result:")
    print(f"  Final Status: {result['final_status']}")
    print(f"  Transaction ID: {result.get('transaction_id')}")
    print(f"  AI Decision: {result.get('ai_result', {}).get('decision')}")
    print(f"  Risk Level: {result.get('ai_result', {}).get('risk_level')}")
    print(f"  Combined Score: {result.get('ai_result', {}).get('combined_score')}")

if __name__ == "__main__":
    asyncio.run(main())
