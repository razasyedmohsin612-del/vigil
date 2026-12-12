export type Role = 'administrator' | 'security_analyst' | 'employee'

export interface User {
  id: number
  organization_id: number
  subject_id: number | null
  email: string
  full_name: string
  role: Role
  is_active: boolean
  created_at: string
}

export interface Organization {
  id: number
  name: string
  slug: string
  created_at: string
}

export interface StatsResponse {
  events: number
  user_days: number
  alerts_by_status: Record<string, number>
  alerts_by_severity: Record<string, number>
}

export interface ReasonItem {
  source: string
  rule?: string
  points?: number
  message: string
}

export interface AlertItem {
  id: number
  user_id: string
  department: string
  day: string
  risk_score: number
  severity: 'low' | 'medium' | 'high' | 'critical'
  status: 'open' | 'approved' | 'dismissed' | 'escalated'
  reasons: ReasonItem[]
  created_at: string
  reviewed_by: string | null
  review_notes: string
  reviewed_at: string | null
}

export interface IncidentItem {
  id: number
  incident_key: string
  title: string
  description: string
  severity: 'low' | 'medium' | 'high' | 'critical'
  status: 'new' | 'investigating' | 'contained' | 'resolved' | 'closed'
  category: string
  detection_source: string
  subject_key: string | null
  device_key: string | null
  assigned_to: string | null
  resolution_summary: string
  created_by: string
  created_at: string
  updated_at: string
  closed_at: string | null
}

export interface IncidentDetail {
  incident: IncidentItem
  alerts: Array<AlertItem & { correlation_reason: string; confidence: number; link_status: string }>
  events: Array<{
    id: number
    timestamp: string
    user_id: string
    event_type: string
    device_id: string
    resource: string
    origin: 'simulated' | 'endpoint_agent'
    size_mb: number
    file_ext: string
  }>
  event_origins: Record<string, number>
  notes: Array<{
    id: number
    author: string
    note_type: string
    content: string
    created_at: string
  }>
  containments: ContainmentAction[]
  timeline: Array<{
    at: string
    kind: string
    title: string
    detail: string
    actor: string
  }>
}

export interface ContainmentAction {
  id: number
  alert_id: number
  incident_id: number | null
  device_id: number | null
  action_type: string
  status: 'pending_approval' | 'approved' | 'rejected'
  requested_by: string
  decided_by: string | null
  notes: string
  created_at: string
  decided_at: string | null
}

export interface EndpointAgentItem {
  agent_id: number
  device_id: number
  device_key: string
  hostname: string
  os_name: string
  os_version: string
  agent_version: string
  status: 'online' | 'offline' | 'registered' | 'revoked'
  last_seen_at: string | null
}

export interface ProtectedFolderItem {
  id: number
  device_id: number | null
  path: string
  is_active: boolean
  created_by: string
  created_at: string
}

export interface DeviceItem {
  id: number
  device_key: string
  hostname: string
  os_name: string
  os_version: string
  subject_id: number | null
  created_at: string
}

export interface KnowledgeDoc {
  id: number
  title: string
  filename: string
  content_type: string
  category: string
  sha256: string
  chunk_count: number
  uploaded_by: string
  created_at: string
}

export interface EvidenceRef {
  source_type: string
  ref_id: string
  title: string
  filename?: string
  page_number?: number | null
  score: number
  excerpt: string
}

export interface CopilotAnalysis {
  summary: string
  observed_facts: string[]
  ai_interpretations: string[]
  recommended_steps: string[]
  suggested_containment: string[]
  uncertainty_note: string
}

export interface CopilotResponse {
  id: number | null
  status: string
  cached: boolean
  model_used: string
  reason?: string
  analysis: CopilotAnalysis | null
  evidence_refs: EvidenceRef[]
}

export interface PQCKeyItem {
  id: number
  algorithm: 'ML-KEM-768' | 'ML-DSA-65'
  label: string
  fingerprint: string
  public_key_b64: string
  created_by: string
  created_at: string
}

export interface AuditEntry {
  id: number
  at: string
  actor: string
  action: string
  target: string
  detail: string
}

export interface EmployeeSelfView {
  account: { id: number; email: string; full_name: string; role: Role }
  subject: { subject_key: string; display_name: string; department: string; role: string } | null
  devices: Array<{ device_key: string; hostname: string; os_name: string; os_version: string }>
}

export interface ContactMessageItem {
  id: number
  at: string
  updated_at: string | null
  name: string
  email: string
  company: string
  subject: string
  message: string
  is_read: boolean
  read_at: string | null
  email_status: 'pending' | 'sent' | 'failed' | 'skipped'
  email_provider_id: string | null
  email_error: string
  email_sent_at: string | null
}

export interface ContactInboxStats {
  total: number
  unread: number
  read: number
  email_failed: number
}
