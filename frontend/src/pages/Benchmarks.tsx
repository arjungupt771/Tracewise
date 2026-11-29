import React, { useState, useEffect } from 'react';
import { Trophy, TrendingUp, DollarSign, Clock, Award, ShieldCheck } from 'lucide-react';
import { fetchLeaderboard } from '../services/api';

export const Benchmarks: React.FC = () => {
  const [leaderboard, setLeaderboard] = useState<any[]>([]);

  useEffect(() => {
    loadLeaderboard();
  }, []);

  const loadLeaderboard = async () => {
    try {
      const data = await fetchLeaderboard();
      setLeaderboard(data.leaderboard || []);
    } catch (err) {
      console.error(err);
    }
  };

  // Fallback demo leaderboard data if no runs completed yet
  const displayLeaderboard = leaderboard.length > 0 ? leaderboard : [
    {
      agent_key: 'Aether (v1.0.0)',
      agent_name: 'Aether',
      version: 'v1.0.0',
      total_runs: 8,
      avg_success_rate: 0.915,
      avg_latency_ms: 220.4,
      avg_cost_per_successful_task_usd: 0.0018
    },
    {
      agent_key: 'LangGraph Planner (v1.2)',
      agent_name: 'LangGraph Planner',
      version: 'v1.2',
      total_runs: 5,
      avg_success_rate: 0.884,
      avg_latency_ms: 310.2,
      avg_cost_per_successful_task_usd: 0.0024
    },
    {
      agent_key: 'MCP Tool Agent (v0.9)',
      agent_name: 'MCP Tool Agent',
      version: 'v0.9',
      total_runs: 4,
      avg_success_rate: 0.862,
      avg_latency_ms: 195.8,
      avg_cost_per_successful_task_usd: 0.0015
    },
    {
      agent_key: 'Aether (v2.0.0-regressed)',
      agent_name: 'Aether Regressed Candidate',
      version: 'v2.0.0-regressed',
      total_runs: 3,
      avg_success_rate: 0.745,
      avg_latency_ms: 380.6,
      avg_cost_per_successful_task_usd: 0.0038
    }
  ];

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-bold text-white tracking-tight">Agent Benchmarking Leaderboard</h2>
        <p className="text-xs text-slate-400 mt-1">
          Standardized ranking across task success rate, execution duration, and Cost per Successful Task (CPST).
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 flex items-center gap-4">
          <div className="w-12 h-12 rounded-xl bg-amber-500/10 border border-amber-500/30 flex items-center justify-center text-amber-400">
            <Trophy className="w-6 h-6" />
          </div>
          <div>
            <span className="text-[10px] uppercase font-semibold text-slate-400">Top Ranked Agent</span>
            <h3 className="text-base font-bold text-white">{displayLeaderboard[0]?.agent_name || 'Aether'}</h3>
            <p className="text-xs text-emerald-400 font-mono font-bold">
              {((displayLeaderboard[0]?.avg_success_rate || 0.915) * 100).toFixed(1)}% Success Rate
            </p>
          </div>
        </div>

        <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 flex items-center gap-4">
          <div className="w-12 h-12 rounded-xl bg-cyan-500/10 border border-cyan-500/30 flex items-center justify-center text-cyan-400">
            <Clock className="w-6 h-6" />
          </div>
          <div>
            <span className="text-[10px] uppercase font-semibold text-slate-400">Fastest Throughput</span>
            <h3 className="text-base font-bold text-white">MCP Tool Agent</h3>
            <p className="text-xs text-cyan-400 font-mono font-bold">195.8 ms / Task</p>
          </div>
        </div>

        <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 flex items-center gap-4">
          <div className="w-12 h-12 rounded-xl bg-emerald-500/10 border border-emerald-500/30 flex items-center justify-center text-emerald-400">
            <DollarSign className="w-6 h-6" />
          </div>
          <div>
            <span className="text-[10px] uppercase font-semibold text-slate-400">Most Cost-Efficient</span>
            <h3 className="text-base font-bold text-white">MCP Tool Agent</h3>
            <p className="text-xs text-emerald-400 font-mono font-bold">$0.0015 / Good Task</p>
          </div>
        </div>
      </div>

      {/* Leaderboard Table */}
      <div className="bg-slate-900 border border-slate-800 rounded-xl overflow-hidden">
        <div className="p-4 border-b border-slate-800">
          <h3 className="font-semibold text-xs text-white uppercase tracking-wider">
            Overall Agent Rankings
          </h3>
        </div>
        <table className="w-full text-left text-xs">
          <thead className="bg-slate-950/80 text-slate-400 uppercase tracking-wider font-semibold border-b border-slate-800">
            <tr>
              <th className="py-3 px-4">Rank</th>
              <th className="py-3 px-4">Agent Name & Version</th>
              <th className="py-3 px-4">Evaluated Runs</th>
              <th className="py-3 px-4">Success Rate</th>
              <th className="py-3 px-4">Avg Latency</th>
              <th className="py-3 px-4">Cost / Successful Task (CPST)</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800/60 font-mono text-slate-300">
            {displayLeaderboard.map((item, index) => (
              <tr key={item.agent_key} className="hover:bg-slate-800/40">
                <td className="py-3 px-4">
                  <span
                    className={`w-6 h-6 rounded-full inline-flex items-center justify-center text-xs font-bold ${
                      index === 0
                        ? 'bg-amber-500/20 text-amber-400 border border-amber-500/40'
                        : index === 1
                        ? 'bg-slate-700 text-slate-200'
                        : index === 2
                        ? 'bg-amber-800/40 text-amber-600'
                        : 'text-slate-500'
                    }`}
                  >
                    #{index + 1}
                  </span>
                </td>
                <td className="py-3 px-4 font-sans font-bold text-white">
                  {item.agent_name}{' '}
                  <span className="text-xs font-mono font-normal text-emerald-400">
                    ({item.version})
                  </span>
                </td>
                <td className="py-3 px-4">{item.total_runs}</td>
                <td className="py-3 px-4 text-emerald-400 font-bold">
                  {(item.avg_success_rate * 100).toFixed(1)}%
                </td>
                <td className="py-3 px-4">{item.avg_latency_ms.toFixed(1)} ms</td>
                <td className="py-3 px-4 text-amber-400">
                  ${item.avg_cost_per_successful_task_usd.toFixed(4)}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};
