import asyncio
import os
from temporalio.client import Client

async def main():
    temporal_host = os.getenv("TEMPORAL_HOST", "localhost")
    client = await Client.connect(f"{temporal_host}:7233")
    
    print("Terminating all running workflows...")
    
    count = 0
    async for workflow in client.list_workflows("ExecutionStatus='Running'"):
        try:
            handle = client.get_workflow_handle(workflow.id)
            await handle.terminate("Bulk termination")
            count += 1
            if count % 100 == 0:
                print(f"Terminated {count} workflows...")
        except Exception as e:
            print(f"Failed to terminate {workflow.id}: {e}")
    
    print(f"Total terminated: {count} workflows")

if __name__ == "__main__":
    asyncio.run(main())
