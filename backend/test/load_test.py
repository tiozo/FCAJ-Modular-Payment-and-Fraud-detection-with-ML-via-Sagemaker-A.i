import asyncio
import uuid
import os
import time
from datetime import datetime
from temporalio.client import Client

async def trigger_workflow(client, workflow_id, amount, user_id, payee_id):
    trace_id = str(uuid.uuid4())
    payload = {
        "trace_id": trace_id,
        "amount": amount,
        "user_id": user_id,
        "payee_id": payee_id,
        "timestamp": datetime.utcnow().isoformat() + "Z"
    }
    
    try:
        result = await client.execute_workflow(
            "PaymentSagaWorkflow",
            payload,
            id=workflow_id,
            task_queue="payment-queue"
        )
        return {"success": True, "trace_id": trace_id, "status": result['final_status']}
    except Exception as e:
        return {"success": False, "trace_id": trace_id, "error": str(e)}

async def main():
    temporal_host = os.getenv("TEMPORAL_HOST", "localhost")
    client = await Client.connect(f"{temporal_host}:7233")
    
    num_requests = 10000
    batch_size = 100
    
    print(f"Starting load test: {num_requests} requests")
    print(f"Batch size: {batch_size}")
    print(f"Target: {temporal_host}:7233")
    print("-" * 50)
    
    start_time = time.time()
    success_count = 0
    failure_count = 0
    
    for batch_num in range(0, num_requests, batch_size):
        batch_start = time.time()
        tasks = []
        
        for i in range(batch_size):
            workflow_num = batch_num + i
            if workflow_num >= num_requests:
                break
                
            workflow_id = f"load-test-{workflow_num}-{int(time.time() * 1000)}"
            amount = 100.0 + (workflow_num % 900)
            user_id = f"user_{workflow_num % 1000}"
            payee_id = f"merchant_{workflow_num % 100}"
            
            tasks.append(trigger_workflow(client, workflow_id, amount, user_id, payee_id))
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        for result in results:
            if isinstance(result, dict) and result.get("success"):
                success_count += 1
            else:
                failure_count += 1
        
        batch_time = time.time() - batch_start
        completed = batch_num + len(tasks)
        elapsed = time.time() - start_time
        rate = completed / elapsed if elapsed > 0 else 0
        
        print(f"Progress: {completed}/{num_requests} | Success: {success_count} | Failed: {failure_count} | Rate: {rate:.2f} req/s | Batch time: {batch_time:.2f}s")
    
    total_time = time.time() - start_time
    
    print("-" * 50)
    print(f"Load test completed!")
    print(f"Total time: {total_time:.2f}s")
    print(f"Total requests: {num_requests}")
    print(f"Successful: {success_count}")
    print(f"Failed: {failure_count}")
    print(f"Average rate: {num_requests / total_time:.2f} req/s")

if __name__ == "__main__":
    asyncio.run(main())
