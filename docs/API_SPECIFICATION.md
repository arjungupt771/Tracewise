# Tracewise: REST & Streaming API Specification

## 1. Overview
The Tracewise API Gateway is exposed at `/api/v1` with JSON request/response formats and Server-Sent Events (SSE) for streaming real-time evaluation logs and progress updates.

## 2. API Endpoints

### 2.1 Projects
- `POST /api/v1/projects`: Create a new project workspace.
- `GET /api/v1/projects`: List all active projects.
- `GET /api/v1/projects/{project_id}`: Retrieve project details, API keys, and settings.
- `PATCH /api/v1/projects/{project_id}`: Update project settings (concurrency, quality gates).

### 2.2 Agents & Versions
- `POST /api/v1/agents`: Register an agent (name, description, adapter type).
- `GET /api/v1/agents`: List registered agents.
- `GET /api/v1/agents/{agent_id}`: Get agent summary and registered versions.
- `POST /api/v1/agents/{agent_id}/versions`: Register a new agent version (prompt, model, tools, config).
- `GET /api/v1/agents/{agent_id}/versions/{version_id}`: Retrieve version details.

### 2.3 Datasets & Test Cases
- `POST /api/v1/datasets`: Create a dataset container.
- `GET /api/v1/datasets`: List datasets with case counts and category summaries.
- `GET /api/v1/datasets/{dataset_id}`: Get dataset metadata.
- `POST /api/v1/datasets/{dataset_id}/import`: Import test cases from JSON/JSONL/CSV.
- `GET /api/v1/datasets/{dataset_id}/export`: Export dataset in JSON format.
- `POST /api/v1/datasets/{dataset_id}/cases`: Add an individual test case.
- `GET /api/v1/datasets/{dataset_id}/cases`: List test cases with category and tag filtering.

### 2.4 Evaluation Runs
- `POST /api/v1/evaluations/run`: Start an evaluation run.
  - Body: `{ project_id, agent_version_id, dataset_id, name, concurrency, evaluators: [...] }`
- `GET /api/v1/evaluations/{run_id}`: Get run status, summary metrics, and quality gate outcome.
- `POST /api/v1/evaluations/{run_id}/cancel`: Abort an in-progress evaluation run.
- `GET /api/v1/evaluations/{run_id}/results`: Paginated list of test case results, scores, and failure categories.
- `GET /api/v1/evaluations/{run_id}/events`: SSE stream emitting real-time case completion events.

### 2.5 Test Results & Human Review
- `GET /api/v1/results/{result_id}`: Get full case result (input, output, tools, scores, failure taxonomy, trace link).
- `POST /api/v1/results/{result_id}/review`: Submit human review (verdict: APPROVED/OVERRIDDEN/REJECTED, notes).

### 2.6 Observability & Traces
- `GET /api/v1/traces/{trace_id}`: Fetch complete hierarchical trace tree and OpenTelemetry spans.
- `GET /api/v1/traces/{trace_id}/waterfall`: Formatted flamegraph/waterfall timeline for frontend rendering.

### 2.7 Regression & Experiments
- `POST /api/v1/regression/compare`: Compare baseline run vs candidate run.
  - Returns: score deltas, newly introduced failures, fixed failures, latency % diff, cost % diff, quality gate decision.
- `POST /api/v1/experiments`: Create an experiment group for multi-model or prompt comparison.
- `GET /api/v1/experiments/{experiment_id}`: Fetch side-by-side run evaluations.

### 2.8 Benchmarks & Analytics
- `GET /api/v1/benchmarks/leaderboard`: Aggregate agent performance rankings across standardized benchmark datasets.
- `GET /api/v1/benchmarks/statistical-analysis`: Paired bootstrap p-value and confidence interval computations.
- `GET /api/v1/reports/{run_id}/export`: Export comprehensive PDF/Markdown evaluation report.
