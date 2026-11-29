import time
import uuid
import pytest
from fastapi.testclient import TestClient
from backend.app.main import app

client = TestClient(app)

def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["service"] == "Tracewise"

def test_end_to_end_api_flow():
    unique_suffix = uuid.uuid4().hex[:8]
    # 1. Create Project
    p_resp = client.post("/api/v1/projects", json={
        "name": f"Integration Test Project {unique_suffix}",
        "description": "Automated API verification"
    })
    assert p_resp.status_code == 200
    proj_id = p_resp.json()["id"]

    # 2. Register Agent & Version
    a_resp = client.post("/api/v1/agents", json={
        "project_id": proj_id,
        "name": "TestBot",
        "adapter_type": "MOCK"
    })
    assert a_resp.status_code == 200
    agent_id = a_resp.json()["id"]

    v_resp = client.post(f"/api/v1/agents/{agent_id}/versions", json={
        "version": "v1.0.0",
        "model_name": "gpt-4o"
    })
    assert v_resp.status_code == 200
    version_id = v_resp.json()["id"]

    # 3. Create Dataset and add test case
    d_resp = client.post("/api/v1/datasets", json={
        "project_id": proj_id,
        "name": "API Benchmark Suite",
        "version": "1.0.0"
    })
    assert d_resp.status_code == 200
    dataset_id = d_resp.json()["id"]

    tc_resp = client.post(f"/api/v1/datasets/{dataset_id}/cases", json={
        "case_id": "api_case_01",
        "category": "basic_execution",
        "input_payload": {"task": "Verify API execution"},
        "expected_output": {"must_complete": True}
    })
    assert tc_resp.status_code == 200

    # 4. Trigger Evaluation Run
    run_resp = client.post("/api/v1/evaluations/run", json={
        "project_id": proj_id,
        "agent_version_id": version_id,
        "dataset_id": dataset_id,
        "name": "CI Run 001",
        "concurrency": 2,
        "timeout_seconds": 15.0
    })
    assert run_resp.status_code == 200
    run_id = run_resp.json()["id"]

    # 5. Get Run status
    fetch_resp = client.get(f"/api/v1/evaluations/{run_id}")
    assert fetch_resp.status_code == 200
    assert fetch_resp.json()["id"] == run_id


def _wait_for_run_completion(run_id: str, timeout_sec: float = 10.0) -> dict:
    deadline = time.time() + timeout_sec
    while time.time() < deadline:
        resp = client.get(f"/api/v1/evaluations/{run_id}")
        assert resp.status_code == 200
        data = resp.json()
        if data["status"] in ("COMPLETED", "FAILED", "CANCELLED", "PARTIAL"):
            return data
        time.sleep(0.05)
    raise AssertionError(f"Run {run_id} did not reach terminal status within {timeout_sec}s")


def test_full_e2e_evaluation_regression_and_traces():
    unique_suffix = uuid.uuid4().hex[:8]

    # 1. Create Project
    p_resp = client.post("/api/v1/projects", json={
        "name": f"E2E Project {unique_suffix}",
        "description": "End-to-end API workflow test",
    })
    assert p_resp.status_code == 200
    proj_id = p_resp.json()["id"]

    # 2. Register AETHER Agent & Baseline/Candidate Versions
    a_resp = client.post("/api/v1/agents", json={
        "project_id": proj_id,
        "name": f"AetherE2E-{unique_suffix}",
        "adapter_type": "AETHER",
    })
    assert a_resp.status_code == 200
    agent_id = a_resp.json()["id"]

    v1_resp = client.post(f"/api/v1/agents/{agent_id}/versions", json={
        "version": "v1.0.0",
        "model_name": "gpt-4o",
        "config": {"profile": "v1.0.0"},
    })
    assert v1_resp.status_code == 200
    v1_id = v1_resp.json()["id"]

    v2_resp = client.post(f"/api/v1/agents/{agent_id}/versions", json={
        "version": "v2.0.0-regressed",
        "model_name": "gpt-4o",
        "config": {"profile": "v2.0.0-regressed"},
    })
    assert v2_resp.status_code == 200
    v2_id = v2_resp.json()["id"]

    # 3. Create Dataset & Import JSON Cases
    d_resp = client.post("/api/v1/datasets", json={
        "project_id": proj_id,
        "name": f"E2E Dataset {unique_suffix}",
        "version": "1.0.0",
    })
    assert d_resp.status_code == 200
    dataset_id = d_resp.json()["id"]

    import_resp = client.post(f"/api/v1/datasets/{dataset_id}/import-json", json={
        "name": "E2E Suite",
        "version": "1.0.0",
        "test_cases": [
            {
                "case_id": "e2e-001",
                "category": "basic_execution",
                "input": {"task": "Summarize the quarterly report"},
                "expected": {"must_complete": True},
            },
            {
                "case_id": "e2e-002",
                "category": "tool_usage",
                "input": {"task": "Search knowledge base for policy"},
                "expected": {"must_complete": True, "required_tools": ["search"]},
            },
        ],
    })
    assert import_resp.status_code == 200

    # 4. Run Baseline Evaluation & Wait
    run1_resp = client.post("/api/v1/evaluations/run", json={
        "project_id": proj_id,
        "agent_version_id": v1_id,
        "dataset_id": dataset_id,
        "name": "Baseline Run",
        "concurrency": 2,
        "timeout_seconds": 15.0,
    })
    assert run1_resp.status_code == 200
    run1_id = run1_resp.json()["id"]
    run1_data = _wait_for_run_completion(run1_id)
    assert run1_data["status"] == "COMPLETED"
    assert run1_data["summary_metrics"]["total_cases"] == 2

    # 5. Verify Results & Traces
    results_resp = client.get(f"/api/v1/evaluations/{run1_id}/results")
    assert results_resp.status_code == 200
    results = results_resp.json()
    assert len(results) == 2
    first_result = results[0]
    assert first_result["trace_id"]

    trace_resp = client.get(f"/api/v1/traces/{first_result['trace_id']}")
    assert trace_resp.status_code == 200
    assert len(trace_resp.json()["spans"]) >= 1

    waterfall_resp = client.get(f"/api/v1/traces/{first_result['trace_id']}/waterfall")
    assert waterfall_resp.status_code == 200
    assert len(waterfall_resp.json()["root_spans"]) >= 1

    # 6. Submit Human Review
    review_resp = client.post(
        f"/api/v1/evaluations/results/{first_result['id']}/review",
        json={"verdict": "PASS", "notes": "Verified in E2E test", "override_score": 0.95},
    )
    assert review_resp.status_code == 200

    # 7. Run Candidate Evaluation & Compare Regression
    run2_resp = client.post("/api/v1/evaluations/run", json={
        "project_id": proj_id,
        "agent_version_id": v2_id,
        "dataset_id": dataset_id,
        "name": "Candidate Run",
        "concurrency": 2,
        "timeout_seconds": 15.0,
    })
    assert run2_resp.status_code == 200
    run2_id = run2_resp.json()["id"]
    run2_data = _wait_for_run_completion(run2_id)
    assert run2_data["status"] == "COMPLETED"

    cmp_resp = client.post("/api/v1/regression/compare", json={
        "baseline_run_id": run1_id,
        "candidate_run_id": run2_id,
        "max_success_rate_drop": 0.0,
    })
    assert cmp_resp.status_code == 200
    cmp_data = cmp_resp.json()
    assert cmp_data["baseline_run_id"] == run1_id
    assert cmp_data["candidate_run_id"] == run2_id
    assert "verdict" in cmp_data
    assert "quality_gate_passed" in cmp_data

    # 8. Verify Leaderboard includes the evaluated agent
    lb_resp = client.get("/api/v1/benchmarks/leaderboard")
    assert lb_resp.status_code == 200
    lb_entries = lb_resp.json()["leaderboard"]
    assert any(entry["agent_name"] == f"AetherE2E-{unique_suffix}" for entry in lb_entries)
