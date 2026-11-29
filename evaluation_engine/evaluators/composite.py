from typing import Dict, Any, List
from evaluation_engine.evaluators.base import EvaluatorScore

class CompositeQualityEvaluator:
    """
    Computes weighted composite quality score across evaluated metrics:
    Q = w_T * T + w_C * C + w_U * U + w_F * F + w_I * I

    Default weights:
    - T (Task Success): 0.30
    - C (Correctness): 0.25
    - U (Tool Usage): 0.20
    - F (Faithfulness): 0.15
    - I (Instruction Adherence): 0.10
    """

    def __init__(self, weights: Dict[str, float] = None):
        self.weights = weights or {
            "task_completion": 0.30,
            "llm_judge_correctness": 0.25,
            "tool_selection": 0.20,
            "llm_judge_faithfulness": 0.15,
            "instruction_adherence": 0.10
        }

    def compute(self, scores: Dict[str, EvaluatorScore]) -> EvaluatorScore:
        total_weight = 0.0
        weighted_sum = 0.0
        evidence: List[str] = []

        for metric_name, weight in self.weights.items():
            if metric_name in scores:
                s = scores[metric_name].score
                weighted_sum += s * weight
                total_weight += weight
                evidence.append(f"{metric_name}: score={s:.2f} (weight={weight:.2f})")

        normalized_score = (weighted_sum / total_weight) if total_weight > 0 else 0.0
        passed = (normalized_score >= 0.70)

        return EvaluatorScore(
            evaluator_name="composite_quality",
            evaluator_type="COMPOSITE",
            score=round(normalized_score, 3),
            passed=passed,
            reason=f"Composite quality score: {normalized_score * 100:.1f}/100 across {len(evidence)} metrics.",
            evidence=evidence,
            details={"weights": self.weights, "raw_scores": {k: v.score for k, v in scores.items()}}
        )
