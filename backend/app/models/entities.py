import uuid
from datetime import datetime, timezone
from sqlalchemy import (
    Column, String, Text, Boolean, Integer, Float, DateTime, ForeignKey, JSON
)
from sqlalchemy.orm import relationship
from backend.app.core.database import Base

def generate_uuid() -> str:
    return str(uuid.uuid4())

def utc_now() -> datetime:
    return datetime.now(timezone.utc)

class User(Base):
    __tablename__ = "users"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    email = Column(String(255), unique=True, nullable=False, index=True)
    username = Column(String(100), unique=True, nullable=False, index=True)
    hashed_password = Column(String(255), nullable=False)
    is_active = Column(Boolean, default=True)
    role = Column(String(50), default="ENGINEER")  # ADMIN, ENGINEER, VIEWER
    created_at = Column(DateTime(timezone=True), default=utc_now)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

class Project(Base):
    __tablename__ = "projects"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    name = Column(String(255), unique=True, nullable=False, index=True)
    description = Column(Text, nullable=True)
    api_key_hash = Column(String(255), nullable=True)
    settings = Column(JSON, default=dict)  # Quality gate thresholds, concurrency limits
    created_at = Column(DateTime(timezone=True), default=utc_now)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    agents = relationship("Agent", back_populates="project", cascade="all, delete-orphan")
    datasets = relationship("Dataset", back_populates="project", cascade="all, delete-orphan")
    runs = relationship("EvaluationRun", back_populates="project", cascade="all, delete-orphan")
    experiments = relationship("Experiment", back_populates="project", cascade="all, delete-orphan")

class Agent(Base):
    __tablename__ = "agents"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    project_id = Column(String(36), ForeignKey("projects.id"), nullable=False, index=True)
    name = Column(String(255), nullable=False, index=True)
    description = Column(Text, nullable=True)
    adapter_type = Column(String(50), nullable=False)  # CUSTOM, MOCK, LANGGRAPH, LANGCHAIN, MCP, AETHER
    created_at = Column(DateTime(timezone=True), default=utc_now)

    project = relationship("Project", back_populates="agents")
    versions = relationship("AgentVersion", back_populates="agent", cascade="all, delete-orphan")

class AgentVersion(Base):
    __tablename__ = "agent_versions"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    agent_id = Column(String(36), ForeignKey("agents.id"), nullable=False, index=True)
    version = Column(String(50), nullable=False, index=True)  # e.g. "v1.0.0", "v2.0-candidate"
    system_prompt = Column(Text, nullable=True)
    model_name = Column(String(100), nullable=True)  # e.g. "gpt-4o", "gemini-1.5-pro", "ollama/llama3"
    model_parameters = Column(JSON, default=dict)  # temperature, top_p, etc.
    tools_schema = Column(JSON, default=list)  # Registered tools and parameter schemas
    config = Column(JSON, default=dict)  # Adapter-specific parameters
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=utc_now)

    agent = relationship("Agent", back_populates="versions")
    runs = relationship("EvaluationRun", back_populates="agent_version")

class Dataset(Base):
    __tablename__ = "datasets"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    project_id = Column(String(36), ForeignKey("projects.id"), nullable=False, index=True)
    name = Column(String(255), nullable=False, index=True)
    description = Column(Text, nullable=True)
    version = Column(String(50), nullable=False, default="1.0.0")
    is_immutable = Column(Boolean, default=False)
    total_cases = Column(Integer, default=0)
    categories = Column(JSON, default=list)  # list of included categories
    created_at = Column(DateTime(timezone=True), default=utc_now)

    project = relationship("Project", back_populates="datasets")
    test_cases = relationship("TestCase", back_populates="dataset", cascade="all, delete-orphan")
    runs = relationship("EvaluationRun", back_populates="dataset")

class TestCase(Base):
    __tablename__ = "test_cases"
    __test__ = False

    id = Column(String(36), primary_key=True, default=generate_uuid)
    dataset_id = Column(String(36), ForeignKey("datasets.id"), nullable=False, index=True)
    external_id = Column(String(100), nullable=False, index=True)  # e.g. "case_001"
    category = Column(String(100), nullable=False, index=True)  # tool_usage, reasoning, memory, etc.
    input_payload = Column(JSON, nullable=False)  # {"task": "Find weather", "context": {...}}
    expected_output = Column(JSON, nullable=False)  # {"required_tools": [...], "outcome": ...}
    constraints = Column(JSON, default=dict)  # {"max_tool_calls": 5, "timeout_seconds": 30}
    tags = Column(JSON, default=list)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=utc_now)

    dataset = relationship("Dataset", back_populates="test_cases")
    test_results = relationship("TestResult", back_populates="test_case")

class EvaluationRun(Base):
    __tablename__ = "evaluation_runs"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    project_id = Column(String(36), ForeignKey("projects.id"), nullable=False, index=True)
    agent_version_id = Column(String(36), ForeignKey("agent_versions.id"), nullable=False, index=True)
    dataset_id = Column(String(36), ForeignKey("datasets.id"), nullable=False, index=True)
    name = Column(String(255), nullable=False)
    status = Column(String(50), nullable=False, default="PENDING", index=True)  # PENDING, QUEUED, RUNNING, COMPLETED, FAILED, CANCELLED, PARTIAL
    configuration = Column(JSON, default=dict)  # Concurrency, timeout, enabled evaluators
    summary_metrics = Column(JSON, default=dict)  # success_rate, p50_latency, total_cost, etc.
    quality_gate_passed = Column(Boolean, nullable=True)
    dataset_snapshot = Column(JSON, nullable=True)  # Exact frozen test case IDs & specs
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now)

    project = relationship("Project", back_populates="runs")
    agent_version = relationship("AgentVersion", back_populates="runs")
    dataset = relationship("Dataset", back_populates="runs")
    test_results = relationship("TestResult", back_populates="evaluation_run", cascade="all, delete-orphan")
    traces = relationship("TraceRecord", back_populates="evaluation_run", cascade="all, delete-orphan")

class TestResult(Base):
    __tablename__ = "test_results"
    __test__ = False

    id = Column(String(36), primary_key=True, default=generate_uuid)
    run_id = Column(String(36), ForeignKey("evaluation_runs.id"), nullable=False, index=True)
    test_case_id = Column(String(36), ForeignKey("test_cases.id"), nullable=False, index=True)
    status = Column(String(50), nullable=False, default="SUCCESS")  # SUCCESS, FAILED, TIMEOUT, ERROR
    passed = Column(Boolean, nullable=False, default=False)
    overall_score = Column(Float, default=0.0)
    execution_output = Column(JSON, default=dict)  # Final response, intermediate steps
    tool_calls = Column(JSON, default=list)  # List of executed tool calls
    tokens_used = Column(JSON, default=lambda: {"prompt": 0, "completion": 0, "total": 0})
    latency_ms = Column(Float, nullable=False, default=0.0)
    cost_usd = Column(Float, nullable=False, default=0.0)
    trace_id = Column(String(64), nullable=True, index=True)
    failure_category = Column(String(100), nullable=True, index=True)  # tool_selection, hallucination, etc.
    human_reviewed = Column(Boolean, default=False)
    human_verdict = Column(String(50), nullable=True)  # APPROVED, OVERRIDDEN, REJECTED
    human_notes = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now)

    evaluation_run = relationship("EvaluationRun", back_populates="test_results")
    test_case = relationship("TestCase", back_populates="test_results")
    scores = relationship("EvaluationScore", back_populates="test_result", cascade="all, delete-orphan")

class EvaluationScore(Base):
    __tablename__ = "evaluation_scores"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    test_result_id = Column(String(36), ForeignKey("test_results.id"), nullable=False, index=True)
    evaluator_name = Column(String(100), nullable=False, index=True)
    evaluator_type = Column(String(50), nullable=False)  # DETERMINISTIC, LLM_JUDGE, COMPOSITE
    score = Column(Float, nullable=False, default=0.0)
    passed = Column(Boolean, nullable=False, default=False)
    reason = Column(Text, nullable=True)
    evidence = Column(JSON, default=list)
    confidence = Column(Float, nullable=True)
    details = Column(JSON, default=dict)
    created_at = Column(DateTime(timezone=True), default=utc_now)

    test_result = relationship("TestResult", back_populates="scores")

class TraceRecord(Base):
    __tablename__ = "traces"

    id = Column(String(64), primary_key=True)  # 64-char Hex or UUID trace ID
    run_id = Column(String(36), ForeignKey("evaluation_runs.id"), nullable=False, index=True)
    test_case_id = Column(String(36), ForeignKey("test_cases.id"), nullable=True, index=True)
    root_span_id = Column(String(64), nullable=True)
    duration_ms = Column(Float, default=0.0)
    total_tokens = Column(Integer, default=0)
    total_cost_usd = Column(Float, default=0.0)
    created_at = Column(DateTime(timezone=True), default=utc_now)

    evaluation_run = relationship("EvaluationRun", back_populates="traces")
    spans = relationship("SpanRecord", back_populates="trace", cascade="all, delete-orphan")

class SpanRecord(Base):
    __tablename__ = "spans"

    id = Column(String(64), primary_key=True)  # Span ID
    trace_id = Column(String(64), ForeignKey("traces.id"), nullable=False, index=True)
    parent_span_id = Column(String(64), nullable=True, index=True)
    name = Column(String(255), nullable=False)
    span_type = Column(String(50), nullable=False)  # AGENT, LLM, TOOL, EVALUATOR
    start_time_ms = Column(Float, nullable=False)
    end_time_ms = Column(Float, nullable=False)
    duration_ms = Column(Float, nullable=False)
    attributes = Column(JSON, default=dict)  # Redacted inputs/outputs, model params, tool args
    events = Column(JSON, default=list)
    status_code = Column(String(50), default="OK")  # OK, ERROR
    status_message = Column(Text, nullable=True)

    trace = relationship("TraceRecord", back_populates="spans")

class Experiment(Base):
    __tablename__ = "experiments"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    project_id = Column(String(36), ForeignKey("projects.id"), nullable=False, index=True)
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    baseline_run_id = Column(String(36), ForeignKey("evaluation_runs.id"), nullable=True)
    candidate_run_id = Column(String(36), ForeignKey("evaluation_runs.id"), nullable=True)
    hypothesis = Column(Text, nullable=True)
    comparison_results = Column(JSON, default=dict)  # Statistical deltas, bootstrap p-values
    created_at = Column(DateTime(timezone=True), default=utc_now)

    project = relationship("Project", back_populates="experiments")

class Alert(Base):
    __tablename__ = "alerts"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    project_id = Column(String(36), ForeignKey("projects.id"), nullable=False, index=True)
    run_id = Column(String(36), ForeignKey("evaluation_runs.id"), nullable=False, index=True)
    severity = Column(String(50), nullable=False)  # CRITICAL, WARNING, INFO
    title = Column(String(255), nullable=False)
    message = Column(Text, nullable=False)
    details = Column(JSON, default=dict)
    acknowledged = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), default=utc_now)
