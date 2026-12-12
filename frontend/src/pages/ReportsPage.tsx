import React, { useEffect, useState } from 'react'
import { apiDownload, apiFetch } from '../services/api'
import type { AuditEntry, StatsResponse } from '../types/api'
import { Banner, EmptyState, PageHeader, StatCard } from '../components/ui'

interface EvalData {
  dataset: { user_days: number; malicious_user_days: number }
  protocol: string
  at_threshold: {
    rules_only: Record<string, number>
    ml_only_top5pct: Record<string, number>
    combined: Record<string, number>
  }
  caveats: string[]
}

export function ReportsPage() {
  const [stats, setStats] = useState<StatsResponse | null>(null)
  const [evalData, setEvalData] = useState<EvalData | null>(null)
  const [audit, setAudit] = useState<AuditEntry[]>([])
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    Promise.all([
      apiFetch<StatsResponse>('/api/stats'),
      apiFetch<AuditEntry[]>('/api/audit?limit=50'),
    ])
      .then(([s, a]) => {
        setStats(s)
        setAudit(a)
      })
      .catch((err) => setError(err instanceof Error ? err.message : 'Failed to load reports'))

    apiFetch<EvalData>('/api/evaluation').then(setEvalData).catch(() => setEvalData(null))
  }, [])

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Governance"
        title="Reports & Audit Trail"
        subtitle="Model evaluation, operational statistics, and immutable analyst audit log"
        actions={
          <>
            <button
              type="button"
              onClick={() => apiDownload('/api/export/alerts?format=csv', 'vigil-alerts.csv').catch((e) => setError(e.message))}
              className="vigil-btn-secondary"
            >
              Export Alerts CSV
            </button>
            <button
              type="button"
              onClick={() => apiDownload('/api/export/alerts?format=json', 'vigil-alerts.json').catch((e) => setError(e.message))}
              className="vigil-btn-secondary"
            >
              Export Alerts JSON
            </button>
          </>
        }
      />

      {error && <Banner kind="error">{error}</Banner>}

      {stats && (
        <>
          <div className="grid grid-cols-2 gap-4 lg:grid-cols-3">
            <StatCard label="Total events" value={stats.events.toLocaleString()} />
            <StatCard label="User-days scored" value={stats.user_days.toLocaleString()} accent="blue" />
            <StatCard label="Open alerts" value={stats.alerts_by_status?.open ?? 0} accent="amber" />
          </div>
          <div className="vigil-glass rounded-xl p-5 text-xs">
            <h2 className="text-sm font-semibold text-white mb-2">Operational Summary</h2>
            <p className="text-slate-300">
              Total events: <strong>{stats.events}</strong> · User-days scored: <strong>{stats.user_days}</strong> · Alerts by status:{' '}
              <code>{JSON.stringify(stats.alerts_by_status)}</code>
            </p>
          </div>
        </>
      )}

      {evalData && (
        <div className="vigil-glass rounded-xl p-5 space-y-3 text-xs">
          <h2 className="text-sm font-semibold text-white">Detection Model Evaluation</h2>
          <p className="text-slate-400">{evalData.dataset.user_days} user-days ({evalData.dataset.malicious_user_days} malicious). {evalData.protocol}</p>
          <div className="overflow-x-auto">
            <table className="w-full text-left">
              <thead className="border-b border-slate-800 text-slate-400 uppercase">
                <tr>
                  <th className="py-2 pr-4">Predictor</th>
                  <th className="py-2 pr-4">Precision</th>
                  <th className="py-2 pr-4">Recall</th>
                  <th className="py-2 pr-4">F1</th>
                  <th className="py-2 pr-4">TP / FP / FN</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/80 text-slate-200">
                {[
                  ['Rules only', evalData.at_threshold.rules_only],
                  ['ML only (top 5%)', evalData.at_threshold.ml_only_top5pct],
                  ['Combined (alert)', evalData.at_threshold.combined],
                ].map(([name, m]) => {
                  const row = m as Record<string, number>
                  return (
                    <tr key={String(name)}>
                      <td className="py-2 pr-4 font-medium">{String(name)}</td>
                      <td className="py-2 pr-4">{row.precision}</td>
                      <td className="py-2 pr-4">{row.recall}</td>
                      <td className="py-2 pr-4">{row.f1}</td>
                      <td className="py-2 pr-4 font-mono">{row.tp} / {row.fp} / {row.fn}</td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
          <ul className="list-disc pl-4 text-slate-400 space-y-0.5">
            {evalData.caveats.map((c, i) => <li key={i}>{c}</li>)}
          </ul>
        </div>
      )}

      <div>
        <h2 className="text-base font-semibold text-white mb-3">Audit Log</h2>
        {audit.length === 0 ? (
          <EmptyState title="No audit entries yet" description="Analyst and administrator actions will appear here." />
        ) : (
          <div className="vigil-glass overflow-x-auto rounded-xl">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-slate-800 bg-obsidian-850 text-slate-400 uppercase">
                <tr>
                  <th className="px-4 py-3">When (UTC)</th>
                  <th className="px-4 py-3">Actor</th>
                  <th className="px-4 py-3">Action</th>
                  <th className="px-4 py-3">Target</th>
                  <th className="px-4 py-3">Detail</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/80">
                {audit.map((r) => (
                  <tr key={r.id}>
                    <td className="px-4 py-2.5 font-mono text-slate-400">{r.at.replace('T', ' ').slice(0, 19)}</td>
                    <td className="px-4 py-2.5 text-white">{r.actor}</td>
                    <td className="px-4 py-2.5 font-mono text-aurora-cyan">{r.action}</td>
                    <td className="px-4 py-2.5 text-slate-300">{r.target}</td>
                    <td className="px-4 py-2.5 text-slate-400">{r.detail}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  )
}
