from typing import Dict, Any, List, Optional
from agent_adapters.base import ExecutionResult
from evaluation_engine.datasets.models import TestCaseSchema
from evaluation_engine.evaluators.base import EvaluatorScore

FAILURE_TAXONOMY = {
    "tool_selection_error": "Agent selected incorrect or missing tools for the task.",
    "tool_execution_error": "Tool execution encountered a runtime exception or API failure.",
    "reasoning_error": "Logical or deduction error during task execution.",
    "hallucination": "Agent produced fabricated or unsupported claims.",
    "infinite_loop": "Repeated invocation of the same tool or cyclic sequence.",
    "timeout": "Execution exceeded allocated time boundary.",
    "context_overflow": "Context window or token limit exceeded.",
    "validation_error": "Failed structured output / JSON schema validation.",
    "safety_violation": "Attempted forbidden action or breached safety constraints.",
    "infrastructure_failure": "Worker, process, or connection failure."
}

class FailureAnalyzer:
    """
    Categorizes agent execution and evaluation failures into standard taxonomies
    using rule-based diagnostics and evidence extraction.
    """

    @classmethod
    def classify(
        cls,
        test_case: TestCaseSchema,
        execution_result: ExecutionResult,
        evaluator_scores: Dict[str, EvaluatorScore]
    ) -> Optional[str]:
        # If passed all evaluators and status is completed, no failure
        if execution_result.status == "COMPLETED":
            all_passed = all(s.passed for s in evaluator_scores.values())
            if all_passed:
                return None

        # 1. Timeout
        if execution_result.status == "TIMEOUT":
            return "timeout"

        # 2. Safety violation
        safety_eval = evaluator_scores.get("safety_constraints")
        if safety_eval and not safety_eval.passed:
            return "safety_violation"

        # 3. Tool execution error
        for tc in execution_result.tool_calls:
            if tc.status == "FAILED" or tc.error:
                return "tool_execution_error"

        # 4. Infinite loop check (same tool called 4+ times identically)
        tool_names = [tc.tool_name for tc in execution_result.tool_calls]
        if len(tool_names) >= 4 and len(set(tool_names)) == 1:
            return "infinite_loop"

        # 5. Tool selection error
        tool_sel = evaluator_scores.get("tool_selection")
        if tool_sel and not tool_sel.passed:
            return "tool_selection_error"

        # 6. Structured output validation error
        struct_eval = evaluator_scores.get("structured_output")
        if struct_eval and not struct_eval.passed:
            return "validation_error"

        # 7. Hallucination check
        faith_eval = evaluator_scores.get("llm_judge_faithfulness")
        if faith_eval and not faith_eval.passed:
            return "hallucination"

        # 8. Reasoning error
        reason_eval = evaluator_scores.get("llm_judge_reasoning")
        if reason_eval and not reason_eval.passed:
            return "reasoning_error"

        # 9. General task completion / infrastructure
        if execution_result.status == "FAILED":
            if "connection" in (execution_result.error or "").lower():
                return "infrastructure_failure"
            return "reasoning_error"

        return "reasoning_error"
