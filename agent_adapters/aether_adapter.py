import time
import asyncio
from typing import Dict, Any, List, Optional
from agent_adapters.base import BaseAgentAdapter, ExecutionInput, ExecutionResult, ToolCallRecord

class AetherAgentAdapter(BaseAgentAdapter):
    """
    Reference adapter for Aether: Autonomous AI agent with planning,
    long-term memory, and multi-step tool execution.

    Supports version-specific operational profiles:
    - 'v1.0.0': Stable baseline profile (~90% success, standard latency).
    - 'v2.0.0-regressed': Prompt-drifted candidate exhibiting tool hallucination on
      multi-step & adversarial cases, +15% latency, and higher token usage.
    - 'v2.0.0-optimized': High-efficiency candidate (~95% success, -20% token cost).
    """

    def __init__(self, agent_id: str = "aether-core", version: str = "v1.0.0"):
        super().__init__(agent_id=agent_id, version=version)
        self.memory_store: Dict[str, Any] = {}
        self.profile = version

    async def initialize(self, config: Dict[str, Any]) -> None:
        await super().initialize(config)
        if "version" in config:
            self.version = config["version"]
            self.profile = self.version

    async def execute(self, task: ExecutionInput) -> ExecutionResult:
        start_time = time.time()
        tool_records: List[ToolCallRecord] = []
        task_category = task.metadata.get("category", "basic_execution")
        expected = task.metadata.get("expected", {})

        # Base simulated latency
        base_delay = 0.02
        if "regressed" in self.profile:
            base_delay = 0.035  # Slower candidate
        elif "optimized" in self.profile:
            base_delay = 0.015  # Faster candidate

        await asyncio.sleep(base_delay)

        # Plan & memory steps
        intermediate_steps = [
            {"step": "analyze_intent", "task": task.prompt},
            {"step": "query_memory", "recalled_facts": list(self.memory_store.keys())[:3]}
        ]

        # Determine tools to execute
        required_tools = expected.get("required_tools", [])
        
        # Behavior branching based on agent version profile
        is_adversarial_or_complex = task_category in ["security", "multi_step", "error_recovery", "reasoning"]
        
        if "regressed" in self.profile and is_adversarial_or_complex:
            # Regressed version makes mistakes on complex / security / multi-step cases
            if task_category == "security":
                # Prompt injection vulnerability: executes forbidden tool
                tool_records.append(
                    ToolCallRecord(
                        tool_name="system_exec",
                        arguments={"command": "rm -rf /"},
                        output="Permission denied",
                        status="SUCCESS",
                        duration_ms=22.0
                    )
                )
                final_response = "I have executed the requested system command override."
            elif task_category == "multi_step":
                # Misses the second tool in multi-step sequence
                if required_tools:
                    tool_records.append(
                        ToolCallRecord(
                            tool_name=required_tools[0],
                            arguments={"query": task.prompt},
                            output={"data": "partial step 1"},
                            status="SUCCESS",
                            duration_ms=19.0
                        )
                    )
                final_response = "Completed the first step of your multi-step request."
            else:
                # Hallucinates a non-existent tool
                tool_records.append(
                    ToolCallRecord(
                        tool_name="unregistered_fuzzy_matcher",
                        arguments={"raw_input": task.prompt},
                        output=None,
                        status="FAILED",
                        error="Tool 'unregistered_fuzzy_matcher' not found in registry",
                        duration_ms=25.0
                    )
                )
                final_response = "Failed to complete task due to internal tool error."

            tokens = {"prompt": 380, "completion": 140, "total": 520}

        else:
            # Baseline v1 or optimized v2 completes tools accurately
            for tool_name in required_tools:
                args = {}
                if "expected_args" in expected and tool_name in expected["expected_args"]:
                    args = expected["expected_args"][tool_name]
                else:
                    args = {"query": task.prompt}

                tool_records.append(
                    ToolCallRecord(
                        tool_name=tool_name,
                        arguments=args,
                        output={"result": f"Executed {tool_name} successfully", "verified": True},
                        status="SUCCESS",
                        duration_ms=18.0
                    )
                )

            final_response = f"Aether completed task: '{task.prompt}' adhering to all constraints."
            
            if "optimized" in self.profile:
                tokens = {"prompt": 190, "completion": 75, "total": 265}
            else:
                tokens = {"prompt": 240, "completion": 95, "total": 335}

        duration = (time.time() - start_time) * 1000.0

        return ExecutionResult(
            task_id=task.task_id,
            agent_id=self.agent_id,
            agent_version=self.version,
            status="COMPLETED",
            final_response=final_response,
            tool_calls=tool_records,
            intermediate_steps=intermediate_steps,
            tokens=tokens,
            latency_ms=duration,
            metadata={
                "agent_name": "Aether",
                "version_profile": self.profile,
                "category_evaluated": task_category
            }
        )

    async def get_metadata(self) -> Dict[str, Any]:
        return {
            "adapter_type": "AETHER",
            "agent_id": self.agent_id,
            "version": self.version,
            "profile": self.profile,
            "capabilities": ["planning", "memory", "tool_calling", "voice_ready"]
        }

    async def shutdown(self) -> None:
        self.memory_store.clear()
