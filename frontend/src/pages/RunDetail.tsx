import React, { useState, useEffect } from 'react';
import { EvaluationRun, TestResult, TraceSpan } from '../types';
import { WaterfallTrace } from '../components/WaterfallTrace';
import {
  ArrowLeft,
  CheckCircle2,
  XCircle,
  Clock,
  Coins,
  Cpu,
  Layers,
  Wrench,
  Search,
  Filter,
  CheckSquare,
  Sparkles,
  AlertOctagon,
  Eye
} from 'lucide-react';
import { fetchRun, fetchRunResults, fetchTraceWaterfall, submitHumanReview } from '../services/api';

interface RunDetailProps {
  runId: string;
  onBack: () => void;
}

export const RunDetail: React.FC<RunDetailProps> = ({ runId, onBack }) => {
  const [run, setRun] = useState<EvaluationRun | null>(null);
  const [results, setResults] = useState<TestResult[]>([]);
  const [selectedResult, setSelectedResult] = useState<TestResult | null>(null);
  const [traceWaterfall, setTraceWaterfall] = useState<any | null>(null);
  const [filterPassed, setFilterPassed] = useState<string>('ALL'); // ALL, PASSED, FAILED
  const [searchTerm, setSearchTerm] = useState('');

  // Human review state
  const [showReviewModal, setShowReviewModal] = useState(false);
  const [reviewVerdict, setReviewVerdict] = useState('APPROVED');
  const [reviewNotes, setReviewNotes] = useState('');
  const [overrideScore, setOverrideScore] = useState<number | undefined>(undefined);

  useEffect(() => {
    loadRunData();
  }, [runId]);

  useEffect(() => {
    if (selectedResult?.trace_id) {
      loadTrace(selectedResult.trace_id);
    } else {
      setTraceWaterfall(null);
    }
  }, [selectedResult]);

  const loadRunData = async () => {
    try {
      const r = await fetchRun(runId);
      setRun(r);
      const res = await fetchRunResults(runId);
      setResults(res);
      if (res.length > 0) setSelectedResult(res[0]);
    } catch (err: any) {
      console.error(err);
    }
  };

  const loadTrace = async (traceId: string) => {
    try {
      const w = await fetchTraceWaterfall(traceId);
      setTraceWaterfall(w);
    } catch (err) {
      setTraceWaterfall(null);
    }
  };

  const handleReviewSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedResult) return;
    try {
      await submitHumanReview(selectedResult.id, reviewVerdict, reviewNotes, overrideScore);
      setShowReviewModal(false);
      loadRunData();
    } catch (err: any) {
      alert(err.message);
    }
  };

  const filteredResults = results.filter((r) => {
    const matchesFilter =
      filterPassed === 'ALL' ||
      (filterPassed === 'PASSED' && r.passed) ||
      (filterPassed === 'FAILED' && !r.passed);

    const matchesSearch =
      (r.external_id || '').toLowerCase().includes(searchTerm.toLowerCase()) ||
      (r.category || '').toLowerCase().includes(searchTerm.toLowerCase()) ||
      (r.failure_category || '').toLowerCase().includes(searchTerm.toLowerCase());

    return matchesFilter && matchesSearch;
  });

  const m = run?.summary_metrics || {};

  return (
    <div className="space-y-6">
      {/* Top Header */}
      <div className="flex items-center justify-between">
        <button
          onClick={onBack}
          className="flex items-center gap-2 text-xs font-semibold text-slate-400 hover:text-white transition"
        >
          <ArrowLeft className="w-4 h-4" /> Back to Evaluations
        </button>

        <div className="flex items-center gap-3">
          <span
            className={`px-2.5 py-1 rounded text-xs font-bold uppercase ${
              run?.status === 'COMPLETED'
                ? 'bg-emerald-500/10 text-emerald-400 border border-emerald-500/30'
                : run?.status === 'PARTIAL'
                ? 'bg-amber-500/10 text-amber-400 border border-amber-500/30'
                : 'bg-rose-500/10 text-rose-400 border border-rose-500/30'
            }`}
          >
            {run?.status}
          </span>
        </div>
      </div>

      {/* Summary Header Card */}
      <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 space-y-4">
        <div>
          <span className="text-[10px] font-mono uppercase tracking-wider text-slate-500">
            Run ID: {run?.id}
          </span>
          <h2 className="text-xl font-bold text-white tracking-tight">{run?.name}</h2>
        </div>

        <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-6 gap-3 pt-3 border-t border-slate-800/80 text-xs">
          <div>
            <span className="text-slate-400 block text-[11px]">Success Rate</span>
            <span className="text-base font-bold text-emerald-400 font-mono">
              {m.success_rate != null ? (m.success_rate * 100).toFixed(1) : '-'}%
            </span>
          </div>

          <div>
            <span className="text-slate-400 block text-[11px]">Cases (Pass / Fail)</span>
            <span className="text-base font-bold text-white font-mono">
              {m.passed_cases ?? 0} / {m.failed_cases ?? 0}
            </span>
          </div>

          <div>
            <span className="text-slate-400 block text-[11px]">Median Latency</span>
            <span className="text-base font-bold text-cyan-400 font-mono">
              {m.latency?.median_ms ? `${m.latency.median_ms} ms` : '-'}
            </span>
          </div>

          <div>
            <span className="text-slate-400 block text-[11px]">P95 Latency</span>
            <span className="text-base font-bold text-purple-400 font-mono">
              {m.latency?.p95_ms ? `${m.latency.p95_ms} ms` : '-'}
            </span>
          </div>

          <div>
            <span className="text-slate-400 block text-[11px]">Total Cost</span>
            <span className="text-base font-bold text-emerald-300 font-mono">
              ${m.total_cost_usd?.toFixed(4) || '0.0000'}
            </span>
          </div>

          <div>
            <span className="text-slate-400 block text-[11px]">Cost / Good Task</span>
            <span className="text-base font-bold text-amber-400 font-mono">
              ${m.cost_per_successful_task_usd?.toFixed(4) || '0.0000'}
            </span>
          </div>
        </div>
      </div>

      {/* Split Case Explorer */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Left: Test Case Table */}
        <div className="lg:col-span-5 space-y-3">
          <div className="flex items-center gap-2">
            <div className="relative flex-1">
              <Search className="w-3.5 h-3.5 absolute left-3 top-2.5 text-slate-500" />
              <input
                type="text"
                placeholder="Filter test cases..."
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                className="w-full bg-slate-900 border border-slate-800 rounded-lg pl-8 pr-3 py-1.5 text-xs text-slate-200 focus:outline-none focus:border-emerald-500"
              />
            </div>

            <select
              value={filterPassed}
              onChange={(e) => setFilterPassed(e.target.value)}
              className="bg-slate-900 border border-slate-800 rounded-lg px-2.5 py-1.5 text-xs text-slate-300 focus:outline-none focus:border-emerald-500"
            >
              <option value="ALL">All Outcomes</option>
              <option value="PASSED">Passed Only</option>
              <option value="FAILED">Failed Only</option>
            </select>
          </div>

          <div className="bg-slate-900 border border-slate-800 rounded-xl overflow-hidden max-h-[640px] overflow-y-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-950/80 text-slate-400 uppercase tracking-wider font-semibold border-b border-slate-800 sticky top-0">
                <tr>
                  <th className="py-2.5 px-3">Verdict</th>
                  <th className="py-2.5 px-3">Case ID</th>
                  <th className="py-2.5 px-3">Category</th>
                  <th className="py-2.5 px-3 text-right">Latency</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60 font-mono text-slate-300">
                {filteredResults.map((r) => (
                  <tr
                    key={r.id}
                    onClick={() => setSelectedResult(r)}
                    className={`hover:bg-slate-800/50 cursor-pointer transition ${
                      selectedResult?.id === r.id ? 'bg-slate-800/70 border-l-2 border-emerald-500' : ''
                    }`}
                  >
                    <td className="py-2.5 px-3">
                      {r.passed ? (
                        <CheckCircle2 className="w-4 h-4 text-emerald-400" />
                      ) : (
                        <XCircle className="w-4 h-4 text-rose-400" />
                      )}
                    </td>
                    <td className="py-2.5 px-3 font-bold text-white whitespace-nowrap">
                      {r.external_id || r.test_case_id}
                    </td>
                    <td className="py-2.5 px-3 font-sans text-slate-400 text-[11px]">
                      {r.category || '-'}
                    </td>
                    <td className="py-2.5 px-3 text-right text-slate-400">
                      {r.latency_ms.toFixed(0)} ms
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        {/* Right: Detailed Case Inspector & Trace Waterfall */}
        <div className="lg:col-span-7 bg-slate-900 border border-slate-800 rounded-xl p-5 space-y-5">
          {selectedResult ? (
            <div className="space-y-5">
              {/* Case Header */}
              <div className="flex items-center justify-between pb-3 border-b border-slate-800">
                <div>
                  <div className="flex items-center gap-2">
                    <h3 className="text-base font-bold text-white font-mono">
                      {selectedResult.external_id || selectedResult.test_case_id}
                    </h3>
                    <span
                      className={`px-2 py-0.5 rounded text-[10px] font-bold uppercase ${
                        selectedResult.passed
                          ? 'bg-emerald-500/10 text-emerald-400 border border-emerald-500/30'
                          : 'bg-rose-500/10 text-rose-400 border border-rose-500/30'
                      }`}
                    >
                      {selectedResult.passed ? 'PASSED' : 'FAILED'}
                    </span>
                    {selectedResult.failure_category && (
                      <span className="px-2 py-0.5 rounded text-[10px] font-bold uppercase bg-amber-500/10 text-amber-400 border border-amber-500/30">
                        {selectedResult.failure_category}
                      </span>
                    )}
                  </div>
                  <p className="text-xs text-slate-400 mt-1 font-sans">
                    Category: <span className="text-slate-300 font-semibold">{selectedResult.category}</span> | Score:{' '}
                    <span className="text-emerald-400 font-bold font-mono">
                      {(selectedResult.overall_score * 100).toFixed(1)}/100
                    </span>
                  </p>
                </div>

                <button
                  onClick={() => setShowReviewModal(true)}
                  className="px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-200 text-xs font-semibold flex items-center gap-1.5 transition"
                >
                  <CheckSquare className="w-3.5 h-3.5" />
                  {selectedResult.human_reviewed ? `Reviewed (${selectedResult.human_verdict})` : 'Human Review'}
                </button>
              </div>

              {/* Execution Diagnostics Cards */}
              <div className="grid grid-cols-3 gap-3 text-xs font-mono">
                <div className="p-2.5 bg-slate-950/60 rounded-lg border border-slate-800">
                  <span className="text-slate-500 text-[10px] block uppercase">Latency</span>
                  <span className="text-white font-bold">{selectedResult.latency_ms.toFixed(1)} ms</span>
                </div>
                <div className="p-2.5 bg-slate-950/60 rounded-lg border border-slate-800">
                  <span className="text-slate-500 text-[10px] block uppercase">Cost</span>
                  <span className="text-emerald-400 font-bold">${selectedResult.cost_usd.toFixed(5)}</span>
                </div>
                <div className="p-2.5 bg-slate-950/60 rounded-lg border border-slate-800">
                  <span className="text-slate-500 text-[10px] block uppercase">Tools Called</span>
                  <span className="text-amber-400 font-bold">{selectedResult.tool_calls.length}</span>
                </div>
              </div>

              {/* Actual Response */}
              <div>
                <label className="text-xs font-semibold text-slate-400 block mb-1">
                  Agent Final Output
                </label>
                <div className="p-3 bg-slate-950 rounded-lg border border-slate-800 font-sans text-xs text-slate-200 leading-relaxed whitespace-pre-wrap">
                  {selectedResult.execution_output?.final_response || 'No response recorded.'}
                </div>
              </div>

              {/* Tool Calls Inspector */}
              {selectedResult.tool_calls.length > 0 && (
                <div>
                  <label className="text-xs font-semibold text-slate-400 block mb-1">
                    Invoked Tool Calls ({selectedResult.tool_calls.length})
                  </label>
                  <div className="space-y-2">
                    {selectedResult.tool_calls.map((tc, idx) => (
                      <div
                        key={idx}
                        className="p-3 bg-slate-950 rounded-lg border border-slate-800 text-xs font-mono space-y-1.5"
                      >
                        <div className="flex items-center justify-between">
                          <span className="text-emerald-400 font-bold flex items-center gap-1.5">
                            <Wrench className="w-3.5 h-3.5 text-amber-400" />
                            {tc.tool_name}
                          </span>
                          <span className="text-slate-400 text-[11px]">{tc.duration_ms} ms</span>
                        </div>
                        <div className="text-slate-400 text-[11px]">
                          Args: <span className="text-slate-200">{JSON.stringify(tc.arguments)}</span>
                        </div>
                        <div className="text-slate-400 text-[11px]">
                          Output: <span className="text-slate-300">{JSON.stringify(tc.output)}</span>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Hierarchical Execution Waterfall Trace */}
              <div>
                <label className="text-xs font-semibold text-slate-400 block mb-1">
                  OpenTelemetry Execution Trace Flamegraph
                </label>
                {traceWaterfall?.root_spans ? (
                  <WaterfallTrace
                    rootSpans={traceWaterfall.root_spans}
                    totalDurationMs={traceWaterfall.duration_ms || selectedResult.latency_ms}
                  />
                ) : (
                  <div className="p-4 bg-slate-950 rounded-lg border border-slate-800 text-slate-500 text-xs text-center">
                    No waterfall spans available for this test case.
                  </div>
                )}
              </div>
            </div>
          ) : (
            <div className="py-20 text-center text-slate-500 text-xs">
              Select a test case on the left to inspect its execution trace and tool telemetry.
            </div>
          )}
        </div>
      </div>

      {/* Human Review Modal */}
      {showReviewModal && selectedResult && (
        <div className="fixed inset-0 bg-slate-950/80 backdrop-blur-sm flex items-center justify-center p-4 z-50">
          <div className="bg-slate-900 border border-slate-800 rounded-2xl w-full max-w-md p-6 space-y-4 shadow-xl">
            <h3 className="text-lg font-bold text-white">Submit Human Review</h3>
            <p className="text-xs text-slate-400">
              Calibrate evaluation scores and annotate edge case behavior.
            </p>
            <form onSubmit={handleReviewSubmit} className="space-y-4 text-xs">
              <div>
                <label className="block text-slate-400 mb-1 font-medium">Verdict</label>
                <select
                  value={reviewVerdict}
                  onChange={(e) => setReviewVerdict(e.target.value)}
                  className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-slate-200 focus:outline-none focus:border-emerald-500"
                >
                  <option value="APPROVED">APPROVED (Confirm Automated Score)</option>
                  <option value="OVERRIDDEN">OVERRIDDEN (Modify Score)</option>
                  <option value="REJECTED">REJECTED (Mark as Evaluator Error)</option>
                </select>
              </div>

              <div>
                <label className="block text-slate-400 mb-1 font-medium">Override Score (0.0 - 1.0)</label>
                <input
                  type="number"
                  step="0.05"
                  min="0"
                  max="1"
                  value={overrideScore ?? selectedResult.overall_score}
                  onChange={(e) => setOverrideScore(parseFloat(e.target.value))}
                  className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-slate-200 focus:outline-none focus:border-emerald-500"
                />
              </div>

              <div>
                <label className="block text-slate-400 mb-1 font-medium">Reviewer Justification</label>
                <textarea
                  value={reviewNotes}
                  onChange={(e) => setReviewNotes(e.target.value)}
                  placeholder="Explain reason for approval or score adjustment..."
                  className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-slate-200 focus:outline-none focus:border-emerald-500 h-20 resize-none font-sans"
                />
              </div>

              <div className="flex justify-end gap-3 pt-2">
                <button
                  type="button"
                  onClick={() => setShowReviewModal(false)}
                  className="px-4 py-2 rounded-lg bg-slate-800 text-slate-300 hover:bg-slate-700 font-medium"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-4 py-2 rounded-lg bg-emerald-500 text-slate-950 font-semibold hover:bg-emerald-400"
                >
                  Save Review
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
