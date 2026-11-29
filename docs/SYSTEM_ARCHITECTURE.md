# Tracewise: System Architecture & Design Specification

## 1. Architectural Principles
1. **Modular Subsystems**: Agent Execution, Evaluation, and Observability are completely independent subsystems. Changes or extensions in one module do not break or require refactoring in the others.
2. **Contract-Driven Boundaries**: Standardized data transfer objects (DTOs) with Pydantic v2 define all internal boundaries (e.g., `ExecutionInput`, `ExecutionResult`, `EvaluationVerdict`, `TraceSpan`).
3. **Reproducible Snapshots**: Executions freeze exact dataset versions, prompt templates, and evaluator definitions.
4. **Resilient Failure Isolation**: Any agent crash, rate limit, or unexpected exception is trapped at the execution harness boundary, converted into a structured `ExecutionResult(status=FAILED, error=...)`, and evaluated as a failure without terminating the suite.

## 2. Component Decomposition

```mermaid
flowchart TD
    subgraph UI ["Presentation Layer (React + TypeScript)"]
        Dashboard["Overview & Metrics"]
        DatasetUI["Dataset & Case Manager"]
        RunUI["Run Monitor & Live Stream"]
        InspectorUI["Case Inspector & Traces"]
        DiffUI["Regression & Benchmark Diff"]
    end

    subgraph API ["Gateway Layer (FastAPI)"]
        Router["REST / SSE Endpoints"]
        AuthMid["Auth & Tenant Isolation"]
        ValidMid["Pydantic Schema Validation"]
    end

    subgraph ServiceLayer ["Core Service Orchestration"]
        EvalMgr["Evaluation Service"]
        TraceMgr["Observability Service"]
        RegrMgr["Regression Engine"]
        StatMgr["Statistical Analyzer"]
    end

    subgraph Storage ["Persistent Infrastructure"]
        DB[(PostgreSQL / SQLite)]
        TraceStore[(OpenTelemetry Trace Store)]
        Cache[(Redis / In-Memory State)]
    end

    subgraph Engine ["Evaluation Engine (Independent Package)"]
        Runner["Async Execution Runner"]
        DetEval["Deterministic Evaluators"]
        LLMJudge["LLM-as-a-Judge"]
        FailureClassifier["Failure Categorizer"]
    end

    subgraph Adapters ["Agent Adapter Subsystem"]
        BaseAdapter["BaseAgentAdapter Interface"]
        CustomPy["Custom Python Adapter"]
        MockAdp["Mock Adapter (Testing)"]
        LangGraphAdp["LangGraph Adapter"]
        LangChainAdp["LangChain Adapter"]
        MCPAdp["MCP Protocol Adapter"]
        AetherAdp["Aether Agent Adapter"]
    end

    UI -->|HTTP / SSE| API
    API --> ServiceLayer
    ServiceLayer --> Storage
    ServiceLayer --> Engine
    Engine --> Adapters
```

## 3. Subsystem Detailed Design

### 3.1 Presentation Layer (Frontend)
- **Technology**: React 18, TypeScript, Tailwind CSS, Lucide Icons, Recharts.
- **State Management**: React Query / Hooks for caching, polling, and Server-Sent Events (SSE) updates.
- **Key Modules**:
  - `Overview`: Aggregated platform health, pass rates, latency trends, cost per run.
  - `Datasets`: Filterable dataset grid, schema validator, test case builder.
  - `Evaluations`: Execution trigger modal, live progress bar, comprehensive test case matrix.
  - `Trace Inspector`: Step-by-step waterfall timeline showing parent-child spans and tool calls.
  - `Regression Comparison`: Side-by-side run differential matrix showing regressions, fixes, and delta metrics.

### 3.2 Gateway Layer (Backend API)
- **Technology**: FastAPI, Pydantic v2, Starlette CORS/Middleware.
- **Key Capabilities**:
  - Request validation and serialization.
  - Asynchronous background task dispatching.
  - Server-Sent Events for streaming evaluation progress.
  - Multi-tenant workspace filtering and API key authorization.

### 3.3 Evaluation Engine
- Independent, separately importable Python package (`evaluation_engine/`).
- **Runner**: Implements an asynchronous task queue with concurrency control (via `asyncio.Semaphore`), timeout wrappers, and exponential retry policies.
- **Deterministic Evaluators**: Pure Python rule engines checking exact outputs, regexes, tool selection Jaccard indices, argument schemas, execution limits, and safety invariants.
- **LLM Judge**: Standardized scoring harness with calibrated prompts, producing structured JSON evaluations with explicit evidence quotes and confidence scores.

### 3.4 Observability Subsystem
- **Tracing**: Native OpenTelemetry span collector creating standard hierarchical traces:
  `run.span -> testcase.span -> agent.init -> agent.llm_call -> agent.tool_call`.
- **Redaction**: Pipeline filter sanitizing sensitive keys, bearer tokens, passwords, and PII from traces.
- **Cost Engine**: Real-time token calculation using cataloged pricing models ($/1M input and output tokens).
- **Failure Analyzer**: Rule-based heuristic categorization attributing errors to tools, reasoning, timeouts, hallucinations, or infrastructure.

### 3.5 Agent Adapter Subsystem
- Enforces the abstract base contract:
  ```python
  class BaseAgentAdapter(ABC):
      @abstractmethod
      async def initialize(self, config: Dict[str, Any]) -> None: ...

      @abstractmethod
      async def execute(self, task: ExecutionInput) -> ExecutionResult: ...

      @abstractmethod
      async def get_metadata(self) -> Dict[str, Any]: ...

      @abstractmethod
      async def shutdown(self) -> None: ...
  ```
- Ensures agents run inside an isolated boundary and return structured `ExecutionResult` records containing responses, tool call history, intermediate events, and timing diagnostics.
