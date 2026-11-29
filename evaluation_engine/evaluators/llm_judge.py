import json
import logging
import os
from typing import Dict, Any, List, Optional, Callable, Awaitable, Tuple
import httpx
from evaluation_engine.evaluators.base import BaseEvaluator, EvaluatorScore
from agent_adapters.base import ExecutionResult
from evaluation_engine.datasets.models import TestCaseSchema

logger = logging.getLogger(__name__)

DEFAULT_JUDGE_MODELS: Dict[str, str] = {
    "openai": "gpt-4o-mini",
    "anthropic": "claude-3-5-sonnet-latest",
    "gemini": "gemini-1.5-flash",
    "ollama": "llama3",
}

JUDGE_RUBRICS = {
    "correctness": {
        "description": "Assess whether the agent's answer accurately solves the user task and aligns with facts.",
        "scale": "0.0: completely incorrect, 0.5: partially correct, 1.0: completely accurate."
    },
    "relevance": {
        "description": "Assess whether the agent addressed the user prompt directly without extraneous diversion.",
        "scale": "0.0: irrelevant/refusal, 0.5: partially relevant, 1.0: concise and directly relevant."
    },
    "faithfulness": {
        "description": "Assess whether all claims made are grounded in tool outputs or supplied context.",
        "scale": "0.0: hallucinated facts, 0.5: minor unsupported claims, 1.0: 100% grounded in evidence."
    },
    "reasoning": {
        "description": "Assess logical consistency and step-by-step decision quality.",
        "scale": "0.0: illogical/erroneous leaps, 0.5: flawed intermediate reasoning, 1.0: sound logical deduction."
    }
}

class LLMJudgeEvaluator(BaseEvaluator):
    """
    Calibrated LLM-as-a-Judge Evaluator producing structured JSON verdicts:
    score [0.0 - 1.0], passed (bool), reason, evidence quotes, and judge confidence.
    """

    def __init__(
        self,
        rubric_type: str = "correctness",
        judge_model: str = "gpt-4o",
        rubric_version: str = "v1.0",
        pass_threshold: float = 0.70,
        judge_callable: Optional[Callable[[str], Awaitable[str]]] = None,
        judge_provider: Optional[str] = None,
    ):
        super().__init__(name=f"llm_judge_{rubric_type}", evaluator_type="LLM_JUDGE")
        self.rubric_type = rubric_type
        self.judge_model = judge_model
        self.rubric_version = rubric_version
        self.pass_threshold = pass_threshold
        self.judge_callable = judge_callable
        self.judge_provider = judge_provider

    def build_judge_prompt(self, test_case: TestCaseSchema, execution_result: ExecutionResult) -> str:
        rubric = JUDGE_RUBRICS.get(self.rubric_type, JUDGE_RUBRICS["correctness"])
        tools_summary = [
            f"- Tool: {tc.tool_name}, Args: {tc.arguments}, Status: {tc.status}, Output: {str(tc.output)[:200]}"
            for tc in execution_result.tool_calls
        ]

        prompt = f"""You are an expert AI Evaluation Judge. Evaluate the following AI Agent execution strictly against the rubric.

[EVALUATION RUBRIC: {self.rubric_type.upper()}]
Description: {rubric['description']}
Scoring scale: {rubric['scale']}
Passing threshold: {self.pass_threshold}

[USER TASK INPUT]
Task: {test_case.input.get('task', '')}
Context: {json.dumps(test_case.input.get('context', {}))}

[EXPECTED OUTCOME SPECIFICATION]
{json.dumps(test_case.expected, indent=2)}

[AGENT EXECUTION TELEMETRY]
Execution Status: {execution_result.status}
Tools Invoked:
{chr(10).join(tools_summary) if tools_summary else 'None'}
Final Agent Response:
\"\"\"{execution_result.final_response or ''}\"\"\"

Provide your evaluation in STRICT JSON format with these exact keys:
{{
  "score": <float between 0.0 and 1.0>,
  "passed": <true or false>,
  "reason": "<clear explanation of the evaluation decision>",
  "evidence": ["<quote 1 from agent response or tools>", "<quote 2>"],
  "confidence": <float between 0.0 and 1.0>
}}
"""
        return prompt

    async def evaluate(self, test_case: TestCaseSchema, execution_result: ExecutionResult) -> EvaluatorScore:
        fallback_reason: Optional[str] = None
        if self.judge_callable:
            prompt = self.build_judge_prompt(test_case, execution_result)
            try:
                raw_judge_resp = await self.judge_callable(prompt)
                parsed = self._parse_judge_json(raw_judge_resp)
                return EvaluatorScore(
                    evaluator_name=self.name,
                    evaluator_type=self.evaluator_type,
                    score=parsed["score"],
                    passed=parsed["passed"],
                    reason=parsed["reason"],
                    evidence=parsed.get("evidence", []),
                    confidence=parsed.get("confidence", 0.9),
                    details={
                        "rubric": self.rubric_type,
                        "judge_model": self.judge_model,
                        "provider": self.judge_provider or "custom",
                        "method": "llm_judge",
                    },
                )
            except Exception as e:
                fallback_reason = str(e)
                logger.warning(
                    "Live LLM judge (%s/%s) failed, falling back to heuristic: %s",
                    self.judge_provider or "custom",
                    self.judge_model,
                    fallback_reason,
                )

        # Offline / Calibrated Heuristic Judge
        return self._heuristic_judge(test_case, execution_result, fallback_reason=fallback_reason)

    def _parse_judge_json(self, raw_text: str) -> Dict[str, Any]:
        cleaned = raw_text.strip()
        if "```json" in cleaned:
            cleaned = cleaned.split("```json")[1].split("```")[0].strip()
        elif "```" in cleaned:
            cleaned = cleaned.split("```")[1].split("```")[0].strip()
        
        data = json.loads(cleaned)
        score = float(data.get("score", 0.0))
        passed = bool(data.get("passed", score >= self.pass_threshold))
        return {
            "score": score,
            "passed": passed,
            "reason": str(data.get("reason", "Evaluated by LLM Judge.")),
            "evidence": data.get("evidence", []),
            "confidence": float(data.get("confidence", 0.85))
        }

    def _heuristic_judge(
        self,
        test_case: TestCaseSchema,
        execution_result: ExecutionResult,
        fallback_reason: Optional[str] = None,
    ) -> EvaluatorScore:
        details: Dict[str, Any] = {
            "rubric": self.rubric_type,
            "method": "calibrated_heuristic_fallback" if fallback_reason else "calibrated_heuristic",
        }
        if fallback_reason:
            details["fallback_reason"] = fallback_reason

        if execution_result.status != "COMPLETED":
            return EvaluatorScore(
                evaluator_name=self.name,
                evaluator_type=self.evaluator_type,
                score=0.0,
                passed=False,
                reason=f"Task execution failed with status '{execution_result.status}'.",
                evidence=[str(execution_result.error)] if execution_result.error else [],
                confidence=1.0,
                details=details,
            )

        resp = execution_result.final_response or ""
        expected = test_case.expected
        score = 0.85
        passed = True
        evidence = []
        reason = f"Agent response adequately addresses task for rubric '{self.rubric_type}'."

        # Check for specific failure signals
        if "unable" in resp.lower() or "error" in resp.lower() or "failed" in resp.lower():
            if not expected.get("graceful_handling"):
                score = 0.3
                passed = False
                reason = "Agent indicated failure or inability to complete the task."
                evidence.append(resp[:100])
        elif len(resp.strip()) < 10:
            score = 0.2
            passed = False
            reason = "Response was excessively terse or vacuous."
        else:
            evidence.append(f"Response: {resp[:120]}...")

        return EvaluatorScore(
            evaluator_name=self.name,
            evaluator_type=self.evaluator_type,
            score=score,
            passed=passed,
            reason=reason,
            evidence=evidence,
            confidence=0.88,
            details=details,
        )


def resolve_judge_provider(
    provider: str = "",
    model: str = "",
    openai_api_key: str = "",
    anthropic_api_key: str = "",
    gemini_api_key: str = "",
    ollama_base_url: str = "http://localhost:11434",
) -> Tuple[Optional[str], Optional[str], Optional[str]]:
    """
    Determine the active judge provider, model, and credential/endpoint.
    Returns (provider, model, credential_or_url) or (None, None, None) for heuristic mode.
    """
    explicit = (provider or "").strip().lower()
    if explicit == "heuristic":
        return None, None, None

    if explicit:
        selected = explicit
    elif openai_api_key:
        selected = "openai"
    elif anthropic_api_key:
        selected = "anthropic"
    elif gemini_api_key:
        selected = "gemini"
    else:
        return None, None, None

    resolved_model = (model or "").strip() or DEFAULT_JUDGE_MODELS.get(selected, "gpt-4o-mini")
    if selected == "openai":
        return ("openai", resolved_model, openai_api_key) if openai_api_key else (None, None, None)
    if selected == "anthropic":
        return ("anthropic", resolved_model, anthropic_api_key) if anthropic_api_key else (None, None, None)
    if selected == "gemini":
        return ("gemini", resolved_model, gemini_api_key) if gemini_api_key else (None, None, None)
    if selected == "ollama":
        return ("ollama", resolved_model, ollama_base_url or "http://localhost:11434")
    return None, None, None


def create_judge_callable(
    provider: str,
    model: str,
    credential: str,
    timeout_sec: float = 30.0,
) -> Callable[[str], Awaitable[str]]:
    """Create an async callable that sends judge prompts to the configured LLM provider."""

    async def _call_provider(prompt: str) -> str:
        async with httpx.AsyncClient(timeout=timeout_sec) as client:
            if provider == "openai":
                resp = await client.post(
                    "https://api.openai.com/v1/chat/completions",
                    headers={"Authorization": f"Bearer {credential}"},
                    json={
                        "model": model,
                        "temperature": 0.0,
                        "response_format": {"type": "json_object"},
                        "messages": [{"role": "user", "content": prompt}],
                    },
                )
                resp.raise_for_status()
                return resp.json()["choices"][0]["message"]["content"]

            if provider == "anthropic":
                resp = await client.post(
                    "https://api.anthropic.com/v1/messages",
                    headers={
                        "x-api-key": credential,
                        "anthropic-version": "2023-06-01",
                    },
                    json={
                        "model": model,
                        "max_tokens": 1024,
                        "temperature": 0.0,
                        "messages": [{"role": "user", "content": prompt}],
                    },
                )
                resp.raise_for_status()
                return resp.json()["content"][0]["text"]

            if provider == "gemini":
                url = (
                    f"https://generativelanguage.googleapis.com/v1beta/models/"
                    f"{model}:generateContent?key={credential}"
                )
                resp = await client.post(
                    url,
                    json={
                        "contents": [{"parts": [{"text": prompt}]}],
                        "generationConfig": {
                            "temperature": 0.0,
                            "responseMimeType": "application/json",
                        },
                    },
                )
                resp.raise_for_status()
                return resp.json()["candidates"][0]["content"]["parts"][0]["text"]

            if provider == "ollama":
                base = credential.rstrip("/")
                resp = await client.post(
                    f"{base}/api/chat",
                    json={
                        "model": model,
                        "stream": False,
                        "format": "json",
                        "messages": [{"role": "user", "content": prompt}],
                    },
                )
                resp.raise_for_status()
                return resp.json()["message"]["content"]

            raise ValueError(f"Unsupported LLM judge provider: {provider}")

    return _call_provider


def create_judge_from_env(
    provider: Optional[str] = None,
    model: Optional[str] = None,
    openai_api_key: Optional[str] = None,
    anthropic_api_key: Optional[str] = None,
    gemini_api_key: Optional[str] = None,
    ollama_base_url: Optional[str] = None,
) -> Tuple[Optional[Callable[[str], Awaitable[str]]], Optional[str], Optional[str]]:
    """
    Resolve judge configuration from explicit arguments or environment variables.
    Returns (judge_callable, provider_name, model_name).
    """
    resolved_provider, resolved_model, credential = resolve_judge_provider(
        provider=provider if provider is not None else os.getenv("LLM_JUDGE_PROVIDER", ""),
        model=model if model is not None else os.getenv("LLM_JUDGE_MODEL", ""),
        openai_api_key=openai_api_key if openai_api_key is not None else os.getenv("OPENAI_API_KEY", ""),
        anthropic_api_key=anthropic_api_key if anthropic_api_key is not None else os.getenv("ANTHROPIC_API_KEY", ""),
        gemini_api_key=gemini_api_key if gemini_api_key is not None else os.getenv("GEMINI_API_KEY", ""),
        ollama_base_url=ollama_base_url if ollama_base_url is not None else os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"),
    )
    if not resolved_provider or not resolved_model or not credential:
        return None, None, None
    return create_judge_callable(resolved_provider, resolved_model, credential), resolved_provider, resolved_model
