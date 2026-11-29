import React, { useState } from 'react';
import { EvaluationRun, Agent, Dataset } from '../types';
import { PlayCircle, CheckCircle, Clock, AlertCircle, Plus, ChevronRight, Layers } from 'lucide-react';
import { startEvaluationRun } from '../services/api';

interface EvaluationsProps {
  runs: EvaluationRun[];
  agents: Agent[];
  datasets: Dataset[];
  currentProjectId?: string;
  onSelectRun: (runId: string) => void;
  onRefresh: () => void;
}

export const Evaluations: React.FC<EvaluationsProps> = ({
  runs,
  agents,
  datasets,
  currentProjectId,
  onSelectRun,
  onRefresh
}) => {
  const [showModal, setShowModal] = useState(false);
  const [runName, setRunName] = useState('');
  const [selectedAgentVersionId, setSelectedAgentVersionId] = useState('');
  const [selectedDatasetId, setSelectedDatasetId] = useState('');
  const [concurrency, setConcurrency] = useState(5);
  const [timeoutSec, setTimeoutSec] = useState(30);
  const [isSubmitting, setIsSubmitting] = useState(false);

  // Flatten versions from agents
  const availableVersions: Array<{ id: string; label: string }> = [];
  agents.forEach(a => {
    (a.versions || []).forEach(v => {
      availableVersions.push({
        id: v.id,
        label: `${a.name} (${v.version} - ${v.model_name || 'default'})`
      });
    });
  });

  const handleStartRun = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!currentProjectId || !selectedAgentVersionId || !selectedDatasetId || !runName) {
      alert("Please fill in all fields.");
      return;
    }

    try {
      setIsSubmitting(true);
      await startEvaluationRun({
        project_id: currentProjectId,
        agent_version_id: selectedAgentVersionId,
        dataset_id: selectedDatasetId,
        name: runName,
        concurrency,
        timeout_seconds: timeoutSec
      });
      setShowModal(false);
      setRunName('');
      setIsSubmitting(false);
      onRefresh();
    } catch (err: any) {
      setIsSubmitting(false);
      alert(err.message);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-xl font-bold text-white tracking-tight">Evaluation Runs</h2>
          <p className="text-xs text-slate-400 mt-1">
            Execute, track, and inspect asynchronous agent evaluation suites.
          </p>
        </div>
        <button
          onClick={() => {
            if (availableVersions.length > 0 && !selectedAgentVersionId) {
              setSelectedAgentVersionId(availableVersions[0].id);
            }
            if (datasets.length > 0 && !selectedDatasetId) {
              setSelectedDatasetId(datasets[0].id);
            }
            setShowModal(true);
          }}
          className="flex items-center gap-2 px-3.5 py-2 text-xs font-semibold rounded-lg bg-emerald-500 text-slate-950 hover:bg-emerald-400 transition"
        >
          <Plus className="w-3.5 h-3.5" /> Start Evaluation
        </button>
      </div>

      <div className="bg-slate-900 border border-slate-800 rounded-xl overflow-hidden">
        <table className="w-full text-left text-xs">
          <thead className="bg-slate-950/80 text-slate-400 uppercase tracking-wider font-semibold border-b border-slate-800">
            <tr>
              <th className="py-3 px-4">Run Name</th>
              <th className="py-3 px-4">Status</th>
              <th className="py-3 px-4">Success Rate</th>
              <th className="py-3 px-4">Cases</th>
              <th className="py-3 px-4">Latency (P50)</th>
              <th className="py-3 px-4">Total Cost</th>
              <th className="py-3 px-4">Execution Time</th>
              <th className="py-3 px-4 text-right">Details</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800/60 font-mono text-slate-300">
            {runs.length === 0 ? (
              <tr>
                <td colSpan={8} className="py-10 text-center text-slate-500 font-sans">
                  No evaluation runs found. Click "Start Evaluation" to begin.
                </td>
              </tr>
            ) : (
              runs.map((r) => {
                const m = r.summary_metrics || {};
                const sr = m.success_rate != null ? (m.success_rate * 100).toFixed(1) : '-';
                return (
                  <tr
                    key={r.id}
                    onClick={() => onSelectRun(r.id)}
                    className="hover:bg-slate-800/50 cursor-pointer transition"
                  >
                    <td className="py-3 px-4 font-sans font-medium text-white flex items-center gap-2">
                      <PlayCircle className="w-3.5 h-3.5 text-emerald-400 shrink-0" />
                      {r.name}
                    </td>
                    <td className="py-3 px-4">
                      <span
                        className={`px-2 py-0.5 rounded text-[10px] font-semibold uppercase ${
                          r.status === 'COMPLETED'
                            ? 'bg-emerald-500/10 text-emerald-400 border border-emerald-500/30'
                            : r.status === 'RUNNING'
                            ? 'bg-cyan-500/10 text-cyan-400 border border-cyan-500/30 animate-pulse'
                            : r.status === 'PARTIAL'
                            ? 'bg-amber-500/10 text-amber-400 border border-amber-500/30'
                            : 'bg-rose-500/10 text-rose-400 border border-rose-500/30'
                        }`}
                      >
                        {r.status}
                      </span>
                    </td>
                    <td className="py-3 px-4 text-emerald-400 font-bold">{sr}%</td>
                    <td className="py-3 px-4">
                      {m.passed_cases ?? 0} / {m.total_cases ?? 0}
                    </td>
                    <td className="py-3 px-4">{m.latency?.p50_ms ? `${m.latency.p50_ms} ms` : '-'}</td>
                    <td className="py-3 px-4">${m.total_cost_usd?.toFixed(4) || '0.0000'}</td>
                    <td className="py-3 px-4 font-sans text-slate-400">
                      {r.created_at ? new Date(r.created_at).toLocaleTimeString() : '-'}
                    </td>
                    <td className="py-3 px-4 text-right">
                      <ChevronRight className="w-4 h-4 text-slate-500 inline" />
                    </td>
                  </tr>
                );
              })
            )}
          </tbody>
        </table>
      </div>

      {/* Trigger Modal */}
      {showModal && (
        <div className="fixed inset-0 bg-slate-950/80 backdrop-blur-sm flex items-center justify-center p-4 z-50">
          <div className="bg-slate-900 border border-slate-800 rounded-2xl w-full max-w-lg p-6 space-y-4 shadow-xl">
            <h3 className="text-lg font-bold text-white">Start New Evaluation Run</h3>
            <form onSubmit={handleStartRun} className="space-y-4 text-xs">
              <div>
                <label className="block text-slate-400 mb-1 font-medium">Evaluation Name</label>
                <input
                  type="text"
                  required
                  value={runName}
                  onChange={(e) => setRunName(e.target.value)}
                  placeholder="e.g. Aether v1 Baseline 200-Case Evaluation"
                  className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-slate-200 focus:outline-none focus:border-emerald-500"
                />
              </div>

              <div>
                <label className="block text-slate-400 mb-1 font-medium">Agent Version Under Test</label>
                <select
                  value={selectedAgentVersionId}
                  onChange={(e) => setSelectedAgentVersionId(e.target.value)}
                  className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-slate-200 focus:outline-none focus:border-emerald-500"
                >
                  {availableVersions.map((v) => (
                    <option key={v.id} value={v.id}>
                      {v.label}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block text-slate-400 mb-1 font-medium">Evaluation Dataset</label>
                <select
                  value={selectedDatasetId}
                  onChange={(e) => setSelectedDatasetId(e.target.value)}
                  className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-slate-200 focus:outline-none focus:border-emerald-500"
                >
                  {datasets.map((d) => (
                    <option key={d.id} value={d.id}>
                      {d.name} ({d.total_cases} cases)
                    </option>
                  ))}
                </select>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-slate-400 mb-1 font-medium">Max Concurrency</label>
                  <input
                    type="number"
                    min={1}
                    max={20}
                    value={concurrency}
                    onChange={(e) => setConcurrency(parseInt(e.target.value) || 5)}
                    className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-slate-200 focus:outline-none focus:border-emerald-500"
                  />
                </div>
                <div>
                  <label className="block text-slate-400 mb-1 font-medium">Case Timeout (Seconds)</label>
                  <input
                    type="number"
                    min={5}
                    max={120}
                    value={timeoutSec}
                    onChange={(e) => setTimeoutSec(parseFloat(e.target.value) || 30)}
                    className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-slate-200 focus:outline-none focus:border-emerald-500"
                  />
                </div>
              </div>

              <div className="flex justify-end gap-3 pt-2">
                <button
                  type="button"
                  onClick={() => setShowModal(false)}
                  className="px-4 py-2 rounded-lg bg-slate-800 text-slate-300 hover:bg-slate-700 font-medium"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={isSubmitting}
                  className="px-4 py-2 rounded-lg bg-emerald-500 text-slate-950 font-semibold hover:bg-emerald-400 disabled:opacity-50"
                >
                  {isSubmitting ? 'Dispatching...' : 'Launch Suite'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
