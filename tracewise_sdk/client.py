import time
import requests
from typing import Dict, Any, List, Optional

class TracewiseClient:
    """
    Lightweight Python SDK for interacting with Tracewise platform.
    Enables programmatic agent registration, dataset syncing,
    evaluation execution, and regression comparison.
    """

    def __init__(self, base_url: str = "http://localhost:8000", api_key: Optional[str] = None):
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.session = requests.Session()
        if api_key:
            self.session.headers.update({"Authorization": f"Bearer {api_key}"})

    def create_project(self, name: str, description: Optional[str] = None) -> Dict[str, Any]:
        resp = self.session.post(f"{self.base_url}/api/v1/projects", json={
            "name": name,
            "description": description
        })
        resp.raise_for_status()
        return resp.json()

    def register_agent(self, project_id: str, name: str, adapter_type: str = "CUSTOM") -> Dict[str, Any]:
        resp = self.session.post(f"{self.base_url}/api/v1/agents", json={
            "project_id": project_id,
            "name": name,
            "adapter_type": adapter_type
        })
        resp.raise_for_status()
        return resp.json()

    def create_agent_version(
        self,
        agent_id: str,
        version: str,
        system_prompt: Optional[str] = None,
        model_name: str = "gpt-4o",
        config: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        resp = self.session.post(f"{self.base_url}/api/v1/agents/{agent_id}/versions", json={
            "version": version,
            "system_prompt": system_prompt,
            "model_name": model_name,
            "config": config or {}
        })
        resp.raise_for_status()
        return resp.json()

    def create_dataset(self, project_id: str, name: str, version: str = "1.0.0") -> Dict[str, Any]:
        resp = self.session.post(f"{self.base_url}/api/v1/datasets", json={
            "project_id": project_id,
            "name": name,
            "version": version
        })
        resp.raise_for_status()
        return resp.json()

    def import_dataset_json(self, dataset_id: str, benchmark_json: Dict[str, Any]) -> Dict[str, Any]:
        resp = self.session.post(f"{self.base_url}/api/v1/datasets/{dataset_id}/import-json", json=benchmark_json)
        resp.raise_for_status()
        return resp.json()

    def trigger_evaluation(
        self,
        project_id: str,
        agent_version_id: str,
        dataset_id: str,
        name: str = "SDK Evaluation",
        concurrency: int = 5,
        timeout_seconds: float = 30.0,
        wait_for_completion: bool = False,
        poll_interval_sec: float = 2.0
    ) -> Dict[str, Any]:
        resp = self.session.post(f"{self.base_url}/api/v1/evaluations/run", json={
            "project_id": project_id,
            "agent_version_id": agent_version_id,
            "dataset_id": dataset_id,
            "name": name,
            "concurrency": concurrency,
            "timeout_seconds": timeout_seconds
        })
        resp.raise_for_status()
        run_data = resp.json()
        run_id = run_data["id"]

        if not wait_for_completion:
            return run_data

        # Poll until complete
        while True:
            time.sleep(poll_interval_sec)
            status_resp = self.session.get(f"{self.base_url}/api/v1/evaluations/{run_id}")
            status_resp.raise_for_status()
            current_run = status_resp.json()
            if current_run["status"] in ["COMPLETED", "FAILED", "CANCELLED", "PARTIAL"]:
                return current_run

    def compare_regression(
        self,
        baseline_run_id: str,
        candidate_run_id: str,
        max_success_rate_drop: float = 0.0,
        max_latency_increase_percent: float = 20.0,
        allow_new_failures: bool = False
    ) -> Dict[str, Any]:
        resp = self.session.post(f"{self.base_url}/api/v1/regression/compare", json={
            "baseline_run_id": baseline_run_id,
            "candidate_run_id": candidate_run_id,
            "max_success_rate_drop": max_success_rate_drop,
            "max_latency_increase_percent": max_latency_increase_percent,
            "allow_new_failures": allow_new_failures
        })
        resp.raise_for_status()
        return resp.json()
