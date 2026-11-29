import json
import pytest
import httpx

from agent_adapters.base import ExecutionResult
from agent_adapters.mock_adapter import MockAgentAdapter
from evaluation_engine.datasets.models import DatasetSchema, TestCaseSchema
from evaluation_engine.evaluators.llm_judge import (
    LLMJudgeEvaluator,
    create_judge_callable,
    create_judge_from_env,
    resolve_judge_provider,
)
from evaluation_engine.runner import EvaluationRunner


def test_resolve_judge_provider_precedence():
    assert resolve_judge_provider() == (None, None, None)

    assert resolve_judge_provider(openai_api_key="sk-test") == ("openai", "gpt-4o-mini", "sk-test")
    assert resolve_judge_provider(anthropic_api_key="ant-test") == ("anthropic", "claude-3-5-sonnet-latest", "ant-test")
    assert resolve_judge_provider(gemini_api_key="gem-test") == ("gemini", "gemini-1.5-flash", "gem-test")

    # Explicit override selects specific provider or disables live judge
    assert resolve_judge_provider(
        provider="gemini",
        model="gemini-1.5-pro",
        openai_api_key="sk-test",
        gemini_api_key="gem-test",
    ) == ("gemini", "gemini-1.5-pro", "gem-test")
    assert resolve_judge_provider(provider="heuristic", openai_api_key="sk-test") == (None, None, None)
    assert resolve_judge_provider(provider="ollama") == ("ollama", "llama3", "http://localhost:11434")


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "provider,model,cred,mock_payload",
    [
        ("openai", "gpt-4o-mini", "sk-test", {"choices": [{"message": {"content": '{"score": 0.9, "passed": true, "reason": "ok"}'}}]}),
        ("anthropic", "claude-3-5-sonnet-latest", "ant-test", {"content": [{"text": '{"score": 0.85, "passed": true, "reason": "ok"}'}]}),
        ("gemini", "gemini-1.5-flash", "gem-test", {"candidates": [{"content": {"parts": [{"text": '{"score": 0.95, "passed": true, "reason": "ok"}'}]}}]}),
        ("ollama", "llama3", "http://localhost:11434", {"message": {"content": '{"score": 0.8, "passed": true, "reason": "ok"}'}}),
    ],
)
async def test_create_judge_callable_providers(monkeypatch, provider, model, cred, mock_payload):
    captured = {}

    class FakeResponse:
        def raise_for_status(self):
            return None

        def json(self):
            return mock_payload

    class FakeAsyncClient:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, tb):
            return False

        async def post(self, url, headers=None, json=None):
            captured["url"] = url
            captured["headers"] = headers or {}
            captured["json"] = json or {}
            return FakeResponse()

    monkeypatch.setattr(httpx, "AsyncClient", FakeAsyncClient)

    judge_fn = create_judge_callable(provider, model, cred)
    raw = await judge_fn("Evaluate this task")
    parsed = json.loads(raw)
    assert parsed["passed"] is True
    assert captured["url"]


@pytest.mark.asyncio
async def test_llm_judge_live_and_fallback():
    case = TestCaseSchema(
        case_id="judge-1",
        category="basic_execution",
        input={"task": "Say hello"},
        expected={"expected_outcome": "A polite greeting"},
    )
    res = ExecutionResult(
        task_id="judge-1",
        agent_id="mock",
        agent_version="1.0.0",
        status="COMPLETED",
        final_response="Hello! How can I assist you today?",
    )

    async def ok_judge(_prompt: str) -> str:
        return json.dumps({
            "score": 0.92,
            "passed": True,
            "reason": "Polite greeting returned.",
            "evidence": ["Hello! How can I assist you today?"],
            "confidence": 0.95,
        })

    live_eval = LLMJudgeEvaluator(
        rubric_type="correctness",
        judge_model="gpt-4o-mini",
        judge_callable=ok_judge,
        judge_provider="openai",
    )
    score = await live_eval.evaluate(case, res)
    assert score.passed is True
    assert score.score == 0.92
    assert score.details["method"] == "llm_judge"
    assert score.details["provider"] == "openai"

    async def failing_judge(_prompt: str) -> str:
        raise RuntimeError("Upstream 429 rate limit")

    fallback_eval = LLMJudgeEvaluator(
        rubric_type="correctness",
        judge_model="gpt-4o-mini",
        judge_callable=failing_judge,
        judge_provider="openai",
    )
    fallback_score = await fallback_eval.evaluate(case, res)
    assert fallback_score.details["method"] == "calibrated_heuristic_fallback"
    assert "429" in fallback_score.details["fallback_reason"]


@pytest.mark.asyncio
async def test_runner_wires_judge_from_env(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-env-test")
    monkeypatch.delenv("LLM_JUDGE_PROVIDER", raising=False)

    judge_fn, provider, model = create_judge_from_env()
    assert judge_fn is not None
    assert provider == "openai"
    assert model == "gpt-4o-mini"

    async def fake_post(self, url, headers=None, json=None):
        class Resp:
            def raise_for_status(self):
                return None

            def json(self_inner):
                return {"choices": [{"message": {"content": '{"score": 0.91, "passed": true, "reason": "Live env judge", "evidence": [], "confidence": 0.9}'}}]}

        return Resp()

    monkeypatch.setattr(httpx.AsyncClient, "post", fake_post)

    runner = EvaluationRunner(concurrency=1)
    dataset = DatasetSchema(
        name="Judge Env Suite",
        test_cases=[
            TestCaseSchema(
                case_id="c1",
                category="basic_execution",
                input={"task": "Say hi"},
                expected={"must_complete": True},
            )
        ],
    )
    adapter = MockAgentAdapter(agent_id="mock", version="1.0.0")
    out = await runner.run("run_judge_env", dataset, adapter)
    judge_score = out.case_results[0].evaluator_scores["llm_judge_correctness"]
    assert judge_score.details["method"] == "llm_judge"
    assert judge_score.details["provider"] == "openai"
    assert judge_score.score == 0.91
