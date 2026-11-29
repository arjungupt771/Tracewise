import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from backend.app.core.database import Base
from backend.app.models import Project, Agent, AgentVersion, Dataset, TestCase, EvaluationRun, TestResult
from backend.app.services.repository import BaseRepository

@pytest.fixture
def db_session():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    yield session
    session.close()

def test_project_repository(db_session):
    repo = BaseRepository(Project, db_session)
    project = repo.create(name="AI Research", description="Core evaluation workspace")
    assert project.id is not None
    assert project.name == "AI Research"

    fetched = repo.get(project.id)
    assert fetched is not None
    assert fetched.name == "AI Research"

    updated = repo.update(fetched, description="Updated workspace")
    assert updated.description == "Updated workspace"

    assert repo.count() == 1

def test_relational_integrity(db_session):
    proj_repo = BaseRepository(Project, db_session)
    agent_repo = BaseRepository(Agent, db_session)
    version_repo = BaseRepository(AgentVersion, db_session)
    dataset_repo = BaseRepository(Dataset, db_session)
    case_repo = BaseRepository(TestCase, db_session)
    run_repo = BaseRepository(EvaluationRun, db_session)
    result_repo = BaseRepository(TestResult, db_session)

    # 1. Project
    project = proj_repo.create(name="E-Commerce Agent Workspace")

    # 2. Agent & Version
    agent = agent_repo.create(
        project_id=project.id,
        name="SupportBot",
        adapter_type="CUSTOM"
    )
    version = version_repo.create(
        agent_id=agent.id,
        version="v1.0.0",
        system_prompt="You are a helpful customer service agent.",
        model_name="gpt-4o"
    )

    # 3. Dataset & TestCase
    dataset = dataset_repo.create(
        project_id=project.id,
        name="Customer Inquiries Benchmark",
        version="1.0.0"
    )
    test_case = case_repo.create(
        dataset_id=dataset.id,
        external_id="case_order_lookup_01",
        category="tool_usage",
        input_payload={"task": "Find status of order #9872"},
        expected_output={"required_tools": ["lookup_order"], "must_complete": True}
    )

    # 4. Evaluation Run & Result
    run = run_repo.create(
        project_id=project.id,
        agent_version_id=version.id,
        dataset_id=dataset.id,
        name="Baseline Evaluation Run",
        status="RUNNING"
    )
    result = result_repo.create(
        run_id=run.id,
        test_case_id=test_case.id,
        status="SUCCESS",
        passed=True,
        overall_score=1.0,
        latency_ms=342.5,
        cost_usd=0.0012
    )

    assert result.id is not None
    assert result.passed is True
    assert run.agent_version.version == "v1.0.0"
    assert test_case.dataset.name == "Customer Inquiries Benchmark"
