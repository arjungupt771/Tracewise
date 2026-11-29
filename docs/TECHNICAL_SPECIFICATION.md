# Tracewise: Technical Specification

## 1. System Components & Runtime Specifications

### 1.1 Backend Runtime
- **Python**: 3.11.9+
- **Web Framework**: FastAPI (ASGI) with Starlette
- **Data Validation**: Pydantic v2 (Strict typing, serialization, model validation)
- **ORM / Persistence**: SQLAlchemy 2.0 (Declarative Base, async/sync sessions), Alembic migrations
- **Analytical Engine**: Pandas 2.x, NumPy 1.26+, SciPy (for bootstrapping & distributions)
- **Task Dispatcher**: Asyncio concurrency pool with Semaphore-based rate limiting; Celery + Redis compatible worker interface

### 1.2 Frontend Runtime
- **Node**: 22+
- **Tooling**: Vite + React 18 + TypeScript 5
- **UI & Styling**: Tailwind CSS, Lucide React (Icons), Recharts (Analytical visualizers)
- **State Management**: React Query / Hooks / Context

## 2. Standardized Execution Contracts

### 2.1 Execution Input Schema
```python
class ExecutionInput(BaseModel):
    task_id: str
    prompt: str
    system_prompt: Optional[str] = None
    context: Dict[str, Any] = Field(default_factory=dict)
    tools: List[Dict[str, Any]] = Field(default_factory=list)
    constraints: Dict[str, Any] = Field(default_factory=dict)
    metadata: Dict[str, Any] = Field(default_factory=dict)
```

### 2.2 Execution Result Schema
```python
class ToolCallRecord(BaseModel):
    call_id: str
    tool_name: str
    arguments: Dict[str, Any]
    output: Optional[Any] = None
    status: str = "SUCCESS"  # SUCCESS | FAILED
    error: Optional[str] = None
    duration_ms: float
    timestamp: float

class ExecutionResult(BaseModel):
    task_id: str
    agent_id: str
    agent_version: str
    status: str = "COMPLETED"  # COMPLETED | FAILED | TIMEOUT | CANCELLED
    final_response: Optional[str] = None
    tool_calls: List[ToolCallRecord] = Field(default_factory=list)
    intermediate_steps: List[Dict[str, Any]] = Field(default_factory=list)
    tokens: Dict[str, int] = Field(default_factory=lambda: {"prompt": 0, "completion": 0, "total": 0})
    latency_ms: float
    time_to_first_token_ms: Optional[float] = None
    error: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)
```

### 2.3 Evaluation Verdict Schema
```python
class EvaluatorScore(BaseModel):
    evaluator_name: str
    evaluator_type: str  # DETERMINISTIC | LLM_JUDGE | COMPOSITE
    score: float  # [0.0 - 1.0]
    passed: bool
    reason: str
    evidence: List[str] = Field(default_factory=list)
    confidence: Optional[float] = None
    details: Dict[str, Any] = Field(default_factory=dict)

class EvaluationResult(BaseModel):
    result_id: str
    run_id: str
    test_case_id: str
    agent_id: str
    scores: Dict[str, EvaluatorScore]
    overall_score: float
    passed: bool
    failure_category: Optional[str] = None  # tool_selection, hallucination, timeout, etc.
    latency_ms: float
    cost_usd: float
    trace_id: str
    timestamp: float
```

## 3. Concurrency, Queue & Failure Recovery Model
1. **Concurrency Control**: Evaluations run via worker pools bounded by `max_concurrent_tasks`.
2. **Task Isolation**: Each test case execution is encapsulated in an isolated async context with `asyncio.wait_for(timeout=max_case_timeout)`.
3. **Partial Run Preservation**: If an individual case raises an unhandled exception or times out, the result is flagged with `status=FAILED`, failure taxonomy is attributed, and the orchestrator immediately moves to the next case.
4. **Resumption & Reconciliation**: Runs maintain an in-database progress counter (`completed_cases`, `failed_cases`). An interrupted run can be resumed by querying unexecuted test case IDs.
