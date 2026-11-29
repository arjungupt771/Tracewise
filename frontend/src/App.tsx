import React, { useState, useEffect } from 'react';
import { Sidebar } from './components/Sidebar';
import { Overview } from './pages/Overview';
import { Agents } from './pages/Agents';
import { Datasets } from './pages/Datasets';
import { Evaluations } from './pages/Evaluations';
import { RunDetail } from './pages/RunDetail';
import { Regression } from './pages/Regression';
import { Benchmarks } from './pages/Benchmarks';
import { Settings } from './pages/Settings';
import { Project, Agent, Dataset, EvaluationRun } from './types';
import { fetchProjects, createProject, fetchAgents, fetchDatasets, fetchRuns } from './services/api';

export function App() {
  const [currentTab, setCurrentTab] = useState<string>('overview');
  const [selectedRunId, setSelectedRunId] = useState<string | null>(null);

  const [projects, setProjects] = useState<Project[]>([]);
  const [currentProject, setCurrentProject] = useState<Project | null>(null);
  const [agents, setAgents] = useState<Agent[]>([]);
  const [datasets, setDatasets] = useState<Dataset[]>([]);
  const [runs, setRuns] = useState<EvaluationRun[]>([]);

  // Create Project Modal
  const [showProjectModal, setShowProjectModal] = useState(false);
  const [newProjectName, setNewProjectName] = useState('');
  const [newProjectDesc, setNewProjectDesc] = useState('');

  useEffect(() => {
    loadProjects();
  }, []);

  useEffect(() => {
    if (currentProject) {
      loadProjectData(currentProject.id);
    }
  }, [currentProject]);

  // Periodic polling for runs
  useEffect(() => {
    const interval = setInterval(() => {
      if (currentProject) {
        fetchRuns(currentProject.id).then(setRuns).catch(console.error);
      }
    }, 4000);
    return () => clearInterval(interval);
  }, [currentProject]);

  const loadProjects = async () => {
    try {
      const data = await fetchProjects();
      setProjects(data);
      if (data.length > 0) {
        setCurrentProject(data[0]);
      }
    } catch (err) {
      console.error(err);
    }
  };

  const loadProjectData = async (projectId: string) => {
    try {
      const [ag, ds, rn] = await Promise.all([
        fetchAgents(projectId),
        fetchDatasets(projectId),
        fetchRuns(projectId)
      ]);
      setAgents(ag);
      setDatasets(ds);
      setRuns(rn);
    } catch (err) {
      console.error(err);
    }
  };

  const handleCreateProject = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newProjectName) return;
    try {
      const p = await createProject(newProjectName, newProjectDesc);
      setProjects([...projects, p]);
      setCurrentProject(p);
      setShowProjectModal(false);
      setNewProjectName('');
      setNewProjectDesc('');
    } catch (err: any) {
      alert(err.message);
    }
  };

  const handleSelectRun = (runId: string) => {
    setSelectedRunId(runId);
  };

  return (
    <div className="flex min-h-screen bg-slate-950 text-slate-100">
      {/* Sidebar Navigation */}
      <Sidebar
        currentTab={currentTab}
        setCurrentTab={(tab) => {
          setSelectedRunId(null);
          setCurrentTab(tab);
        }}
        projects={projects}
        currentProject={currentProject}
        setCurrentProject={setCurrentProject}
        onOpenCreateProject={() => setShowProjectModal(true)}
      />

      {/* Main Content Area */}
      <main className="flex-1 ml-64 p-8 max-w-7xl mx-auto w-full min-h-screen overflow-x-hidden">
        {selectedRunId ? (
          <RunDetail runId={selectedRunId} onBack={() => setSelectedRunId(null)} />
        ) : (
          <>
            {currentTab === 'overview' && (
              <Overview
                runs={runs}
                onSelectRun={handleSelectRun}
                onNavigate={(tab) => {
                  setSelectedRunId(null);
                  setCurrentTab(tab);
                }}
              />
            )}
            {currentTab === 'evaluations' && (
              <Evaluations
                runs={runs}
                agents={agents}
                datasets={datasets}
                currentProjectId={currentProject?.id}
                onSelectRun={handleSelectRun}
                onRefresh={() => currentProject && loadProjectData(currentProject.id)}
              />
            )}
            {currentTab === 'agents' && (
              <Agents
                agents={agents}
                currentProjectId={currentProject?.id}
                onRefresh={() => currentProject && loadProjectData(currentProject.id)}
              />
            )}
            {currentTab === 'datasets' && (
              <Datasets
                datasets={datasets}
                currentProjectId={currentProject?.id}
                onRefresh={() => currentProject && loadProjectData(currentProject.id)}
              />
            )}
            {currentTab === 'regression' && <Regression runs={runs} />}
            {currentTab === 'benchmarks' && <Benchmarks />}
            {currentTab === 'settings' && <Settings />}
          </>
        )}
      </main>

      {/* Create Project Modal */}
      {showProjectModal && (
        <div className="fixed inset-0 bg-slate-950/80 backdrop-blur-sm flex items-center justify-center p-4 z-50">
          <div className="bg-slate-900 border border-slate-800 rounded-2xl w-full max-w-md p-6 space-y-4 shadow-xl">
            <h3 className="text-lg font-bold text-white">Create Workspace Project</h3>
            <form onSubmit={handleCreateProject} className="space-y-4 text-xs">
              <div>
                <label className="block text-slate-400 mb-1 font-medium">Project Name</label>
                <input
                  type="text"
                  required
                  value={newProjectName}
                  onChange={(e) => setNewProjectName(e.target.value)}
                  placeholder="e.g. Aether AI Infrastructure"
                  className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-slate-200 focus:outline-none focus:border-emerald-500"
                />
              </div>

              <div>
                <label className="block text-slate-400 mb-1 font-medium">Description</label>
                <textarea
                  value={newProjectDesc}
                  onChange={(e) => setNewProjectDesc(e.target.value)}
                  placeholder="Workspace scope and objectives..."
                  className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-slate-200 focus:outline-none focus:border-emerald-500 h-20 resize-none font-sans"
                />
              </div>

              <div className="flex justify-end gap-3 pt-2">
                <button
                  type="button"
                  onClick={() => setShowProjectModal(false)}
                  className="px-4 py-2 rounded-lg bg-slate-800 text-slate-300 hover:bg-slate-700 font-medium"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-4 py-2 rounded-lg bg-emerald-500 text-slate-950 font-semibold hover:bg-emerald-400"
                >
                  Create Project
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}

export default App;
