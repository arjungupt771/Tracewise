export interface Project {
  id: string;
  name: string;
  description?: string;
  settings: Record<string, any>;
  created_at?: string;
}

export interface AgentVersion {
  id: string;
  agent_id: string;
  version: string;
  system_prompt?: string;
  model_name?: string;
  model_parameters: Record<string, any>;
  tools_schema: Array<Record<string, any>>;
  created_at?: string;
}

export interface Agent {
  id: string;
  project_id: string;
  name: string;
  description?: string;
  adapter_type: string;
  versions: AgentVersion[];
  created_at?: string;
}

export interface TestCase {
  id: string;
  dataset_id: string;
  external_id: string;
  category: string;
  input_payload: Record<string, any>;
  expected_output: Record<string, any>;
  constraints: Record<string, any>;
  tags: string[];
}

export interface Dataset {
  id: string;
  project_id: string;
  name: string;
  description?: string;
  version: string;
  total_cases: number;
  categories: string[];
  is_immutable: boolean;
  created_at?: string;
}

export interface EvaluationRun {
  id: string;
  project_id: string;
  agent_version_id: string;
  dataset_id: string;
  name: string;
  status: string;
  summary_metrics: {
    success_rate?: number;
    passed_cases?: number;
    failed_cases?: number;
    total_cases?: number;
    throughput_cases_per_sec?: number;
    total_cost_usd?: number;
    cost_per_successful_task_usd?: number;
    latency?: {
      mean_ms?: number;
      median_ms?: number;
      p50_ms?: number;
      p90_ms?: number;
      p95_ms?: number;
      p99_ms?: number;
    };
    total_tokens?: {
      prompt: number;
      completion: number;
      total: number;
    };
  };
  quality_gate_passed?: boolean;
  started_at?: string;
  completed_at?: string;
  created_at?: string;
}

export interface TestResult {
  id: string;
  run_id: string;
  test_case_id: string;
  external_id?: string;
  category?: string;
  status: string;
  passed: boolean;
  overall_score: number;
  latency_ms: number;
  cost_usd: number;
  failure_category?: string;
  tool_calls: Array<{
    tool_name: string;
    arguments: Record<string, any>;
    output: any;
    status: string;
    duration_ms: number;
  }>;
  execution_output: Record<string, any>;
  trace_id?: string;
  human_reviewed?: boolean;
  human_verdict?: string;
  human_notes?: string;
}

export interface TraceSpan {
  span_id: string;
  parent_span_id?: string;
  name: string;
  span_type: string;
  start_time_ms: number;
  end_time_ms: number;
  duration_ms: number;
  attributes: Record<string, any>;
  status_code: string;
  children?: TraceSpan[];
}
