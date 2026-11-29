from typing import Dict, Any, List, Optional
from pydantic import BaseModel, Field
from evaluation_engine.runner import RunExecutionOutput, CaseEvaluationOutput
from evaluation_engine.regression.statistical import StatisticalAnalyzer

class QualityGateThresholds(BaseModel):
    max_success_rate_drop: float = 0.0  # 0.0 = no drop allowed; e.g. 0.05 allows up to 5% drop
    max_latency_increase_percent: float = 20.0  # e.g. max 20% slower
    max_cost_increase_percent: float = 25.0  # e.g. max 25% cost increase
    allow_new_failures: bool = False  # If false, any test case that passed in baseline must pass in candidate

class CaseDiff(BaseModel):
    case_id: str
    baseline_passed: bool
    candidate_passed: bool
    baseline_score: float
    candidate_score: float
    score_delta: float
    baseline_latency_ms: float
    candidate_latency_ms: float
    latency_delta_ms: float
    status: str  # UNCHANGED_PASS | UNCHANGED_FAIL | REGRESSION | IMPROVEMENT
    candidate_failure_category: Optional[str] = None

class RegressionReport(BaseModel):
    baseline_run_id: str
    candidate_run_id: str
    quality_gate_passed: bool
    verdict: str  # APPROVED | REJECTED_REGRESSION
    reasons: List[str] = Field(default_factory=list)
    summary_deltas: Dict[str, Any]
    statistical_significance: Dict[str, Any]
    wilson_intervals: Dict[str, Any]
    newly_failed_cases: List[str]
    fixed_cases: List[str]
    case_diffs: List[CaseDiff]

class RegressionDetector:
    """
    Compares baseline and candidate evaluation runs, isolates regressions,
    calculates statistical significance, and enforces CI/CD quality gates.
    """

    @classmethod
    def compare_runs(
        cls,
        baseline: RunExecutionOutput,
        candidate: RunExecutionOutput,
        thresholds: Optional[QualityGateThresholds] = None
    ) -> RegressionReport:
        thresh = thresholds or QualityGateThresholds()
        
        base_map: Dict[str, CaseEvaluationOutput] = {c.test_case_id: c for c in baseline.case_results}
        cand_map: Dict[str, CaseEvaluationOutput] = {c.test_case_id: c for c in candidate.case_results}

        # Match common test cases
        common_case_ids = [cid for cid in base_map if cid in cand_map]

        case_diffs: List[CaseDiff] = []
        newly_failed: List[str] = []
        fixed: List[str] = []
        
        base_scores = []
        cand_scores = []

        for cid in common_case_ids:
            b_case = base_map[cid]
            c_case = cand_map[cid]

            b_score = b_case.overall_score
            c_score = c_case.overall_score
            base_scores.append(b_score)
            cand_scores.append(c_score)

            diff_status = "UNCHANGED_PASS"
            if b_case.passed and not c_case.passed:
                diff_status = "REGRESSION"
                newly_failed.append(cid)
            elif not b_case.passed and c_case.passed:
                diff_status = "IMPROVEMENT"
                fixed.append(cid)
            elif not b_case.passed and not c_case.passed:
                diff_status = "UNCHANGED_FAIL"

            case_diffs.append(
                CaseDiff(
                    case_id=cid,
                    baseline_passed=b_case.passed,
                    candidate_passed=c_case.passed,
                    baseline_score=round(b_score, 3),
                    candidate_score=round(c_score, 3),
                    score_delta=round(c_score - b_score, 3),
                    baseline_latency_ms=round(b_case.latency_ms, 2),
                    candidate_latency_ms=round(c_case.latency_ms, 2),
                    latency_delta_ms=round(c_case.latency_ms - b_case.latency_ms, 2),
                    status=diff_status,
                    candidate_failure_category=c_case.failure_category
                )
            )

        # Calculate high-level deltas
        b_sum = baseline.summary_metrics
        c_sum = candidate.summary_metrics

        b_sr = b_sum.get("success_rate", 0.0)
        c_sr = c_sum.get("success_rate", 0.0)
        sr_delta = round(c_sr - b_sr, 4)

        b_lat = b_sum.get("latency", {}).get("mean_ms", 1.0)
        c_lat = c_sum.get("latency", {}).get("mean_ms", 1.0)
        lat_pct_change = round(((c_lat - b_lat) / b_lat) * 100.0, 2) if b_lat > 0 else 0.0

        b_cost = b_sum.get("total_cost_usd", 0.0)
        c_cost = c_sum.get("total_cost_usd", 0.0)
        cost_pct_change = round(((c_cost - b_cost) / b_cost) * 100.0, 2) if b_cost > 0 else 0.0

        # Statistical analysis
        stats = StatisticalAnalyzer.paired_bootstrap_test(base_scores, cand_scores)
        wilson_base = StatisticalAnalyzer.calculate_wilson_score_interval(baseline.passed_cases, baseline.total_cases)
        wilson_cand = StatisticalAnalyzer.calculate_wilson_score_interval(candidate.passed_cases, candidate.total_cases)

        # Evaluate quality gate
        gate_passed = True
        reasons = []

        if sr_delta < -thresh.max_success_rate_drop:
            gate_passed = False
            reasons.append(f"Success rate dropped by {abs(sr_delta)*100:.1f}%, exceeding max allowed drop of {thresh.max_success_rate_drop*100:.1f}%.")

        if not thresh.allow_new_failures and len(newly_failed) > 0:
            gate_passed = False
            reasons.append(f"Detected {len(newly_failed)} newly introduced test case failures: {newly_failed[:5]}...")

        if lat_pct_change > thresh.max_latency_increase_percent:
            gate_passed = False
            reasons.append(f"Mean latency increased by {lat_pct_change:.1f}%, exceeding limit of {thresh.max_latency_increase_percent:.1f}%.")

        if cost_pct_change > thresh.max_cost_increase_percent:
            gate_passed = False
            reasons.append(f"Total expenditure increased by {cost_pct_change:.1f}%, exceeding limit of {thresh.max_cost_increase_percent:.1f}%.")

        if gate_passed:
            reasons.append("All quality gate criteria satisfied. Candidate is compliant.")

        return RegressionReport(
            baseline_run_id=baseline.run_id,
            candidate_run_id=candidate.run_id,
            quality_gate_passed=gate_passed,
            verdict="APPROVED" if gate_passed else "REJECTED_REGRESSION",
            reasons=reasons,
            summary_deltas={
                "success_rate_baseline": b_sr,
                "success_rate_candidate": c_sr,
                "success_rate_delta": sr_delta,
                "mean_latency_ms_baseline": b_lat,
                "mean_latency_ms_candidate": c_lat,
                "latency_pct_change": lat_pct_change,
                "cost_usd_baseline": b_cost,
                "cost_usd_candidate": c_cost,
                "cost_pct_change": cost_pct_change
            },
            statistical_significance=stats,
            wilson_intervals={"baseline": wilson_base, "candidate": wilson_cand},
            newly_failed_cases=newly_failed,
            fixed_cases=fixed,
            case_diffs=case_diffs
        )
