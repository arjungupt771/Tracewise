import pytest
from evaluation_engine.regression.statistical import StatisticalAnalyzer
from evaluation_engine.regression.detector import RegressionDetector, QualityGateThresholds
from evaluation_engine.runner import RunExecutionOutput, CaseEvaluationOutput
from agent_adapters.base import ExecutionResult
from observability.tracing import Trace

def test_wilson_score_interval():
    # 85 successes out of 100
    res = StatisticalAnalyzer.calculate_wilson_score_interval(85, 100)
    assert res["point_estimate"] == 0.85
    assert 0.75 < res["ci_lower"] < 0.85
    assert 0.85 < res["ci_upper"] < 0.95

def test_paired_bootstrap_test():
    base = [0.8, 0.9, 0.7, 0.85, 0.8]
    cand = [0.95, 0.98, 0.92, 0.96, 0.94]  # Clearly better
    stats = StatisticalAnalyzer.paired_bootstrap_test(base, cand, n_bootstraps=500)
    assert stats["observed_mean_diff"] > 0
    assert stats["p_value"] <= 0.05

def test_regression_detector_gate_rejection():
    # Construct synthetic baseline run with 2 passed cases
    c1_base = CaseEvaluationOutput(
        test_case_id="case_1",
        status="COMPLETED",
        passed=True,
        overall_score=1.0,
        execution_result=ExecutionResult(task_id="case_1", agent_id="a", agent_version="v1", latency_ms=100.0),
        evaluator_scores={},
        latency_ms=100.0,
        cost_usd=0.01,
        trace=Trace(run_id="base", test_case_id="case_1")
    )
    c2_base = CaseEvaluationOutput(
        test_case_id="case_2",
        status="COMPLETED",
        passed=True,
        overall_score=1.0,
        execution_result=ExecutionResult(task_id="case_2", agent_id="a", agent_version="v1", latency_ms=100.0),
        evaluator_scores={},
        latency_ms=100.0,
        cost_usd=0.01,
        trace=Trace(run_id="base", test_case_id="case_2")
    )
    baseline = RunExecutionOutput(
        run_id="base_run",
        status="COMPLETED",
        total_cases=2,
        passed_cases=2,
        failed_cases=0,
        summary_metrics={"success_rate": 1.0, "latency": {"mean_ms": 100.0}, "total_cost_usd": 0.02},
        case_results=[c1_base, c2_base],
        duration_sec=0.2
    )

    # Candidate where case_2 regressed (fails)
    c1_cand = CaseEvaluationOutput(
        test_case_id="case_1",
        status="COMPLETED",
        passed=True,
        overall_score=1.0,
        execution_result=ExecutionResult(task_id="case_1", agent_id="a", agent_version="v2", latency_ms=110.0),
        evaluator_scores={},
        latency_ms=110.0,
        cost_usd=0.01,
        trace=Trace(run_id="cand", test_case_id="case_1")
    )
    c2_cand = CaseEvaluationOutput(
        test_case_id="case_2",
        status="FAILED",
        passed=False,
        overall_score=0.2,
        execution_result=ExecutionResult(task_id="case_2", agent_id="a", agent_version="v2", latency_ms=250.0),
        evaluator_scores={},
        failure_category="tool_selection_error",
        latency_ms=250.0,
        cost_usd=0.015,
        trace=Trace(run_id="cand", test_case_id="case_2")
    )
    candidate = RunExecutionOutput(
        run_id="cand_run",
        status="PARTIAL",
        total_cases=2,
        passed_cases=1,
        failed_cases=1,
        summary_metrics={"success_rate": 0.5, "latency": {"mean_ms": 180.0}, "total_cost_usd": 0.025},
        case_results=[c1_cand, c2_cand],
        duration_sec=0.3
    )

    thresholds = QualityGateThresholds(max_success_rate_drop=0.0, allow_new_failures=False)
    report = RegressionDetector.compare_runs(baseline, candidate, thresholds)

    assert report.quality_gate_passed is False
    assert report.verdict == "REJECTED_REGRESSION"
    assert "case_2" in report.newly_failed_cases
    assert len(report.reasons) > 0
