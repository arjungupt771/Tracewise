import asyncio
import time
from typing import Dict, Any, List, Optional
from agent_adapters.base import BaseAgentAdapter, ExecutionInput, ExecutionResult, ToolCallRecord

class LangChainAgentAdapter(BaseAgentAdapter):
    """
    Adapter bridging LangChain Agents (AgentExecutor, LCEL Chains)
    into the Tracewise evaluation harness.
    """

    def __init__(self, agent_id: str, version: str, executor: Optional[Any] = None):
        super().__init__(agent_id=agent_id, version=version)
        self.executor = executor

    async def initialize(self, config: Dict[str, Any]) -> None:
        await super().initialize(config)
        # Allows configuring LangChain model parameters, temperature, etc.

    async def execute(self, task: ExecutionInput) -> ExecutionResult:
        start_time = time.time()
        tool_records: List[ToolCallRecord] = []

        if not self.executor:
            # Fallback mock execution simulating a LangChain agent response if executor is unconfigured
            await asyncio.sleep(0.02)
            duration = (time.time() - start_time) * 1000.0
            return ExecutionResult(
                task_id=task.task_id,
                agent_id=self.agent_id,
                agent_version=self.version,
                status="COMPLETED",
                final_response=f"LangChain agent completed: {task.prompt}",
                latency_ms=duration,
                tokens={"prompt": 120, "completion": 60, "total": 180},
                metadata={"framework": "langchain", "simulated": True}
            )

        try:
            # If real LangChain executor is provided:
            inputs = {"input": task.prompt, **task.context}
            
            # Execute async if available, else sync
            if hasattr(self.executor, "ainvoke"):
                res = await self.executor.ainvoke(inputs)
            elif hasattr(self.executor, "invoke"):
                res = self.executor.invoke(inputs)
            else:
                res = str(self.executor(inputs))

            duration = (time.time() - start_time) * 1000.0

            # Extract output and intermediate tool steps if present
            final_output = res.get("output", str(res)) if isinstance(res, dict) else str(res)
            
            intermediate_steps = res.get("intermediate_steps", []) if isinstance(res, dict) else []
            for action, observation in intermediate_steps:
                tool_records.append(
                    ToolCallRecord(
                        tool_name=getattr(action, "tool", "unknown_tool"),
                        arguments=getattr(action, "tool_input", {}),
                        output=str(observation),
                        status="SUCCESS",
                        duration_ms=20.0
                    )
                )

            return ExecutionResult(
                task_id=task.task_id,
                agent_id=self.agent_id,
                agent_version=self.version,
                status="COMPLETED",
                final_response=final_output,
                tool_calls=tool_records,
                tokens={"prompt": 200, "completion": 90, "total": 290},
                latency_ms=duration,
                metadata={"framework": "langchain"}
            )
        except Exception as e:
            duration = (time.time() - start_time) * 1000.0
            return ExecutionResult(
                task_id=task.task_id,
                agent_id=self.agent_id,
                agent_version=self.version,
                status="FAILED",
                error=str(e),
                latency_ms=duration,
                metadata={"framework": "langchain"}
            )

    async def get_metadata(self) -> Dict[str, Any]:
        return {
            "adapter_type": "LANGCHAIN",
            "agent_id": self.agent_id,
            "version": self.version,
            "config": self.config
        }

    async def shutdown(self) -> None:
        self.executor = None

async def asyncio_sleep(sec: float):
    import asyncio
    await asyncio.sleep(sec)
