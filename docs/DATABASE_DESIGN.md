# Tracewise: Database Design Specification

## 1. Schema Overview
Tracewise utilizes SQLAlchemy 2.0 with PostgreSQL (or SQLite for isolated local testing). The relational model enforces multi-tenancy, immutable evaluation runs, hierarchical execution traces, and detailed test result scoring.

```mermaid
erDiagram
    PROJECT ||--o{ AGENT : contains
    PROJECT ||--o{ DATASET : owns
    PROJECT ||--o{ EVALUATION_RUN : executes
    PROJECT ||--o{ EXPERIMENT : groups

    AGENT ||--o{ AGENT_VERSION : tracks
    DATASET ||--o{ TEST_CASE : defines
    
    EVALUATION_RUN }o--|| AGENT_VERSION : targets
    EVALUATION_RUN }o--|| DATASET : evaluates
    EVALUATION_RUN ||--o{ TEST_RESULT : produces
    EVALUATION_RUN ||--o{ TRACE : records
    
    TEST_RESULT ||--o{ EVALUATION_SCORE : details
    TEST_RESULT }o--|| TEST_CASE : references
    
    TRACE ||--o{ TRACE_SPAN : contains
```

## 2. Table Specifications

### 2.1 `projects`
- `id` (VARCHAR(36), PK): UUID
- `name` (VARCHAR(255), UNIQUE, NOT NULL): Project name
- `description` (TEXT): Overview and metadata
- `api_key_hash` (VARCHAR(255)): Securely hashed authentication token
- `settings` (JSONB): Default concurrency, quality gate thresholds, notification webhooks
- `created_at` (TIMESTAMP WITH TIME ZONE)
- `updated_at` (TIMESTAMP WITH TIME ZONE)

### 2.2 `agents`
- `id` (VARCHAR(36), PK): UUID
- `project_id` (VARCHAR(36), FK -> projects.id, NOT NULL, INDEX)
- `name` (VARCHAR(255), NOT NULL)
- `description` (TEXT)
- `adapter_type` (VARCHAR(50), NOT NULL): `CUSTOM`, `MOCK`, `LANGGRAPH`, `LANGCHAIN`, `MCP`, `AETHER`
- `created_at` (TIMESTAMP WITH TIME ZONE)

### 2.3 `agent_versions`
- `id` (VARCHAR(36), PK): UUID
- `agent_id` (VARCHAR(36), FK -> agents.id, NOT NULL, INDEX)
- `version` (VARCHAR(50), NOT NULL): e.g. "v1.0.0", "v1.1-preview"
- `system_prompt` (TEXT): Full system instructions
- `model_name` (VARCHAR(100)): e.g. "gpt-4o", "claude-3-5-sonnet", "gemini-1.5-pro", "ollama/llama3"
- `model_parameters` (JSONB): temperature, top_p, max_tokens, stop sequences
- `tools_schema` (JSONB): Array of tools exposed to the agent
- `config` (JSONB): Adapter-specific initialization parameters
- `is_active` (BOOLEAN, DEFAULT TRUE)
- `created_at` (TIMESTAMP WITH TIME ZONE)

### 2.4 `datasets`
- `id` (VARCHAR(36), PK): UUID
- `project_id` (VARCHAR(36), FK -> projects.id, NOT NULL, INDEX)
- `name` (VARCHAR(255), NOT NULL)
- `description` (TEXT)
- `version` (VARCHAR(50), NOT NULL)
- `is_immutable` (BOOLEAN, DEFAULT FALSE): Set true once referenced by a completed run
- `total_cases` (INTEGER, DEFAULT 0)
- `categories` (JSONB): List of category tags included in dataset
- `created_at` (TIMESTAMP WITH TIME ZONE)

### 2.5 `test_cases`
- `id` (VARCHAR(36), PK): UUID
- `dataset_id` (VARCHAR(36), FK -> datasets.id, NOT NULL, INDEX)
- `external_id` (VARCHAR(100), NOT NULL, INDEX): e.g. "tool_case_042"
- `category` (VARCHAR(100), NOT NULL, INDEX): tool_usage, reasoning, memory, etc.
- `input_payload` (JSONB, NOT NULL): prompt, context, constraints
- `expected_output` (JSONB, NOT NULL): expected tools, schema, exact answers, constraints
- `tags` (JSONB): Array of searchable tags
- `is_active` (BOOLEAN, DEFAULT TRUE)
- `created_at` (TIMESTAMP WITH TIME ZONE)

### 2.6 `evaluation_runs`
- `id` (VARCHAR(36), PK): UUID
- `project_id` (VARCHAR(36), FK -> projects.id, NOT NULL, INDEX)
- `agent_version_id` (VARCHAR(36), FK -> agent_versions.id, NOT NULL, INDEX)
- `dataset_id` (VARCHAR(36), FK -> datasets.id, NOT NULL, INDEX)
- `name` (VARCHAR(255), NOT NULL)
- `status` (VARCHAR(50), NOT NULL, INDEX): PENDING, QUEUED, RUNNING, COMPLETED, FAILED, CANCELLED, PARTIAL
- `configuration` (JSONB): Concurrency, evaluators enabled, timeout limits
- `summary_metrics` (JSONB): Total cases, passed, failed, success rate, P50/P95 latency, total cost
- `quality_gate_passed` (BOOLEAN): Evaluated against regression criteria
- `started_at` (TIMESTAMP WITH TIME ZONE)
- `completed_at` (TIMESTAMP WITH TIME ZONE)
- `error_message` (TEXT)

### 2.7 `test_results`
- `id` (VARCHAR(36), PK): UUID
- `run_id` (VARCHAR(36), FK -> evaluation_runs.id, NOT NULL, INDEX)
- `test_case_id` (VARCHAR(36), FK -> test_cases.id, NOT NULL, INDEX)
- `status` (VARCHAR(50), NOT NULL): SUCCESS, FAILED, TIMEOUT, ERROR
- `execution_output` (JSONB): Final response, raw output
- `tool_calls` (JSONB): Invoked tools with arguments, status, and duration
- `tokens_used` (JSONB): prompt, completion, total
- `latency_ms` (FLOAT, NOT NULL)
- `cost_usd` (FLOAT, NOT NULL, DEFAULT 0.0)
- `trace_id` (VARCHAR(64), INDEX)
- `failure_category` (VARCHAR(100), INDEX)
- `human_reviewed` (BOOLEAN, DEFAULT FALSE)
- `human_verdict` (VARCHAR(50)): APPROVED, OVERRIDDEN, REJECTED
- `human_notes` (TEXT)
- `created_at` (TIMESTAMP WITH TIME ZONE)

### 2.8 `evaluation_scores`
- `id` (VARCHAR(36), PK): UUID
- `test_result_id` (VARCHAR(36), FK -> test_results.id, NOT NULL, INDEX)
- `evaluator_name` (VARCHAR(100), NOT NULL, INDEX)
- `evaluator_type` (VARCHAR(50), NOT NULL): DETERMINISTIC, LLM_JUDGE, COMPOSITE
- `score` (FLOAT, NOT NULL): [0.0 - 1.0]
- `passed` (BOOLEAN, NOT NULL)
- `reason` (TEXT)
- `evidence` (JSONB): List of supporting facts or quotes
- `confidence` (FLOAT)
- `details` (JSONB)
- `created_at` (TIMESTAMP WITH TIME ZONE)

### 2.9 `traces` & `trace_spans`
- `traces`: `id`, `run_id`, `test_case_id`, `root_span_id`, `duration_ms`, `created_at`
- `trace_spans`: `id`, `trace_id`, `parent_span_id`, `name`, `span_type` (AGENT, LLM, TOOL, EVALUATOR), `start_time_ms`, `end_time_ms`, `attributes` (JSONB), `events` (JSONB), `status_code`, `status_message`

### 2.10 `experiments` & `alerts`
- `experiments`: Groups comparative runs testing prompt variants, models, or temperature configs.
- `alerts`: Regression notifications, threshold breaches, and quality gate triggers.
