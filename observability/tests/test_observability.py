import pytest
from observability.redaction import RedactionEngine
from observability.cost_tracker import CostTracker
from observability.failure_analyzer import FailureAnalyzer
from observability.metrics import PerformanceMetricsCalculator
from observability.tracing import Trace

def test_redaction_engine():
    raw_text = "My api_key='sk-ant-api03-secret1234567890' and password='mypassword123' contact test@example.com"
    clean = RedactionEngine.redact_text(raw_text)
    assert "sk-ant" not in clean
    assert "[REDACTED_API_KEY]" in clean
    assert "[REDACTED_PASSWORD]" in clean
    assert "[REDACTED_EMAIL]" in clean

def test_cost_tracker():
    cost_gpt4o = CostTracker.calculate_cost("gpt-4o", prompt_tokens=1000, completion_tokens=500)
    # 1000 * 5/1M + 500 * 15/1M = 0.005 + 0.0075 = 0.0125
    assert cost_gpt4o == 0.0125

    cpst = CostTracker.calculate_cpst(total_cost_usd=1.25, successful_tasks=10)
    assert cpst == 0.125

def test_trace_hierarchy_and_waterfall():
    trace = Trace(run_id="run_100", test_case_id="case_01")
    root = trace.start_span("agent_execution", "AGENT", attributes={"input": "Hello world"})
    
    llm_span = trace.start_span("model_generation", "LLM", parent_span_id=root.span_id)
    llm_span.end()
    
    tool_span = trace.start_span("tool_call_calc", "TOOL", parent_span_id=root.span_id)
    tool_span.end()
    
    root.end()
    trace.close()

    assert len(trace.spans) == 3
    waterfall = trace.to_waterfall_format()
    assert len(waterfall["root_spans"]) == 1
    assert len(waterfall["root_spans"][0]["children"]) == 2

    langfuse_export = trace.export_langfuse_json()
    assert langfuse_export["id"] == trace.trace_id
    assert len(langfuse_export["spans"]) == 3
