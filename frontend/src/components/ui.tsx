import React, { useEffect, useId, useRef, useState } from 'react'
import { Check, ChevronDown, Moon, Sun } from 'lucide-react'
import { useTheme } from '../features/theme/ThemeContext'

const SEV_STYLES: Record<string, string> = {
  critical: 'bg-rose-500/15 text-rose-300 border-rose-500/40 shadow-[0_0_12px_rgba(244,63,94,0.16)]',
  high: 'bg-amber-500/15 text-amber-300 border-amber-500/40',
  medium: 'bg-cyan-500/15 text-cyan-300 border-cyan-500/40',
  low: 'bg-slate-500/15 text-slate-300 border-slate-500/40',
}

export function SeverityBadge({ severity }: { severity: string }) {
  const cls = SEV_STYLES[severity] || SEV_STYLES.low
  return (
    <span className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-[11px] font-semibold uppercase tracking-wider ${cls}`}>
      <span
        className={`h-1.5 w-1.5 rounded-full ${
          severity === 'critical'
            ? 'bg-rose-400 animate-pulse'
            : severity === 'high'
            ? 'bg-amber-400'
            : severity === 'medium'
            ? 'bg-cyan-400'
            : 'bg-slate-400'
        }`}
      />
      {severity}
    </span>
  )
}

export function StatusBadge({ status }: { status: string }) {
  const map: Record<string, string> = {
    open: 'bg-rose-500/15 text-rose-300 border-rose-500/35',
    new: 'bg-rose-500/15 text-rose-300 border-rose-500/35',
    investigating: 'bg-indigo-500/15 text-indigo-300 border-indigo-500/35',
    contained: 'bg-amber-500/15 text-amber-300 border-amber-500/35',
    pending_approval: 'bg-amber-500/15 text-amber-300 border-amber-500/35',
    approved: 'bg-emerald-500/15 text-emerald-300 border-emerald-500/35',
    resolved: 'bg-emerald-500/15 text-emerald-300 border-emerald-500/35',
    online: 'bg-emerald-500/15 text-emerald-300 border-emerald-500/35',
    completed: 'bg-emerald-500/15 text-emerald-300 border-emerald-500/35',
    closed: 'bg-slate-500/15 text-slate-300 border-slate-500/35',
    dismissed: 'bg-slate-500/15 text-slate-300 border-slate-500/35',
    rejected: 'bg-rose-500/15 text-rose-300 border-rose-500/35',
    offline: 'bg-slate-500/15 text-slate-400 border-slate-600/40',
    escalated: 'bg-amber-500/15 text-amber-300 border-amber-500/35',
    unavailable: 'bg-slate-500/15 text-slate-300 border-slate-600/50',
    quota_exhausted: 'bg-amber-500/15 text-amber-300 border-amber-500/35',
    timeout: 'bg-amber-500/15 text-amber-300 border-amber-500/35',
  }
  const cls = map[status] || 'bg-slate-700/40 text-slate-300 border-slate-600'
  return (
    <span className={`inline-flex items-center rounded-md border px-2 py-0.5 text-[11px] font-medium capitalize ${cls}`}>
      {status.replace(/_/g, ' ')}
    </span>
  )
}

export function OriginBadge({ origin }: { origin: string }) {
  const isAgent = origin === 'endpoint_agent'
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-md border px-2 py-0.5 font-mono text-[11px] ${
        isAgent
          ? 'border-teal-500/40 bg-teal-500/15 text-teal-300'
          : 'border-indigo-500/40 bg-indigo-500/15 text-indigo-300'
      }`}
    >
      <span className={`h-1.5 w-1.5 rounded-full ${isAgent ? 'bg-teal-400' : 'bg-indigo-400'}`} />
      {origin}
    </span>
  )
}

export function PageHeader({
  eyebrow,
  title,
  subtitle,
  actions,
}: {
  eyebrow?: string
  title: string
  subtitle?: string
  actions?: React.ReactNode
}) {
  return (
    <div className="flex flex-wrap items-end justify-between gap-4 border-b border-cyan-500/10 pb-5">
      <div>
        {eyebrow && (
          <p className="text-[11px] font-mono uppercase tracking-[0.18em] text-aurora-cyan">
            {eyebrow}
          </p>
        )}
        <h1 className="mt-1 text-2xl font-bold tracking-tight text-white">{title}</h1>
        {subtitle && <p className="mt-1 text-xs text-slate-400">{subtitle}</p>}
      </div>
      {actions && <div className="flex flex-wrap items-center gap-2">{actions}</div>}
    </div>
  )
}

export function StatCard({
  label,
  value,
  hint,
  accent = 'cyan',
  icon,
}: {
  label: string
  value: string | number
  hint?: string
  accent?: 'cyan' | 'blue' | 'amber' | 'rose' | 'emerald' | 'violet'
  icon?: React.ReactNode
}) {
  const accentMap: Record<string, string> = {
    cyan: 'text-aurora-cyan border-cyan-500/20',
    blue: 'text-blue-400 border-blue-500/20',
    amber: 'text-amber-300 border-amber-500/20',
    rose: 'text-rose-300 border-rose-500/20',
    emerald: 'text-emerald-300 border-emerald-500/20',
    violet: 'text-violet-300 border-violet-500/20',
  }
  return (
    <div className={`vigil-glass vigil-glass-hover relative overflow-hidden rounded-xl p-4 ${accentMap[accent]}`}>
      <div className="absolute -right-6 -top-8 h-20 w-20 rounded-full bg-current opacity-[0.06] blur-2xl" />
      <div className="flex items-start justify-between gap-2">
        <p className="text-xs font-medium text-slate-400">{label}</p>
        {icon && <div className="rounded-lg border border-white/5 bg-obsidian-950/70 p-1.5 text-slate-300">{icon}</div>}
      </div>
      <p className={`mt-2 text-2xl font-bold tracking-tight ${accent === 'cyan' ? 'text-white' : accentMap[accent].split(' ')[0]}`}>
        {value}
      </p>
      {hint && <p className="mt-1 text-[11px] text-slate-500">{hint}</p>}
    </div>
  )
}

export function Panel({ children, className = '' }: { children: React.ReactNode; className?: string }) {
  return <div className={`vigil-glass relative overflow-hidden rounded-xl ${className}`}>{children}</div>
}

export function Banner({
  kind,
  children,
}: {
  kind: 'error' | 'ok' | 'warn' | 'info'
  children: React.ReactNode
}) {
  const map = {
    error: 'border-rose-500/40 bg-rose-500/10 text-rose-300',
    ok: 'border-emerald-500/40 bg-emerald-500/10 text-emerald-300',
    warn: 'border-amber-500/35 bg-amber-500/10 text-amber-200',
    info: 'border-cyan-500/35 bg-cyan-500/10 text-cyan-200',
  }
  return (
    <div role={kind === 'error' ? 'alert' : 'status'} className={`rounded-xl border px-4 py-3 text-sm ${map[kind]}`}>
      {children}
    </div>
  )
}

export function DistBars({
  title,
  data,
  accent = 'cyan',
}: {
  title: string
  data: Record<string, number>
  accent?: 'cyan' | 'rose' | 'violet' | 'amber'
}) {
  const entries = Object.entries(data)
  const max = Math.max(1, ...entries.map(([, v]) => v))
  const bar: Record<string, string> = {
    cyan: 'from-cyan-400 to-blue-500',
    rose: 'from-rose-400 to-orange-400',
    violet: 'from-violet-400 to-cyan-400',
    amber: 'from-amber-400 to-rose-400',
  }
  return (
    <Panel className="p-5">
      <h2 className="text-sm font-semibold text-white">{title}</h2>
      {entries.length === 0 ? (
        <p className="mt-3 text-xs text-slate-500">No data for this window.</p>
      ) : (
        <div className="mt-4 space-y-3">
          {entries.map(([label, value]) => (
            <div key={label}>
              <div className="mb-1 flex items-center justify-between text-[11px]">
                <span className="capitalize text-slate-300">{label.replace(/_/g, ' ')}</span>
                <span className="font-mono text-slate-400">{value}</span>
              </div>
              <div className="h-1.5 overflow-hidden rounded-full bg-slate-800">
                <div
                  className={`h-full rounded-full bg-gradient-to-r ${bar[accent]}`}
                  style={{ width: `${Math.max(4, (value / max) * 100)}%` }}
                />
              </div>
            </div>
          ))}
        </div>
      )}
    </Panel>
  )
}

export function EmptyState({ title, description }: { title: string; description: string }) {
  return (
    <div className="vigil-glass rounded-xl border-dashed border-slate-700/80 px-6 py-12 text-center">
      <p className="text-sm font-semibold text-slate-200">{title}</p>
      <p className="mt-1.5 text-xs text-slate-400 max-w-md mx-auto">{description}</p>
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
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 backdrop-blur-sm p-4" role="dialog" aria-modal="true">
      <div className="vigil-glass w-full max-w-md rounded-2xl p-6 shadow-2xl">
        <h3 className="text-base font-semibold text-white">{title}</h3>
        <p className="mt-2 text-sm text-slate-300">{message}</p>
        <div className="mt-6 flex justify-end gap-3">
          <button type="button" onClick={onCancel} className="vigil-btn-secondary">
            Cancel
          </button>
          <button type="button" onClick={onConfirm} className="vigil-btn-primary text-xs py-2">
            {confirmLabel}
          </button>
        </div>
      </div>
    </div>
  )
}

export function ThemeToggle({ className = '' }: { className?: string }) {
  const { theme, toggleTheme } = useTheme()
  const isDark = theme === 'dark'
  const label = isDark ? 'Switch to Light Mode' : 'Switch to Dark Mode'
  return (
    <button
      type="button"
      onClick={toggleTheme}
      title={label}
      aria-label={label}
      className={`group relative inline-flex h-9 w-9 items-center justify-center rounded-xl border border-slate-700/80 bg-obsidian-900/80 text-slate-300 transition-all duration-200 hover:border-aurora-cyan/60 hover:text-aurora-cyan active:scale-95 ${className}`}
    >
      {isDark ? (
        <Sun className="h-4 w-4 transition-transform duration-200 group-hover:rotate-12" />
      ) : (
        <Moon className="h-4 w-4 transition-transform duration-200 group-hover:-rotate-12" />
      )}
      <span className="pointer-events-none absolute -bottom-8 left-1/2 hidden -translate-x-1/2 whitespace-nowrap rounded-md border border-slate-700/80 bg-obsidian-900 px-2 py-0.5 text-[10px] font-medium text-slate-200 shadow-lg group-hover:block">
        {label}
      </span>
    </button>
  )
}

export interface SelectOption {
  value: string
  label: string
}

export function CustomSelect({
  value,
  onChange,
  options,
  ariaLabel,
  className = '',
  size = 'sm',
}: {
  value: string
  onChange: (value: string) => void
  options: SelectOption[]
  ariaLabel?: string
  className?: string
  size?: 'xs' | 'sm'
}) {
  const [open, setOpen] = useState(false)
  const [activeIdx, setActiveIdx] = useState(() => Math.max(0, options.findIndex((o) => o.value === value)))
  const rootRef = useRef<HTMLDivElement>(null)
  const listId = useId()

  const selected = options.find((o) => o.value === value) || options[0]

  useEffect(() => {
    function onDocClick(e: MouseEvent) {
      if (rootRef.current && !rootRef.current.contains(e.target as Node)) {
        setOpen(false)
      }
    }
    if (open) {
      document.addEventListener('mousedown', onDocClick)
      return () => document.removeEventListener('mousedown', onDocClick)
    }
  }, [open])

  function handleKeyDown(e: React.KeyboardEvent) {
    if (e.key === 'Escape') {
      setOpen(false)
      return
    }
    if (e.key === 'ArrowDown') {
      e.preventDefault()
      if (!open) {
        setOpen(true)
        setActiveIdx(Math.max(0, options.findIndex((o) => o.value === value)))
      } else {
        setActiveIdx((i) => (i + 1) % options.length)
      }
    } else if (e.key === 'ArrowUp') {
      e.preventDefault()
      if (!open) {
        setOpen(true)
      } else {
        setActiveIdx((i) => (i - 1 + options.length) % options.length)
      }
    } else if (e.key === 'Enter' || e.key === ' ') {
      e.preventDefault()
      if (!open) {
        setOpen(true)
      } else if (options[activeIdx]) {
        onChange(options[activeIdx].value)
        setOpen(false)
      }
    }
  }

  return (
    <div ref={rootRef} className={`relative inline-block ${className}`}>
      <button
        type="button"
        role="combobox"
        aria-expanded={open}
        aria-controls={listId}
        aria-haspopup="listbox"
        aria-label={ariaLabel}
        onKeyDown={handleKeyDown}
        onClick={() => setOpen((o) => !o)}
        className={`vigil-input flex items-center justify-between gap-2.5 text-left ${
          size === 'xs' ? 'py-1.5 text-xs' : 'py-2 text-xs sm:text-sm'
        }`}
      >
        <span className="truncate">{selected?.label ?? 'Select…'}</span>
        <ChevronDown className={`h-3.5 w-3.5 shrink-0 text-slate-400 transition-transform duration-150 ${open ? 'rotate-180 text-aurora-cyan' : ''}`} />
      </button>

      {open && (
        <ul
          id={listId}
          role="listbox"
          className="vigil-glass absolute left-0 z-50 mt-1.5 max-h-60 min-w-full w-max overflow-y-auto rounded-xl p-1 shadow-2xl"
          style={{ backgroundColor: 'var(--vigil-surface-solid)' }}
        >
          {options.map((opt, idx) => {
            const isSelected = opt.value === value
            const isActive = idx === activeIdx
            return (
              <li
                key={opt.value}
                role="option"
                aria-selected={isSelected}
                onMouseEnter={() => setActiveIdx(idx)}
                onClick={() => {
                  onChange(opt.value)
                  setOpen(false)
                }}
                className={`flex cursor-pointer items-center justify-between gap-3 rounded-lg px-3 py-2 text-xs transition-colors ${
                  isSelected
                    ? 'bg-cyan-400/15 font-semibold text-aurora-cyan'
                    : isActive
                    ? 'bg-slate-500/15 text-white'
                    : 'text-slate-300 hover:bg-slate-500/10'
                }`}
              >
                <span>{opt.label}</span>
                {isSelected && <Check className="h-3.5 w-3.5 shrink-0 text-aurora-cyan" />}
              </li>
            )
          })}
        </ul>
      )}
    </div>
  )
}

export function LoadingSkeleton({ rows = 3 }: { rows?: number }) {
  return (
    <div className="vigil-glass rounded-2xl p-5 space-y-3" aria-busy="true" aria-label="Loading">
      {Array.from({ length: rows }).map((_, i) => (
        <div
          key={i}
          className="h-4 animate-pulse rounded-lg bg-slate-700/30"
          style={{ width: `${92 - i * 11}%` }}
        />
      ))}
    </div>
  )
}
