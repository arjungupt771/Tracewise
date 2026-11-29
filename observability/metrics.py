from typing import List, Dict, Any
import numpy as np

class PerformanceMetricsCalculator:
    """
    Computes rigorous latency distributions and throughput metrics
    for evaluation runs.
    """

    @classmethod
    def calculate_latency_metrics(cls, latencies_ms: List[float]) -> Dict[str, float]:
        if not latencies_ms:
            return {
                "mean_ms": 0.0,
                "median_ms": 0.0,
                "p50_ms": 0.0,
                "p90_ms": 0.0,
                "p95_ms": 0.0,
                "p99_ms": 0.0,
                "min_ms": 0.0,
                "max_ms": 0.0
            }

        arr = np.array(latencies_ms)
        return {
            "mean_ms": round(float(np.mean(arr)), 2),
            "median_ms": round(float(np.median(arr)), 2),
            "p50_ms": round(float(np.percentile(arr, 50)), 2),
            "p90_ms": round(float(np.percentile(arr, 90)), 2),
            "p95_ms": round(float(np.percentile(arr, 95)), 2),
            "p99_ms": round(float(np.percentile(arr, 99)), 2),
            "min_ms": round(float(np.min(arr)), 2),
            "max_ms": round(float(np.max(arr)), 2)
        }

    @classmethod
    def calculate_run_summary(
        cls,
        total_cases: int,
        passed_cases: int,
        failed_cases: int,
        latencies_ms: List[float],
        costs_usd: List[float],
        tokens: Dict[str, int],
        duration_sec: float
    ) -> Dict[str, Any]:
        success_rate = (passed_cases / total_cases) if total_cases > 0 else 0.0
        throughput = (total_cases / duration_sec) if duration_sec > 0 else 0.0
        total_cost = sum(costs_usd)
        cpst = (total_cost / passed_cases) if passed_cases > 0 else total_cost

        return {
            "total_cases": total_cases,
            "passed_cases": passed_cases,
            "failed_cases": failed_cases,
            "success_rate": round(success_rate, 4),
            "throughput_cases_per_sec": round(throughput, 2),
            "total_cost_usd": round(total_cost, 4),
            "cost_per_successful_task_usd": round(cpst, 4),
            "total_tokens": tokens,
            "latency": cls.calculate_latency_metrics(latencies_ms)
        }
