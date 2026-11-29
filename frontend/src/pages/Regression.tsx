import React, { useState } from 'react';
import { EvaluationRun } from '../types';
import {
  GitCompare,
  TrendingDown,
  TrendingUp,
  AlertTriangle,
  CheckCircle,
  XCircle,
  ShieldAlert,
  ArrowRight,
  SlidersHorizontal
} from 'lucide-react';
import { compareRegression } from '../services/api';

interface RegressionProps {
  runs: EvaluationRun[];
}

export const Regression: React.FC<RegressionProps> = ({ runs }) => {
  const [baselineId, setBaselineId] = useState<string>(runs[0]?.id || '');
  const [candidateId, setCandidateId] = useState<string>(runs[1]?.id || runs[0]?.id || '');
  const [maxDrop, setMaxDrop] = useState<number>(0.0);
  const [maxLatencyIncrease, setMaxLatencyIncrease] = useState<number>(20.0);
  const [report, setReport] = useState<any | null>(null);
  const [isLoading, setIsLoading] = useState(false);

  const handleCompare = async () => {
    if (!baselineId || !candidateId) return;
    try {
      setIsLoading(true);
      const res = await compareRegression({
        baseline_run_id: baselineId,
        candidate_run_id: candidateId,
        max_success_rate_drop: maxDrop,
        max_latency_increase_percent: maxLatencyIncrease,
        allow_new_failures: false
      });
      setReport(res);
      setIsLoading(false);
    } catch (err: any) {
      setIsLoading(false);
      alert(err.message);
    }
  };

  const deltas = report?.summary_deltas || {};
  const stats = report?.statistical_significance || {};
  const wilson = report?.wilson_intervals || {};

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-xl font-bold text-white tracking-tight">Regression Testing & Quality Gates</h2>
          <p className="text-xs text-slate-400 mt-1">
            Detect quality degradation, newly introduced failures, and latency regressions between baseline and candidate agent versions.
          </p>
        </div>
      </div>

      {/* Selectors Card */}
      <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 space-y-4">
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label className="text-xs font-semibold text-slate-400 block mb-1">
              Baseline Run (Reference Model/Prompt)
            </label>
            <select
              value={baselineId}
              onChange={(e) => setBaselineId(e.target.value)}
              className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-xs text-slate-200 focus:outline-none focus:border-emerald-500 font-mono"
            >
              <option value="">Select Baseline Run...</option>
              {runs.map((r) => (
                <option key={r.id} value={r.id}>
                  {r.name} ({r.summary_metrics?.success_rate ? `${(r.summary_metrics.success_rate * 100).toFixed(1)}%` : r.status})
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="text-xs font-semibold text-slate-400 block mb-1">
              Candidate Run (New Model/Prompt Under Test)
            </label>
            <select
              value={candidateId}
              onChange={(e) => setCandidateId(e.target.value)}
              className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-xs text-slate-200 focus:outline-none focus:border-emerald-500 font-mono"
            >
              <option value="">Select Candidate Run...</option>
              {runs.map((r) => (
                <option key={r.id} value={r.id}>
                  {r.name} ({r.summary_metrics?.success_rate ? `${(r.summary_metrics.success_rate * 100).toFixed(1)}%` : r.status})
                </option>
              ))}
            </select>
          </div>
        </div>

        {/* Quality Gate Thresholds */}
        <div className="pt-3 border-t border-slate-800 flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-4 text-xs">
            <span className="text-slate-400 font-semibold flex items-center gap-1.5">
              <SlidersHorizontal className="w-3.5 h-3.5" /> Quality Gate Policies:
            </span>
            <div className="flex items-center gap-1.5 text-slate-300">
              <span>Max allowed SR drop:</span>
              <input
                type="number"
                step="0.01"
                min="0"
                value={maxDrop}
                onChange={(e) => setMaxDrop(parseFloat(e.target.value) || 0)}
                className="w-16 bg-slate-950 border border-slate-700 rounded px-2 py-0.5 text-xs text-center font-mono"
              />
            </div>
            <div className="flex items-center gap-1.5 text-slate-300">
              <span>Max latency increase:</span>
              <input
                type="number"
                min="0"
                value={maxLatencyIncrease}
                onChange={(e) => setMaxLatencyIncrease(parseFloat(e.target.value) || 20)}
                className="w-16 bg-slate-950 border border-slate-700 rounded px-2 py-0.5 text-xs text-center font-mono"
              />
              <span>%</span>
            </div>
          </div>

          <button
            onClick={handleCompare}
            disabled={isLoading || !baselineId || !candidateId}
            className="flex items-center gap-2 px-5 py-2 text-xs font-semibold rounded-lg bg-emerald-500 text-slate-950 hover:bg-emerald-400 disabled:opacity-50 transition"
          >
            <GitCompare className="w-3.5 h-3.5" />
            {isLoading ? 'Computing Diff...' : 'Execute Regression Analysis'}
          </button>
        </div>
      </div>

      {/* Regression Results View */}
      {report && (
        <div className="space-y-6">
          {/* Quality Gate Verdict Banner */}
          <div
            className={`p-5 rounded-xl border flex items-center justify-between ${
              report.quality_gate_passed
                ? 'bg-emerald-500/10 border-emerald-500/30 text-emerald-300'
                : 'bg-rose-500/10 border-rose-500/30 text-rose-300'
            }`}
          >
            <div className="flex items-center gap-3">
              {report.quality_gate_passed ? (
                <CheckCircle className="w-6 h-6 text-emerald-400" />
              ) : (
                <ShieldAlert className="w-6 h-6 text-rose-400" />
              )}
              <div>
                <h3 className="font-bold text-base">
                  CI Quality Gate: {report.verdict}
                </h3>
                <p className="text-xs text-slate-400 mt-0.5">
                  {report.reasons?.[0] || 'Evaluated against regression policies.'}
                </p>
              </div>
            </div>
            <span
              className={`px-3 py-1 rounded-full text-xs font-bold uppercase tracking-wider ${
                report.quality_gate_passed
                  ? 'bg-emerald-500 text-slate-950'
                  : 'bg-rose-500 text-white'
              }`}
            >
              {report.quality_gate_passed ? 'PASS' : 'FAIL'}
            </span>
          </div>

          {/* Metric Comparison Cards */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div className="bg-slate-900 border border-slate-800 rounded-xl p-4">
              <span className="text-[11px] font-semibold uppercase text-slate-400 block mb-1">
                Task Success Rate Delta
              </span>
              <div className="flex items-baseline gap-2">
                <span className="text-2xl font-bold font-mono text-white">
                  {(deltas.success_rate_delta * 100).toFixed(1)}%
                </span>
                <span
                  className={`text-xs font-semibold px-1.5 py-0.5 rounded ${
                    deltas.success_rate_delta >= 0
                      ? 'bg-emerald-500/10 text-emerald-400'
                      : 'bg-rose-500/10 text-rose-400'
                  }`}
                >
                  {deltas.success_rate_delta >= 0 ? '+' : ''}
                  {(deltas.success_rate_delta * 100).toFixed(1)} pp
                </span>
              </div>
              <p className="text-xs text-slate-500 mt-1 font-mono">
                {(deltas.success_rate_baseline * 100).toFixed(1)}% →{' '}
                {(deltas.success_rate_candidate * 100).toFixed(1)}%
              </p>
            </div>

            <div className="bg-slate-900 border border-slate-800 rounded-xl p-4">
              <span className="text-[11px] font-semibold uppercase text-slate-400 block mb-1">
                Average Latency Delta
              </span>
              <div className="flex items-baseline gap-2">
                <span className="text-2xl font-bold font-mono text-white">
                  {deltas.latency_pct_change > 0 ? '+' : ''}
                  {deltas.latency_pct_change}%
                </span>
                <span
                  className={`text-xs font-semibold px-1.5 py-0.5 rounded ${
                    deltas.latency_pct_change <= 0
                      ? 'bg-emerald-500/10 text-emerald-400'
                      : 'bg-rose-500/10 text-rose-400'
                  }`}
                >
                  {deltas.latency_pct_change <= 0 ? 'Faster' : 'Slower'}
                </span>
              </div>
              <p className="text-xs text-slate-500 mt-1 font-mono">
                {deltas.mean_latency_ms_baseline?.toFixed(0)} ms →{' '}
                {deltas.mean_latency_ms_candidate?.toFixed(0)} ms
              </p>
            </div>

            <div className="bg-slate-900 border border-slate-800 rounded-xl p-4">
              <span className="text-[11px] font-semibold uppercase text-slate-400 block mb-1">
                Expenditure Delta
              </span>
              <div className="flex items-baseline gap-2">
                <span className="text-2xl font-bold font-mono text-white">
                  {deltas.cost_pct_change > 0 ? '+' : ''}
                  {deltas.cost_pct_change}%
                </span>
                <span
                  className={`text-xs font-semibold px-1.5 py-0.5 rounded ${
                    deltas.cost_pct_change <= 0
                      ? 'bg-emerald-500/10 text-emerald-400'
                      : 'bg-amber-500/10 text-amber-400'
                  }`}
                >
                  {deltas.cost_pct_change <= 0 ? 'Cheaper' : 'More Expensive'}
                </span>
              </div>
              <p className="text-xs text-slate-500 mt-1 font-mono">
                ${deltas.cost_usd_baseline?.toFixed(4)} → ${deltas.cost_usd_candidate?.toFixed(4)}
              </p>
            </div>
          </div>

          {/* Statistical Significance & Confidence Intervals */}
          <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 space-y-3">
            <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-400">
              Statistical Significance & Wilson 95% Confidence Intervals
            </h4>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-xs font-mono">
              <div className="p-3 bg-slate-950 rounded-lg border border-slate-800 space-y-1">
                <span className="text-slate-400 block font-sans">Paired Bootstrap Significance</span>
                <div>
                  p-value:{' '}
                  <span className={`font-bold ${stats.p_value < 0.05 ? 'text-emerald-400' : 'text-slate-300'}`}>
                    {stats.p_value}
                  </span>{' '}
                  ({stats.statistically_significant ? 'Statistically Significant' : 'Not Significant'})
                </div>
                <div className="text-slate-500 text-[11px]">
                  95% Resampling CI: [{stats.ci_lower_95}, {stats.ci_upper_95}]
                </div>
              </div>

              <div className="p-3 bg-slate-950 rounded-lg border border-slate-800 space-y-1">
                <span className="text-slate-400 block font-sans">Wilson Binomial Score Interval</span>
                <div>
                  Baseline CI: [{wilson.baseline?.ci_lower}, {wilson.baseline?.ci_upper}]
                </div>
                <div>
                  Candidate CI: [{wilson.candidate?.ci_lower}, {wilson.candidate?.ci_upper}]
                </div>
              </div>
            </div>
          </div>

          {/* Newly Failed Cases (Critical Regressions) */}
          {report.newly_failed_cases?.length > 0 && (
            <div className="bg-slate-900 border border-rose-500/30 rounded-xl p-5 space-y-3">
              <div className="flex items-center gap-2 text-rose-400">
                <AlertTriangle className="w-4 h-4" />
                <h4 className="font-bold text-sm">
                  Newly Introduced Failures ({report.newly_failed_cases.length} cases)
                </h4>
              </div>
              <p className="text-xs text-slate-400">
                These test cases passed in the baseline version but failed in the candidate version!
              </p>
              <div className="flex flex-wrap gap-2">
                {report.newly_failed_cases.map((cid: string) => (
                  <span
                    key={cid}
                    className="px-2.5 py-1 rounded bg-rose-500/10 border border-rose-500/30 font-mono text-rose-300 text-xs"
                  >
                    {cid}
                  </span>
                ))}
              </div>
            </div>
          )}

          {/* Fixed Cases Table */}
          {report.fixed_cases?.length > 0 && (
            <div className="bg-slate-900 border border-emerald-500/30 rounded-xl p-5 space-y-3">
              <div className="flex items-center gap-2 text-emerald-400">
                <CheckCircle className="w-4 h-4" />
                <h4 className="font-bold text-sm">Fixed Cases ({report.fixed_cases.length} cases)</h4>
              </div>
              <p className="text-xs text-slate-400">
                These test cases failed in baseline but were successfully resolved by the candidate.
              </p>
              <div className="flex flex-wrap gap-2">
                {report.fixed_cases.map((cid: string) => (
                  <span
                    key={cid}
                    className="px-2.5 py-1 rounded bg-emerald-500/10 border border-emerald-500/30 font-mono text-emerald-300 text-xs"
                  >
                    {cid}
                  </span>
                ))}
              </div>
            </div>
          )}

          {/* Case Differential Matrix */}
          <div className="bg-slate-900 border border-slate-800 rounded-xl overflow-hidden">
            <div className="p-4 border-b border-slate-800">
              <h4 className="font-semibold text-xs text-white uppercase tracking-wider">
                Full Paired Test Case Differential Matrix ({report.case_diffs?.length || 0} cases)
              </h4>
            </div>
            <div className="max-h-96 overflow-y-auto">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-950/80 text-slate-400 uppercase tracking-wider font-semibold border-b border-slate-800 sticky top-0">
                  <tr>
                    <th className="py-2.5 px-4">Case ID</th>
                    <th className="py-2.5 px-4">Status</th>
                    <th className="py-2.5 px-4">Baseline Score</th>
                    <th className="py-2.5 px-4">Candidate Score</th>
                    <th className="py-2.5 px-4">Latency Delta</th>
                    <th className="py-2.5 px-4">Failure Category</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/60 font-mono text-slate-300">
                  {report.case_diffs?.map((diff: any) => (
                    <tr key={diff.case_id} className="hover:bg-slate-800/40">
                      <td className="py-2.5 px-4 font-bold text-white">{diff.case_id}</td>
                      <td className="py-2.5 px-4">
                        <span
                          className={`px-2 py-0.5 rounded text-[10px] font-bold uppercase ${
                            diff.status === 'REGRESSION'
                              ? 'bg-rose-500/10 text-rose-400 border border-rose-500/30'
                              : diff.status === 'IMPROVEMENT'
                              ? 'bg-emerald-500/10 text-emerald-400 border border-emerald-500/30'
                              : diff.status === 'UNCHANGED_PASS'
                              ? 'bg-slate-800 text-slate-300'
                              : 'bg-amber-500/10 text-amber-400'
                          }`}
                        >
                          {diff.status}
                        </span>
                      </td>
                      <td className="py-2.5 px-4">{diff.baseline_score.toFixed(2)}</td>
                      <td className="py-2.5 px-4 font-bold text-white">{diff.candidate_score.toFixed(2)}</td>
                      <td className="py-2.5 px-4">
                        {diff.latency_delta_ms > 0 ? '+' : ''}
                        {diff.latency_delta_ms} ms
                      </td>
                      <td className="py-2.5 px-4 font-sans text-slate-400">
                        {diff.candidate_failure_category || '-'}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
