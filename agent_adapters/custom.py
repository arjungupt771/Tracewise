import time
import inspect
from typing import Dict, Any, Callable, Optional, List
from agent_adapters.base import BaseAgentAdapter, ExecutionInput, ExecutionResult, ToolCallRecord

class CustomPythonAgentAdapter(BaseAgentAdapter):
    """
    Adapter for evaluating arbitrary Python agents (functions, callable classes, or pipeline runners).
    Supports injecting tools and capturing function call telemetry.
    """

    def __init__(
        self,
        agent_id: str,
        version: str,
        runner_fn: Optional[Callable[[Dict[str, Any]], Any]] = None
    ):
        super().__init__(agent_id=agent_id, version=version)
        self.runner_fn = runner_fn
        self.registered_tools: Dict[str, Callable] = {}

    def register_tool(self, name: str, fn: Callable) -> None:
        self.registered_tools[name] = fn

    async def initialize(self, config: Dict[str, Any]) -> None:
        await super().initialize(config)
        # Allows dynamically loading a callable path if provided in config
        callable_target = config.get("callable_target")
        if callable_target and not self.runner_fn:
            # Can import target dynamically e.g. "my_module.my_agent"
            import importlib
            mod_name, func_name = callable_target.rsplit(".", 1)
            mod = importlib.import_module(mod_name)
            self.runner_fn = getattr(mod, func_name)

    async def execute(self, task: ExecutionInput) -> ExecutionResult:
        start_time = time.time()
        tool_calls: List[ToolCallRecord] = []

        if not self.runner_fn:
            return ExecutionResult(
                task_id=task.task_id,
                agent_id=self.agent_id,
                agent_version=self.version,
                status="FAILED",
                error="CustomPythonAgentAdapter has no runner function configured.",
                latency_ms=(time.time() - start_time) * 1000.0
            )

        try:
            # Prepare payload
            payload = {
                "prompt": task.prompt,
                "context": task.context,
                "system_prompt": task.system_prompt,
                "tools": self.registered_tools,
                "constraints": task.constraints
            }

            # Handle both async and sync runners
            if inspect.iscoroutinefunction(self.runner_fn):
                raw_output = await self.runner_fn(payload)
            else:
                raw_output = self.runner_fn(payload)

            duration = (time.time() - start_time) * 1000.0

            # If raw_output is a dictionary with structured response
            if isinstance(raw_output, dict):
                response_text = raw_output.get("response", str(raw_output))
                tokens = raw_output.get("tokens", {"prompt": 100, "completion": 50, "total": 150})
                # Extract any recorded tool calls
                if "tool_calls" in raw_output:
                    for tc in raw_output["tool_calls"]:
                        tool_calls.append(ToolCallRecord(**tc) if isinstance(tc, dict) else tc)
            else:
                response_text = str(raw_output)
                tokens = {"prompt": 100, "completion": 50, "total": 150}

            return ExecutionResult(
                task_id=task.task_id,
                agent_id=self.agent_id,
                agent_version=self.version,
                status="COMPLETED",
                final_response=response_text,
                tool_calls=tool_calls,
                tokens=tokens,
                latency_ms=duration,
                metadata={"custom_python": True}
            )

        except Exception as e:
            duration = (time.time() - start_time) * 1000.0
            return ExecutionResult(
                task_id=task.task_id,
                agent_id=self.agent_id,
                agent_version=self.version,
                status="FAILED",
                error=str(e),
                latency_ms=duration
            )

    async def get_metadata(self) -> Dict[str, Any]:
        return {
            "adapter_type": "CUSTOM_PYTHON",
            "agent_id": self.agent_id,
            "version": self.version,
            "tools_registered": list(self.registered_tools.keys()),
            "config": self.config
        }

    async def shutdown(self) -> None:
        self.registered_tools.clear()
