import React, { useCallback, useEffect, useState } from 'react'
import {
  AlertTriangle,
  CheckCircle2,
  Mail,
  MailOpen,
  RefreshCw,
  Reply,
  Search,
  Trash2,
} from 'lucide-react'
import { apiFetch } from '../services/api'
import type { ContactInboxStats, ContactMessageItem } from '../types/api'
import { ConfirmDialog, CustomSelect, EmptyState, StatCard } from './ui'

const PAGE_SIZE = 10

function EmailStatusBadge({ status }: { status: ContactMessageItem['email_status'] }) {
  const styles: Record<string, string> = {
    sent: 'border-emerald-500/35 bg-emerald-500/15 text-emerald-300',
    failed: 'border-rose-500/40 bg-rose-500/15 text-rose-300',
    skipped: 'border-amber-500/35 bg-amber-500/10 text-amber-200',
    pending: 'border-slate-600/40 bg-slate-500/15 text-slate-300',
  }
  return (
    <span className={`inline-flex items-center rounded-md border px-2 py-0.5 text-[11px] font-medium capitalize ${styles[status] || styles.pending}`}>
      {status}
    </span>
  )
}

export function ContactInbox({
  onError,
  onFlash,
}: {
  onError: (msg: string) => void
  onFlash: (msg: string) => void
}) {
  const [stats, setStats] = useState<ContactInboxStats>({ total: 0, unread: 0, read: 0, email_failed: 0 })
  const [items, setItems] = useState<ContactMessageItem[]>([])
  const [total, setTotal] = useState(0)
  const [offset, setOffset] = useState(0)
  const [q, setQ] = useState('')
  const [readFilter, setReadFilter] = useState('all')
  const [dateFrom, setDateFrom] = useState('')
  const [dateTo, setDateTo] = useState('')
  const [selected, setSelected] = useState<ContactMessageItem | null>(null)
  const [confirmDelete, setConfirmDelete] = useState<ContactMessageItem | null>(null)
  const [loading, setLoading] = useState(true)
  const [busyId, setBusyId] = useState<number | null>(null)

  const loadInbox = useCallback(async () => {
    setLoading(true)
    try {
      const params = new URLSearchParams({
        limit: String(PAGE_SIZE),
        offset: String(offset),
        read_status: readFilter,
      })
      if (q.trim()) params.set('q', q.trim())
      if (dateFrom) params.set('date_from', dateFrom)
      if (dateTo) params.set('date_to', dateTo)

      const [st, list] = await Promise.all([
        apiFetch<ContactInboxStats>('/api/contact/stats'),
        apiFetch<{ total: number; items: ContactMessageItem[] }>(`/api/contact?${params.toString()}`),
      ])
      setStats(st)
      setTotal(list.total)
      setItems(list.items)
      setSelected((prev) => (prev ? list.items.find((i) => i.id === prev.id) ?? prev : null))
    } catch (err) {
      onError(err instanceof Error ? err.message : 'Failed to load contact inbox')
    } finally {
      setLoading(false)
    }
  }, [offset, readFilter, q, dateFrom, dateTo, onError])

  useEffect(() => {
    loadInbox()
  }, [loadInbox])

  async function toggleRead(msg: ContactMessageItem, nextRead: boolean) {
    setBusyId(msg.id)
    try {
      const updated = await apiFetch<ContactMessageItem>(`/api/contact/${msg.id}/read`, {
        method: 'PATCH',
        body: JSON.stringify({ is_read: nextRead }),
      })
      setSelected(updated)
      onFlash(`Message #${msg.id} marked as ${nextRead ? 'read' : 'unread'}.`)
      loadInbox()
    } catch (err) {
      onError(err instanceof Error ? err.message : 'Failed to update read status')
    } finally {
      setBusyId(null)
    }
  }

  async function retryEmail(msg: ContactMessageItem) {
    setBusyId(msg.id)
    try {
      const updated = await apiFetch<ContactMessageItem>(`/api/contact/${msg.id}/retry-email`, {
        method: 'POST',
      })
      setSelected(updated)
      onFlash(
        updated.email_status === 'sent'
          ? `Notification sent for message #${msg.id}.`
          : `Notification retry status: ${updated.email_status}`,
      )
      loadInbox()
    } catch (err) {
      onError(err instanceof Error ? err.message : 'Email retry failed')
    } finally {
      setBusyId(null)
    }
  }

  async function handleDelete() {
    if (!confirmDelete) return
    const target = confirmDelete
    setBusyId(target.id)
    try {
      await apiFetch(`/api/contact/${target.id}`, { method: 'DELETE' })
      setConfirmDelete(null)
      if (selected?.id === target.id) setSelected(null)
      onFlash(`Deleted message #${target.id} from ${target.email}.`)
      loadInbox()
    } catch (err) {
      onError(err instanceof Error ? err.message : 'Delete failed')
    } finally {
      setBusyId(null)
    }
  }

  const pageStart = total === 0 ? 0 : offset + 1
  const pageEnd = Math.min(total, offset + items.length)

  return (
    <div className="vigil-glass rounded-2xl p-5 space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-base font-semibold text-white">Contact Inbox</h2>
          <p className="text-xs text-slate-400">
            Public Contact Us submissions, read/unread triage, and Resend email notification tracking
          </p>
        </div>
        <button type="button" onClick={loadInbox} className="vigil-btn-secondary">
          <RefreshCw className="h-3.5 w-3.5" />
          Refresh
        </button>
      </div>

      {/* Overview Statistics */}
      <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        <StatCard label="Total Messages" value={stats.total} icon={<Mail className="h-4 w-4" />} />
        <StatCard label="Unread" value={stats.unread} accent="amber" icon={<Mail className="h-4 w-4" />} />
        <StatCard label="Read" value={stats.read} accent="emerald" icon={<MailOpen className="h-4 w-4" />} />
        <StatCard label="Email Failures" value={stats.email_failed} accent="rose" icon={<AlertTriangle className="h-4 w-4" />} />
      </div>

      {/* Search & Filters */}
      <div className="flex flex-wrap items-end gap-3">
        <div className="relative flex-1 min-w-[200px]">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-slate-400" />
          <input
            aria-label="Search contact messages"
            placeholder="Search sender, email, subject, message…"
            value={q}
            onChange={(e) => {
              setOffset(0)
              setQ(e.target.value)
            }}
            className="vigil-input pl-9 py-1.5 text-xs"
          />
        </div>
        <CustomSelect
          ariaLabel="Filter contact messages by read status"
          value={readFilter}
          onChange={(v) => {
            setOffset(0)
            setReadFilter(v)
          }}
          size="xs"
          options={[
            { value: 'all', label: 'All messages' },
            { value: 'unread', label: 'Unread only' },
            { value: 'read', label: 'Read only' },
          ]}
        />
        <div>
          <label className="block text-[10px] text-slate-400 mb-0.5">From</label>
          <input
            type="date"
            aria-label="Filter from date"
            value={dateFrom}
            onChange={(e) => {
              setOffset(0)
              setDateFrom(e.target.value)
            }}
            className="vigil-input py-1.5 text-xs w-auto"
          />
        </div>
        <div>
          <label className="block text-[10px] text-slate-400 mb-0.5">To</label>
          <input
            type="date"
            aria-label="Filter to date"
            value={dateTo}
            onChange={(e) => {
              setOffset(0)
              setDateTo(e.target.value)
            }}
            className="vigil-input py-1.5 text-xs w-auto"
          />
        </div>
      </div>

      {/* Message List & Details */}
      <div className="grid gap-5 lg:grid-cols-[minmax(0,1.25fr)_minmax(0,1fr)]">
        <div className="space-y-3">
          {loading ? (
            <div className="py-10 text-center text-xs text-slate-400">Loading inbox…</div>
          ) : items.length === 0 ? (
            <EmptyState title="No contact messages found" description="Try clearing your search or date filters." />
          ) : (
            <div className="overflow-x-auto rounded-xl border border-slate-800/80">
              <table className="vigil-table text-xs">
                <thead>
                  <tr>
                    <th>Sender</th>
                    <th>Subject</th>
                    <th>Received</th>
                    <th>Status</th>
                    <th>Email</th>
                  </tr>
                </thead>
                <tbody>
                  {items.map((row) => (
                    <tr
                      key={row.id}
                      onClick={() => setSelected(row)}
                      className={`cursor-pointer ${
                        selected?.id === row.id ? 'bg-cyan-400/10' : ''
                      } ${!row.is_read ? 'font-semibold' : ''}`}
                    >
                      <td>
                        <div className="text-white">{row.name}</div>
                        <div className="text-[11px] text-slate-400">{row.email}</div>
                      </td>
                      <td className="max-w-[180px] truncate text-slate-200">{row.subject || '—'}</td>
                      <td className="font-mono text-[11px] text-slate-400 whitespace-nowrap">
                        {row.at.replace('T', ' ').slice(0, 16)}
                      </td>
                      <td>
                        <span
                          className={`inline-flex items-center rounded border px-2 py-0.5 text-[10px] font-medium ${
                            row.is_read
                              ? 'border-slate-600/40 bg-slate-500/10 text-slate-400'
                              : 'border-amber-500/40 bg-amber-500/15 text-amber-300'
                          }`}
                        >
                          {row.is_read ? 'Read' : 'Unread'}
                        </span>
                      </td>
                      <td>
                        <EmailStatusBadge status={row.email_status} />
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          {/* Pagination */}
          <div className="flex items-center justify-between text-xs text-slate-400">
            <span>
              Showing {pageStart}–{pageEnd} of {total}
            </span>
            <div className="flex gap-2">
              <button
                type="button"
                disabled={offset === 0}
                onClick={() => setOffset(Math.max(0, offset - PAGE_SIZE))}
                className="vigil-btn-secondary py-1 px-3"
              >
                Previous
              </button>
              <button
                type="button"
                disabled={offset + PAGE_SIZE >= total}
                onClick={() => setOffset(offset + PAGE_SIZE)}
                className="vigil-btn-secondary py-1 px-3"
              >
                Next
              </button>
            </div>
          </div>
        </div>

        {/* Message Detail Panel */}
        <div className="rounded-xl border border-slate-800/80 bg-obsidian-950/60 p-4">
          {!selected ? (
            <div className="py-12 text-center text-xs text-slate-400">
              Select a message to view full details, toggle read status, reply, or retry email delivery.
            </div>
          ) : (
            <div className="space-y-4 text-xs">
              <div className="flex flex-wrap items-start justify-between gap-2 border-b border-slate-800/80 pb-3">
                <div>
                  <p className="text-[11px] font-mono text-aurora-cyan">Message #{selected.id}</p>
                  <h3 className="mt-0.5 text-sm font-semibold text-white">{selected.subject || 'General Inquiry'}</h3>
                  <p className="mt-1 text-slate-300">
                    {selected.name} &lt;<span className="text-aurora-cyan">{selected.email}</span>&gt;
                    {selected.company ? ` · ${selected.company}` : ''}
                  </p>
                  <p className="mt-0.5 font-mono text-[11px] text-slate-400">
                    Submitted: {selected.at.replace('T', ' ').slice(0, 19)} UTC
                  </p>
                </div>
                <EmailStatusBadge status={selected.email_status} />
              </div>

              <div className="rounded-lg border border-slate-800/80 bg-obsidian-900/70 p-3.5 text-sm leading-relaxed text-slate-200 whitespace-pre-wrap">
                {selected.message}
              </div>

              <div className="rounded-lg border border-slate-800/80 bg-obsidian-900/50 p-3 space-y-1">
                <div className="flex items-center justify-between">
                  <span className="text-slate-400">Notification Delivery</span>
                  <span className="inline-flex items-center gap-1 font-mono text-[11px] text-slate-300">
                    {selected.email_status === 'sent' && <CheckCircle2 className="h-3.5 w-3.5 text-emerald-400" />}
                    {selected.email_status}
                  </span>
                </div>
                {selected.email_provider_id && (
                  <p className="font-mono text-[11px] text-slate-400">Provider ID: {selected.email_provider_id}</p>
                )}
                {selected.email_error && (
                  <p className="text-[11px] text-rose-400">Error: {selected.email_error}</p>
                )}
              </div>

              <div className="flex flex-wrap gap-2 pt-1">
                <a
                  href={`mailto:${encodeURIComponent(selected.email)}?subject=${encodeURIComponent(
                    `Re: ${selected.subject || 'VIGIL Inquiry'}`,
                  )}`}
                  className="vigil-btn-primary py-1.5 px-3 text-xs"
                >
                  <Reply className="h-3.5 w-3.5" />
                  Reply
                </a>

                <button
                  type="button"
                  disabled={busyId === selected.id}
                  onClick={() => toggleRead(selected, !selected.is_read)}
                  className="vigil-btn-secondary py-1.5 px-3"
                >
                  {selected.is_read ? 'Mark as Unread' : 'Mark as Read'}
                </button>

                {selected.email_status !== 'sent' && (
                  <button
                    type="button"
                    disabled={busyId === selected.id}
                    onClick={() => retryEmail(selected)}
                    className="vigil-btn-secondary py-1.5 px-3"
                  >
                    <RefreshCw className="h-3.5 w-3.5" />
                    Retry Email
                  </button>
                )}

                <button
                  type="button"
                  disabled={busyId === selected.id}
                  onClick={() => setConfirmDelete(selected)}
                  className="vigil-btn-danger py-1.5 px-3 ml-auto"
                >
                  <Trash2 className="h-3.5 w-3.5" />
                  Delete
                </button>
              </div>
            </div>
          )}
        </div>
      </div>

      <ConfirmDialog
        open={confirmDelete !== null}
        title="Delete Contact Message"
        message={`Permanently delete message #${confirmDelete?.id} from ${confirmDelete?.email}?`}
        confirmLabel="Delete Message"
        onConfirm={handleDelete}
        onCancel={() => setConfirmDelete(null)}
      />
    </div>
  )
}
