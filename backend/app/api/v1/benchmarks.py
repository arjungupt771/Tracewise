from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from typing import List, Dict, Any
from backend.app.core.database import get_db
from backend.app.models.entities import EvaluationRun, Agent, AgentVersion
from backend.app.services.repository import BaseRepository

router = APIRouter(prefix="/benchmarks", tags=["benchmarks"])

@router.get("/leaderboard")
def get_leaderboard(db: Session = Depends(get_db)):
    run_repo = BaseRepository(EvaluationRun, db)
    runs = run_repo.list(limit=100)

    # Group by agent
    agent_map: Dict[str, Any] = {}
    for r in runs:
        if not r.summary_metrics or r.status not in ["COMPLETED", "PARTIAL"]:
            continue

        agent_name = r.agent_version.agent.name if r.agent_version and r.agent_version.agent else "Unknown"
        version_str = r.agent_version.version if r.agent_version else "v1.0"
        key = f"{agent_name} ({version_str})"

        metrics = r.summary_metrics
        sr = metrics.get("success_rate", 0.0)
        mean_lat = metrics.get("latency", {}).get("mean_ms", 0.0)
        cost = metrics.get("total_cost_usd", 0.0)
        cpst = metrics.get("cost_per_successful_task_usd", 0.0)

        if key not in agent_map:
            agent_map[key] = {
                "agent_name": agent_name,
                "version": version_str,
                "total_runs": 0,
                "success_rates": [],
                "latencies": [],
                "costs": [],
                "cpst_list": []
            }

        agent_map[key]["total_runs"] += 1
        agent_map[key]["success_rates"].append(sr)
        agent_map[key]["latencies"].append(mean_lat)
        agent_map[key]["costs"].append(cost)
        agent_map[key]["cpst_list"].append(cpst)

    leaderboard = []
    for k, v in agent_map.items():
        avg_sr = sum(v["success_rates"]) / len(v["success_rates"]) if v["success_rates"] else 0.0
        avg_lat = sum(v["latencies"]) / len(v["latencies"]) if v["latencies"] else 0.0
        avg_cpst = sum(v["cpst_list"]) / len(v["cpst_list"]) if v["cpst_list"] else 0.0
        
        leaderboard.append({
            "agent_key": k,
            "agent_name": v["agent_name"],
            "version": v["version"],
            "total_runs": v["total_runs"],
            "avg_success_rate": round(avg_sr, 4),
            "avg_latency_ms": round(avg_lat, 2),
            "avg_cost_per_successful_task_usd": round(avg_cpst, 4)
        })

    # Sort descending by success rate, ascending by latency
    leaderboard.sort(key=lambda x: (-x["avg_success_rate"], x["avg_latency_ms"]))
    return {"leaderboard": leaderboard}
