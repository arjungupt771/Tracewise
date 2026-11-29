# Tracewise

Tracewise is a local and containerized platform for evaluating AI agents against versioned test datasets. It provides a FastAPI service, a React dashboard, pluggable agent adapters, execution metrics and traces, and baseline-versus-candidate regression comparisons.

## What it does

- Organizes work into projects, agents, agent versions, datasets, evaluation runs, and per-case results.
- Runs test cases concurrently through a common adapter interface and records output, tool calls, tokens, latency, cost estimates, and traces.
- Provides deterministic evaluators and an LLM-as-a-Judge evaluator. Setting `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `GEMINI_API_KEY`, or `LLM_JUDGE_PROVIDER=ollama` enables live model judging automatically; when no provider is configured (or on provider error), it falls back to a calibrated heuristic judge.
- Compares two completed runs with statistical analysis and configurable quality gates.
- Exposes a REST API and an SSE event stream for run progress, and a React dashboard.
- Includes a 200-case benchmark dataset, a Python SDK/CLI, and an end-to-end demonstration script.

## Repository map

| Path | Purpose |
| --- | --- |
| `backend/app` | FastAPI application, API routes, SQLAlchemy models, and persistence |
| `evaluation_engine` | Dataset schemas/loaders, evaluation runner, evaluators, and regression analysis |
| `agent_adapters` | Adapter contract and mock, custom, Aether, LangGraph, LangChain, and MCP adapters |
| `observability` | Tracing, metrics, cost tracking, redaction, and failure analysis utilities |
| `tracewise_sdk` | Python HTTP client and command-line interface |
| `frontend` | React + TypeScript dashboard served by Vite during development |
| `evaluation_engine/datasets/benchmark_200.json` | Included 200-case benchmark suite |
| `scripts/run_e2e_demonstration.py` | Direct runner demonstration comparing Aether baseline and regressed versions |
| `docs` | API, architecture, evaluation, integration, database, requirements, and roadmap details |

## Requirements

- Python 3.11 or newer
- Node.js 18 or newer and npm
- Git (to clone the repository)
- SQLite is used by default and is included with Python. No Redis or PostgreSQL server is required for local mode.
- Docker / Docker Compose (optional, for one-command containerized startup with PostgreSQL)

## Quick start (One-command options)

### Option A: Docker Compose (API + Dashboard + PostgreSQL)

```powershell
docker compose up --build
```

This builds the backend (`http://localhost:8000`) and Nginx-served frontend (`http://localhost:3000`) with PostgreSQL (`postgres:16-alpine`) and proxies `/api` requests from the dashboard to the backend.

### Option B: Local one-command launcher (SQLite + Vite)

```powershell
pip install -r backend\requirements.txt
python scripts\dev.py
```

`scripts/dev.py` installs `frontend/node_modules` if missing and launches both the FastAPI server (`http://127.0.0.1:8000`) and Vite dashboard (`http://localhost:3000`).

## Run locally (manual steps)

Run these commands from the repository root. On Windows, use PowerShell commands shown here; macOS/Linux users can substitute `source .venv/bin/activate` for activation.

### 1. Create the Python environment

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r backend\requirements.txt
```

If PowerShell blocks activation, run the venv interpreter directly instead: `.\.venv\Scripts\python.exe` and `.\.venv\Scripts\uvicorn.exe`.

### 2. Configure environment (optional)

The application loads a `.env` file from the working directory. Defaults are suitable for local SQLite development. To make a local config file:

```powershell
Copy-Item .env.example .env
```

The application can also run without a `.env` file. Review [Configuration](#configuration) before adding provider credentials. Keep `.env` private and do not commit secrets.

### 3. Start the API

In the first terminal, from the repository root:

```powershell
uvicorn backend.app.main:app --reload --host 127.0.0.1 --port 8000
```

The service creates the database tables on startup. With the default `DATABASE_URL`, SQLite creates `tracewise.db` in the current working directory.

Check the service and API docs:

- Health: <http://127.0.0.1:8000/health>
- OpenAPI / Swagger UI: <http://127.0.0.1:8000/docs>
- ReDoc: <http://127.0.0.1:8000/redoc>

### 4. Start the dashboard

In a second terminal:

```powershell
cd frontend
npm ci
npm run dev
```

Open <http://localhost:3000>. Vite proxies `/api` requests to `http://127.0.0.1:8000` as configured in `frontend/vite.config.ts`. Keep that default backend address unless you also update the Vite proxy.

For a production frontend bundle:

```powershell
cd frontend
npm run build
npm run preview
```

The preview server is for frontend preview only; the FastAPI backend must still be running separately.

### Stop services

Press `Ctrl+C` in each terminal. Local SQLite data remains in `tracewise.db`.

## First-use workflow

1. Open the dashboard or call the API to create a project.
2. Register an agent under the project and add an agent version.
3. Create a dataset and import JSON test cases, or add cases individually.
4. Start an evaluation run using the project, version, and dataset IDs.
5. Inspect run status, case results, and traces in the dashboard/API.
6. Run a second version against the same dataset and compare the two runs through Regression.

Agent adapter type names recognized by the evaluation API are `MOCK`, `AETHER`, `LANGGRAPH`, `LANGCHAIN`, and `MCP`. Other values use the custom Python adapter. The adapter implementations for external frameworks are optional integrations; install their framework packages and configure the adapter before selecting them. For an out-of-the-box evaluation, use `MOCK` or `AETHER`.

### Example: create project and resources with the SDK

The SDK is currently imported from the repository source rather than installed as a standalone package. From the repository root, with the backend running:

```powershell
python -c "from tracewise_sdk.client import TracewiseClient; c=TracewiseClient(); p=c.create_project('Demo'); a=c.register_agent(p['id'], 'Mock agent', 'MOCK'); v=c.create_agent_version(a['id'], '1.0.0'); d=c.create_dataset(p['id'], 'Smoke dataset'); payload={'name':'Smoke dataset','version':'1.0.0','test_cases':[{'case_id':'hello','category':'basic_execution','input':{'task':'Say hello'},'expected':{'expected_outcome':'A greeting'}}]}; c.import_dataset_json(d['id'], payload); print({'project_id':p['id'],'agent_version_id':v['id'],'dataset_id':d['id']})"
```

Use the printed IDs to launch an evaluation. The client SDK exposes the same steps as individual methods (`create_project`, `register_agent`, `create_agent_version`, `create_dataset`, and `import_dataset_json`).

### Run an evaluation with the CLI

The CLI has `run` and `compare` commands. Run it from the repository root:

```powershell
python -m tracewise_sdk.cli run --project-id <PROJECT_ID> --agent-version-id <VERSION_ID> --dataset-id <DATASET_ID> --name "Local run" --wait
```

Add `--url http://127.0.0.1:8000` to target a non-default API address. `--wait` polls until the run reaches a terminal state. Compare two run IDs:

```powershell
python -m tracewise_sdk.cli compare --baseline <BASELINE_RUN_ID> --candidate <CANDIDATE_RUN_ID> --max-drop 0 --fail-on-regression
```

`--fail-on-regression` returns a nonzero exit code if the reported quality gate fails, which is useful in CI. The CLI currently does not require an API key.

## API overview

All platform routes use the `/api/v1` prefix. The complete schema and request/response models are available at `/docs`.

| Resource | Routes | Purpose |
| --- | --- | --- |
| Projects | `/projects` | Create, list, and retrieve projects |
| Agents | `/agents` | Register/list agents and create versions |
| Datasets | `/datasets` | Create/list datasets, manage cases, import JSON |
| Evaluations | `/evaluations` | Start/list/get runs, cancel, fetch results, stream events, submit human review |
| Traces | `/traces/{trace_id}` | Retrieve trace details or waterfall spans |
| Regression | `/regression/compare` | Compare baseline and candidate run IDs |
| Benchmarks | `/benchmarks/leaderboard` | Get leaderboard data |

Run progress is streamed from `/api/v1/evaluations/{run_id}/events` using Server-Sent Events. The event channel and active-run registry are in memory, so active runs/events are not durable across API process restarts.

## Dataset format

`POST /api/v1/datasets/{dataset_id}/import-json` accepts a dataset object with `test_cases`. A case uses this shape:

```json
{
  "name": "Support checks",
  "version": "1.0.0",
  "test_cases": [
    {
      "case_id": "support-001",
      "category": "basic_execution",
      "input": {"task": "Answer the customer question", "context": {}},
      "expected": {"expected_outcome": "A correct, relevant answer"},
      "constraints": {"max_tool_calls": 3},
      "tags": ["smoke"]
    }
  ]
}
```

Supported benchmark categories are `basic_execution`, `tool_usage`, `multi_step`, `reasoning`, `retrieval`, `memory`, `error_recovery`, `security`, and `edge_cases`. The loader module also supports JSON, JSONL, and CSV locally; the HTTP import route currently accepts JSON. See `evaluation_engine/datasets/loader.py` and `docs/API_SPECIFICATION.md` for details.

## Configuration

Settings are read from process environment variables and `.env` in the working directory. See `.env.example` and `backend/app/core/config.py` for defaults.

| Variable | Default | Notes |
| --- | --- | --- |
| `ENVIRONMENT` | `development` | Environment label returned by `/health` |
| `LOG_LEVEL` | `INFO` | Reserved application logging setting |
| `DATABASE_URL` | `sqlite:///./tracewise.db` | Sync SQLAlchemy database URL; SQLite is the local default |
| `REDIS_URL` | `redis://localhost:6379/0` | Present in settings; Redis is not required by the current API flow |
| `SECRET_KEY` | Development placeholder | Replace with a strong secret for deployments; current API does not implement user authentication |
| `API_KEY_SALT` | Development placeholder | Configured value; SDK API-key option is not enforced by the current routes |
| `CORS_ORIGINS` | localhost origins and `*` | Configure explicit trusted origins for deployments |
| `OPENAI_API_KEY` | Empty | Enables live OpenAI LLM-as-a-Judge (`gpt-4o-mini` by default) |
| `ANTHROPIC_API_KEY` | Empty | Enables live Anthropic LLM-as-a-Judge (`claude-3-5-sonnet-latest` by default) |
| `GEMINI_API_KEY` | Empty | Enables live Gemini LLM-as-a-Judge (`gemini-1.5-flash` by default) |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Local Ollama endpoint (used when `LLM_JUDGE_PROVIDER=ollama`) |
| `LLM_JUDGE_PROVIDER` | Empty (auto) | Explicit judge override: `openai`, `anthropic`, `gemini`, `ollama`, or `heuristic` |
| `LLM_JUDGE_MODEL` | Empty (provider default) | Explicit judge model name override |
| `DEFAULT_MAX_CONCURRENCY` | `5` | Defined in settings; API run requests also accept concurrency |
| `DEFAULT_CASE_TIMEOUT_SECONDS` | `60` | Defined in settings; API run requests also accept timeout |

## Evaluation and regression details

The runner executes dataset cases through the selected adapter and saves a result for each case. Deterministic checks include execution status and expected tool behavior; evaluation summaries include pass rates, score, latency, token usage, and estimated cost. The code includes correctness/relevance/faithfulness/reasoning judge rubrics and calibration utilities. To use a real LLM judge, supply a `judge_callable` in code; the provider environment variables do not currently wire one into API-created runs.

Regression comparison takes a baseline and candidate run and reports metric deltas, statistical evidence, newly failed cases, and a quality-gate verdict. Thresholds are defined in the regression API request / `evaluation_engine/regression` implementation. Use the CLI command above for CI exit behavior.

## Demonstration workflow

From the repository root with the Python environment active:

```powershell
python scripts\run_e2e_demonstration.py
```

The script directly executes an Aether v1 baseline and intentionally regressed v2 against the included 200-case dataset, persists runs to the configured database, compares results, and writes `docs/BENCHMARK_REPORT.md`. It uses a simulated reference adapter and does not require external model API keys. It can update database state and overwrite the benchmark report file.

## Tests and quality checks

Run Python tests from the repository root:

```powershell
python -m pytest
```

Run the frontend type-check/build:

```powershell
cd frontend
npm run build
```

The Python tests cover backend APIs/database behavior, the evaluation runner and regression engine, datasets, observability utilities, and adapters.

## Implementation status & known limitations

- **Authentication & multi-tenancy**: `SECRET_KEY` and `API_KEY_SALT` are configuration placeholders; API routes do not currently enforce user authentication, RBAC, or API-key validation.
- **External agent adapters**: `MOCK` and `AETHER` run out of the box. `LANGGRAPH`, `LANGCHAIN`, and `MCP` adapters execute live when initialized with a framework instance in Python, and fall back to simulated responses when invoked via the REST API without a wired runtime object.
- **Live LLM judging**: Configured provider keys (`OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `GEMINI_API_KEY`) or `LLM_JUDGE_PROVIDER=ollama` automatically enable live HTTP-based judging in `EvaluationRunner` and API runs. If no key is set or a provider request fails, the judge falls back to the calibrated heuristic and records `method` in score `details`.
- **In-memory run events & Redis**: SSE progress streaming uses in-memory `asyncio.Queue` channels; active run state is not persisted across API restarts. `REDIS_URL` is reserved and unused in the current flow.
- **Tracing export**: Execution traces and spans are persisted to SQLite/PostgreSQL and rendered in the dashboard waterfall view; `LANGFUSE_*` environment variables are placeholders with no active exporter.

## Troubleshooting

- **API cannot find a database driver or database**: check `DATABASE_URL`. Default local development uses `sqlite:///./tracewise.db`; Docker Compose uses `postgresql+psycopg2://...` (`psycopg2-binary` is included in `backend/requirements.txt`).
- **Dashboard shows API errors**: confirm the API health endpoint works on port 8000 and that the Vite proxy (or Nginx in Docker) points to the backend.
- **Port already in use**: change the API port with `--port` or frontend port in `frontend/vite.config.ts`; update the Vite proxy target if you move the API.
- **External adapter import/runtime error**: install the corresponding framework dependencies and follow `docs/AGENT_INTEGRATION_SPEC.md`; not every optional framework package is included in the base requirements.
- **Evaluation is heuristic rather than model-judged**: set `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, or `GEMINI_API_KEY` (or `LLM_JUDGE_PROVIDER=ollama`) in `.env`. Check score `details.method` (`llm_judge` vs `calibrated_heuristic`).

## Documentation

- [Project overview](docs/PROJECT_OVERVIEW.md)
- [System architecture](docs/SYSTEM_ARCHITECTURE.md)
- [API specification](docs/API_SPECIFICATION.md)
- [Agent integration specification](docs/AGENT_INTEGRATION_SPEC.md)
- [Evaluation methodology](docs/EVALUATION_METHODOLOGY.md)
- [Database design](docs/DATABASE_DESIGN.md)
- [Requirements](docs/REQUIREMENTS.md)
- [Roadmap](docs/ROADMAP.md)
- [Benchmark report](docs/BENCHMARK_REPORT.md)

## Security and operational notes

This project is a development/evaluation harness, not a hardened production deployment. The current API has no authentication or authorization middleware, development secrets and permissive CORS defaults must be replaced, and evaluation progress state is in memory. Do not expose it to an untrusted network with sensitive data until access control, secret management, persistence, and deployment settings have been reviewed.
#   T r a c e w i s e  
 