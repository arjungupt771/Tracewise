from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from backend.app.core.database import get_db
from backend.app.models.entities import EvaluationRun, TestResult
from backend.app.schemas.schemas import RegressionCompareRequest
from backend.app.services.repository import BaseRepository
from evaluation_engine.regression.detector import (
    RegressionDetector, QualityGateThresholds
)
from evaluation_engine.runner import RunExecutionOutput, CaseEvaluationOutput
from agent_adapters.base import ExecutionResult
from observability.tracing import Trace

router = APIRouter(prefix="/regression", tags=["regression"])

def convert_db_run_to_output(run: EvaluationRun, results: list) -> RunExecutionOutput:
    case_outs = []
    for r in results:
        ext_id = r.test_case.external_id if r.test_case else r.test_case_id
        case_outs.append(
            CaseEvaluationOutput(
                test_case_id=ext_id,
                status=r.status,
                passed=r.passed,
                overall_score=r.overall_score,
                execution_result=ExecutionResult(
                    task_id=ext_id,
                    agent_id=run.agent_version.agent_id if run.agent_version else "agent",
                    agent_version=run.agent_version.version if run.agent_version else "v1",
                    status="COMPLETED" if r.passed else "FAILED",
                    latency_ms=r.latency_ms
                ),
                evaluator_scores={},
                failure_category=r.failure_category,
                cost_usd=r.cost_usd,
                latency_ms=r.latency_ms,
                trace=Trace(run_id=run.id, test_case_id=ext_id)
            )
        )

    passed_count = sum(1 for c in case_outs if c.passed)
    failed_count = len(case_outs) - passed_count

    return RunExecutionOutput(
        run_id=run.id,
        status=run.status,
        total_cases=len(case_outs),
        passed_cases=passed_count,
        failed_cases=failed_count,
        summary_metrics=run.summary_metrics or {
            "success_rate": passed_count / len(case_outs) if case_outs else 0.0,
            "latency": {"mean_ms": 100.0},
            "total_cost_usd": sum(c.cost_usd for c in case_outs)
        },
        case_results=case_outs,
        duration_sec=1.0
    )

@router.post("/compare")
def compare_evaluation_runs(data: RegressionCompareRequest, db: Session = Depends(get_db)):
    run_repo = BaseRepository(EvaluationRun, db)
    base_run = run_repo.get(data.baseline_run_id)
    cand_run = run_repo.get(data.candidate_run_id)

    if not base_run or not cand_run:
        raise HTTPException(status_code=404, detail="One or both evaluation runs not found")

    res_repo = BaseRepository(TestResult, db)
    base_results = res_repo.list(limit=500, run_id=base_run.id)
    cand_results = res_repo.list(limit=500, run_id=cand_run.id)

    base_output = convert_db_run_to_output(base_run, base_results)
    cand_output = convert_db_run_to_output(cand_run, cand_results)

    thresholds = QualityGateThresholds(
        max_success_rate_drop=data.max_success_rate_drop,
        max_latency_increase_percent=data.max_latency_increase_percent,
        max_cost_increase_percent=data.max_cost_increase_percent,
        allow_new_failures=data.allow_new_failures
    )

    report = RegressionDetector.compare_runs(base_output, cand_output, thresholds)
    return report.model_dump()
