from typing import Dict, Any, List, Optional
from datetime import datetime
from pydantic import BaseModel, Field

# --- Projects ---
class ProjectCreate(BaseModel):
    name: str
    description: Optional[str] = None
    settings: Dict[str, Any] = Field(default_factory=dict)

class ProjectResponse(BaseModel):
    id: str
    name: str
    description: Optional[str] = None
    settings: Dict[str, Any]
    created_at: Optional[datetime] = None

# --- Agents & Versions ---
class AgentCreate(BaseModel):
    project_id: str
    name: str
    description: Optional[str] = None
    adapter_type: str = "CUSTOM"  # CUSTOM, MOCK, LANGGRAPH, LANGCHAIN, MCP, AETHER

class AgentVersionCreate(BaseModel):
    version: str
    system_prompt: Optional[str] = None
    model_name: Optional[str] = "gpt-4o"
    model_parameters: Dict[str, Any] = Field(default_factory=dict)
    tools_schema: List[Dict[str, Any]] = Field(default_factory=list)
    config: Dict[str, Any] = Field(default_factory=dict)

class AgentVersionResponse(BaseModel):
    id: str
    agent_id: str
    version: str
    system_prompt: Optional[str] = None
    model_name: Optional[str] = None
    model_parameters: Dict[str, Any] = Field(default_factory=dict)
    tools_schema: List[Dict[str, Any]] = Field(default_factory=list)
    created_at: Optional[datetime] = None

class AgentResponse(BaseModel):
    id: str
    project_id: str
    name: str
    description: Optional[str] = None
    adapter_type: str
    versions: List[AgentVersionResponse] = Field(default_factory=list)
    created_at: Optional[datetime] = None

# --- Datasets & TestCases ---
class TestCaseCreate(BaseModel):
    case_id: str
    category: str = "basic_execution"
    input_payload: Dict[str, Any]
    expected_output: Dict[str, Any]
    constraints: Dict[str, Any] = Field(default_factory=dict)
    tags: List[str] = Field(default_factory=list)

class TestCaseResponse(BaseModel):
    id: str
    dataset_id: str
    external_id: str
    category: str
    input_payload: Dict[str, Any]
    expected_output: Dict[str, Any]
    constraints: Dict[str, Any]
    tags: List[str]
    created_at: Optional[datetime] = None

class DatasetCreate(BaseModel):
    project_id: str
    name: str
    description: Optional[str] = None
    version: str = "1.0.0"

class DatasetResponse(BaseModel):
    id: str
    project_id: str
    name: str
    description: Optional[str] = None
    version: str
    total_cases: int
    categories: List[str]
    is_immutable: bool
    created_at: Optional[datetime] = None

# --- Evaluation Runs ---
class EvaluationRunCreate(BaseModel):
    project_id: str
    agent_version_id: str
    dataset_id: str
    name: str
    concurrency: int = 5
    timeout_seconds: float = 30.0
    evaluator_names: Optional[List[str]] = None

class EvaluationRunResponse(BaseModel):
    id: str
    project_id: str
    agent_version_id: str
    dataset_id: str
    name: str
    status: str
    summary_metrics: Dict[str, Any]
    quality_gate_passed: Optional[bool] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    error_message: Optional[str] = None
    created_at: Optional[datetime] = None

# --- Test Results & Human Review ---
class TestResultResponse(BaseModel):
    id: str
    run_id: str
    test_case_id: str
    external_id: Optional[str] = None
    category: Optional[str] = None
    status: str
    passed: bool
    overall_score: float
    latency_ms: float
    cost_usd: float
    failure_category: Optional[str] = None
    tool_calls: List[Dict[str, Any]]
    execution_output: Dict[str, Any]
    trace_id: Optional[str] = None
    human_reviewed: bool = False
    human_verdict: Optional[str] = None
    human_notes: Optional[str] = None

class HumanReviewSubmit(BaseModel):
    verdict: str  # APPROVED, OVERRIDDEN, REJECTED
    override_score: Optional[float] = None
    notes: Optional[str] = None

# --- Regression & Experiments ---
class RegressionCompareRequest(BaseModel):
    baseline_run_id: str
    candidate_run_id: str
    max_success_rate_drop: float = 0.0
    max_latency_increase_percent: float = 20.0
    max_cost_increase_percent: float = 25.0
    allow_new_failures: bool = False

class ExperimentCreate(BaseModel):
    project_id: str
    name: str
    description: Optional[str] = None
    baseline_run_id: Optional[str] = None
    candidate_run_id: Optional[str] = None
    hypothesis: Optional[str] = None
