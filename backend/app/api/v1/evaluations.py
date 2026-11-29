import asyncio
import json
from datetime import datetime, timezone
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from backend.app.core.config import settings
from backend.app.core.database import get_db, SessionLocal
from backend.app.models.entities import (
    EvaluationRun, TestResult, EvaluationScore, TraceRecord, SpanRecord,
    AgentVersion, Agent, Dataset, TestCase
)
from backend.app.schemas.schemas import (
    EvaluationRunCreate, EvaluationRunResponse, TestResultResponse, HumanReviewSubmit
)
from backend.app.services.repository import BaseRepository
from evaluation_engine.runner import EvaluationRunner, RunExecutionOutput, CaseEvaluationOutput
from evaluation_engine.evaluators.llm_judge import create_judge_from_env
from evaluation_engine.datasets.models import DatasetSchema, TestCaseSchema
from agent_adapters.mock_adapter import MockAgentAdapter
from agent_adapters.custom import CustomPythonAgentAdapter
from agent_adapters.langgraph_adapter import LangGraphAgentAdapter
from agent_adapters.langchain_adapter import LangChainAgentAdapter
from agent_adapters.mcp_adapter import MCPAgentAdapter
from agent_adapters.aether_adapter import AetherAgentAdapter

router = APIRouter(prefix="/evaluations", tags=["evaluations"])

# In-memory store for active runner instances & live event channels
active_runners: dict = {}
run_event_queues: dict = {}

def get_adapter_instance(agent: Agent, version: AgentVersion):
    adapter_type = agent.adapter_type.upper()
    if adapter_type == "MOCK":
        return MockAgentAdapter(agent_id=agent.id, version=version.version)
    elif adapter_type == "AETHER":
        return AetherAgentAdapter(agent_id=agent.id, version=version.version)
    elif adapter_type == "LANGGRAPH":
        return LangGraphAgentAdapter(agent_id=agent.id, version=version.version)
    elif adapter_type == "LANGCHAIN":
        return LangChainAgentAdapter(agent_id=agent.id, version=version.version)
    elif adapter_type == "MCP":
        return MCPAgentAdapter(agent_id=agent.id, version=version.version)
    else:
        return CustomPythonAgentAdapter(agent_id=agent.id, version=version.version)

async def execute_evaluation_background(run_id: str, concurrency: int, timeout_sec: float):
    db: Session = SessionLocal()
    try:
        run_repo = BaseRepository(EvaluationRun, db)
        run = run_repo.get(run_id)
        if not run:
            return

        run_repo.update(run, status="RUNNING", started_at=datetime.now(timezone.utc))

        ver_repo = BaseRepository(AgentVersion, db)
        version = ver_repo.get(run.agent_version_id)
        agent_repo = BaseRepository(Agent, db)
        agent = agent_repo.get(version.agent_id)

        adapter = get_adapter_instance(agent, version)
        await adapter.initialize(version.config or {})

        # Load dataset test cases
        case_repo = BaseRepository(TestCase, db)
        db_cases = case_repo.list(limit=500, dataset_id=run.dataset_id)
        
        test_case_schemas = [
            TestCaseSchema(
                case_id=c.external_id,
                category=c.category,
                input=c.input_payload,
                expected=c.expected_output,
                constraints=c.constraints or {},
                tags=c.tags or []
            )
            for c in db_cases
        ]
        dataset_schema = DatasetSchema(name=run.dataset.name, test_cases=test_case_schemas)

        judge_callable, judge_provider, judge_model = create_judge_from_env(
            provider=settings.LLM_JUDGE_PROVIDER,
            model=settings.LLM_JUDGE_MODEL,
            openai_api_key=settings.OPENAI_API_KEY,
            anthropic_api_key=settings.ANTHROPIC_API_KEY,
            gemini_api_key=settings.GEMINI_API_KEY,
            ollama_base_url=settings.OLLAMA_BASE_URL,
        )

        runner = EvaluationRunner(
            concurrency=concurrency,
            default_timeout_sec=timeout_sec,
            model_name=version.model_name or "gpt-4o",
            judge_callable=judge_callable,
            judge_provider=judge_provider,
            judge_model=judge_model,
        )
        active_runners[run_id] = runner

        # Progress event callback
        def on_case_progress(case_out: CaseEvaluationOutput, current: int, total: int):
            if run_id in run_event_queues:
                event_data = {
                    "type": "CASE_PROGRESS",
                    "current": current,
                    "total": total,
                    "case_id": case_out.test_case_id,
                    "passed": case_out.passed,
                    "score": case_out.overall_score,
                    "latency_ms": case_out.latency_ms
                }
                run_event_queues[run_id].put_nowait(event_data)

        # Run execution suite
        run_out: RunExecutionOutput = await runner.run(
            run_id=run_id,
            dataset=dataset_schema,
            adapter=adapter,
            progress_callback=on_case_progress
        )

        # Persist test results, scores, and traces into database
        db_cases_by_ext_id = {c.external_id: c for c in db_cases}
        res_repo = BaseRepository(TestResult, db)
        score_repo = BaseRepository(EvaluationScore, db)
        trace_repo = BaseRepository(TraceRecord, db)
        span_repo = BaseRepository(SpanRecord, db)

        for case_out in run_out.case_results:
            db_case = db_cases_by_ext_id.get(case_out.test_case_id)
            if not db_case:
                continue

            # Create TestResult
            t_res = res_repo.create(
                run_id=run_id,
                test_case_id=db_case.id,
                status=case_out.status,
                passed=case_out.passed,
                overall_score=case_out.overall_score,
                execution_output={"final_response": case_out.execution_result.final_response},
                tool_calls=[tc.model_dump() for tc in case_out.execution_result.tool_calls],
                tokens_used=case_out.execution_result.tokens,
                latency_ms=case_out.latency_ms,
                cost_usd=case_out.cost_usd,
                trace_id=case_out.trace.trace_id,
                failure_category=case_out.failure_category
            )

            # Create EvaluationScores
            for score in case_out.evaluator_scores.values():
                score_repo.create(
                    test_result_id=t_res.id,
                    evaluator_name=score.evaluator_name,
                    evaluator_type=score.evaluator_type,
                    score=score.score,
                    passed=score.passed,
                    reason=score.reason,
                    evidence=score.evidence,
                    confidence=score.confidence,
                    details=score.details
                )

            # Create TraceRecord
            trace_repo.create(
                id=case_out.trace.trace_id,
                run_id=run_id,
                test_case_id=db_case.id,
                root_span_id=case_out.trace.root_span_id,
                duration_ms=case_out.trace.duration_ms
            )

            # Create SpanRecords
            for span in case_out.trace.spans:
                span_repo.create(
                    id=span.span_id,
                    trace_id=case_out.trace.trace_id,
                    parent_span_id=span.parent_span_id,
                    name=span.name,
                    span_type=span.span_type,
                    start_time_ms=span.start_time_ms,
                    end_time_ms=span.end_time_ms or span.start_time_ms,
                    duration_ms=span.duration_ms,
                    attributes=span.attributes,
                    events=span.events,
                    status_code=span.status_code,
                    status_message=span.status_message
                )

        # Update run status
        run_repo.update(
            run,
            status=run_out.status,
            summary_metrics=run_out.summary_metrics,
            completed_at=datetime.now(timezone.utc)
        )

        # Mark dataset as immutable
        ds_repo = BaseRepository(Dataset, db)
        ds = ds_repo.get(run.dataset_id)
        if ds and not ds.is_immutable:
            ds_repo.update(ds, is_immutable=True)

        if run_id in run_event_queues:
            run_event_queues[run_id].put_nowait({"type": "RUN_COMPLETED", "summary": run_out.summary_metrics})

    except Exception as e:
        run_repo = BaseRepository(EvaluationRun, db)
        run = run_repo.get(run_id)
        if run:
            run_repo.update(
                run,
                status="FAILED",
                error_message=str(e),
                completed_at=datetime.now(timezone.utc)
            )
    finally:
        if run_id in active_runners:
            del active_runners[run_id]
        db.close()

@router.post("/run", response_model=EvaluationRunResponse)
def start_evaluation_run(
    data: EvaluationRunCreate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    run_repo = BaseRepository(EvaluationRun, db)
    run = run_repo.create(
        project_id=data.project_id,
        agent_version_id=data.agent_version_id,
        dataset_id=data.dataset_id,
        name=data.name,
        status="QUEUED",
        configuration={
            "concurrency": data.concurrency,
            "timeout_seconds": data.timeout_seconds,
            "evaluator_names": data.evaluator_names
        },
        summary_metrics={}
    )

    run_event_queues[run.id] = asyncio.Queue()
    background_tasks.add_task(
        execute_evaluation_background,
        run.id,
        data.concurrency,
        data.timeout_seconds
    )
    return run

@router.get("", response_model=List[EvaluationRunResponse])
def list_evaluation_runs(project_id: str = None, skip: int = 0, limit: int = 50, db: Session = Depends(get_db)):
    run_repo = BaseRepository(EvaluationRun, db)
    filters = {"project_id": project_id} if project_id else {}
    return run_repo.list(skip=skip, limit=limit, **filters)

@router.get("/{run_id}", response_model=EvaluationRunResponse)
def get_evaluation_run(run_id: str, db: Session = Depends(get_db)):
    run_repo = BaseRepository(EvaluationRun, db)
    run = run_repo.get(run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Evaluation run not found")
    return run

@router.post("/{run_id}/cancel")
def cancel_evaluation_run(run_id: str, db: Session = Depends(get_db)):
    if run_id in active_runners:
        active_runners[run_id].request_cancellation()
    run_repo = BaseRepository(EvaluationRun, db)
    run = run_repo.get(run_id)
    if run:
        run_repo.update(run, status="CANCELLED")
    return {"status": "CANCEL_REQUESTED", "run_id": run_id}

@router.get("/{run_id}/results", response_model=List[TestResultResponse])
def get_run_results(run_id: str, skip: int = 0, limit: int = 200, db: Session = Depends(get_db)):
    res_repo = BaseRepository(TestResult, db)
    results = res_repo.list(skip=skip, limit=limit, run_id=run_id)
    
    out = []
    for r in results:
        out.append(
            TestResultResponse(
                id=r.id,
                run_id=r.run_id,
                test_case_id=r.test_case_id,
                external_id=r.test_case.external_id if r.test_case else None,
                category=r.test_case.category if r.test_case else None,
                status=r.status,
                passed=r.passed,
                overall_score=r.overall_score,
                latency_ms=r.latency_ms,
                cost_usd=r.cost_usd,
                failure_category=r.failure_category,
                tool_calls=r.tool_calls or [],
                execution_output=r.execution_output or {},
                trace_id=r.trace_id,
                human_reviewed=r.human_reviewed,
                human_verdict=r.human_verdict,
                human_notes=r.human_notes
            )
        )
    return out

@router.get("/{run_id}/events")
async def stream_run_events(run_id: str):
    """Server-Sent Events (SSE) stream for live execution logs and progress."""
    queue = run_event_queues.get(run_id)
    if not queue:
        queue = asyncio.Queue()
        run_event_queues[run_id] = queue

    async def event_generator():
        while True:
            event = await queue.get()
            yield f"data: {json.dumps(event)}\n\n"
            if event.get("type") == "RUN_COMPLETED":
                break

    return StreamingResponse(event_generator(), media_type="text/event-stream")

@router.post("/results/{result_id}/review")
def review_test_result(result_id: str, review: HumanReviewSubmit, db: Session = Depends(get_db)):
    res_repo = BaseRepository(TestResult, db)
    res = res_repo.get(result_id)
    if not res:
        raise HTTPException(status_code=404, detail="Test result not found")

    updates = {
        "human_reviewed": True,
        "human_verdict": review.verdict,
        "human_notes": review.notes
    }
    if review.override_score is not None:
        updates["overall_score"] = review.override_score
        updates["passed"] = bool(review.override_score >= 0.70)

    updated = res_repo.update(res, **updates)
    return {"status": "SUCCESS", "result_id": updated.id, "verdict": updated.human_verdict}
