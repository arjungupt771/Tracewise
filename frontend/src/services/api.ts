const API_BASE = '/api/v1';

export async function fetchProjects() {
  const res = await fetch(`${API_BASE}/projects`);
  if (!res.ok) throw new Error('Failed to fetch projects');
  return res.json();
}

export async function createProject(name: string, description?: string) {
  const res = await fetch(`${API_BASE}/projects`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ name, description })
  });
  if (!res.ok) throw new Error('Failed to create project');
  return res.json();
}

export async function fetchAgents(projectId?: string) {
  const url = projectId ? `${API_BASE}/agents?project_id=${projectId}` : `${API_BASE}/agents`;
  const res = await fetch(url);
  if (!res.ok) throw new Error('Failed to fetch agents');
  return res.json();
}

export async function registerAgent(projectId: string, name: string, adapterType: string) {
  const res = await fetch(`${API_BASE}/agents`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ project_id: projectId, name, adapter_type: adapterType })
  });
  if (!res.ok) throw new Error('Failed to register agent');
  return res.json();
}

export async function createAgentVersion(agentId: string, versionData: any) {
  const res = await fetch(`${API_BASE}/agents/${agentId}/versions`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(versionData)
  });
  if (!res.ok) throw new Error('Failed to create agent version');
  return res.json();
}

export async function fetchDatasets(projectId?: string) {
  const url = projectId ? `${API_BASE}/datasets?project_id=${projectId}` : `${API_BASE}/datasets`;
  const res = await fetch(url);
  if (!res.ok) throw new Error('Failed to fetch datasets');
  return res.json();
}

export async function createDataset(projectId: string, name: string, version: string = "1.0.0") {
  const res = await fetch(`${API_BASE}/datasets`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ project_id: projectId, name, version })
  });
  if (!res.ok) throw new Error('Failed to create dataset');
  return res.json();
}

export async function importDatasetJson(datasetId: string, payload: any) {
  const res = await fetch(`${API_BASE}/datasets/${datasetId}/import-json`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload)
  });
  if (!res.ok) throw new Error('Failed to import dataset JSON');
  return res.json();
}

export async function fetchTestCases(datasetId: string, category?: string) {
  const url = category
    ? `${API_BASE}/datasets/${datasetId}/cases?category=${category}`
    : `${API_BASE}/datasets/${datasetId}/cases`;
  const res = await fetch(url);
  if (!res.ok) throw new Error('Failed to fetch test cases');
  return res.json();
}

export async function fetchRuns(projectId?: string) {
  const url = projectId ? `${API_BASE}/evaluations?project_id=${projectId}` : `${API_BASE}/evaluations`;
  const res = await fetch(url);
  if (!res.ok) throw new Error('Failed to fetch runs');
  return res.json();
}

export async function fetchRun(runId: string) {
  const res = await fetch(`${API_BASE}/evaluations/${runId}`);
  if (!res.ok) throw new Error('Failed to fetch run');
  return res.json();
}

export async function startEvaluationRun(payload: any) {
  const res = await fetch(`${API_BASE}/evaluations/run`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload)
  });
  if (!res.ok) throw new Error('Failed to start evaluation run');
  return res.json();
}

export async function fetchRunResults(runId: string) {
  const res = await fetch(`${API_BASE}/evaluations/${runId}/results`);
  if (!res.ok) throw new Error('Failed to fetch run results');
  return res.json();
}

export async function fetchTraceWaterfall(traceId: string) {
  const res = await fetch(`${API_BASE}/traces/${traceId}/waterfall`);
  if (!res.ok) throw new Error('Failed to fetch trace waterfall');
  return res.json();
}

export async function compareRegression(payload: any) {
  const res = await fetch(`${API_BASE}/regression/compare`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload)
  });
  if (!res.ok) throw new Error('Failed to compare regression runs');
  return res.json();
}

export async function fetchLeaderboard() {
  const res = await fetch(`${API_BASE}/benchmarks/leaderboard`);
  if (!res.ok) throw new Error('Failed to fetch leaderboard');
  return res.json();
}

export async function submitHumanReview(resultId: string, verdict: string, notes?: string, overrideScore?: number) {
  const res = await fetch(`${API_BASE}/evaluations/results/${resultId}/review`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ verdict, notes, override_score: overrideScore })
  });
  if (!res.ok) throw new Error('Failed to submit human review');
  return res.json();
}
