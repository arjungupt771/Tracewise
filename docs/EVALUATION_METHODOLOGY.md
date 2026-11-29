# Tracewise: Evaluation Methodology & Metric Formulation

## 1. Multi-Tiered Evaluation Paradigm
Tracewise rejects single, opaque "composite scores" as the sole measure of agent fitness. Instead, it enforces a tiered, multidimensional evaluation structure:

```
+---------------------------------------------------------------+
|                       Agent Evaluation                        |
+---------------+---------------+---------------+---------------+
|    Quality    |  Performance  |     Cost      |  Reliability  |
|    Metrics    |    Metrics    |    Metrics    |    Metrics    |
+---------------+---------------+---------------+---------------+
| - Task Succ.  | - Latency P50 | - Token Cost  | - Crash Rate  |
| - Tool Acc.   | - Latency P95 | - $/Good Task | - Timeout Rate|
| - Arg Acc.    | - Latency P99 | - Prompt Cost | - Recov. Rate |
| - Adherence   | - TTFT        | - Compl. Cost | - Retry Rate  |
| - Grounding   | - Throughput  | - Drift %     | - Loop Rate   |
+---------------+---------------+---------------+---------------+
```

## 2. Quality Metrics Formulation

### 2.1 Task Success Rate (\(T\))
\[
T = \frac{\sum_{i=1}^{N} \mathbb{I}(\text{Case}_i \text{ passed all mandatory assertions})}{N}
\]
Where \(\mathbb{I}\) is the indicator function and \(N\) is the total number of evaluated test cases.

### 2.2 Tool Selection Accuracy (\(S_{\text{tool}}\))
For each test case with expected tools \(E\) and invoked tools \(A\):
\[
\text{Jaccard}(E, A) = \frac{|E \cap A|}{|E \cup A|}
\]
Tool selection precision and recall:
\[
P_{\text{tool}} = \frac{|E \cap A|}{|A|}, \quad R_{\text{tool}} = \frac{|E \cap A|}{|E|}
\]

### 2.3 Tool Argument Adherence (\(A_{\text{arg}}\))
Evaluates whether invoked tools supplied arguments strictly matching schema constraints and expected reference values:
\[
A_{\text{arg}} = \frac{\sum_{c \in A} \text{MatchScore}(\text{args}_c, \text{expected\_args}_c)}{|A|}
\]

### 2.4 Instruction Adherence (\(I\))
Deterministic regex & rule checking of required phrases, prohibited terms, output formatting constraints (e.g. JSON schema, word bounds).

### 2.5 Faithfulness & Groundedness (\(F\))
Measures the fraction of claims made in the agent's final response that are directly substantiated by tool outputs or provided context:
\[
F = \frac{\text{Substantiated Claims}}{\text{Total Claims}}
\]

### 2.6 Configurable Weighted Quality Score (\(Q\))
\[
Q = w_T T + w_C C + w_U U + w_F F + w_I I
\]
Default baseline weights:
- \(w_T = 0.30\) (Task success)
- \(w_C = 0.25\) (Answer correctness)
- \(w_U = 0.20\) (Tool usage quality)
- \(w_F = 0.15\) (Faithfulness)
- \(w_I = 0.10\) (Instruction adherence)

*Note: All weights are fully configurable by project, and dashboard reporting displays individual metric breakdowns alongside any composite score.*

## 3. Performance & Cost Metrics Formulation

### 3.1 Latency Distribution
- **P50 (Median)**: 50th percentile of case completion durations.
- **P90 / P95 / P99**: Tail latencies capturing outlier delays or rate limit stalls.
- **TTFT (Time To First Token)**: Latency until streaming generation initiates.

### 3.2 Financial Expenditure
Using model catalog pricing \((P_{\text{prompt}}, P_{\text{completion}})\):
\[
\text{Cost} = \sum_{\text{calls}} \left( \text{Tokens}_{\text{in}} \times P_{\text{prompt}} + \text{Tokens}_{\text{out}} \times P_{\text{completion}} \right)
\]
**Cost per Successful Task (CPST)**:
\[
\text{CPST} = \frac{\text{Total Run Cost (USD)}}{\text{Number of Successful Cases}}
\]
This critical metric detects if an agent version improves success slightly while doubling cost.

## 4. Statistical Rigor in Regression Testing

### 4.1 Wilson Score Confidence Intervals
For success rate \(\hat{p}\) on sample size \(n\), the 95% confidence interval is:
\[
w = \frac{1}{1 + \frac{z^2}{n}} \left( \hat{p} + \frac{z^2}{2n} \pm z \sqrt{\frac{\hat{p}(1-\hat{p})}{n} + \frac{z^2}{4n^2}} \right)
\]
Where \(z = 1.96\). Tracewise reports this uncertainty to prevent false celebrations over statistically noisy improvements.

### 4.2 Paired Bootstrap Resampling
To test if Candidate \(B\) is genuinely superior to Baseline \(A\):
1. Take \(B = 10,000\) bootstrap samples of paired differences \((\text{Score}_{B, i} - \text{Score}_{A, i})\).
2. Calculate the empirical \(p\)-value and 95% bootstrap confidence interval.
3. Reject the null hypothesis only if \(p < 0.05\).
