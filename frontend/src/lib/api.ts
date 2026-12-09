// Typed fetch client for the ValidAI backend API.
// Base URL comes from VITE_API_URL (default http://localhost:8000).
// Every request carries X-User-Role / X-User-Name headers (see RoleContext).

export type Role = 'Author' | 'QA Reviewer' | 'Administrator'

export interface Project {
  id: string
  name: string
  description: string
  system_type: string
  status: 'Draft' | 'In Review' | 'Approved' | 'Rejected'
}

export interface Requirement {
  id: string
  project_id: string
  req_id: string
  title: string
  description: string
  category: string
  priority: string
  status: string
  acceptance_criteria: string
  version: number
}

export interface AIAnalysis {
  id: string
  kind: string
  model: string
  prompt_version: string
  output: Record<string, unknown> | string
  citations: { source?: string; topic?: string; summary?: string }[] | string[]
  created_at: string
}

export interface Risk {
  id: string
  requirement_id: string
  title: string
  failure_scenario: string
  impact_area: string
  severity: number
  probability: number
  detectability: number
  rps: number
  mitigation: string
  testing_coverage: string
  rationale: string
  status: string
}

export interface TestCase {
  id: string
  requirement_id: string
  risk_id?: string | null
  test_id: string
  type: string
  objective: string
  preconditions: string
  test_data: string
  steps: string[]
  expected_results: string
  actual_results: string
  status: 'Not Run' | 'Pass' | 'Fail' | 'Blocked'
  evidence: string
  reviewer_comments: string
}

export interface RTMRow {
  requirement_id?: string
  req_id?: string
  requirement_title?: string
  title?: string
  risks?: { id: string; title: string }[] | string[]
  tests?: { id: string; test_id: string; status: string }[] | string[]
  test_results?: string[]
  defects?: { id: string; title: string; severity: string; status: string }[] | string[]
  covered?: boolean
}

export interface Defect {
  id: string
  test_case_id: string
  title: string
  description: string
  severity: string
  status: string
}

export interface Approval {
  id: string
  document_type: string
  document_id: string
  status: 'Pending' | 'Approved' | 'Rejected'
  role: string
  reviewer: string
  comments: string
}

export interface AuditLog {
  id: string
  actor: string
  role: string
  action: string
  entity_type: string
  entity_id: string
  details: string
  timestamp: string
  prev_hash: string
  hash: string
}

export interface DashboardData {
  counts: Record<string, number>
  coverage_pct: number
  risk_distribution: Record<string, number>
  test_results: Record<string, number>
  readiness: string
  gaps: string[]
}

export interface KnowledgeItem {
  id: string
  source: string
  topic: string
  summary: string
  guidance: string
}

const BASE = (import.meta.env.VITE_API_URL as string | undefined) || 'http://localhost:8000'

export class ApiError extends Error {
  status: number
  constructor(status: number, message: string) {
    super(message)
    this.status = status
  }
}

export interface RoleHeaders {
  role: Role
  name: string
}

let roleHeaders: RoleHeaders = { role: 'Author', name: 'Demo User' }

export function setRoleHeaders(h: RoleHeaders) {
  roleHeaders = h
}

export function getRoleHeaders() {
  return roleHeaders
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    ...init,
    headers: {
      'Content-Type': 'application/json',
      'X-User-Role': roleHeaders.role,
      'X-User-Name': roleHeaders.name,
      ...(init.headers || {}),
    },
  })
  if (!res.ok) {
    let msg = `Request failed (${res.status})`
    try {
      const body = await res.json()
      msg = body.detail || body.message || msg
    } catch {
      // keep default message
    }
    throw new ApiError(res.status, msg)
  }
  if (res.status === 204) return undefined as T
  return res.json() as Promise<T>
}

export const api = {
  health: () => request<{ status: string }>('/health'),
  listProjects: () => request<Project[]>('/api/v1/projects'),
  createProject: (data: Partial<Project>) =>
    request<Project>('/api/v1/projects', { method: 'POST', body: JSON.stringify(data) }),
  getProject: (id: string) => request<Project>(`/api/v1/projects/${id}`),
  updateProject: (id: string, data: Partial<Project>) =>
    request<Project>(`/api/v1/projects/${id}`, { method: 'PATCH', body: JSON.stringify(data) }),

  listRequirements: (pid: string) => request<Requirement[]>(`/api/v1/projects/${pid}/requirements`),
  createRequirement: (pid: string, data: Partial<Requirement>) =>
    request<Requirement>(`/api/v1/projects/${pid}/requirements`, { method: 'POST', body: JSON.stringify(data) }),
  updateRequirement: (id: string, data: Partial<Requirement>) =>
    request<Requirement>(`/api/v1/requirements/${id}`, { method: 'PATCH', body: JSON.stringify(data) }),
  deleteRequirement: (id: string) =>
    request<void>(`/api/v1/requirements/${id}`, { method: 'DELETE' }),
  aiReview: (pid: string, rid: string) =>
    request<AIAnalysis>(`/api/v1/projects/${pid}/requirements/${rid}/ai-review`, { method: 'POST' }),

  listRisks: (pid: string) => request<Risk[]>(`/api/v1/projects/${pid}/risks`),
  createRisk: (pid: string, data: Partial<Risk>) =>
    request<Risk>(`/api/v1/projects/${pid}/risks`, { method: 'POST', body: JSON.stringify(data) }),
  updateRisk: (id: string, data: Partial<Risk>) =>
    request<Risk>(`/api/v1/risks/${id}`, { method: 'PATCH', body: JSON.stringify(data) }),
  generateRisks: (pid: string) => request<Risk[]>(`/api/v1/projects/${pid}/risks/generate`, { method: 'POST' }),

  listTestCases: (pid: string) => request<TestCase[]>(`/api/v1/projects/${pid}/test-cases`),
  createTestCase: (pid: string, data: Partial<TestCase>) =>
    request<TestCase>(`/api/v1/projects/${pid}/test-cases`, { method: 'POST', body: JSON.stringify(data) }),
  updateTestCase: (id: string, data: Partial<TestCase>) =>
    request<TestCase>(`/api/v1/test-cases/${id}`, { method: 'PATCH', body: JSON.stringify(data) }),
  generateTestCases: (pid: string) => request<TestCase[]>(`/api/v1/projects/${pid}/test-cases/generate`, { method: 'POST' }),

  getRtm: (pid: string) => request<RTMRow[]>(`/api/v1/projects/${pid}/rtm`),
  rtmExportUrl: (pid: string) => `${BASE}/api/v1/projects/${pid}/rtm/export?format=csv`,

  listDefects: (pid: string) => request<Defect[]>(`/api/v1/projects/${pid}/defects`),
  createDefect: (pid: string, data: Partial<Defect>) =>
    request<Defect>(`/api/v1/projects/${pid}/defects`, { method: 'POST', body: JSON.stringify(data) }),
  updateDefect: (id: string, data: Partial<Defect>) =>
    request<Defect>(`/api/v1/defects/${id}`, { method: 'PATCH', body: JSON.stringify(data) }),

  listApprovals: (pid: string) => request<Approval[]>(`/api/v1/projects/${pid}/approvals`),
  createApproval: (pid: string, data: Partial<Approval>) =>
    request<Approval>(`/api/v1/projects/${pid}/approvals`, { method: 'POST', body: JSON.stringify(data) }),
  updateApproval: (id: string, data: Partial<Approval>) =>
    request<Approval>(`/api/v1/approvals/${id}`, { method: 'PATCH', body: JSON.stringify(data) }),

  getAudit: (pid: string) => request<AuditLog[]>(`/api/v1/projects/${pid}/audit`),
  getDashboard: (pid: string) => request<DashboardData>(`/api/v1/projects/${pid}/dashboard`),
  listKnowledge: () => request<KnowledgeItem[]>('/api/v1/knowledge'),
  seedDemo: () => request<Project>('/api/v1/seed/demo', { method: 'POST' }),
}
