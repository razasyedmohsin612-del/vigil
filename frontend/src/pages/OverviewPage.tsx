import React, { useCallback, useEffect, useState } from 'react'
import { apiDownload, apiFetch } from '../services/api'
import type { AlertItem, StatsResponse } from '../types/api'
import { EmptyState, SeverityBadge, StatusBadge } from '../components/ui'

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
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-bold text-white">Security Overview &amp; Alerts</h1>
          <p className="text-xs text-slate-400">Real-time insider-threat and RansomGuard alert disposition</p>
        </div>
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => apiDownload('/api/export/alerts?format=csv', 'vigil-alerts.csv').catch((e) => setError(e.message))}
            className="rounded-lg border border-slate-700 px-3 py-1.5 text-xs font-medium text-slate-200 hover:border-aurora-cyan"
          >
            Export CSV
          </button>
          <button
            type="button"
            onClick={() => apiDownload('/api/export/alerts?format=json', 'vigil-alerts.json').catch((e) => setError(e.message))}
            className="rounded-lg border border-slate-700 px-3 py-1.5 text-xs font-medium text-slate-200 hover:border-aurora-cyan"
          >
            Export JSON
          </button>
        </div>
      </div>

      {error && <div className="rounded-lg border border-rose-500/40 bg-rose-500/10 px-4 py-3 text-sm text-rose-300">{error}</div>}
      {flash && <div className="rounded-lg border border-emerald-500/40 bg-emerald-500/10 px-4 py-3 text-sm text-emerald-300">{flash}</div>}

      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        <div className="rounded-xl border border-slate-800 bg-obsidian-900 p-4">
          <p className="text-xs text-slate-400">Events Ingested</p>
          <p className="mt-1 text-2xl font-bold text-white">{stats ? stats.events.toLocaleString() : '–'}</p>
        </div>
        <div className="rounded-xl border border-slate-800 bg-obsidian-900 p-4">
          <p className="text-xs text-slate-400">User-Days Scored</p>
          <p className="mt-1 text-2xl font-bold text-white">{stats ? stats.user_days.toLocaleString() : '–'}</p>
        </div>
        <div className="rounded-xl border border-slate-800 bg-obsidian-900 p-4">
          <p className="text-xs text-slate-400">Open Alerts</p>
          <p className="mt-1 text-2xl font-bold text-amber-300">{stats?.alerts_by_status?.open ?? 0}</p>
        </div>
        <div className="rounded-xl border border-slate-800 bg-obsidian-900 p-4">
          <p className="text-xs text-slate-400">Critical Alerts</p>
          <p className="mt-1 text-2xl font-bold text-rose-300">{stats?.alerts_by_severity?.critical ?? 0}</p>
        </div>
      </div>

      <div className="flex items-center justify-between">
        <h2 className="text-base font-semibold text-white">Alert Queue</h2>
        <select
          aria-label="Filter alerts by status"
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="rounded-lg border border-slate-700 bg-obsidian-900 px-3 py-1.5 text-xs text-slate-200"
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
        <div className="overflow-x-auto rounded-xl border border-slate-800 bg-obsidian-900">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-slate-800 bg-obsidian-850 text-xs uppercase text-slate-400">
              <tr>
                <th className="px-4 py-3">Subject</th>
                <th className="px-4 py-3">Day</th>
                <th className="px-4 py-3">Risk</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Detection Reasons</th>
                <th className="px-4 py-3">Disposition</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/80">
              {alerts.map((a) => (
                <tr key={a.id} className="hover:bg-obsidian-850/40">
                  <td className="px-4 py-3">
                    <div className="font-semibold text-white">{a.user_id}</div>
                    <div className="text-xs text-slate-400">{a.department || '—'}</div>
                  </td>
                  <td className="px-4 py-3 font-mono text-xs text-slate-300">{a.day}</td>
                  <td className="px-4 py-3">
                    <SeverityBadge severity={a.severity} />
                    <div className="mt-1 font-mono text-xs text-slate-300">{a.risk_score}</div>
                  </td>
                  <td className="px-4 py-3">
                    <StatusBadge status={a.status} />
                    {a.reviewed_by && <div className="mt-1 text-[11px] text-slate-400">by {a.reviewed_by}</div>}
                  </td>
                  <td className="px-4 py-3">
                    <ul className="list-disc pl-4 text-xs text-slate-300 space-y-0.5">
                      {a.reasons.map((r, i) => (
                        <li key={i}>{r.message}</li>
                      ))}
                    </ul>
                  </td>
                  <td className="px-4 py-3">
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
          <form onSubmit={submitReview} className="w-full max-w-md rounded-xl border border-slate-700 bg-obsidian-900 p-6 shadow-2xl space-y-4">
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
              className="w-full rounded-lg border border-slate-700 bg-obsidian-950 p-3 text-sm text-white focus:border-aurora-cyan focus:outline-none"
            />
            <div className="flex justify-end gap-3">
              <button
                type="button"
                onClick={() => { setReviewing(null); setReviewNotes('') }}
                className="rounded-lg border border-slate-700 px-3.5 py-2 text-xs text-slate-300"
              >
                Cancel
              </button>
              <button type="submit" className="rounded-lg bg-aurora-cyan px-4 py-2 text-xs font-semibold text-obsidian-950">
                Submit Review
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  )
}
