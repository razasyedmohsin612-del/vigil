import React, { useCallback, useEffect, useState } from 'react'
import { apiFetch } from '../services/api'
import type { CopilotResponse, IncidentDetail, IncidentItem } from '../types/api'
import { EmptyState, OriginBadge, SeverityBadge, StatusBadge } from '../components/ui'

export function IncidentsPage() {
  const [items, setItems] = useState<IncidentItem[]>([])
  const [total, setTotal] = useState(0)
  const [q, setQ] = useState('')
  const [statusFilter, setStatusFilter] = useState('')
  const [sevFilter, setSevFilter] = useState('')
  const [detail, setDetail] = useState<IncidentDetail | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [flash, setFlash] = useState<string | null>(null)

  const [editState, setEditState] = useState({ status: '', severity: '', assigned_to: '', resolution_summary: '' })
  const [noteForm, setNoteForm] = useState({ note_type: 'finding', content: '' })
  const [aiPrompt, setAiPrompt] = useState('Summarize this incident, explain correlated alerts, and recommend investigation steps.')
  const [aiResult, setAiResult] = useState<CopilotResponse | null>(null)
  const [aiLoading, setAiLoading] = useState(false)

  const load = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const params = new URLSearchParams()
      if (q.trim()) params.set('q', q.trim())
      if (statusFilter) params.set('status', statusFilter)
      if (sevFilter) params.set('severity', sevFilter)
      const data = await apiFetch<{ total: number; items: IncidentItem[] }>(`/api/incidents?${params.toString()}`)
      setItems(data.items)
      setTotal(data.total)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load incidents')
    } finally {
      setLoading(false)
    }
  }, [q, statusFilter, sevFilter])

  useEffect(() => {
    load()
  }, [load])

  async function openDetail(id: number) {
    try {
      const d = await apiFetch<IncidentDetail>(`/api/incidents/${id}`)
      setDetail(d)
      setAiResult(null)
      setEditState({
        status: d.incident.status,
        severity: d.incident.severity,
        assigned_to: d.incident.assigned_to || '',
        resolution_summary: d.incident.resolution_summary || '',
      })
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load incident detail')
    }
  }

  async function runCorrelation() {
    setError(null)
    try {
      const res = await apiFetch<{ incidents_created: number; incidents_updated: number; alerts_linked: number }>(
        '/api/incidents/correlate',
        { method: 'POST' },
      )
      setFlash(`Correlation complete: ${res.incidents_created} created, ${res.alerts_linked} alerts linked.`)
      load()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Correlation failed')
    }
  }

  async function saveIncidentUpdate(e: React.FormEvent) {
    e.preventDefault()
    if (!detail) return
    try {
      await apiFetch(`/api/incidents/${detail.incident.id}`, {
        method: 'PATCH',
        body: JSON.stringify(editState),
      })
      setFlash(`Updated ${detail.incident.incident_key}.`)
      await Promise.all([openDetail(detail.incident.id), load()])
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Update failed')
    }
  }

  async function addNote(e: React.FormEvent) {
    e.preventDefault()
    if (!detail) return
    try {
      await apiFetch(`/api/incidents/${detail.incident.id}/notes`, {
        method: 'POST',
        body: JSON.stringify(noteForm),
      })
      setNoteForm({ note_type: 'finding', content: '' })
      openDetail(detail.incident.id)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to add note')
    }
  }

  async function requestContainment(actionType: 'isolate_folder' | 'lock_agent_sync' | 'quarantine_alert') {
    if (!detail) return
    try {
      await apiFetch(`/api/incidents/${detail.incident.id}/containment`, {
        method: 'POST',
        body: JSON.stringify({ action_type: actionType, notes: 'Requested from SOC Incident Investigation' }),
      })
      setFlash(`Containment request '${actionType}' submitted for approval.`)
      openDetail(detail.incident.id)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Containment request failed')
    }
  }

  async function decideContainment(cid: number, decision: 'approved' | 'rejected') {
    if (!detail) return
    try {
      await apiFetch(`/api/ransomguard/containment/${cid}/decide`, {
        method: 'POST',
        body: JSON.stringify({ decision, notes: `Decided in ${detail.incident.incident_key}` }),
      })
      setFlash(`Containment #${cid} ${decision}.`)
      openDetail(detail.incident.id)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Decision failed')
    }
  }

  async function analyzeWithCopilot() {
    if (!detail) return
    setAiLoading(true)
    try {
      const res = await apiFetch<CopilotResponse>(`/api/copilot/incidents/${detail.incident.id}/analyze`, {
        method: 'POST',
        body: JSON.stringify({ prompt: aiPrompt }),
      })
      setAiResult(res)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Copilot request failed')
    } finally {
      setAiLoading(false)
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-bold text-white">Incidents &amp; Threat Correlation</h1>
          <p className="text-xs text-slate-400">Deterministic alert clustering, timelines, and analyst-approved containment ({total} total)</p>
        </div>
        <button
          type="button"
          onClick={runCorrelation}
          className="rounded-lg bg-aurora-cyan px-4 py-2 text-xs font-semibold text-obsidian-950 hover:bg-cyan-300"
        >
          Correlate Open Alerts
        </button>
      </div>

      {error && <div className="rounded-lg border border-rose-500/40 bg-rose-500/10 px-4 py-3 text-sm text-rose-300">{error}</div>}
      {flash && <div className="rounded-lg border border-emerald-500/40 bg-emerald-500/10 px-4 py-3 text-sm text-emerald-300">{flash}</div>}

      <div className="flex flex-wrap gap-3">
        <input
          placeholder="Search key, title, subject…"
          value={q}
          onChange={(e) => setQ(e.target.value)}
          className="rounded-lg border border-slate-700 bg-obsidian-900 px-3 py-1.5 text-sm text-white placeholder-slate-500"
        />
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="rounded-lg border border-slate-700 bg-obsidian-900 px-3 py-1.5 text-xs text-slate-200"
        >
          <option value="">All statuses</option>
          <option value="new">New</option>
          <option value="investigating">Investigating</option>
          <option value="contained">Contained</option>
          <option value="resolved">Resolved</option>
          <option value="closed">Closed</option>
        </select>
        <select
          value={sevFilter}
          onChange={(e) => setSevFilter(e.target.value)}
          className="rounded-lg border border-slate-700 bg-obsidian-900 px-3 py-1.5 text-xs text-slate-200"
        >
          <option value="">All severities</option>
          <option value="critical">Critical</option>
          <option value="high">High</option>
          <option value="medium">Medium</option>
          <option value="low">Low</option>
        </select>
      </div>

      {loading ? (
        <div className="py-10 text-center text-sm text-slate-400">Loading incidents…</div>
      ) : items.length === 0 ? (
        <EmptyState title="No incidents found" description="Click 'Correlate Open Alerts' to cluster open alerts into incidents." />
      ) : (
        <div className="overflow-x-auto rounded-xl border border-slate-800 bg-obsidian-900">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-slate-800 bg-obsidian-850 text-xs uppercase text-slate-400">
              <tr>
                <th className="px-4 py-3">Key</th>
                <th className="px-4 py-3">Title</th>
                <th className="px-4 py-3">Severity</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Source</th>
                <th className="px-4 py-3">Assignee</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/80">
              {items.map((inc) => (
                <tr
                  key={inc.id}
                  onClick={() => openDetail(inc.id)}
                  className="cursor-pointer hover:bg-obsidian-850/60"
                >
                  <td className="px-4 py-3 font-mono text-xs text-aurora-cyan">{inc.incident_key}</td>
                  <td className="px-4 py-3 font-medium text-white">{inc.title}</td>
                  <td className="px-4 py-3"><SeverityBadge severity={inc.severity} /></td>
                  <td className="px-4 py-3"><StatusBadge status={inc.status} /></td>
                  <td className="px-4 py-3"><OriginBadge origin={inc.detection_source} /></td>
                  <td className="px-4 py-3 text-xs text-slate-300">{inc.assigned_to || 'Unassigned'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {detail && (
        <div className="rounded-xl border border-slate-700 bg-obsidian-900 p-6 space-y-6">
          <div className="flex flex-wrap items-start justify-between gap-4 border-b border-slate-800 pb-4">
            <div>
              <p className="font-mono text-xs text-aurora-cyan">{detail.incident.incident_key}</p>
              <h2 className="text-lg font-bold text-white">{detail.incident.title}</h2>
              <div className="mt-2 flex flex-wrap items-center gap-2 text-xs text-slate-400">
                <span>Subject: <strong className="text-slate-200">{detail.incident.subject_key || 'N/A'}</strong></span>
                <span>• Device: <strong className="text-slate-200">{detail.incident.device_key || 'N/A'}</strong></span>
                {Object.entries(detail.event_origins).map(([orig, count]) => (
                  <span key={orig} className="inline-flex items-center gap-1">
                    <OriginBadge origin={orig} /> <span>({count})</span>
                  </span>
                ))}
              </div>
            </div>
            <button
              type="button"
              onClick={() => setDetail(null)}
              className="rounded-lg border border-slate-700 px-3 py-1.5 text-xs text-slate-300 hover:text-white"
            >
              Close
            </button>
          </div>

          <form onSubmit={saveIncidentUpdate} className="grid gap-3 sm:grid-cols-4 items-end">
            <div>
              <label className="block text-xs text-slate-400 mb-1">Status</label>
              <select
                value={editState.status}
                onChange={(e) => setEditState({ ...editState, status: e.target.value })}
                className="w-full rounded-lg border border-slate-700 bg-obsidian-950 px-3 py-2 text-xs text-white"
              >
                <option value="new">new</option>
                <option value="investigating">investigating</option>
                <option value="contained">contained</option>
                <option value="resolved">resolved</option>
                <option value="closed">closed</option>
              </select>
            </div>
            <div>
              <label className="block text-xs text-slate-400 mb-1">Severity</label>
              <select
                value={editState.severity}
                onChange={(e) => setEditState({ ...editState, severity: e.target.value })}
                className="w-full rounded-lg border border-slate-700 bg-obsidian-950 px-3 py-2 text-xs text-white"
              >
                <option value="critical">critical</option>
                <option value="high">high</option>
                <option value="medium">medium</option>
                <option value="low">low</option>
              </select>
            </div>
            <div>
              <label className="block text-xs text-slate-400 mb-1">Assign analyst (email)</label>
              <input
                type="email"
                value={editState.assigned_to}
                onChange={(e) => setEditState({ ...editState, assigned_to: e.target.value })}
                placeholder="analyst@company.com"
                className="w-full rounded-lg border border-slate-700 bg-obsidian-950 px-3 py-2 text-xs text-white"
              />
            </div>
            <button type="submit" className="rounded-lg bg-aurora-cyan px-4 py-2 text-xs font-semibold text-obsidian-950">
              Update Incident
            </button>
          </form>

          <div className="grid gap-6 lg:grid-cols-2">
            <div>
              <h3 className="text-sm font-semibold text-white mb-2">Correlated Alerts ({detail.alerts.length})</h3>
              <ul className="space-y-2 text-xs">
                {detail.alerts.map((a) => (
                  <li key={a.id} className="rounded-lg border border-slate-800 bg-obsidian-950 p-3">
                    <div className="flex items-center justify-between">
                      <span className="font-semibold text-white">Alert #{a.id} · Score {a.risk_score}</span>
                      <SeverityBadge severity={a.severity} />
                    </div>
                    <p className="mt-1 text-slate-400">{a.correlation_reason}</p>
                  </li>
                ))}
              </ul>
            </div>

            <div>
              <div className="flex items-center justify-between mb-2">
                <h3 className="text-sm font-semibold text-white">Containment Workflow</h3>
                <button
                  type="button"
                  onClick={() => requestContainment('isolate_folder')}
                  className="rounded border border-amber-500/40 bg-amber-500/10 px-2.5 py-1 text-xs text-amber-300 hover:bg-amber-500/20"
                >
                  Request Isolate Folder
                </button>
              </div>
              {detail.containments.length === 0 ? (
                <p className="text-xs text-slate-400">No containment requests for this incident.</p>
              ) : (
                <ul className="space-y-2 text-xs">
                  {detail.containments.map((c) => (
                    <li key={c.id} className="rounded-lg border border-slate-800 bg-obsidian-950 p-3 flex items-center justify-between gap-2">
                      <div>
                        <span className="font-mono text-white">{c.action_type}</span>{' '}
                        <StatusBadge status={c.status} />
                        <div className="mt-1 text-slate-400">Requested by {c.requested_by}</div>
                      </div>
                      {c.status === 'pending_approval' && (
                        <div className="flex gap-1.5">
                          <button
                            type="button"
                            onClick={() => decideContainment(c.id, 'approved')}
                            className="rounded bg-emerald-500/20 px-2.5 py-1 text-emerald-300"
                          >
                            Approve
                          </button>
                          <button
                            type="button"
                            onClick={() => decideContainment(c.id, 'rejected')}
                            className="rounded bg-rose-500/20 px-2.5 py-1 text-rose-300"
                          >
                            Reject
                          </button>
                        </div>
                      )}
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </div>

          <div className="border-t border-slate-800 pt-4">
            <h3 className="text-sm font-semibold text-white mb-2">Chronological Timeline</h3>
            <ul className="space-y-1.5 text-xs text-slate-300 max-h-52 overflow-y-auto">
              {detail.timeline.map((t, idx) => (
                <li key={idx} className="flex gap-3">
                  <span className="font-mono text-slate-500 shrink-0">{t.at.replace('T', ' ').slice(0, 19)}</span>
                  <span><strong className="text-white">{t.title}</strong> — {t.detail}</span>
                </li>
              ))}
            </ul>

            <form onSubmit={addNote} className="mt-4 flex flex-wrap gap-2">
              <select
                value={noteForm.note_type}
                onChange={(e) => setNoteForm({ ...noteForm, note_type: e.target.value })}
                className="rounded-lg border border-slate-700 bg-obsidian-950 px-3 py-2 text-xs text-white"
              >
                <option value="finding">finding</option>
                <option value="evidence">evidence</option>
                <option value="decision">decision</option>
                <option value="note">note</option>
              </select>
              <input
                required
                minLength={2}
                placeholder="Add investigation note…"
                value={noteForm.content}
                onChange={(e) => setNoteForm({ ...noteForm, content: e.target.value })}
                className="flex-1 min-w-[200px] rounded-lg border border-slate-700 bg-obsidian-950 px-3 py-2 text-xs text-white"
              />
              <button type="submit" className="rounded-lg border border-slate-600 px-3.5 py-2 text-xs font-medium text-white hover:border-aurora-cyan">
                Add Note
              </button>
            </form>
          </div>

          <div className="border-t border-slate-800 pt-4">
            <h3 className="text-sm font-semibold text-white">AI Security Copilot (Grounded Investigation)</h3>
            <div className="mt-2 flex flex-wrap gap-2">
              <input
                value={aiPrompt}
                onChange={(e) => setAiPrompt(e.target.value)}
                className="flex-1 min-w-[240px] rounded-lg border border-slate-700 bg-obsidian-950 px-3 py-2 text-xs text-white"
              />
              <button
                type="button"
                disabled={aiLoading}
                onClick={analyzeWithCopilot}
                className="rounded-lg bg-indigo-500 px-4 py-2 text-xs font-semibold text-white hover:bg-indigo-400 disabled:opacity-60"
              >
                {aiLoading ? 'Analyzing…' : 'Analyze Incident'}
              </button>
            </div>
            {aiResult && (
              <div className="mt-3 rounded-lg border border-slate-800 bg-obsidian-950 p-4 text-xs space-y-2">
                {aiResult.status !== 'completed' || !aiResult.analysis ? (
                  <p className="text-amber-300">
                    Copilot status: <code>{aiResult.status}</code> — {aiResult.reason}
                  </p>
                ) : (
                  <>
                    <p className="text-white font-medium">{aiResult.analysis.summary}</p>
                    <div>
                      <p className="font-semibold text-aurora-cyan">Observed Facts:</p>
                      <ul className="list-disc pl-4 text-slate-300">{aiResult.analysis.observed_facts.map((f, i) => <li key={i}>{f}</li>)}</ul>
                    </div>
                    <div>
                      <p className="font-semibold text-indigo-300">AI Interpretations (Advisory):</p>
                      <ul className="list-disc pl-4 text-slate-300">{aiResult.analysis.ai_interpretations.map((f, i) => <li key={i}>{f}</li>)}</ul>
                    </div>
                    <div>
                      <p className="font-semibold text-slate-200">Evidence References ({aiResult.evidence_refs.length}):</p>
                      <ul className="list-disc pl-4 text-slate-400">{aiResult.evidence_refs.map((r, i) => <li key={i}><code>{r.ref_id}</code> {r.title}</li>)}</ul>
                    </div>
                  </>
                )}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  )
}
