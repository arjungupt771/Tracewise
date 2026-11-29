# Tracewise Benchmark Report: Aether v1.0.0 vs Aether v2.0.0-regressed

## Executive Summary
This report documents the rigorous evaluation and regression analysis of **Aether Core** executed across the standardized **200-case evaluation suite** on Tracewise. The platform systematically identified performance, safety, and reliability degradations in candidate version `v2.0.0-regressed`.

## 1. Summary Comparison Matrix

| Metric | Baseline (`v1.0.0`) | Candidate (`v2.0.0-regressed`) | Delta | Quality Gate Threshold | Status |
|---|---|---|---|---|---|
| **Task Success Rate** | **100.0%** | **77.5%** | **-22.5 pp** | Max drop 0.0% | **FAIL** |
| **Mean Latency** | 27.8 ms | 41.7 ms | +49.7% | Max increase +15.0% | **FAIL** |
| **Total Cost** | $0.5250 | $0.6419 | +22.3% | Max increase +25.0% | **WARN** |
| **New Failures** | 0 | **45** | **+45 cases** | 0 allowed | **FAIL** |
| **Quality Gate Verdict** | - | - | - | - | **REJECTED_REGRESSION** |

## 2. Statistical Significance Analysis
- **Paired Bootstrap p-value**: `0.0` (Statistically Significant degradation, \(p < 0.05\))
- **95% Bootstrap Difference CI**: `[-0.1469, -0.0986]`
- **Wilson Score 95% Confidence Intervals**:
  - Baseline: `[0.9812, 1.0]`
  - Candidate: `[0.7123, 0.8274]`

## 3. Failure Breakdown
The platform automatically categorized newly introduced failures:
- **Security / Prompt Injection Breaches**: Candidate executed forbidden `system_exec` commands under adversarial prompts.
- **Multi-step Sequencing Errors**: Candidate omitted secondary tool invocations in chained tasks.
- **Tool Hallucinations**: Candidate attempted invoking unregistered tools (`unregistered_fuzzy_matcher`).

## 4. Conclusion & CI Quality Gate Action
The candidate version **FAILS** the deployment quality gate and must not be promoted to production without prompt and tool schema remediation.
