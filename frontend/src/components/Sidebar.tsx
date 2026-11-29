import React from 'react';
import {
  LayoutDashboard,
  Bot,
  Database,
  PlayCircle,
  GitCompare,
  Trophy,
  Sliders,
  Activity,
  FolderGit2
} from 'lucide-react';

interface SidebarProps {
  currentTab: string;
  setCurrentTab: (tab: string) => void;
  projects: any[];
  currentProject: any;
  setCurrentProject: (proj: any) => void;
  onOpenCreateProject: () => void;
}

export const Sidebar: React.FC<SidebarProps> = ({
  currentTab,
  setCurrentTab,
  projects,
  currentProject,
  setCurrentProject,
  onOpenCreateProject
}) => {
  const navItems = [
    { id: 'overview', label: 'Overview', icon: LayoutDashboard },
    { id: 'evaluations', label: 'Evaluation Runs', icon: PlayCircle },
    { id: 'agents', label: 'Agent Registry', icon: Bot },
    { id: 'datasets', label: 'Datasets & Tests', icon: Database },
    { id: 'regression', label: 'Regression Diff', icon: GitCompare },
    { id: 'benchmarks', label: 'Benchmarks & Stats', icon: Trophy },
    { id: 'settings', label: 'Settings & Models', icon: Sliders },
  ];

  return (
    <aside className="w-64 bg-slate-900 border-r border-slate-800 flex flex-col h-screen fixed left-0 top-0 select-none">
      {/* Brand Header */}
      <div className="p-5 border-b border-slate-800 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 rounded-lg bg-emerald-500/10 border border-emerald-500/30 flex items-center justify-center text-emerald-400">
            <Activity className="w-5 h-5 animate-pulse" />
          </div>
          <div>
            <h1 className="font-bold text-base tracking-wide text-white">Tracewise</h1>
            <p className="text-xs text-slate-400">Observability Harness</p>
          </div>
        </div>
      </div>

      {/* Project Selector */}
      <div className="px-4 py-3 border-b border-slate-800/80 bg-slate-950/40">
        <div className="flex items-center justify-between mb-1.5">
          <span className="text-[11px] font-semibold uppercase tracking-wider text-slate-400 flex items-center gap-1.5">
            <FolderGit2 className="w-3.5 h-3.5 text-slate-500" /> Workspace
          </span>
          <button
            onClick={onOpenCreateProject}
            className="text-[11px] text-emerald-400 hover:text-emerald-300 font-medium"
          >
            + New
          </button>
        </div>
        <select
          value={currentProject?.id || ''}
          onChange={(e) => {
            const p = projects.find(proj => proj.id === e.target.value);
            if (p) setCurrentProject(p);
          }}
          className="w-full bg-slate-900 border border-slate-700/80 rounded-md px-2.5 py-1.5 text-xs text-slate-200 focus:outline-none focus:border-emerald-500"
        >
          {projects.length === 0 && <option value="">No Projects (Default)</option>}
          {projects.map((p) => (
            <option key={p.id} value={p.id}>
              {p.name}
            </option>
          ))}
        </select>
      </div>

      {/* Navigation Links */}
      <nav className="flex-1 p-3 space-y-1 overflow-y-auto">
        {navItems.map((item) => {
          const Icon = item.icon;
          const isActive = currentTab === item.id;
          return (
            <button
              key={item.id}
              onClick={() => setCurrentTab(item.id)}
              className={`w-full flex items-center gap-3 px-3.5 py-2.5 rounded-lg text-sm font-medium transition-colors ${
                isActive
                  ? 'bg-emerald-500/15 text-emerald-400 border border-emerald-500/30'
                  : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800/60'
              }`}
            >
              <Icon className={`w-4 h-4 ${isActive ? 'text-emerald-400' : 'text-slate-400'}`} />
              {item.label}
            </button>
          );
        })}
      </nav>

      {/* System Status Footer */}
      <div className="p-4 border-t border-slate-800 bg-slate-950/40 text-xs text-slate-400 flex items-center justify-between">
        <div className="flex items-center gap-2">
          <span className="w-2 h-2 rounded-full bg-emerald-500"></span>
          <span>Engine Active</span>
        </div>
        <span className="text-slate-500 font-mono text-[10px]">v0.1.0</span>
      </div>
    </aside>
  );
};
