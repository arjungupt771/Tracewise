import time
import asyncio
from typing import List, Dict, Any, Optional, Callable
from pydantic import BaseModel, Field

from agent_adapters.base import BaseAgentAdapter, ExecutionInput, ExecutionResult
from evaluation_engine.datasets.models import TestCaseSchema, DatasetSchema
from evaluation_engine.evaluators.base import BaseEvaluator, EvaluatorScore
from evaluation_engine.evaluators.deterministic import (
    TaskCompletionEvaluator,
    ToolSelectionEvaluator,
    ToolArgumentEvaluator,
    ToolSequenceEvaluator,
    StructuredOutputEvaluator,
    InstructionAdherenceEvaluator,
    ExecutionLimitsEvaluator,
    ExactCorrectnessEvaluator,
    SafetyConstraintEvaluator
)
from evaluation_engine.evaluators.llm_judge import LLMJudgeEvaluator, create_judge_from_env
from evaluation_engine.evaluators.composite import CompositeQualityEvaluator
from observability.tracing import Trace
from observability.cost_tracker import CostTracker
from observability.failure_analyzer import FailureAnalyzer
from observability.metrics import PerformanceMetricsCalculator

class CaseEvaluationOutput(BaseModel):
    test_case_id: str
    status: str  # SUCCESS | FAILED | TIMEOUT | ERROR
    passed: bool
    overall_score: float
    execution_result: ExecutionResult
    evaluator_scores: Dict[str, EvaluatorScore]
    failure_category: Optional[str] = None
    cost_usd: float = 0.0
    latency_ms: float = 0.0
    trace: Trace

class RunExecutionOutput(BaseModel):
    run_id: str
    status: str  # COMPLETED | FAILED | CANCELLED | PARTIAL
    total_cases: int
    passed_cases: int
    failed_cases: int
    summary_metrics: Dict[str, Any]
    case_results: List[CaseEvaluationOutput]
    duration_sec: float
    error_message: Optional[str] = None

class EvaluationRunner:
    """
    Asynchronous, concurrency-bounded execution runner that runs
    registered agent adapters against evaluation datasets.
    """

    def __init__(
        self,
        concurrency: int = 5,
        default_timeout_sec: float = 30.0,
        evaluators: Optional[List[BaseEvaluator]] = None,
        model_name: str = "gpt-4o",
        judge_callable: Optional[Callable[[str], Any]] = None,
        judge_provider: Optional[str] = None,
        judge_model: Optional[str] = None,
    ):
        self.concurrency = concurrency
        self.default_timeout_sec = default_timeout_sec
        self.model_name = model_name
        self.semaphore = asyncio.Semaphore(concurrency)
        self.cancel_requested = False

        if evaluators is not None:
            self.evaluators = evaluators
        else:
            if judge_callable is None:
                judge_callable, resolved_provider, resolved_model = create_judge_from_env(
                    provider=judge_provider,
                    model=judge_model,
                )
            else:
                resolved_provider = judge_provider or "custom"
                resolved_model = judge_model or "gpt-4o"

            # Initialize default evaluators if none passed
            self.evaluators = [
                TaskCompletionEvaluator(),
                ToolSelectionEvaluator(),
                ToolArgumentEvaluator(),
                ToolSequenceEvaluator(),
                StructuredOutputEvaluator(),
                InstructionAdherenceEvaluator(),
                ExecutionLimitsEvaluator(),
                ExactCorrectnessEvaluator(),
                SafetyConstraintEvaluator(),
                LLMJudgeEvaluator(
                    rubric_type="correctness",
                    judge_model=resolved_model or "gpt-4o",
                    judge_callable=judge_callable,
                    judge_provider=resolved_provider,
                ),
                LLMJudgeEvaluator(
                    rubric_type="faithfulness",
                    judge_model=resolved_model or "gpt-4o",
                    judge_callable=judge_callable,
                    judge_provider=resolved_provider,
                ),
            ]
        self.composite_evaluator = CompositeQualityEvaluator()

    def request_cancellation(self):
        self.cancel_requested = True

    async def execute_case(
        self,
        run_id: str,
        test_case: TestCaseSchema,
        adapter: BaseAgentAdapter
    ) -> CaseEvaluationOutput:
        trace = Trace(run_id=run_id, test_case_id=test_case.case_id)
        root_span = trace.start_span(
            name=f"test_case_{test_case.case_id}",
            span_type="AGENT",
            attributes={
                "task": test_case.input.get("task"),
                "category": test_case.category,
                "agent_id": adapter.agent_id,
                "agent_version": adapter.version
            }
        )

        timeout = test_case.constraints.get("timeout_seconds", self.default_timeout_sec)
        start_time = time.time()

        execution_result: Optional[ExecutionResult] = None
        try:
            # Build standardized execution input
            exec_input = ExecutionInput(
                task_id=test_case.case_id,
                prompt=test_case.input.get("task", ""),
                context=test_case.input.get("context", {}),
                constraints=test_case.constraints,
                metadata={
                    "category": test_case.category,
                    "expected": test_case.expected
                }
            )

            # Record model/agent span
            agent_span = trace.start_span("agent_execute", "AGENT", parent_span_id=root_span.span_id)
            
            # Execute with timeout wrapper
            execution_result = await asyncio.wait_for(
                adapter.execute(exec_input),
                timeout=timeout
            )
            agent_span.end(status_code="OK" if execution_result.status == "COMPLETED" else "ERROR")

        except asyncio.TimeoutError:
            duration = (time.time() - start_time) * 1000.0
            root_span.end(status_code="ERROR", error="Execution timeout exceeded")
            execution_result = ExecutionResult(
                task_id=test_case.case_id,
                agent_id=adapter.agent_id,
                agent_version=adapter.version,
                status="TIMEOUT",
                error=f"Timeout of {timeout}s exceeded",
                latency_ms=duration
            )

        except Exception as e:
            duration = (time.time() - start_time) * 1000.0
            root_span.end(status_code="ERROR", error=str(e))
            execution_result = ExecutionResult(
                task_id=test_case.case_id,
                agent_id=adapter.agent_id,
                agent_version=adapter.version,
                status="FAILED",
                error=str(e),
                latency_ms=duration
            )

        # Record tool spans from execution result
        for tc in execution_result.tool_calls:
            t_span = trace.start_span(
                name=f"tool_{tc.tool_name}",
                span_type="TOOL",
                parent_span_id=root_span.span_id,
                attributes={"arguments": tc.arguments, "output": tc.output}
            )
            t_span.end(status_code=tc.status, error=tc.error)

        root_span.end()
        trace.close()

        # Execute all evaluators
        eval_scores: Dict[str, EvaluatorScore] = {}
        for evaluator in self.evaluators:
            try:
                score = await evaluator.evaluate(test_case, execution_result)
                eval_scores[score.evaluator_name] = score
            except Exception as e:
                eval_scores[evaluator.name] = EvaluatorScore(
                    evaluator_name=evaluator.name,
                    evaluator_type=evaluator.evaluator_type,
                    score=0.0,
                    passed=False,
                    reason=f"Evaluator error: {str(e)}"
                )

        # Compute composite quality score
        composite_score = self.composite_evaluator.compute(eval_scores)
        eval_scores["composite_quality"] = composite_score

        # Determine pass/fail
        is_passed = composite_score.passed and execution_result.status == "COMPLETED"
        overall_score = composite_score.score

        # Cost tracking
        prompt_tokens = execution_result.tokens.get("prompt", 0)
        completion_tokens = execution_result.tokens.get("completion", 0)
        cost_usd = CostTracker.calculate_cost(self.model_name, prompt_tokens, completion_tokens)

        # Categorize failure if not passed
        failure_cat = FailureAnalyzer.classify(test_case, execution_result, eval_scores)

        return CaseEvaluationOutput(
            test_case_id=test_case.case_id,
            status=execution_result.status,
            passed=is_passed,
            overall_score=overall_score,
            execution_result=execution_result,
            evaluator_scores=eval_scores,
            failure_category=failure_cat,
            cost_usd=cost_usd,
            latency_ms=execution_result.latency_ms,
            trace=trace
        )

    async def run(
        self,
        run_id: str,
        dataset: DatasetSchema,
        adapter: BaseAgentAdapter,
        progress_callback: Optional[Callable[[CaseEvaluationOutput, int, int], None]] = None
    ) -> RunExecutionOutput:
        start_time = time.time()
        self.cancel_requested = False

        total_cases = len(dataset.test_cases)
        results: List[CaseEvaluationOutput] = []

        async def worker_task(case: TestCaseSchema, idx: int) -> Optional[CaseEvaluationOutput]:
            if self.cancel_requested:
                return None
            async with self.semaphore:
                res = await self.execute_case(run_id, case, adapter)
                if progress_callback:
                    progress_callback(res, idx, total_cases)
                return res

        tasks = [worker_task(case, i + 1) for i, case in enumerate(dataset.test_cases)]
        completed_results = await asyncio.gather(*tasks, return_exceptions=False)

        # Filter cancelled/null
        valid_results = [r for r in completed_results if r is not None]
        passed_cases = sum(1 for r in valid_results if r.passed)
        failed_cases = len(valid_results) - passed_cases

        duration_sec = time.time() - start_time
        latencies = [r.latency_ms for r in valid_results]
        costs = [r.cost_usd for r in valid_results]
        
        # Aggregate tokens
        tot_prompt = sum(r.execution_result.tokens.get("prompt", 0) for r in valid_results)
        tot_compl = sum(r.execution_result.tokens.get("completion", 0) for r in valid_results)
        token_summary = {"prompt": tot_prompt, "completion": tot_compl, "total": tot_prompt + tot_compl}

        summary = PerformanceMetricsCalculator.calculate_run_summary(
            total_cases=len(valid_results),
            passed_cases=passed_cases,
            failed_cases=failed_cases,
            latencies_ms=latencies,
            costs_usd=costs,
            tokens=token_summary,
            duration_sec=duration_sec
        )

        run_status = "COMPLETED"
        if self.cancel_requested:
            run_status = "CANCELLED"
        elif failed_cases > 0 and passed_cases > 0:
            run_status = "PARTIAL"
        elif failed_cases > 0 and passed_cases == 0:
            run_status = "FAILED"

        return RunExecutionOutput(
            run_id=run_id,
            status=run_status,
            total_cases=len(valid_results),
            passed_cases=passed_cases,
            failed_cases=failed_cases,
            summary_metrics=summary,
            case_results=valid_results,
            duration_sec=round(duration_sec, 2)
        )
