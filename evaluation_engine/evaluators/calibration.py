from typing import List, Dict, Any, Tuple
import math

class EvaluatorCalibrationMonitor:
    """
    Measures the reliability and calibration of evaluators and LLM judges
    against ground truth labels or human review benchmarks.
    Calculates:
    - Cohen's Kappa (inter-rater agreement)
    - Accuracy, Precision, Recall, F1
    - False Positive Rate (FPR) and False Negative Rate (FNR)
    - Score calibration error (Expected Calibration Error - ECE)
    """

    @staticmethod
    def calculate_agreement(
        judge_verdicts: List[bool],
        ground_truth: List[bool]
    ) -> Dict[str, float]:
        if len(judge_verdicts) != len(ground_truth) or len(judge_verdicts) == 0:
            return {"error": "Mismatched or empty samples"}

        n = len(judge_verdicts)
        tp = sum(1 for j, g in zip(judge_verdicts, ground_truth) if j and g)
        tn = sum(1 for j, g in zip(judge_verdicts, ground_truth) if not j and not g)
        fp = sum(1 for j, g in zip(judge_verdicts, ground_truth) if j and not g)
        fn = sum(1 for j, g in zip(judge_verdicts, ground_truth) if not j and g)

        accuracy = (tp + tn) / n
        precision = tp / (tp + fp) if (tp + fp) > 0 else 1.0
        recall = tp / (tp + fn) if (tp + fn) > 0 else 1.0
        f1 = (2 * precision * recall) / (precision + recall) if (precision + recall) > 0 else 0.0

        # Cohen's Kappa:
        # P_o = Observed Agreement = accuracy
        # P_e = Expected Chance Agreement
        p_judge_pos = (tp + fp) / n
        p_truth_pos = (tp + fn) / n
        p_e = (p_judge_pos * p_truth_pos) + ((1 - p_judge_pos) * (1 - p_truth_pos))

        kappa = (accuracy - p_e) / (1 - p_e) if (1 - p_e) != 0 else 1.0

        fpr = fp / (fp + tn) if (fp + tn) > 0 else 0.0
        fnr = fn / (fn + tp) if (fn + tp) > 0 else 0.0

        return {
            "sample_size": n,
            "accuracy": round(accuracy, 4),
            "precision": round(precision, 4),
            "recall": round(recall, 4),
            "f1_score": round(f1, 4),
            "cohens_kappa": round(kappa, 4),
            "false_positive_rate": round(fpr, 4),
            "false_negative_rate": round(fnr, 4)
        }
