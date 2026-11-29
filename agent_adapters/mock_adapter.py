import time
import asyncio
from typing import Dict, Any, List, Optional
from agent_adapters.base import BaseAgentAdapter, ExecutionInput, ExecutionResult, ToolCallRecord

class MockAgentAdapter(BaseAgentAdapter):
    """
    Mock agent adapter for unit testing, test suite calibration, and CI validation.
    Supports programmed behaviors, configurable delays, and deliberate faults.
    """

    def __init__(
        self,
        agent_id: str = "mock-agent",
        version: str = "1.0.0",
        simulated_latency_ms: float = 10.0,
        tool_behavior: Optional[Dict[str, Any]] = None,
        should_fail: bool = False,
        failure_error: str = "Simulated execution error",
        timeout_trigger: bool = False,
        token_cost: Optional[Dict[str, int]] = None
    ):
        super().__init__(agent_id=agent_id, version=version)
        self.simulated_latency_ms = simulated_latency_ms
        self.tool_behavior = tool_behavior or {}
        self.should_fail = should_fail
        self.failure_error = failure_error
        self.timeout_trigger = timeout_trigger
        self.token_cost = token_cost or {"prompt": 150, "completion": 80, "total": 230}

    async def initialize(self, config: Dict[str, Any]) -> None:
        await super().initialize(config)
        if "simulated_latency_ms" in config:
            self.simulated_latency_ms = float(config["simulated_latency_ms"])
        if "should_fail" in config:
            self.should_fail = bool(config["should_fail"])

    async def execute(self, task: ExecutionInput) -> ExecutionResult:
        start_time = time.time()

        if self.timeout_trigger:
            await asyncio.sleep(10.0)  # Trigger timeout if wrapper enforces lower timeout

        if self.simulated_latency_ms > 0:
            await asyncio.sleep(self.simulated_latency_ms / 1000.0)

        if self.should_fail:
            duration = (time.time() - start_time) * 1000.0
            return ExecutionResult(
                task_id=task.task_id,
                agent_id=self.agent_id,
                agent_version=self.version,
                status="FAILED",
                error=self.failure_error,
                latency_ms=duration,
                tokens={"prompt": 50, "completion": 0, "total": 50}
            )

        # Simulate tool calls if expected or configured
        tool_records: List[ToolCallRecord] = []
        if self.tool_behavior:
            for tool_name, tool_data in self.tool_behavior.items():
                tool_records.append(
                    ToolCallRecord(
                        tool_name=tool_name,
                        arguments=tool_data.get("arguments", {}),
                        output=tool_data.get("output", "success"),
                        status=tool_data.get("status", "SUCCESS"),
                        duration_ms=tool_data.get("duration_ms", 15.0)
                    )
                )

        final_response = f"Processed task: '{task.prompt}' successfully with mock agent."
        duration = (time.time() - start_time) * 1000.0

        return ExecutionResult(
            task_id=task.task_id,
            agent_id=self.agent_id,
            agent_version=self.version,
            status="COMPLETED",
            final_response=final_response,
            tool_calls=tool_records,
            tokens=self.token_cost,
            latency_ms=duration,
            metadata={"mock": True, "task_context": task.context}
        )

    async def get_metadata(self) -> Dict[str, Any]:
        return {
            "adapter_type": "MOCK",
            "agent_id": self.agent_id,
            "version": self.version,
            "simulated_latency_ms": self.simulated_latency_ms,
            "config": self.config
        }

    async def shutdown(self) -> None:
        pass
