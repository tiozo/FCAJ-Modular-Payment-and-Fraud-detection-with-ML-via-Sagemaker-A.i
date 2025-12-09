from datetime import timedelta
from typing import Dict, Any
from temporalio import workflow
from temporalio.common import RetryPolicy

with workflow.unsafe.imports_passed_through():
    from activities import (
        validate_request,
        reserve_funds,
        check_fraud_sagemaker,
        commit_ledger,
        rollback_funds,
        finalize_notification
    )

@workflow.defn
class PaymentSagaWorkflow:
    @workflow.run
    async def run(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        trace_id = payload.get("trace_id")
        reservation_id = None
        transaction_id = None
        final_status = "FAILED"
        ai_result = {}
        
        retry_policy = RetryPolicy(
            initial_interval=timedelta(seconds=1),
            maximum_interval=timedelta(seconds=10),
            maximum_attempts=3,
            backoff_coefficient=2.0
        )
        
        try:
            # Step 1: Validate
            await workflow.execute_activity(
                validate_request,
                payload,
                start_to_close_timeout=timedelta(seconds=10),
                retry_policy=retry_policy
            )
            
            # Step 2: Reserve Funds
            reserve_result = await workflow.execute_activity(
                reserve_funds,
                payload,
                start_to_close_timeout=timedelta(seconds=10),
                retry_policy=retry_policy
            )
            reservation_id = reserve_result["reservation_id"]
            
            # Step 3: AI Fraud Check
            ai_result = await workflow.execute_activity(
                check_fraud_sagemaker,
                payload,
                start_to_close_timeout=timedelta(seconds=15),
                retry_policy=retry_policy
            )
            
            # Step 4: Decision Branch
            if ai_result.get("decision") == "ALLOW":
                commit_result = await workflow.execute_activity(
                    commit_ledger,
                    {**payload, "reservation_id": reservation_id},
                    start_to_close_timeout=timedelta(seconds=10),
                    retry_policy=retry_policy
                )
                transaction_id = commit_result["transaction_id"]
                final_status = "SUCCESS"
            else:
                await workflow.execute_activity(
                    rollback_funds,
                    {
                        **payload,
                        "reservation_id": reservation_id,
                        "reason": f"AI rejected: {ai_result.get('risk_level', 'UNKNOWN')}"
                    },
                    start_to_close_timeout=timedelta(seconds=10),
                    retry_policy=retry_policy
                )
                final_status = "REJECTED"
                
        except Exception as e:
            final_status = "FAILED"
            if reservation_id:
                try:
                    await workflow.execute_activity(
                        rollback_funds,
                        {
                            **payload,
                            "reservation_id": reservation_id,
                            "reason": f"Error: {str(e)}"
                        },
                        start_to_close_timeout=timedelta(seconds=10)
                    )
                except:
                    pass
            raise
        finally:
            # Step 5: Finalize
            await workflow.execute_activity(
                finalize_notification,
                {
                    **payload,
                    "final_status": final_status,
                    "transaction_id": transaction_id,
                    "ai_decision": ai_result.get("decision"),
                    "risk_level": ai_result.get("risk_level"),
                    "combined_score": ai_result.get("combined_score")
                },
                start_to_close_timeout=timedelta(seconds=10)
            )
        
        return {
            "trace_id": trace_id,
            "final_status": final_status,
            "transaction_id": transaction_id,
            "reservation_id": reservation_id,
            "ai_result": ai_result
        }
