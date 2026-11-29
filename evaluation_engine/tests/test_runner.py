import pytest
from evaluation_engine.runner import EvaluationRunner
from evaluation_engine.datasets.models import DatasetSchema, TestCaseSchema
from agent_adapters.mock_adapter import MockAgentAdapter

@pytest.mark.asyncio
async def test_evaluation_runner_batch():
    # Build 5 test cases
    cases = [
        TestCaseSchema(
            case_id=f"c_{i}",
            category="tool_usage",
            input={"task": f"Calculate {i}+{i}"},
            expected={"required_tools": ["calc"], "must_complete": True}
        )
        for i in range(5)
    ]
    dataset = DatasetSchema(name="Test Dataset", test_cases=cases)
    adapter = MockAgentAdapter(
        agent_id="mock-agent",
        version="1.0.0",
        tool_behavior={"calc": {"arguments": {}, "output": "success"}}
    )

    runner = EvaluationRunner(concurrency=3)
    out = await runner.run(run_id="run_test_01", dataset=dataset, adapter=adapter)

    assert out.total_cases == 5
    assert out.passed_cases == 5
    assert out.status == "COMPLETED"
    assert out.summary_metrics["success_rate"] == 1.0
    assert out.summary_metrics["total_cost_usd"] > 0.0
    assert len(out.case_results) == 5
    assert out.case_results[0].trace.trace_id is not None
