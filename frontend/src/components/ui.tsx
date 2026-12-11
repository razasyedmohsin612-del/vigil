import React from 'react'

const SEV_STYLES: Record<string, string> = {
  critical: 'bg-rose-500/15 text-rose-300 border-rose-500/40',
  high: 'bg-amber-500/15 text-amber-300 border-amber-500/40',
  medium: 'bg-cyan-500/15 text-cyan-300 border-cyan-500/40',
  low: 'bg-slate-500/15 text-slate-300 border-slate-500/40',
}

export function SeverityBadge({ severity }: { severity: string }) {
  const cls = SEV_STYLES[severity] || SEV_STYLES.low
  return (
    <span className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-semibold uppercase tracking-wide ${cls}`}>
      {severity}
    </span>
  )
}

export function StatusBadge({ status }: { status: string }) {
  const map: Record<string, string> = {
    open: 'bg-rose-500/15 text-rose-300 border-rose-500/30',
    new: 'bg-rose-500/15 text-rose-300 border-rose-500/30',
    investigating: 'bg-indigo-500/15 text-indigo-300 border-indigo-500/30',
    contained: 'bg-amber-500/15 text-amber-300 border-amber-500/30',
    pending_approval: 'bg-amber-500/15 text-amber-300 border-amber-500/30',
    approved: 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30',
    resolved: 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30',
    online: 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30',
    closed: 'bg-slate-500/15 text-slate-300 border-slate-500/30',
    dismissed: 'bg-slate-500/15 text-slate-300 border-slate-500/30',
    rejected: 'bg-rose-500/15 text-rose-300 border-rose-500/30',
    offline: 'bg-slate-500/15 text-slate-400 border-slate-600/40',
    escalated: 'bg-amber-500/15 text-amber-300 border-amber-500/30',
  }
  const cls = map[status] || 'bg-slate-700/40 text-slate-300 border-slate-600'
  return (
    <span className={`inline-flex items-center rounded border px-2 py-0.5 text-xs font-medium ${cls}`}>
      {status.replace(/_/g, ' ')}
    </span>
  )
}

export function OriginBadge({ origin }: { origin: string }) {
  const isAgent = origin === 'endpoint_agent'
  return (
    <span
      className={`inline-flex items-center rounded border px-2 py-0.5 font-mono text-[11px] ${
        isAgent
          ? 'border-teal-500/40 bg-teal-500/15 text-teal-300'
          : 'border-indigo-500/40 bg-indigo-500/15 text-indigo-300'
      }`}
    >
      {origin}
    </span>
  )
}

export function EmptyState({ title, description }: { title: string; description: string }) {
  return (
    <div className="rounded-lg border border-dashed border-slate-700/80 bg-obsidian-900/40 px-6 py-10 text-center">
      <p className="text-sm font-medium text-slate-200">{title}</p>
      <p className="mt-1 text-xs text-slate-400">{description}</p>
    </div>
  )
}

export function ConfirmDialog({
  open,
  title,
  message,
  confirmLabel = 'Confirm',
  onConfirm,
  onCancel,
}: {
  open: boolean
  title: string
  message: string
  confirmLabel?: string
  onConfirm: () => void
  onCancel: () => void
}) {
  if (!open) return null
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4" role="dialog" aria-modal="true">
      <div className="w-full max-w-md rounded-xl border border-slate-700 bg-obsidian-900 p-6 shadow-2xl">
        <h3 className="text-base font-semibold text-white">{title}</h3>
        <p className="mt-2 text-sm text-slate-300">{message}</p>
        <div className="mt-5 flex justify-end gap-3">
          <button
            type="button"
            onClick={onCancel}
            className="rounded-lg border border-slate-700 px-3.5 py-2 text-xs font-medium text-slate-300 hover:bg-slate-800"
          >
            Cancel
          </button>
          <button
            type="button"
            onClick={onConfirm}
            className="rounded-lg bg-aurora-cyan px-3.5 py-2 text-xs font-semibold text-obsidian-950 hover:bg-cyan-300"
          >
            {confirmLabel}
          </button>
        </div>
      </div>
    </div>
  )
}
