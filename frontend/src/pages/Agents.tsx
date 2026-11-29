import React, { useState } from 'react';
import { Agent } from '../types';
import { Bot, Plus, Cpu, Code2, Tag, Check, Calendar } from 'lucide-react';
import { registerAgent, createAgentVersion } from '../services/api';

interface AgentsProps {
  agents: Agent[];
  currentProjectId?: string;
  onRefresh: () => void;
}

export const Agents: React.FC<AgentsProps> = ({ agents, currentProjectId, onRefresh }) => {
  const [showModal, setShowModal] = useState(false);
  const [showVersionModal, setShowVersionModal] = useState<string | null>(null);

  // New Agent Form
  const [name, setName] = useState('');
  const [adapterType, setAdapterType] = useState('CUSTOM');
  const [description, setDescription] = useState('');

  // New Version Form
  const [version, setVersion] = useState('');
  const [modelName, setModelName] = useState('gpt-4o');
  const [systemPrompt, setSystemPrompt] = useState('');

  const handleCreateAgent = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!currentProjectId || !name) return;
    try {
      await registerAgent(currentProjectId, name, adapterType);
      setShowModal(false);
      setName('');
      setDescription('');
      onRefresh();
    } catch (err: any) {
      alert(err.message);
    }
  };

  const handleCreateVersion = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!showVersionModal || !version) return;
    try {
      await createAgentVersion(showVersionModal, {
        version,
        model_name: modelName,
        system_prompt: systemPrompt
      });
      setShowVersionModal(null);
      setVersion('');
      setSystemPrompt('');
      onRefresh();
    } catch (err: any) {
      alert(err.message);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-xl font-bold text-white tracking-tight">Agent Registry</h2>
          <p className="text-xs text-slate-400 mt-1">
            Framework-independent agent definitions, versions, and adapter bindings.
          </p>
        </div>
        <button
          onClick={() => setShowModal(true)}
          className="flex items-center gap-2 px-3.5 py-2 text-xs font-semibold rounded-lg bg-emerald-500 text-slate-950 hover:bg-emerald-400 transition"
        >
          <Plus className="w-3.5 h-3.5" /> Register Agent
        </button>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
        {agents.map((agent) => (
          <div
            key={agent.id}
            className="bg-slate-900 border border-slate-800 rounded-xl p-5 hover:border-slate-700 transition flex flex-col justify-between"
          >
            <div>
              <div className="flex items-center justify-between mb-3">
                <span className="px-2 py-0.5 rounded text-[10px] font-semibold uppercase bg-slate-800 text-emerald-400 border border-slate-700">
                  {agent.adapter_type}
                </span>
                <span className="text-[11px] text-slate-500 flex items-center gap-1">
                  <Calendar className="w-3 h-3" />
                  {agent.created_at ? new Date(agent.created_at).toLocaleDateString() : 'Active'}
                </span>
              </div>
              <h3 className="text-base font-bold text-white flex items-center gap-2">
                <Bot className="w-4 h-4 text-emerald-400" />
                {agent.name}
              </h3>
              <p className="text-xs text-slate-400 mt-1 line-clamp-2">
                {agent.description || 'No description provided.'}
              </p>

              {/* Versions List */}
              <div className="mt-4 pt-3 border-t border-slate-800/80 space-y-2">
                <div className="flex items-center justify-between text-xs font-semibold text-slate-400">
                  <span>Registered Versions</span>
                  <span className="text-[11px] text-slate-500 font-mono">
                    {agent.versions?.length || 0} versions
                  </span>
                </div>
                <div className="space-y-1.5 max-h-36 overflow-y-auto">
                  {agent.versions?.map((v) => (
                    <div
                      key={v.id}
                      className="flex items-center justify-between px-2.5 py-1.5 rounded bg-slate-950/60 border border-slate-800 text-xs"
                    >
                      <div className="flex items-center gap-1.5 font-mono text-emerald-400 font-medium">
                        <Tag className="w-3 h-3 text-slate-500" />
                        {v.version}
                      </div>
                      <span className="text-[10px] text-slate-400 flex items-center gap-1">
                        <Cpu className="w-3 h-3 text-slate-500" />
                        {v.model_name || 'default'}
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            </div>

            <div className="mt-5 pt-3 border-t border-slate-800">
              <button
                onClick={() => setShowVersionModal(agent.id)}
                className="w-full py-1.5 px-3 text-xs font-semibold rounded bg-slate-800 hover:bg-slate-700 text-slate-200 transition text-center"
              >
                + Add Version
              </button>
            </div>
          </div>
        ))}
      </div>

      {/* Register Agent Modal */}
      {showModal && (
        <div className="fixed inset-0 bg-slate-950/80 backdrop-blur-sm flex items-center justify-center p-4 z-50">
          <div className="bg-slate-900 border border-slate-800 rounded-2xl w-full max-w-md p-6 space-y-4 shadow-xl">
            <h3 className="text-lg font-bold text-white">Register New Agent</h3>
            <form onSubmit={handleCreateAgent} className="space-y-4 text-xs">
              <div>
                <label className="block text-slate-400 mb-1 font-medium">Agent Name</label>
                <input
                  type="text"
                  required
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  placeholder="e.g. Aether Assistant"
                  className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-slate-200 focus:outline-none focus:border-emerald-500"
                />
              </div>

              <div>
                <label className="block text-slate-400 mb-1 font-medium">Adapter Type</label>
                <select
                  value={adapterType}
                  onChange={(e) => setAdapterType(e.target.value)}
                  className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-slate-200 focus:outline-none focus:border-emerald-500"
                >
                  <option value="CUSTOM">Custom Python Adapter</option>
                  <option value="AETHER">Aether Agent Adapter</option>
                  <option value="LANGGRAPH">LangGraph Adapter</option>
                  <option value="LANGCHAIN">LangChain Adapter</option>
                  <option value="MCP">Model Context Protocol (MCP)</option>
                  <option value="MOCK">Mock Agent (Deterministic)</option>
                </select>
              </div>

              <div>
                <label className="block text-slate-400 mb-1 font-medium">Description</label>
                <textarea
                  value={description}
                  onChange={(e) => setDescription(e.target.value)}
                  placeholder="Describe agent capabilities and architecture..."
                  className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-slate-200 focus:outline-none focus:border-emerald-500 h-20 resize-none"
                />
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
                  className="px-4 py-2 rounded-lg bg-emerald-500 text-slate-950 font-semibold hover:bg-emerald-400"
                >
                  Register
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Add Version Modal */}
      {showVersionModal && (
        <div className="fixed inset-0 bg-slate-950/80 backdrop-blur-sm flex items-center justify-center p-4 z-50">
          <div className="bg-slate-900 border border-slate-800 rounded-2xl w-full max-w-md p-6 space-y-4 shadow-xl">
            <h3 className="text-lg font-bold text-white">Add Agent Version</h3>
            <form onSubmit={handleCreateVersion} className="space-y-4 text-xs">
              <div>
                <label className="block text-slate-400 mb-1 font-medium">Version Tag</label>
                <input
                  type="text"
                  required
                  value={version}
                  onChange={(e) => setVersion(e.target.value)}
                  placeholder="e.g. v2.0-candidate"
                  className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-slate-200 focus:outline-none focus:border-emerald-500"
                />
              </div>

              <div>
                <label className="block text-slate-400 mb-1 font-medium">Model</label>
                <input
                  type="text"
                  value={modelName}
                  onChange={(e) => setModelName(e.target.value)}
                  placeholder="e.g. gpt-4o, claude-3-5-sonnet, ollama/llama3"
                  className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-slate-200 focus:outline-none focus:border-emerald-500"
                />
              </div>

              <div>
                <label className="block text-slate-400 mb-1 font-medium">System Instructions</label>
                <textarea
                  value={systemPrompt}
                  onChange={(e) => setSystemPrompt(e.target.value)}
                  placeholder="System instructions or prompt template..."
                  className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-slate-200 focus:outline-none focus:border-emerald-500 h-24 resize-none font-mono text-[11px]"
                />
              </div>

              <div className="flex justify-end gap-3 pt-2">
                <button
                  type="button"
                  onClick={() => setShowVersionModal(null)}
                  className="px-4 py-2 rounded-lg bg-slate-800 text-slate-300 hover:bg-slate-700 font-medium"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-4 py-2 rounded-lg bg-emerald-500 text-slate-950 font-semibold hover:bg-emerald-400"
                >
                  Save Version
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
