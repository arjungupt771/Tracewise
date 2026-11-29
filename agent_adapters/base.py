from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional
import time
import uuid
from pydantic import BaseModel, Field

class ToolCallRecord(BaseModel):
    call_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    tool_name: str
    arguments: Dict[str, Any] = Field(default_factory=dict)
    output: Optional[Any] = None
    status: str = "SUCCESS"  # SUCCESS | FAILED
    error: Optional[str] = None
    duration_ms: float = 0.0
    timestamp: float = Field(default_factory=time.time)

class ExecutionInput(BaseModel):
    task_id: str
    prompt: str
    system_prompt: Optional[str] = None
    context: Dict[str, Any] = Field(default_factory=dict)
    tools: List[Dict[str, Any]] = Field(default_factory=list)
    constraints: Dict[str, Any] = Field(default_factory=dict)
    metadata: Dict[str, Any] = Field(default_factory=dict)

class ExecutionResult(BaseModel):
    task_id: str
    agent_id: str
    agent_version: str
    status: str = "COMPLETED"  # COMPLETED | FAILED | TIMEOUT | CANCELLED
    final_response: Optional[str] = None
    tool_calls: List[ToolCallRecord] = Field(default_factory=list)
    intermediate_steps: List[Dict[str, Any]] = Field(default_factory=list)
    tokens: Dict[str, int] = Field(default_factory=lambda: {"prompt": 0, "completion": 0, "total": 0})
    latency_ms: float = 0.0
    time_to_first_token_ms: Optional[float] = None
    error: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)

class BaseAgentAdapter(ABC):
    """
    Framework-agnostic interface that every agent must implement
    for evaluation in Tracewise.
    """

    def __init__(self, agent_id: str, version: str):
        self.agent_id = agent_id
        self.version = version
        self.config: Dict[str, Any] = {}

    @abstractmethod
    async def initialize(self, config: Dict[str, Any]) -> None:
        """Initialize models, connection pools, and environment."""
        self.config = config

    @abstractmethod
    async def execute(self, task: ExecutionInput) -> ExecutionResult:
        """
        Execute task and produce standardized ExecutionResult telemetry.
        """
        pass

    @abstractmethod
    async def get_metadata(self) -> Dict[str, Any]:
        """Return agent configuration, parameters, and tool registry."""
        pass

    @abstractmethod
    async def shutdown(self) -> None:
        """Clean up resources, terminate subprocesses."""
        pass
