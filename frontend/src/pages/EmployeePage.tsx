import React, { useEffect, useState } from 'react'
import { apiFetch } from '../services/api'
import type { EmployeeSelfView } from '../types/api'

export function EmployeePage() {
  const [data, setData] = useState<EmployeeSelfView | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    apiFetch<EmployeeSelfView>('/api/employee/me')
      .then(setData)
      .catch((err) => setError(err instanceof Error ? err.message : 'Failed to load account'))
  }, [])

  return (
    <div className="space-y-6 max-w-3xl">
      <div>
        <h1 className="text-xl font-bold text-white">My Account &amp; Assigned Devices</h1>
        <p className="text-xs text-slate-400">Employee self-service view scoped strictly to your own account</p>
      </div>

      {error && <div className="rounded-lg border border-rose-500/40 bg-rose-500/10 px-4 py-3 text-sm text-rose-300">{error}</div>}

      {data && (
        <div className="space-y-4">
          <div className="rounded-xl border border-slate-800 bg-obsidian-900 p-5 text-sm space-y-1">
            <p className="text-white font-semibold">{data.account.full_name}</p>
            <p className="text-slate-400">{data.account.email}</p>
            <p className="text-xs font-mono text-aurora-cyan uppercase pt-1">Role: {data.account.role}</p>
          </div>

          {data.subject && (
            <div className="rounded-xl border border-slate-800 bg-obsidian-900 p-5 text-xs space-y-1">
              <p className="font-semibold text-white">Monitored Subject Profile</p>
              <p className="text-slate-300">Subject Key: <code>{data.subject.subject_key}</code></p>
              <p className="text-slate-400">Department: {data.subject.department || '—'} · Role: {data.subject.role || '—'}</p>
            </div>
          )}

          <div className="rounded-xl border border-slate-800 bg-obsidian-900 p-5 text-xs">
            <p className="font-semibold text-white mb-2">Assigned Devices ({data.devices.length})</p>
            {data.devices.length === 0 ? (
              <p className="text-slate-400">No endpoint devices assigned to your account.</p>
            ) : (
              <ul className="space-y-2">
                {data.devices.map((d) => (
                  <li key={d.device_key} className="rounded border border-slate-800 bg-obsidian-950 p-3 flex justify-between">
                    <span className="font-mono text-aurora-cyan">{d.device_key}</span>
                    <span className="text-slate-300">{d.hostname || 'Workstation'} ({d.os_name} {d.os_version})</span>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </div>
      )}
    </div>
  )
}
