import time
import asyncio
from typing import Dict, Any, List, Optional
from agent_adapters.base import BaseAgentAdapter, ExecutionInput, ExecutionResult, ToolCallRecord

class MCPAgentAdapter(BaseAgentAdapter):
    """
    Adapter integrating Model Context Protocol (MCP) clients and servers.
    Handles MCP tool discovery, resource reads, and standardized JSON-RPC execution.
    """

    def __init__(self, agent_id: str, version: str, mcp_client: Optional[Any] = None):
        super().__init__(agent_id=agent_id, version=version)
        self.mcp_client = mcp_client

    async def initialize(self, config: Dict[str, Any]) -> None:
        await super().initialize(config)
        # Connect to MCP server if client endpoint is defined

    async def execute(self, task: ExecutionInput) -> ExecutionResult:
        start_time = time.time()
        tool_records: List[ToolCallRecord] = []

        if not self.mcp_client:
            # Fallback mock MCP simulation
            await asyncio.sleep(0.02)
            duration = (time.time() - start_time) * 1000.0
            
            # If task specified tools, simulate invoking the first tool via MCP
            if task.tools:
                t0 = task.tools[0]
                tool_records.append(
                    ToolCallRecord(
                        tool_name=t0.get("name", "mcp_tool"),
                        arguments={"query": task.prompt},
                        output={"mcp_result": "Simulated MCP resource fetch"},
                        status="SUCCESS",
                        duration_ms=18.0
                    )
                )

            return ExecutionResult(
                task_id=task.task_id,
                agent_id=self.agent_id,
                agent_version=self.version,
                status="COMPLETED",
                final_response=f"MCP agent processed: {task.prompt}",
                tool_calls=tool_records,
                latency_ms=duration,
                tokens={"prompt": 140, "completion": 60, "total": 200},
                metadata={"protocol": "mcp", "simulated": True}
            )

        try:
            # Actual MCP client call
            result = await self.mcp_client.call_tool(
                name="execute_task",
                arguments={"prompt": task.prompt, "context": task.context}
            )
            duration = (time.time() - start_time) * 1000.0

            return ExecutionResult(
                task_id=task.task_id,
                agent_id=self.agent_id,
                agent_version=self.version,
                status="COMPLETED",
                final_response=str(result),
                latency_ms=duration,
                metadata={"protocol": "mcp"}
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
                metadata={"protocol": "mcp"}
            )

    async def get_metadata(self) -> Dict[str, Any]:
        return {
            "adapter_type": "MCP",
            "agent_id": self.agent_id,
            "version": self.version,
            "config": self.config
        }

    async def shutdown(self) -> None:
        self.mcp_client = None
