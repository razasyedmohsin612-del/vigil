import React, { useCallback, useEffect, useState } from 'react'
import { useAuth } from '../features/auth/AuthContext'
import { apiFetch } from '../services/api'
import type { ContainmentAction, EndpointAgentItem, ProtectedFolderItem } from '../types/api'
import { ConfirmDialog, EmptyState, OriginBadge, StatusBadge } from '../components/ui'

export function EndpointsPage() {
  const { hasRole } = useAuth()
  const isAdmin = hasRole('administrator')

  const [agents, setAgents] = useState<EndpointAgentItem[]>([])
  const [folders, setFolders] = useState<ProtectedFolderItem[]>([])
  const [rgStatus, setRgStatus] = useState<{
    endpoint_events: number
    simulated_events: number
    containment_actions: ContainmentAction[]
  } | null>(null)
  const [newPath, setNewPath] = useState('')
  const [confirmDel, setConfirmDel] = useState<ProtectedFolderItem | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [flash, setFlash] = useState<string | null>(null)

  const load = useCallback(async () => {
    setError(null)
    try {
      const [ag, fl, rg] = await Promise.all([
        apiFetch<EndpointAgentItem[]>('/api/agents'),
        apiFetch<ProtectedFolderItem[]>('/api/protected-folders'),
        apiFetch<{ endpoint_events: number; simulated_events: number; containment_actions: ContainmentAction[] }>(
          '/api/ransomguard/status',
        ),
      ])
      setAgents(ag)
      setFolders(fl)
      setRgStatus(rg)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load endpoint monitoring')
    }
  }, [])

  useEffect(() => {
    load()
  }, [load])

  async function addFolder(e: React.FormEvent) {
    e.preventDefault()
    setError(null)
    try {
      await apiFetch('/api/protected-folders', {
        method: 'POST',
        body: JSON.stringify({ path: newPath.trim() }),
      })
      setNewPath('')
      setFlash('Protected folder added.')
      load()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to add protected folder')
    }
  }

  async function removeFolder() {
    if (!confirmDel) return
    try {
      await apiFetch(`/api/protected-folders/${confirmDel.id}`, { method: 'DELETE' })
      setFlash(`Removed protected folder ${confirmDel.path}.`)
      setConfirmDel(null)
      load()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to remove folder')
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold text-white">Endpoint Monitoring &amp; RansomGuard</h1>
        <p className="text-xs text-slate-400">
          macOS agent uses polling-based protected-folder monitoring. Containment requires analyst approval; no automatic file deletion or process killing.
        </p>
      </div>

      {error && <div className="rounded-lg border border-rose-500/40 bg-rose-500/10 px-4 py-3 text-sm text-rose-300">{error}</div>}
      {flash && <div className="rounded-lg border border-emerald-500/40 bg-emerald-500/10 px-4 py-3 text-sm text-emerald-300">{flash}</div>}

      {rgStatus && (
        <div className="grid grid-cols-2 gap-4 sm:grid-cols-3">
          <div className="rounded-xl border border-slate-800 bg-obsidian-900 p-4">
            <p className="text-xs text-slate-400">Genuine Endpoint Events</p>
            <div className="mt-1 flex items-center gap-2">
              <span className="text-2xl font-bold text-white">{rgStatus.endpoint_events}</span>
              <OriginBadge origin="endpoint_agent" />
            </div>
          </div>
          <div className="rounded-xl border border-slate-800 bg-obsidian-900 p-4">
            <p className="text-xs text-slate-400">Simulated Org Events</p>
            <div className="mt-1 flex items-center gap-2">
              <span className="text-2xl font-bold text-white">{rgStatus.simulated_events}</span>
              <OriginBadge origin="simulated" />
            </div>
          </div>
          <div className="rounded-xl border border-slate-800 bg-obsidian-900 p-4">
            <p className="text-xs text-slate-400">Registered Agents</p>
            <p className="mt-1 text-2xl font-bold text-aurora-cyan">{agents.length}</p>
          </div>
        </div>
      )}

      <div>
        <h2 className="text-base font-semibold text-white mb-3">Registered macOS Agents</h2>
        {agents.length === 0 ? (
          <EmptyState title="No endpoint agents registered" description="Administrators can register macOS devices in the Administration panel." />
        ) : (
          <div className="overflow-x-auto rounded-xl border border-slate-800 bg-obsidian-900">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-800 bg-obsidian-850 text-xs uppercase text-slate-400">
                <tr>
                  <th className="px-4 py-3">Device Key</th>
                  <th className="px-4 py-3">Hostname</th>
                  <th className="px-4 py-3">OS</th>
                  <th className="px-4 py-3">Agent</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3">Last Heartbeat</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/80">
                {agents.map((a) => (
                  <tr key={a.agent_id}>
                    <td className="px-4 py-3 font-mono text-xs text-white">{a.device_key}</td>
                    <td className="px-4 py-3 text-xs text-slate-300">{a.hostname || '—'}</td>
                    <td className="px-4 py-3 text-xs text-slate-300">{a.os_name} {a.os_version}</td>
                    <td className="px-4 py-3 font-mono text-xs text-slate-300">{a.agent_version}</td>
                    <td className="px-4 py-3"><StatusBadge status={a.status} /></td>
                    <td className="px-4 py-3 font-mono text-xs text-slate-400">{a.last_seen_at ? a.last_seen_at.replace('T', ' ').slice(0, 19) : 'Never'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <div>
        <h2 className="text-base font-semibold text-white mb-3">Protected Folders</h2>
        {isAdmin && (
          <form onSubmit={addFolder} className="mb-4 flex flex-wrap gap-2">
            <input
              required
              placeholder="/Users/alice/Documents/Confidential"
              value={newPath}
              onChange={(e) => setNewPath(e.target.value)}
              className="flex-1 min-w-[260px] rounded-lg border border-slate-700 bg-obsidian-900 px-3 py-2 text-sm text-white placeholder-slate-500"
            />
            <button type="submit" className="rounded-lg bg-aurora-cyan px-4 py-2 text-xs font-semibold text-obsidian-950">
              Add Protected Folder
            </button>
          </form>
        )}
        {folders.length === 0 ? (
          <EmptyState title="No protected folders configured" description="Add targeted folders (never '/' or system roots) for macOS agent monitoring." />
        ) : (
          <div className="overflow-x-auto rounded-xl border border-slate-800 bg-obsidian-900">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-800 bg-obsidian-850 text-xs uppercase text-slate-400">
                <tr>
                  <th className="px-4 py-3">Folder Path</th>
                  <th className="px-4 py-3">Created By</th>
                  {isAdmin && <th className="px-4 py-3">Action</th>}
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/80">
                {folders.map((f) => (
                  <tr key={f.id}>
                    <td className="px-4 py-3 font-mono text-xs text-white">{f.path}</td>
                    <td className="px-4 py-3 text-xs text-slate-400">{f.created_by}</td>
                    {isAdmin && (
                      <td className="px-4 py-3">
                        <button
                          type="button"
                          onClick={() => setConfirmDel(f)}
                          className="rounded border border-rose-500/40 px-2.5 py-1 text-xs text-rose-300 hover:bg-rose-500/10"
                        >
                          Remove
                        </button>
                      </td>
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <ConfirmDialog
        open={confirmDel !== null}
        title="Remove Protected Folder"
        message={`Stop monitoring '${confirmDel?.path}'?`}
        confirmLabel="Remove Folder"
        onConfirm={removeFolder}
        onCancel={() => setConfirmDel(null)}
      />
    </div>
  )
}
