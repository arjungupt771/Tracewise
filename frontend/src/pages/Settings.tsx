import React from 'react';
import { Sliders, Key, DollarSign, Database, Server, Shield } from 'lucide-react';

export const Settings: React.FC = () => {
  const modelPricing = [
    { model: 'gpt-4o', input: '$5.00', output: '$15.00', provider: 'OpenAI' },
    { model: 'gpt-4o-mini', input: '$0.15', output: '$0.60', provider: 'OpenAI' },
    { model: 'claude-3-5-sonnet', input: '$3.00', output: '$15.00', provider: 'Anthropic' },
    { model: 'claude-3-haiku', input: '$0.25', output: '$1.25', provider: 'Anthropic' },
    { model: 'gemini-1.5-pro', input: '$3.50', output: '$10.50', provider: 'Google Cloud' },
    { model: 'gemini-1.5-flash', input: '$0.35', output: '$1.05', provider: 'Google Cloud' },
    { model: 'mistral-large', input: '$2.00', output: '$6.00', provider: 'Mistral' },
    { model: 'ollama/llama3', input: '$0.00 (Local)', output: '$0.00 (Local)', provider: 'Ollama (Local)' },
  ];

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-bold text-white tracking-tight">Platform Configuration</h2>
        <p className="text-xs text-slate-400 mt-1">
          Model provider pricing rates, execution environment boundaries, and OpenTelemetry exporters.
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* Environment Status */}
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 space-y-4">
          <div className="flex items-center gap-2 pb-3 border-b border-slate-800">
            <Server className="w-4 h-4 text-emerald-400" />
            <h3 className="font-bold text-sm text-white">System Runtime & Database</h3>
          </div>
          <div className="space-y-2 text-xs font-mono">
            <div className="flex justify-between py-1 border-b border-slate-800/60">
              <span className="text-slate-400">Backend Gateway</span>
              <span className="text-white">FastAPI (ASGI)</span>
            </div>
            <div className="flex justify-between py-1 border-b border-slate-800/60">
              <span className="text-slate-400">Database Engine</span>
              <span className="text-emerald-400">SQLAlchemy 2.0 (PostgreSQL / SQLite)</span>
            </div>
            <div className="flex justify-between py-1 border-b border-slate-800/60">
              <span className="text-slate-400">Tracing Subsystem</span>
              <span className="text-cyan-400">In-process Trace & Span Store</span>
            </div>
            <div className="flex justify-between py-1 border-b border-slate-800/60">
              <span className="text-slate-400">LLM-as-a-Judge</span>
              <span className="text-purple-400">Env-configured (OpenAI / Anthropic / Gemini / Ollama / Heuristic)</span>
            </div>
          </div>
        </div>

        {/* Security & Masking */}
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 space-y-4">
          <div className="flex items-center gap-2 pb-3 border-b border-slate-800">
            <Shield className="w-4 h-4 text-emerald-400" />
            <h3 className="font-bold text-sm text-white">Privacy & Redaction Policies</h3>
          </div>
          <p className="text-xs text-slate-400 leading-relaxed">
            All traces, tool calls, and model outputs automatically pass through the Tracewise Redaction Engine.
            API keys, passwords, bearer tokens, credit card sequences, and email addresses are masked prior to persistence.
          </p>
          <div className="p-3 bg-slate-950 rounded-lg border border-slate-800 text-xs font-mono text-emerald-400">
            [REDACTED_API_KEY], [REDACTED_TOKEN], [REDACTED_PASSWORD]
          </div>
        </div>
      </div>

      {/* Model Pricing Catalog */}
      <div className="bg-slate-900 border border-slate-800 rounded-xl overflow-hidden">
        <div className="p-4 border-b border-slate-800 flex items-center justify-between">
          <div>
            <h3 className="font-semibold text-xs text-white uppercase tracking-wider">
              Versioned Model Pricing Catalog (Per 1 Million Tokens)
            </h3>
            <p className="text-xs text-slate-400">Used for calculating real-time cost and CPST metrics</p>
          </div>
          <DollarSign className="w-4 h-4 text-emerald-400" />
        </div>
        <table className="w-full text-left text-xs">
          <thead className="bg-slate-950/80 text-slate-400 uppercase tracking-wider font-semibold border-b border-slate-800">
            <tr>
              <th className="py-2.5 px-4">Provider</th>
              <th className="py-2.5 px-4">Model Name</th>
              <th className="py-2.5 px-4">Input Rate (/1M tokens)</th>
              <th className="py-2.5 px-4">Output Rate (/1M tokens)</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800/60 font-mono text-slate-300">
            {modelPricing.map((m) => (
              <tr key={m.model} className="hover:bg-slate-800/40">
                <td className="py-2.5 px-4 font-sans text-slate-400">{m.provider}</td>
                <td className="py-2.5 px-4 font-bold text-white">{m.model}</td>
                <td className="py-2.5 px-4 text-emerald-400">{m.input}</td>
                <td className="py-2.5 px-4 text-purple-400">{m.output}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};
