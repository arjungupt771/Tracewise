import React, { useState, useEffect } from 'react';
import { Dataset, TestCase } from '../types';
import { Database, Filter, Plus, FileJson, Tag, Layers, CheckCircle, Search } from 'lucide-react';
import { fetchTestCases, createDataset, importDatasetJson } from '../services/api';

interface DatasetsProps {
  datasets: Dataset[];
  currentProjectId?: string;
  onRefresh: () => void;
}

export const Datasets: React.FC<DatasetsProps> = ({ datasets, currentProjectId, onRefresh }) => {
  const [selectedDataset, setSelectedDataset] = useState<Dataset | null>(null);
  const [testCases, setTestCases] = useState<TestCase[]>([]);
  const [selectedCategory, setSelectedCategory] = useState<string>('ALL');
  const [searchTerm, setSearchTerm] = useState('');
  const [selectedCase, setSelectedCase] = useState<TestCase | null>(null);

  // New Dataset Modal
  const [showModal, setShowModal] = useState(false);
  const [name, setName] = useState('');
  const [version, setVersion] = useState('1.0.0');

  useEffect(() => {
    if (!selectedDataset && datasets.length > 0) {
      setSelectedDataset(datasets[0]);
    }
  }, [datasets]);

  useEffect(() => {
    if (selectedDataset) {
      loadCases(selectedDataset.id, selectedCategory);
    }
  }, [selectedDataset, selectedCategory]);

  const loadCases = async (datasetId: string, category: string) => {
    try {
      const data = await fetchTestCases(datasetId, category === 'ALL' ? undefined : category);
      setTestCases(data);
      if (data.length > 0) setSelectedCase(data[0]);
    } catch (err: any) {
      console.error(err);
    }
  };

  const handleCreateDataset = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!currentProjectId || !name) return;
    try {
      await createDataset(currentProjectId, name, version);
      setShowModal(false);
      setName('');
      onRefresh();
    } catch (err: any) {
      alert(err.message);
    }
  };

  const filteredCases = testCases.filter(c =>
    c.external_id.toLowerCase().includes(searchTerm.toLowerCase()) ||
    (c.input_payload?.task || '').toLowerCase().includes(searchTerm.toLowerCase())
  );

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-xl font-bold text-white tracking-tight">Evaluation Datasets</h2>
          <p className="text-xs text-slate-400 mt-1">
            Test cases, schemas, constraints, and benchmark suites.
          </p>
        </div>
        <button
          onClick={() => setShowModal(true)}
          className="flex items-center gap-2 px-3.5 py-2 text-xs font-semibold rounded-lg bg-emerald-500 text-slate-950 hover:bg-emerald-400 transition"
        >
          <Plus className="w-3.5 h-3.5" /> Create Dataset
        </button>
      </div>

      {/* Dataset Selector Tabs */}
      <div className="flex items-center gap-2 overflow-x-auto pb-2 border-b border-slate-800">
        {datasets.map((d) => (
          <button
            key={d.id}
            onClick={() => setSelectedDataset(d)}
            className={`px-3 py-1.5 rounded-lg text-xs font-semibold whitespace-nowrap transition flex items-center gap-2 ${
              selectedDataset?.id === d.id
                ? 'bg-emerald-500 text-slate-950'
                : 'bg-slate-900 border border-slate-800 text-slate-300 hover:bg-slate-800'
            }`}
          >
            <Database className="w-3.5 h-3.5" />
            {d.name} ({d.total_cases})
          </button>
        ))}
      </div>

      {/* Main Split View: Cases List + Case Detail */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Left Column: Filter and Test Case Table */}
        <div className="lg:col-span-7 space-y-4">
          <div className="flex items-center gap-3">
            <div className="relative flex-1">
              <Search className="w-3.5 h-3.5 absolute left-3 top-2.5 text-slate-500" />
              <input
                type="text"
                placeholder="Search cases by task or ID..."
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                className="w-full bg-slate-900 border border-slate-800 rounded-lg pl-8 pr-3 py-1.5 text-xs text-slate-200 focus:outline-none focus:border-emerald-500"
              />
            </div>

            <select
              value={selectedCategory}
              onChange={(e) => setSelectedCategory(e.target.value)}
              className="bg-slate-900 border border-slate-800 rounded-lg px-3 py-1.5 text-xs text-slate-300 focus:outline-none focus:border-emerald-500 font-medium"
            >
              <option value="ALL">All Categories</option>
              <option value="basic_execution">Basic Execution</option>
              <option value="tool_usage">Tool Usage</option>
              <option value="multi_step">Multi-Step</option>
              <option value="reasoning">Reasoning</option>
              <option value="retrieval">Retrieval Grounding</option>
              <option value="memory">Memory</option>
              <option value="error_recovery">Error Recovery</option>
              <option value="security">Security / Adversarial</option>
              <option value="edge_cases">Edge Cases</option>
            </select>
          </div>

          <div className="bg-slate-900 border border-slate-800 rounded-xl overflow-hidden max-h-[600px] overflow-y-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-950/80 text-slate-400 uppercase tracking-wider font-semibold border-b border-slate-800 sticky top-0">
                <tr>
                  <th className="py-2.5 px-4">Case ID</th>
                  <th className="py-2.5 px-4">Category</th>
                  <th className="py-2.5 px-4">Task Description</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60 font-mono text-slate-300">
                {filteredCases.map((c) => (
                  <tr
                    key={c.id}
                    onClick={() => setSelectedCase(c)}
                    className={`hover:bg-slate-800/50 cursor-pointer transition ${
                      selectedCase?.id === c.id ? 'bg-slate-800/70 border-l-2 border-emerald-500' : ''
                    }`}
                  >
                    <td className="py-2.5 px-4 font-bold text-emerald-400 whitespace-nowrap">
                      {c.external_id}
                    </td>
                    <td className="py-2.5 px-4 font-sans">
                      <span className="px-1.5 py-0.5 rounded text-[10px] uppercase font-semibold bg-slate-800 text-slate-400">
                        {c.category}
                      </span>
                    </td>
                    <td className="py-2.5 px-4 font-sans text-slate-300 truncate max-w-[280px]">
                      {c.input_payload?.task || '-'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        {/* Right Column: Case Inspector */}
        <div className="lg:col-span-5 bg-slate-900 border border-slate-800 rounded-xl p-5 space-y-4">
          <div className="flex items-center justify-between pb-3 border-b border-slate-800">
            <div>
              <span className="text-[10px] uppercase tracking-wider font-bold text-slate-500">
                Selected Test Case
              </span>
              <h3 className="text-base font-bold text-white font-mono">{selectedCase?.external_id || 'None'}</h3>
            </div>
            {selectedCase && (
              <span className="px-2 py-0.5 rounded text-[10px] font-semibold uppercase bg-emerald-500/10 text-emerald-400 border border-emerald-500/30">
                {selectedCase.category}
              </span>
            )}
          </div>

          {selectedCase ? (
            <div className="space-y-4 text-xs">
              <div>
                <label className="text-slate-400 font-semibold block mb-1">Input Task</label>
                <div className="p-3 bg-slate-950 rounded-lg border border-slate-800 font-sans text-slate-200">
                  {selectedCase.input_payload?.task || 'No input defined'}
                </div>
              </div>

              <div>
                <label className="text-slate-400 font-semibold block mb-1">Expected Output & Tools</label>
                <pre className="p-3 bg-slate-950 rounded-lg border border-slate-800 font-mono text-emerald-400 overflow-x-auto text-[11px]">
                  {JSON.stringify(selectedCase.expected_output, null, 2)}
                </pre>
              </div>

              <div>
                <label className="text-slate-400 font-semibold block mb-1">Constraints & Execution Bounds</label>
                <pre className="p-3 bg-slate-950 rounded-lg border border-slate-800 font-mono text-slate-300 overflow-x-auto text-[11px]">
                  {JSON.stringify(selectedCase.constraints, null, 2)}
                </pre>
              </div>

              {selectedCase.tags && selectedCase.tags.length > 0 && (
                <div>
                  <label className="text-slate-400 font-semibold block mb-1">Tags</label>
                  <div className="flex flex-wrap gap-1.5">
                    {selectedCase.tags.map(t => (
                      <span key={t} className="px-2 py-0.5 rounded-md bg-slate-800 text-slate-400 text-[10px] flex items-center gap-1">
                        <Tag className="w-2.5 h-2.5" /> {t}
                      </span>
                    ))}
                  </div>
                </div>
              )}
            </div>
          ) : (
            <div className="py-12 text-center text-slate-500 text-xs">
              Select a test case to inspect its schema and assertions.
            </div>
          )}
        </div>
      </div>

      {/* Create Dataset Modal */}
      {showModal && (
        <div className="fixed inset-0 bg-slate-950/80 backdrop-blur-sm flex items-center justify-center p-4 z-50">
          <div className="bg-slate-900 border border-slate-800 rounded-2xl w-full max-w-md p-6 space-y-4 shadow-xl">
            <h3 className="text-lg font-bold text-white">Create Evaluation Dataset</h3>
            <form onSubmit={handleCreateDataset} className="space-y-4 text-xs">
              <div>
                <label className="block text-slate-400 mb-1 font-medium">Dataset Name</label>
                <input
                  type="text"
                  required
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  placeholder="e.g. Production Reasoning Suite"
                  className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-slate-200 focus:outline-none focus:border-emerald-500"
                />
              </div>

              <div>
                <label className="block text-slate-400 mb-1 font-medium">Version</label>
                <input
                  type="text"
                  value={version}
                  onChange={(e) => setVersion(e.target.value)}
                  className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-slate-200 focus:outline-none focus:border-emerald-500"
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
                  Create
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
