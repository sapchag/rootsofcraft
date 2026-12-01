import type {
  CalculatorResponse,
  ChatResponse,
  MaterialItem,
  MatchParams,
  MatchResponse,
  ProgramCard,
  ProgramDetail,
  Session,
  SessionCreate,
  SessionCreated,
} from '../types';

export const API_URL: string = import.meta.env.VITE_API_URL ?? 'http://localhost:8000';

const TOKEN_KEY = 'korni_token';
const ROLE_KEY = 'korni_role';

export function getToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}

export function setToken(token: string): void {
  localStorage.setItem(TOKEN_KEY, token);
}

export function clearToken(): void {
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem(ROLE_KEY);
}

export function setRole(role: UserProfile): void {
  localStorage.setItem(ROLE_KEY, JSON.stringify(role));
}

export function getStoredRole(): UserProfile | null {
  const raw = localStorage.getItem(ROLE_KEY);
  if (!raw) return null;
  try {
    return JSON.parse(raw) as UserProfile;
  } catch {
    return null;
  }
}

export interface UserProfile {
  id: number;
  full_name: string;
  email: string;
  role: string;
  org_name?: string | null;
  is_admin: boolean;
}

async function request<T>(path: string, options: RequestInit = {}, auth = true): Promise<T> {
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 30000);

  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
  };
  if (auth) {
    const token = getToken();
    if (token) headers['Authorization'] = `Bearer ${token}`;
  }

  let res: Response;
  try {
    res = await fetch(`${API_URL}${path}`, {
      ...options,
      headers: { ...headers, ...(options.headers ?? {}) },
      signal: controller.signal,
    });
  } catch (err) {
    clearTimeout(timeout);
    if (err instanceof DOMException && err.name === 'AbortError') {
      throw new Error('Время ожидания ответа истекло');
    }
    throw new Error('Ошибка сети. Проверьте соединение с сервером.');
  }
  clearTimeout(timeout);

  if (res.status === 204) {
    return undefined as T;
  }

  if (!res.ok) {
    let detail = `Ошибка запроса (${res.status})`;
    try {
      const body = await res.json();
      if (body && typeof body.detail === 'string') detail = body.detail;
      else if (body && Array.isArray(body.detail)) detail = body.detail.map((d: { msg?: string }) => d.msg).join(', ');
    } catch {
      /* ignore parse errors */
    }
    throw new Error(detail);
  }
  return (await res.json()) as T;
}

export const api = {
  // ==== Авторизация (публичные маршруты) ====
  register: (body: {
    full_name: string;
    email: string;
    password: string;
    role: string;
    org_name?: string;
  }) => request('/api/v1/auth/register', { method: 'POST', body: JSON.stringify(body) }, false),
  login: (body: { email: string; password: string }) =>
    request<{ access_token: string; token_type: string; expires_in: number }>(
      '/api/v1/auth/login',
      { method: 'POST', body: JSON.stringify(body) },
      false,
    ),
  me: () => request<UserProfile>('/api/v1/auth/me'),

  // ==== Публичная витрина (каталог, карточка, материалы) ====
  programs: (params: Record<string, string> = {}) => {
    const qs = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v) qs.set(k, v);
    });
    const q = qs.toString();
    return request<ProgramCard[]>(`/api/v1/programs${q ? `?${q}` : ''}`);
  },
  program: (id: string) => request<ProgramDetail>(`/api/v1/programs/${id}`),
  materials: (program_id: string, material_type?: string) => {
    const qs = new URLSearchParams({ program_id });
    if (material_type) qs.set('material_type', material_type);
    return request<MaterialItem[]>(`/api/v1/materials?${qs.toString()}`);
  },

  // ==== Интерактивные сервисы ====
  match: (body: MatchParams) =>
    request<MatchResponse>('/api/v1/programs/match', { method: 'POST', body: JSON.stringify(body) }),
  chat: (body: { question: string; context: { age: number; participants_count: number; program_id: string } }) =>
    request<ChatResponse>('/api/v1/ai/chat', { method: 'POST', body: JSON.stringify(body) }),
  calculator: (program_id: string, participants_count: number) =>
    request<CalculatorResponse>(`/api/v1/calculator/materials?program_id=${program_id}&participants_count=${participants_count}`),

  // ==== Отчёты ====
  createSession: (body: SessionCreate) =>
    request<SessionCreated>('/api/v1/sessions', { method: 'POST', body: JSON.stringify(body) }),
  sessions: (params: Record<string, string> = {}) => {
    const qs = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v) qs.set(k, v);
    });
    return request<Session[]>(`/api/v1/sessions?${qs.toString()}`);
  },

  // ==== Админ-панель ====
  adminPrograms: () => request<AdminProgram[]>('/api/v1/programs/admin'),
  createProgram: (body: AdminProgramCreate) =>
    request<ProgramDetail>('/api/v1/programs', { method: 'POST', body: JSON.stringify(body) }),
  publishProgram: (id: string) =>
    request<ProgramDetail>(`/api/v1/programs/${id}/publish`, { method: 'PUT' }),
  createMaterial: (program_id: string, body: { name: string; material_type: string; url: string }) =>
    request<MaterialItem>(`/api/v1/materials?program_id=${program_id}`, { method: 'POST', body: JSON.stringify(body) }),
  deleteMaterial: (material_id: number) =>
    request<void>(`/api/v1/materials/${material_id}`, { method: 'DELETE' }),
  adminSessions: (params: Record<string, string> = {}) => {
    const qs = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v) qs.set(k, v);
    });
    return request<AdminSession[]>(`/api/v1/admin/sessions?${qs.toString()}`);
  },
  adminStats: () => request<AdminStats>('/api/v1/stats/overview'),
};

// ==== Админ-типы ====
export interface AdminProgram {
  id: string;
  title: string;
  description: string;
  age_min: number;
  age_max: number;
  duration_minutes: number;
  tree_type: string | null;
  craft_type: string | null;
  safety_instructions: string;
  status: string;
  materials_count: number;
}

export interface AdminProgramCreate {
  title: string;
  description: string;
  age_min: number;
  age_max: number;
  duration_minutes: number;
  scenario: string;
  tree_type?: string | null;
  craft_type?: string | null;
  required_tools?: string[];
  safety_instructions: string;
}

export interface AdminSession {
  id: string;
  program_id: string;
  program_title?: string | null;
  specialist_id?: number | null;
  specialist_name?: string | null;
  date: string;
  venue: string;
  participants_count: number;
  comment?: string | null;
}

export interface AdminStats {
  programs_total: number;
  programs_published: number;
  specialists_total: number;
  sessions_total: number;
  participants_total: number;
  top_programs: { program_id: string; sessions: number; participants: number }[];
}