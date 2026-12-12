import React, { useCallback, useEffect, useState } from 'react'
import { Activity, AlertTriangle, Database, Users } from 'lucide-react'
import { apiDownload, apiFetch } from '../services/api'
import type { AlertItem, StatsResponse } from '../types/api'
import { Banner, DistBars, EmptyState, PageHeader, SeverityBadge, StatCard, StatusBadge } from '../components/ui'

export function OverviewPage() {
  const [stats, setStats] = useState<StatsResponse | null>(null)
  const [alerts, setAlerts] = useState<AlertItem[]>([])
  const [statusFilter, setStatusFilter] = useState<string>('open')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [flash, setFlash] = useState<string | null>(null)
  const [reviewing, setReviewing] = useState<{ alert: AlertItem; decision: 'approved' | 'escalated' | 'dismissed' } | null>(null)
  const [reviewNotes, setReviewNotes] = useState('')

  const load = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const qs = statusFilter ? `?status=${encodeURIComponent(statusFilter)}&limit=200` : '?limit=200'
      const [s, a] = await Promise.all([
        apiFetch<StatsResponse>('/api/stats'),
        apiFetch<AlertItem[]>(`/api/alerts${qs}`),
      ])
      setStats(s)
      setAlerts(a)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load overview')
    } finally {
      setLoading(false)
    }
  }, [statusFilter])

  useEffect(() => {
    load()
  }, [load])

  async function submitReview(e: React.FormEvent) {
    e.preventDefault()
    if (!reviewing) return
    try {
      await apiFetch<AlertItem>(`/api/alerts/${reviewing.alert.id}/review`, {
        method: 'POST',
        body: JSON.stringify({ decision: reviewing.decision, notes: reviewNotes.trim() }),
      })
      setFlash(`Alert #${reviewing.alert.id} marked as ${reviewing.decision}.`)
      setReviewing(null)
      setReviewNotes('')
      load()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Review failed')
    }
  }

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Security Operations"
        title="Security Overview & Alerts"
        subtitle="Real-time insider-threat and RansomGuard alert disposition"
        actions={
          <>
            <button
              type="button"
              onClick={() => apiDownload('/api/export/alerts?format=csv', 'vigil-alerts.csv').catch((e) => setError(e.message))}
              className="vigil-btn-secondary"
            >
              Export CSV
            </button>
            <button
              type="button"
              onClick={() => apiDownload('/api/export/alerts?format=json', 'vigil-alerts.json').catch((e) => setError(e.message))}
              className="vigil-btn-secondary"
            >
              Export JSON
            </button>
          </>
        }
      />

      {error && <Banner kind="error">{error}</Banner>}
      {flash && <Banner kind="ok">{flash}</Banner>}

      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        <StatCard label="Events Ingested" value={stats ? stats.events.toLocaleString() : '–'} icon={<Database className="h-4 w-4" />} />
        <StatCard label="User-Days Scored" value={stats ? stats.user_days.toLocaleString() : '–'} accent="blue" icon={<Users className="h-4 w-4" />} />
        <StatCard label="Open Alerts" value={stats?.alerts_by_status?.open ?? 0} accent="amber" icon={<Activity className="h-4 w-4" />} />
        <StatCard label="Critical Alerts" value={stats?.alerts_by_severity?.critical ?? 0} accent="rose" icon={<AlertTriangle className="h-4 w-4" />} />
      </div>

      {stats && (
        <div className="grid gap-4 lg:grid-cols-2">
          <DistBars title="Threat Severity Distribution" data={stats.alerts_by_severity || {}} accent="rose" />
          <DistBars title="Incident / Alert Status Mix" data={stats.alerts_by_status || {}} accent="cyan" />
        </div>
      )}

      <div className="flex items-center justify-between">
        <h2 className="text-base font-semibold text-white">Alert Queue</h2>
        <select
          aria-label="Filter alerts by status"
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="vigil-input w-auto py-1.5 text-xs"
        >
          <option value="open">Open</option>
          <option value="escalated">Escalated</option>
          <option value="approved">Approved</option>
          <option value="dismissed">Dismissed</option>
          <option value="">All statuses</option>
        </select>
      </div>

      {loading ? (
        <div className="py-12 text-center text-sm text-slate-400">Loading alerts…</div>
      ) : alerts.length === 0 ? (
        <EmptyState title="No alerts match this filter" description="Ingest events or switch the status filter to inspect historical alerts." />
      ) : (
        <div className="vigil-glass overflow-x-auto rounded-xl">
          <table className="vigil-table">
            <thead>
              <tr>
                <th>Subject</th>
                <th>Day</th>
                <th>Risk</th>
                <th>Status</th>
                <th>Detection Reasons</th>
                <th>Disposition</th>
              </tr>
            </thead>
            <tbody>
              {alerts.map((a) => (
                <tr key={a.id}>
                  <td>
                    <div className="font-semibold text-white">{a.user_id}</div>
                    <div className="text-xs text-slate-400">{a.department || '—'}</div>
                  </td>
                  <td className="font-mono text-xs text-slate-300">{a.day}</td>
                  <td>
                    <SeverityBadge severity={a.severity} />
                    <div className="mt-1 font-mono text-xs text-slate-300">{a.risk_score}</div>
                  </td>
                  <td>
                    <StatusBadge status={a.status} />
                    {a.reviewed_by && <div className="mt-1 text-[11px] text-slate-400">by {a.reviewed_by}</div>}
                  </td>
                  <td>
                    <ul className="list-disc pl-4 text-xs text-slate-300 space-y-0.5">
                      {a.reasons.map((r, i) => (
                        <li key={i}>{r.message}</li>
                      ))}
                    </ul>
                  </td>
                  <td>
                    <div className="flex flex-wrap gap-1.5">
                      <button
                        type="button"
                        onClick={() => setReviewing({ alert: a, decision: 'approved' })}
                        className="rounded border border-emerald-500/40 bg-emerald-500/10 px-2.5 py-1 text-xs font-medium text-emerald-300 hover:bg-emerald-500/20"
                      >
                        Confirm
                      </button>
                      <button
                        type="button"
                        onClick={() => setReviewing({ alert: a, decision: 'escalated' })}
                        className="rounded border border-amber-500/40 bg-amber-500/10 px-2.5 py-1 text-xs font-medium text-amber-300 hover:bg-amber-500/20"
                      >
                        Escalate
                      </button>
                      <button
                        type="button"
                        onClick={() => setReviewing({ alert: a, decision: 'dismissed' })}
                        className="rounded border border-slate-600 px-2.5 py-1 text-xs font-medium text-slate-300 hover:bg-slate-800"
                      >
                        Dismiss
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {reviewing && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4" role="dialog" aria-modal="true">
          <form onSubmit={submitReview} className="vigil-glass w-full max-w-md rounded-xl p-6 shadow-2xl space-y-4">
            <h3 className="text-base font-semibold text-white">
              Review Alert #{reviewing.alert.id} ({reviewing.decision})
            </h3>
            <p className="text-xs text-slate-400">
              Your authenticated email will be recorded in the audit log as the reviewer.
            </p>
            <textarea
              rows={3}
              placeholder="Optional investigation notes..."
              value={reviewNotes}
              onChange={(e) => setReviewNotes(e.target.value)}
              className="vigil-input"
            />
            <div className="flex justify-end gap-3">
              <button
                type="button"
                onClick={() => { setReviewing(null); setReviewNotes('') }}
                className="vigil-btn-secondary"
              >
                Cancel
              </button>
              <button type="submit" className="vigil-btn-primary text-xs py-2">
                Submit Review
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  )
}
