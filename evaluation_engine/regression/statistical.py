import math
import numpy as np
from typing import Dict, Any, List, Tuple

class StatisticalAnalyzer:
    """
    Computes statistical significance, confidence intervals,
    and paired bootstrap comparisons for agent evaluations.
    """

    @staticmethod
    def calculate_wilson_score_interval(
        success_count: int,
        total_count: int,
        confidence_level: float = 0.95
    ) -> Dict[str, float]:
        """
        Computes Wilson score interval for binomial proportion (success rate).
        """
        if total_count <= 0:
            return {"point_estimate": 0.0, "ci_lower": 0.0, "ci_upper": 0.0, "margin_of_error": 0.0}

        p = success_count / total_count
        # Standard normal quantile: 1.96 for 95%
        z = 1.96 if confidence_level == 0.95 else 2.576

        denominator = 1.0 + (z**2 / total_count)
        centre_adjusted_probability = p + (z**2 / (2.0 * total_count))
        adjusted_standard_deviation = math.sqrt((p * (1.0 - p) / total_count) + (z**2 / (4.0 * total_count**2)))

        lower = (centre_adjusted_probability - (z * adjusted_standard_deviation)) / denominator
        upper = (centre_adjusted_probability + (z * adjusted_standard_deviation)) / denominator

        ci_lower = max(0.0, round(lower, 4))
        ci_upper = min(1.0, round(upper, 4))

        return {
            "point_estimate": round(p, 4),
            "ci_lower": ci_lower,
            "ci_upper": ci_upper,
            "margin_of_error": round((ci_upper - ci_lower) / 2.0, 4)
        }

    @staticmethod
    def paired_bootstrap_test(
        baseline_scores: List[float],
        candidate_scores: List[float],
        n_bootstraps: int = 2000,
        random_seed: int = 42
    ) -> Dict[str, Any]:
        """
        Performs paired bootstrap resampling to determine if candidate
        significantly outperforms or underperforms baseline.
        """
        if len(baseline_scores) != len(candidate_scores) or len(baseline_scores) == 0:
            return {"error": "Mismatched or empty sample sizes"}

        np.random.seed(random_seed)
        n = len(baseline_scores)
        diffs = np.array(candidate_scores) - np.array(baseline_scores)
        observed_mean_diff = float(np.mean(diffs))

        # Resample differences with replacement
        bootstrap_means = []
        for _ in range(n_bootstraps):
            indices = np.random.randint(0, n, size=n)
            resampled_diff = np.mean(diffs[indices])
            bootstrap_means.append(resampled_diff)

        bootstrap_arr = np.array(bootstrap_means)
        ci_lower = float(np.percentile(bootstrap_arr, 2.5))
        ci_upper = float(np.percentile(bootstrap_arr, 97.5))

        # Approximate two-tailed p-value: proportion of bootstrap samples crossing 0
        if observed_mean_diff > 0:
            p_val = float(np.mean(bootstrap_arr <= 0) * 2.0)
        elif observed_mean_diff < 0:
            p_val = float(np.mean(bootstrap_arr >= 0) * 2.0)
        else:
            p_val = 1.0

        p_val = min(1.0, max(0.0, p_val))
        statistically_significant = bool(p_val < 0.05 and (ci_lower > 0 or ci_upper < 0))

        return {
            "sample_size": n,
            "observed_mean_diff": round(observed_mean_diff, 4),
            "ci_lower_95": round(ci_lower, 4),
            "ci_upper_95": round(ci_upper, 4),
            "p_value": round(p_val, 4),
            "statistically_significant": statistically_significant
        }
