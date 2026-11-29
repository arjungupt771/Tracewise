# Tracewise: Agent Integration Specification

## 1. Principles of Agent Independence
The core thesis of Tracewise is that the evaluation platform MUST NOT be tightly coupled to any single agent library or framework. An agent under evaluation is a "black box with structured execution telemetry."

To achieve this:
1. Agent code never imports `Tracewise` directly inside its core logic.
2. An **Adapter** wraps the agent, translating framework-specific abstractions (LangGraph states, LangChain agent executors, MCP client connections, or custom Python scripts) into standardized `ExecutionInput` and `ExecutionResult` structures.
3. Observability telemetry is captured via standardized OpenTelemetry spans or extracted from the adapter's `ExecutionResult`.

## 2. The Abstract Agent Adapter Interface

```python
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional

class BaseAgentAdapter(ABC):
    """
    Standard interface that every agent must implement to be evaluated by Tracewise.
    """

    def __init__(self, agent_id: str, version: str):
        self.agent_id = agent_id
        self.version = version
        self.config: Dict[str, Any] = {}

    @abstractmethod
    async def initialize(self, config: Dict[str, Any]) -> None:
        """
        Configure the agent runtime (load weights, initialize clients, establish DB pools).
        """
        self.config = config

    @abstractmethod
    async def execute(self, task: "ExecutionInput") -> "ExecutionResult":
        """
        Execute the agent against a specific test case task.
        Must return a standardized ExecutionResult containing output, tool calls, and timing.
        """
        pass

    @abstractmethod
    async def get_metadata(self) -> Dict[str, Any]:
        """
        Return agent metadata (model, temperature, tools available, system prompt hash).
        """
        pass

    @abstractmethod
    async def shutdown(self) -> None:
        """
        Clean up resources, close connections, terminate subprocesses.
        """
        pass
```

## 3. Supported Adapter Types

### 3.1 Custom Python Agent Adapter (`CustomPythonAgentAdapter`)
- Wraps any custom Python class, function, or CLI executable.
- Handles user-defined function calling, tool mocking, and step tracing.

### 3.2 Mock Agent Adapter (`MockAgentAdapter`)
- Deterministic adapter used for platform unit/integration testing, CI sanity validation, and baseline calibration.
- Configurable failure modes: simulated timeouts, simulated tool argument mismatch, simulated hallucination.

### 3.3 LangGraph Adapter (`LangGraphAgentAdapter`)
- Bridges stateful LangGraph workflows (`StateGraph`, `CompiledGraph`).
- Maps graph nodes, state transitions, and checkpoints to Tracewise trace spans.
- Extracts intermediate tool calls from `AIMessage.tool_calls`.

### 3.4 LangChain Adapter (`LangChainAgentAdapter`)
- Bridges LangChain `AgentExecutor` or LCEL Runnables.
- Maps callbacks (`on_tool_start`, `on_tool_end`, `on_llm_start`, `on_llm_end`) into Tracewise execution telemetry.

### 3.5 MCP (Model Context Protocol) Adapter (`MCPAgentAdapter`)
- Interacts with agents exposing or consuming MCP JSON-RPC protocols.
- Standardizes MCP tool discovery, resource reads, and prompt templates into evaluation test cases.

### 3.6 Aether Agent Adapter (`AetherAgentAdapter`)
- Reference integration demonstrating complex agent evaluation:
  - Planning and sub-task decomposition.
  - Long-term memory query & storage.
  - Multi-step tool calls.
  - Configurable deliberate regressions (for Phase 18 demonstration): prompt version toggle causing tool hallucinations or latency degradation.
