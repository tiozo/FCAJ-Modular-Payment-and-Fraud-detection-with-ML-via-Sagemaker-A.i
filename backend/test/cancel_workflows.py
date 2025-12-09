import asyncio
import os
from temporalio.client import Client

async def main():
    temporal_host = os.getenv("TEMPORAL_HOST", "localhost")
    client = await Client.connect(f"{temporal_host}:7233")
    
    print("Fetching all running workflows...")
    
    async for workflow in client.list_workflows("ExecutionStatus='Running'"):
        try:
            handle = client.get_workflow_handle(workflow.id)
            await handle.cancel()
            print(f"Cancelled: {workflow.id}")
        except Exception as e:
            print(f"Failed to cancel {workflow.id}: {e}")
    
    print("All workflows cancelled!")

if __name__ == "__main__":
    asyncio.run(main())
