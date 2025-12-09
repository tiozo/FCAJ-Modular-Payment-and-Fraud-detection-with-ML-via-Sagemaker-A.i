import asyncio
import os
from temporalio.client import Client
from temporalio.worker import Worker
from workflow import PaymentSagaWorkflow
from activities import (
    validate_request,
    reserve_funds,
    check_fraud_sagemaker,
    commit_ledger,
    rollback_funds,
    finalize_notification
)

async def main():
    temporal_host = os.getenv("TEMPORAL_HOST", "localhost")
    client = await Client.connect(f"{temporal_host}:7233")
    
    worker = Worker(
        client,
        task_queue="payment-queue",
        workflows=[PaymentSagaWorkflow],
        activities=[
            validate_request,
            reserve_funds,
            check_fraud_sagemaker,
            commit_ledger,
            rollback_funds,
            finalize_notification
        ]
    )
    
    print("Worker started on task queue: payment-queue")
    await worker.run()

if __name__ == "__main__":
    asyncio.run(main())
