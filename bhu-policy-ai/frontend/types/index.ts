// ============================================================
// BhuPolicy AI — Shared Type Definitions
// ============================================================

// ---- User & Auth ----
export interface User {
  id: string;
  email: string;
  full_name: string;
  role: 'admin' | 'researcher' | 'analyst' | 'readonly';
  is_active: boolean;
  created_at: string;
}

export interface LoginRequest {
  email: string;
  password: string;
}

export interface RegisterRequest {
  email: string;
  password: string;
  full_name: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  user: User;
}

// ---- Files ----
export type FileStatus =
  | 'uploaded'
  | 'validating'
  | 'processing'
  | 'extracting'
  | 'indexing'
  | 'analysing'
  | 'awaiting_approval'
  | 'ready'
  | 'failed';

export interface FileUpload {
  id: string;
  filename: string;
  original_filename: string;
  file_type: string;
  file_size: number;
  title: string;
  description: string;
  category: string;
  source_url: string;
  workspace_id: string | null;
  status: FileStatus;
  error_message: string | null;
  created_at: string;
  updated_at: string;
}

// ---- Datasets ----
export interface Dataset {
  id: string;
  name: string;
  description: string;
  row_count: number;
  column_count: number;
  file_type: string;
  sheet_name: string | null;
  status: string;
  created_at: string;
}

export interface DatasetColumn {
  name: string;
  data_type: string;
  is_numeric: boolean;
  is_date: boolean;
  null_count: number;
  distinct_count: number;
  min_value: string | null;
  max_value: string | null;
  mean_value: number | null;
}

export interface DatasetProfile {
  dataset: Dataset;
  columns: DatasetColumn[];
  sample_rows: Record<string, unknown>[];
}

export interface AnalysisResult {
  answer: string;
  calculation_method: string;
  columns_used: string[];
  filters_applied: string[];
  result_table: Record<string, unknown>[] | null;
  chart_data: unknown | null;
  chart_type: string | null;
}

// ---- Research / Chat ----
export type AnalysisScope =
  | 'single_file'
  | 'selected_files'
  | 'workspace'
  | 'dataset'
  | 'compare_datasets'
  | 'compare_documents'
  | 'combined';

export interface ResearchQuery {
  question: string;
  file_ids: string[];
  dataset_ids: string[];
  workspace_id: string | null;
  analysis_scope: AnalysisScope;
}

export interface Citation {
  id: string;
  citation_text: string;
  page_number: number | null;
  document_title: string | null;
  relevance_score: number;
  citation_type: 'document' | 'dataset' | 'calculation';
}

export interface ResearchResponse {
  answer: string;
  citations: Citation[];
  calculations: unknown[];
  charts: unknown[];
  metadata: {
    retrieval_time_ms: number;
    generation_time_ms: number;
    total_chunks_retrieved: number;
    analysis_type: string;
  };
}

export interface Message {
  id: string;
  role: 'user' | 'assistant' | 'system';
  content: string;
  citations?: Citation[];
  metadata?: unknown;
  created_at: string;
}

export interface Conversation {
  id: string;
  title: string;
  messages: Message[];
  created_at: string;
}

// ---- Workspaces ----
export interface Workspace {
  id: string;
  name: string;
  description: string;
  is_default: boolean;
  file_count?: number;
  created_at: string;
}

// ---- GIS ----
export interface Region {
  id: string;
  name: string;
  level: 'country' | 'state' | 'district';
  parent_id: string | null;
  code: string;
}

export interface GeoIndicator {
  id: string;
  name: string;
  unit: string;
  category: string;
}

export interface Observation {
  indicator_id: string;
  area_id: string;
  value: number;
  reporting_period: string;
  reporting_year: number;
  source: string;
}

// ---- Scenarios ----
export interface PolicyScenario {
  id: string;
  name: string;
  description: string;
  indicator_name: string;
  area_name: string;
  baseline_value: number;
  baseline_period: string;
  formula_type: 'absolute_increase' | 'percentage_increase' | 'compound_growth';
  annual_increment: number;
  num_periods: number;
  results: { period: number; year: string; value: number }[];
  created_at: string;
}

// ---- Dashboard ----
export interface DashboardSummary {
  total_documents: number;
  total_datasets: number;
  total_uploads: number;
  active_workspaces: number;
  total_conversations: number;
  recent_uploads: FileUpload[];
}

// ---- Data Sources ----
export interface DataSource {
  id: string;
  name: string;
  official_url: string;
  category: string;
  integration_method: string;
  status: string;
  last_sync: string | null;
  last_reporting_period: string | null;
  attribution: string;
  limitations: string;
}
