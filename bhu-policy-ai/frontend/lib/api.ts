// ============================================================
// BhuPolicy AI — Typed API Client
// ============================================================
import type {
  TokenResponse,
  LoginRequest,
  RegisterRequest,
  User,
  FileUpload,
  FileListResponse,
  FilePreviewResponse,
  Dataset,
  DatasetProfile,
  AnalysisResult,
  ResearchQuery,
  ResearchResponse,
  Conversation,
  Citation,
  Region,
  GeoIndicator,
  Observation,
  MapDataResponse,
  PolicyScenario,
  DashboardSummary,
  DataSource,
  Workspace,
} from '@/types';

const BASE_URL = process.env.NEXT_PUBLIC_API_URL ?? 'http://localhost:8000';

// ---- helpers ----

function getToken(): string | null {
  if (typeof window === 'undefined') return null;
  return localStorage.getItem('access_token');
}

function authHeaders(): HeadersInit {
  const token = getToken();
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
  };
  if (token) headers['Authorization'] = `Bearer ${token}`;
  return headers;
}

function authHeadersMultipart(): HeadersInit {
  const token = getToken();
  const headers: Record<string, string> = {};
  if (token) headers['Authorization'] = `Bearer ${token}`;
  return headers;
}

export class ApiError extends Error {
  status: number;
  detail: string;

  constructor(status: number, detail: string) {
    super(detail);
    this.name = 'ApiError';
    this.status = status;
    this.detail = detail;
  }
}

async function handleResponse<T>(res: Response): Promise<T> {
  if (!res.ok) {
    let detail = `Request failed with status ${res.status}`;
    try {
      const body = await res.json();
      detail = body.detail ?? body.message ?? detail;
    } catch {
      // ignore parse errors
    }
    throw new ApiError(res.status, detail);
  }
  if (res.status === 204) return undefined as unknown as T;
  return res.json() as Promise<T>;
}

async function get<T>(path: string, params?: Record<string, string>): Promise<T> {
  const url = new URL(`${BASE_URL}${path}`);
  if (params) {
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== null && v !== '') {
        url.searchParams.set(k, v);
      }
    });
  }
  const res = await fetch(url.toString(), { headers: authHeaders() });
  return handleResponse<T>(res);
}

async function post<T>(path: string, body?: unknown): Promise<T> {
  const res = await fetch(`${BASE_URL}${path}`, {
    method: 'POST',
    headers: authHeaders(),
    body: body !== undefined ? JSON.stringify(body) : undefined,
  });
  return handleResponse<T>(res);
}

async function put<T>(path: string, body?: unknown): Promise<T> {
  const res = await fetch(`${BASE_URL}${path}`, {
    method: 'PUT',
    headers: authHeaders(),
    body: body !== undefined ? JSON.stringify(body) : undefined,
  });
  return handleResponse<T>(res);
}

async function del<T = void>(path: string): Promise<T> {
  const res = await fetch(`${BASE_URL}${path}`, {
    method: 'DELETE',
    headers: authHeaders(),
  });
  return handleResponse<T>(res);
}

// ---- Auth ----

export const auth = {
  async login(data: LoginRequest): Promise<TokenResponse> {
    const formData = new URLSearchParams();
    formData.set('username', data.email);
    formData.set('password', data.password);
    const res = await fetch(`${BASE_URL}/api/auth/login`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
      body: formData.toString(),
    });
    return handleResponse<TokenResponse>(res);
  },

  async register(data: RegisterRequest): Promise<TokenResponse> {
    return post<TokenResponse>('/api/auth/register', data);
  },

  async getMe(): Promise<User> {
    return get<User>('/api/auth/me');
  },

  logout() {
    if (typeof window !== 'undefined') {
      localStorage.removeItem('access_token');
    }
  },
};

// ---- Files ----

export const files = {
  async upload(
    fileOrPayload:
      | File
      | {
          file: File;
          title?: string;
          description?: string;
          category?: string;
          source_url?: string;
          workspace_id?: string;
        },
    metaOrProgress?:
      | {
          title?: string;
          description?: string;
          category?: string;
          source_url?: string;
          workspace_id?: string;
        }
      | ((pct: number) => void),
    onProgress?: (pct: number) => void,
  ): Promise<FileUpload> {
    return new Promise((resolve, reject) => {
      let actualFile: File;
      let meta: {
        title?: string;
        description?: string;
        category?: string;
        source_url?: string;
        workspace_id?: string;
      } = {};
      let progressCallback = onProgress;

      if (fileOrPayload instanceof File) {
        actualFile = fileOrPayload;
        if (typeof metaOrProgress === 'object' && metaOrProgress !== null) {
          meta = metaOrProgress;
        } else if (typeof metaOrProgress === 'function') {
          progressCallback = metaOrProgress;
        }
      } else {
        actualFile = fileOrPayload.file;
        meta = fileOrPayload;
        if (typeof metaOrProgress === 'function') {
          progressCallback = metaOrProgress;
        }
      }

      const formData = new FormData();
      formData.append('file', actualFile);
      if (meta?.title) formData.append('title', meta.title);
      if (meta?.description) formData.append('description', meta.description);
      if (meta?.category) formData.append('category', meta.category);
      if (meta?.source_url) formData.append('source_url', meta.source_url);
      if (meta?.workspace_id) formData.append('workspace_id', meta.workspace_id);

      const xhr = new XMLHttpRequest();
      xhr.open('POST', `${BASE_URL}/api/files/upload`);
      const token = getToken();
      if (token) xhr.setRequestHeader('Authorization', `Bearer ${token}`);

      xhr.upload.onprogress = (e) => {
        if (e.lengthComputable && progressCallback) {
          progressCallback(Math.round((e.loaded / e.total) * 100));
        }
      };

      xhr.onload = () => {
        if (xhr.status >= 200 && xhr.status < 300) {
          resolve(JSON.parse(xhr.responseText));
        } else {
          let detail = 'Upload failed';
          try {
            detail = JSON.parse(xhr.responseText).detail ?? detail;
          } catch {
            // ignore
          }
          reject(new ApiError(xhr.status, detail));
        }
      };

      xhr.onerror = () => reject(new ApiError(0, 'Network error during upload'));
      xhr.send(formData);
    });
  },

  async uploadMultiple(
    fileListOrPayload:
      | File[]
      | {
          files: File[];
          category?: string;
          workspace_id?: string;
        },
    metaOrProgress?:
      | {
          workspace_id?: string;
          category?: string;
        }
      | ((pct: number) => void),
    onProgress?: (pct: number) => void,
  ): Promise<FileUpload[]> {
    return new Promise((resolve, reject) => {
      let actualFiles: File[];
      let meta: {
        workspace_id?: string;
        category?: string;
      } = {};
      let progressCallback = onProgress;

      if (Array.isArray(fileListOrPayload)) {
        actualFiles = fileListOrPayload;
        if (typeof metaOrProgress === 'object' && metaOrProgress !== null) {
          meta = metaOrProgress;
        } else if (typeof metaOrProgress === 'function') {
          progressCallback = metaOrProgress;
        }
      } else {
        actualFiles = fileListOrPayload.files;
        meta = fileListOrPayload;
        if (typeof metaOrProgress === 'function') {
          progressCallback = metaOrProgress;
        }
      }

      const formData = new FormData();
      actualFiles.forEach((f) => formData.append('files', f));
      if (meta?.workspace_id) formData.append('workspace_id', meta.workspace_id);
      if (meta?.category) formData.append('category', meta.category);

      const xhr = new XMLHttpRequest();
      xhr.open('POST', `${BASE_URL}/api/files/upload-multiple`);
      const token = getToken();
      if (token) xhr.setRequestHeader('Authorization', `Bearer ${token}`);

      xhr.upload.onprogress = (e) => {
        if (e.lengthComputable && onProgress) {
          onProgress(Math.round((e.loaded / e.total) * 100));
        }
      };

      xhr.onload = () => {
        if (xhr.status >= 200 && xhr.status < 300) {
          resolve(JSON.parse(xhr.responseText));
        } else {
          let detail = 'Upload failed';
          try {
            detail = JSON.parse(xhr.responseText).detail ?? detail;
          } catch {
            // ignore
          }
          reject(new ApiError(xhr.status, detail));
        }
      };

      xhr.onerror = () => reject(new ApiError(0, 'Network error during upload'));
      xhr.send(formData);
    });
  },

  async list(params?: {
    workspace_id?: string;
    status?: string;
    category?: string;
    search?: string;
    page?: number;
    page_size?: number;
  }): Promise<FileListResponse> {
    const qp: Record<string, string> = {};
    if (params?.workspace_id) qp.workspace_id = params.workspace_id;
    if (params?.status) qp.status_filter = params.status;
    if (params?.category) qp.category_filter = params.category;
    if (params?.search) qp.search = params.search;
    if (params?.page) qp.page = String(params.page);
    if (params?.page_size) qp.page_size = String(params.page_size);
    return get<FileListResponse>('/api/files', qp);
  },

  async get(id: string): Promise<FileUpload> {
    return get<FileUpload>(`/api/files/${id}`);
  },

  async delete(id: string): Promise<void> {
    return del(`/api/files/${id}`);
  },

  async preview(id: string): Promise<FilePreviewResponse> {
    return get<FilePreviewResponse>(`/api/files/${id}/preview`);
  },

  async status(id: string): Promise<{ status: string; error_message: string | null }> {
    return get(`/api/files/${id}/status`);
  },

  async retry(id: string): Promise<{ message: string; status: string }> {
    return post(`/api/files/${id}/retry`);
  },
};

// ---- Research ----

export const research = {
  async ask(query: ResearchQuery): Promise<ResearchResponse> {
    return post<ResearchResponse>('/api/research/ask', query);
  },

  async getConversations(): Promise<Conversation[]> {
    return get<Conversation[]>('/api/research/conversations');
  },

  async getConversation(id: string): Promise<Conversation> {
    return get<Conversation>(`/api/research/conversations/${id}`);
  },

  async getCitation(id: string): Promise<Citation> {
    return get<Citation>(`/api/research/citations/${id}`);
  },
};

// ---- Datasets ----

export const datasets = {
  async list(): Promise<Dataset[]> {
    return get<Dataset[]>('/api/datasets');
  },

  async preview(id: string, params?: { limit?: number }): Promise<Record<string, unknown>[]> {
    const qp: Record<string, string> = {};
    if (params?.limit) qp.limit = String(params.limit);
    return get(`/api/datasets/${id}/preview`, qp);
  },

  async profile(id: string): Promise<DatasetProfile> {
    return get<DatasetProfile>(`/api/datasets/${id}/profile`);
  },

  async getProfile(id: string): Promise<DatasetProfile> {
    return datasets.profile(id);
  },

  async analyse(id: string, question: string): Promise<AnalysisResult> {
    return post<AnalysisResult>(`/api/datasets/${id}/analyse`, { question });
  },

  async export(id: string, format: 'csv' | 'xlsx' = 'csv'): Promise<Blob> {
    const res = await fetch(`${BASE_URL}/api/datasets/${id}/export?format=${format}`, {
      headers: authHeadersMultipart(),
    });
    if (!res.ok) throw new ApiError(res.status, 'Export failed');
    return res.blob();
  },

  async exportCsv(id: string): Promise<Blob> {
    return datasets.export(id, 'csv');
  },
};

// ---- Geo / GIS ----

export const geo = {
  async getRegions(params?: { level?: string; parent_id?: string }): Promise<Region[]> {
    const qp: Record<string, string> = {};
    if (params?.level) qp.level = params.level;
    if (params?.parent_id) qp.parent_id = params.parent_id;
    return get<Region[]>('/api/geo/regions', qp);
  },

  async getRegion(id: string): Promise<Region> {
    return get<Region>(`/api/geo/regions/${id}`);
  },

  async getIndicators(): Promise<GeoIndicator[]> {
    return get<GeoIndicator[]>('/api/geo/indicators');
  },

  async getMapData(
    param: string | { indicator_id?: string; reporting_period?: string; period?: string; classification?: string; level?: string },
    period?: string
  ): Promise<MapDataResponse> {
    const qp: Record<string, string> = {};
    if (typeof param === 'string') {
      qp.indicator_id = param;
      if (period) qp.reporting_period = period;
    } else if (param) {
      if (param.indicator_id) qp.indicator_id = param.indicator_id;
      if (param.reporting_period) qp.reporting_period = param.reporting_period;
      if (param.period) qp.reporting_period = param.period;
      if (param.classification) qp.classification = param.classification;
      if (param.level) qp.level = param.level;
    }
    return get<MapDataResponse>('/api/geo/map', qp);
  },

  async getObservations(params: {
    indicator_id: string;
    area_id?: string;
    period?: string;
  }): Promise<Observation[]> {
    const qp: Record<string, string> = { indicator_id: params.indicator_id };
    if (params.area_id) qp.area_id = params.area_id;
    if (params.period) qp.period = params.period;
    return get<Observation[]>('/api/geo/observations', qp);
  },

  async getComparisons(params: {
    indicator_id: string;
    area_ids: string[];
    period?: string;
  }): Promise<Observation[]> {
    const qp: Record<string, string> = {
      indicator_id: params.indicator_id,
      area_ids: params.area_ids.join(','),
    };
    if (params.period) qp.period = params.period;
    return get<Observation[]>('/api/geo/comparisons', qp);
  },
};

// ---- Dashboard ----

export const dashboard = {
  async getSummary(): Promise<DashboardSummary> {
    return get<DashboardSummary>('/api/dashboard/summary');
  },

  async getActivity(): Promise<{ events: { type: string; description: string; timestamp: string }[] }> {
    return get('/api/dashboard/activity');
  },
};

// ---- Sources ----

export const sources = {
  async list(): Promise<DataSource[]> {
    return get<DataSource[]>('/api/sources');
  },

  async get(id: string): Promise<DataSource> {
    return get<DataSource>(`/api/sources/${id}`);
  },

  async sync(id: string): Promise<{ message: string }> {
    return post(`/api/sources/${id}/sync`);
  },

  async getStatus(id: string): Promise<{ status: string; last_sync: string | null }> {
    return get(`/api/sources/${id}/status`);
  },
};

// ---- Scenarios ----

export const scenarios = {
  async create(data: {
    name: string;
    description?: string;
    indicator_id: string;
    area_id: string;
    baseline_value?: number;
    baseline_period?: string;
    formula_type: string;
    annual_increment: number;
    num_periods: number;
    upper_bound?: number;
  }): Promise<PolicyScenario> {
    return post<PolicyScenario>('/api/scenarios', data);
  },

  async list(): Promise<PolicyScenario[]> {
    return get<PolicyScenario[]>('/api/scenarios');
  },

  async get(id: string): Promise<PolicyScenario> {
    return get<PolicyScenario>(`/api/scenarios/${id}`);
  },

  async compare(ids: string[]): Promise<PolicyScenario[]> {
    return post<PolicyScenario[]>('/api/scenarios/compare', { ids });
  },
};

// ---- Workspaces ----

export const workspaces = {
  async list(): Promise<Workspace[]> {
    return get<Workspace[]>('/api/workspaces');
  },

  async create(data: { name: string; description: string }): Promise<Workspace> {
    return post<Workspace>('/api/workspaces', data);
  },

  async get(id: string): Promise<Workspace> {
    return get<Workspace>(`/api/workspaces/${id}`);
  },

  async update(id: string, data: { name?: string; description?: string }): Promise<Workspace> {
    return put<Workspace>(`/api/workspaces/${id}`, data);
  },

  async delete(id: string): Promise<void> {
    return del(`/api/workspaces/${id}`);
  },

  async addFile(workspaceId: string, fileId: string): Promise<void> {
    return post(`/api/workspaces/${workspaceId}/files/${fileId}`);
  },

  async removeFile(workspaceId: string, fileId: string): Promise<void> {
    return del(`/api/workspaces/${workspaceId}/files/${fileId}`);
  },
};

export const api = {
  auth,
  files,
  research,
  datasets,
  geo,
  dashboard,
  sources,
  scenarios,
  workspaces,
};

export default api;
