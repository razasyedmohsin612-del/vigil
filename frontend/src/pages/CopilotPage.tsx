import React, { useCallback, useEffect, useRef, useState } from 'react'
import { apiFetch } from '../services/api'
import type { CopilotResponse, EvidenceRef, KnowledgeDoc } from '../types/api'
import { Banner, ConfirmDialog, CustomSelect, EmptyState, PageHeader, StatusBadge } from '../components/ui'
import { VigilRobot } from '../components/VigilRobot'

const SUGGESTIONS = [
  'Summarize currently open alerts and recommended next steps.',
  'How should analysts respond to a protected-folder write burst?',
  'Explain how simulated telemetry is distinguished from endpoint agent events.',
]

interface ChatTurn {
  id: number
  prompt: string
  response?: CopilotResponse
  error?: string
}

function TypingDots() {
  return (
    <div className="flex items-center gap-1.5 px-1 py-1" aria-label="Copilot is thinking">
      <span className="h-1.5 w-1.5 rounded-full bg-cyan-300 animate-vigil-typing-1" />
      <span className="h-1.5 w-1.5 rounded-full bg-cyan-300 animate-vigil-typing-2" />
      <span className="h-1.5 w-1.5 rounded-full bg-violet-300 animate-vigil-typing-3" />
    </div>
  )
}

function AnalysisCard({ resp }: { resp: CopilotResponse }) {
  if (resp.status !== 'completed' || !resp.analysis) {
    return (
      <p className="text-amber-300">
        Status: <code>{resp.status}</code> — {resp.reason}
      </p>
    )
  }
  const a = resp.analysis
  return (
    <div className="space-y-3">
      <p className="text-sm font-medium text-white">{a.summary}</p>
      <div>
        <p className="font-semibold text-aurora-cyan">Observed Facts</p>
        <ul className="mt-1 list-disc space-y-0.5 pl-4 text-slate-300">
          {(a.observed_facts || []).map((f, i) => (
            <li key={i}>{f}</li>
          ))}
        </ul>
      </div>
      <div>
        <p className="font-semibold text-indigo-300">AI Interpretations (Advisory Only):</p>
        <ul className="mt-1 list-disc space-y-0.5 pl-4 text-slate-300">
          {(a.ai_interpretations || []).map((f, i) => (
            <li key={i}>{f}</li>
          ))}
        </ul>
      </div>
      <div>
        <p className="font-semibold text-slate-200">Recommended Steps</p>
        <ul className="mt-1 list-disc space-y-0.5 pl-4 text-slate-300">
          {(a.recommended_steps || []).map((f, i) => (
            <li key={i}>{f}</li>
          ))}
        </ul>
      </div>
      {(a.suggested_containment || []).length > 0 && (
        <div>
          <p className="font-semibold text-amber-300">Suggested Containment</p>
          <ul className="mt-1 list-disc space-y-0.5 pl-4 text-slate-300">
            {(a.suggested_containment || []).map((f, i) => (
              <li key={i}>{f}</li>
            ))}
          </ul>
        </div>
      )}
      {a.uncertainty_note && <p className="text-[11px] italic text-slate-500">{a.uncertainty_note}</p>}
      <div>
        <p className="font-semibold text-slate-300">Retrieved Evidence ({resp.evidence_refs.length})</p>
        {resp.evidence_refs.length === 0 ? (
          <p className="mt-1 text-slate-500">No documents were retrieved for this query.</p>
        ) : (
          <ul className="mt-1 space-y-1.5">
            {resp.evidence_refs.map((r, i) => (
              <li key={i} className="rounded-lg border border-slate-800 bg-obsidian-950/80 px-3 py-2">
                <p className="font-medium text-white">
                  <code className="text-aurora-cyan">{r.ref_id}</code> {r.title}
                </p>
                {r.excerpt && <p className="mt-1 text-slate-400">{r.excerpt}</p>}
              </li>
            ))}
          </ul>
        )}
      </div>
      <p className="text-[10px] uppercase tracking-wider text-slate-500">
        Advisory only · {resp.model_used}
        {resp.cached ? ' · cached' : ''}
      </p>
    </div>
  )
}

export function CopilotPage() {
  const [status, setStatus] = useState<{ configured: boolean; model: string; max_output_tokens: number } | null>(null)
  const [docs, setDocs] = useState<KnowledgeDoc[]>([])
  const [prompt, setPrompt] = useState('')
  const [turns, setTurns] = useState<ChatTurn[]>([])
  const [asking, setAsking] = useState(false)
  const threadRef = useRef<HTMLDivElement>(null)

  const [ragQuery, setRagQuery] = useState('')
  const [ragHits, setRagHits] = useState<{ knowledge: EvidenceRef[]; operational: EvidenceRef[] } | null>(null)

  const [title, setTitle] = useState('')
  const [category, setCategory] = useState('policy')
  const [file, setFile] = useState<File | null>(null)
  const [confirmDoc, setConfirmDoc] = useState<KnowledgeDoc | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [flash, setFlash] = useState<string | null>(null)

  const load = useCallback(async () => {
    try {
      const [st, d] = await Promise.all([
        apiFetch<{ configured: boolean; model: string; max_output_tokens: number }>('/api/copilot/status'),
        apiFetch<KnowledgeDoc[]>('/api/knowledge/documents'),
      ])
      setStatus(st)
      setDocs(d)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load Copilot & RAG')
    }
  }, [])

  useEffect(() => {
    load()
  }, [load])

  useEffect(() => {
    if (threadRef.current) {
      threadRef.current.scrollTop = threadRef.current.scrollHeight
    }
  }, [turns, asking])

  async function askCopilot(e: React.FormEvent) {
    e.preventDefault()
    const q = prompt.trim()
    if (q.length < 3) return
    setAsking(true)
    setError(null)
    const id = Date.now()
    setTurns((prev) => [...prev, { id, prompt: q }])
    setPrompt('')
    try {
      const res = await apiFetch<CopilotResponse>('/api/copilot/ask', {
        method: 'POST',
        body: JSON.stringify({ prompt: q }),
      })
      setTurns((prev) => prev.map((t) => (t.id === id ? { ...t, response: res } : t)))
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Copilot request failed'
      setTurns((prev) => prev.map((t) => (t.id === id ? { ...t, error: message } : t)))
      setError(message)
    } finally {
      setAsking(false)
    }
  }

  async function searchRag(e: React.FormEvent) {
    e.preventDefault()
    setError(null)
    try {
      const res = await apiFetch<{ knowledge: EvidenceRef[]; operational: EvidenceRef[] }>(
        `/api/knowledge/search?q=${encodeURIComponent(ragQuery)}`,
      )
      setRagHits(res)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'RAG search failed')
    }
  }

  async function uploadDoc(e: React.FormEvent) {
    e.preventDefault()
    if (!file) return
    setError(null)
    const fd = new FormData()
    fd.append('title', title.trim())
    fd.append('category', category)
    fd.append('file', file)
    try {
      await apiFetch('/api/knowledge/documents', { method: 'POST', body: fd })
      setTitle('')
      setFile(null)
      setFlash('Knowledge document uploaded and indexed locally.')
      load()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Upload failed')
    }
  }

  async function deleteDoc() {
    if (!confirmDoc) return
    try {
      await apiFetch(`/api/knowledge/documents/${confirmDoc.id}`, { method: 'DELETE' })
      setFlash(`Deleted ${confirmDoc.filename}.`)
      setConfirmDoc(null)
      load()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Delete failed')
    }
  }

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Grounded Investigation"
        title="AI Security Copilot & RAG Knowledge Base"
        subtitle={
          status
            ? `Model: ${status.model} · Max output tokens: ${status.max_output_tokens} · OpenAI API: ${
                status.configured ? 'Configured' : 'Not configured (local RAG remains active)'
              }`
            : 'Evidence-grounded security assistant'
        }
      />

      {error && <Banner kind="error">{error}</Banner>}
      {flash && <Banner kind="ok">{flash}</Banner>}

      <div className="grid gap-6 xl:grid-cols-[minmax(0,1fr)_300px]">
        <div className="vigil-glass relative flex min-h-[520px] flex-col overflow-hidden rounded-2xl">
          <div className="absolute inset-x-0 top-0 h-px bg-gradient-to-r from-transparent via-cyan-400/50 to-transparent" />
          <div className="flex items-center justify-between border-b border-slate-800/80 px-5 py-3">
            <div>
              <h2 className="text-base font-semibold text-white">Ask Security Copilot</h2>
              <p className="text-[11px] text-slate-500">Advisory only · grounded in retrieved evidence</p>
            </div>
            {status && <StatusBadge status={status.configured ? 'online' : 'unavailable'} />}
          </div>

          <div ref={threadRef} className="flex-1 space-y-4 overflow-y-auto px-4 py-5 sm:px-5">
            {turns.length === 0 && (
              <div className="flex flex-col items-center py-6 text-center">
                <VigilRobot thinking={false} />
                <p className="mt-2 max-w-md text-sm text-slate-400">
                  Ask about open alerts, ransomware response, or investigation steps. Copilot retrieves authorized
                  documents and telemetry — it never fabricates evidence.
                </p>
                <div className="mt-4 flex flex-wrap justify-center gap-2">
                  {SUGGESTIONS.map((s) => (
                    <button
                      key={s}
                      type="button"
                      onClick={() => setPrompt(s)}
                      className="rounded-full border border-cyan-500/25 bg-cyan-400/5 px-3 py-1.5 text-left text-[11px] text-slate-300 hover:border-cyan-400/50 hover:text-white"
                    >
                      {s}
                    </button>
                  ))}
                </div>
              </div>
            )}

            {turns.map((turn) => (
              <div key={turn.id} className="space-y-3">
                <div className="flex justify-end">
                  <div className="max-w-[85%] rounded-2xl rounded-br-md border border-blue-400/25 bg-blue-500/15 px-4 py-2.5 text-sm text-slate-100">
                    {turn.prompt}
                  </div>
                </div>
                <div className="flex items-start gap-3">
                  <VigilRobot thinking={!turn.response && !turn.error} compact />
                  <div className="max-w-[85%] flex-1 rounded-2xl rounded-bl-md border border-cyan-400/20 bg-obsidian-950/80 px-4 py-3 text-xs">
                    {turn.error && <p className="text-rose-300">{turn.error}</p>}
                    {!turn.error && !turn.response && <TypingDots />}
                    {turn.response && <AnalysisCard resp={turn.response} />}
                  </div>
                </div>
              </div>
            ))}
          </div>

          <form onSubmit={askCopilot} className="border-t border-slate-800/80 p-4">
            <div className="flex flex-wrap gap-2">
              <input
                required
                minLength={3}
                placeholder="Ask about active alerts, ransomware response, or investigation steps…"
                value={prompt}
                onChange={(e) => setPrompt(e.target.value)}
                className="vigil-input flex-1 min-w-[240px]"
              />
              <button type="submit" disabled={asking} className="vigil-btn-primary text-xs py-2 px-4">
                {asking ? 'Querying…' : 'Ask Copilot'}
              </button>
            </div>
          </form>
        </div>

        <aside className="space-y-4">
          <div className="vigil-glass hidden overflow-hidden rounded-2xl p-4 text-center xl:block">
            <VigilRobot thinking={asking} />
            <p className="text-[11px] font-mono uppercase tracking-widest text-aurora-cyan">VIGIL Companion</p>
            <p className="mt-1 text-[11px] text-slate-500">Visual assistant only. Analysis comes from the Copilot API.</p>
          </div>
        </aside>
      </div>

      <div className="vigil-glass rounded-xl p-5 space-y-4">
        <h2 className="text-base font-semibold text-white">Local-Embedding RAG Search</h2>
        <form onSubmit={searchRag} className="flex flex-wrap gap-2">
          <input
            required
            minLength={2}
            placeholder="Search playbooks, policies, and alerts…"
            value={ragQuery}
            onChange={(e) => setRagQuery(e.target.value)}
            className="vigil-input flex-1 min-w-[240px]"
          />
          <button type="submit" className="vigil-btn-secondary">
            Search RAG
          </button>
        </form>
        {ragHits && (
          <div className="grid gap-4 md:grid-cols-2 text-xs">
            <div>
              <p className="font-semibold text-aurora-cyan mb-1">Knowledge Hits ({ragHits.knowledge.length})</p>
              {ragHits.knowledge.map((h, i) => (
                <div key={i} className="mb-2 rounded border border-slate-800 bg-obsidian-950 p-2.5">
                  <div className="font-semibold text-white">{h.title} {h.page_number ? `(p.${h.page_number})` : ''}</div>
                  <div className="text-slate-400 mt-1">{h.excerpt}</div>
                </div>
              ))}
            </div>
            <div>
              <p className="font-semibold text-indigo-300 mb-1">Operational Hits ({ragHits.operational.length})</p>
              {ragHits.operational.map((h, i) => (
                <div key={i} className="mb-2 rounded border border-slate-800 bg-obsidian-950 p-2.5">
                  <div className="font-semibold text-white">{h.title}</div>
                  <div className="text-slate-400 mt-1">{h.excerpt}</div>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>

      <div className="vigil-glass rounded-xl p-5 space-y-4">
        <h2 className="text-base font-semibold text-white">Knowledge Base Documents</h2>
        <form onSubmit={uploadDoc} className="flex flex-wrap gap-3 items-end">
          <div>
            <label className="block text-xs text-slate-400 mb-1">Title</label>
            <input
              required
              minLength={2}
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="Incident Playbook"
              className="vigil-input"
            />
          </div>
          <div>
            <label className="block text-xs text-slate-400 mb-1">Category</label>
            <CustomSelect
              ariaLabel="Document category"
              value={category}
              onChange={setCategory}
              size="xs"
              className="w-full"
              options={[
                { value: 'policy', label: 'policy' },
                { value: 'playbook', label: 'playbook' },
                { value: 'standard', label: 'standard' },
              ]}
            />
          </div>
          <div>
            <label className="block text-xs text-slate-400 mb-1">File (.txt, .md, .pdf)</label>
            <input
              required
              type="file"
              accept=".txt,.md,.pdf"
              onChange={(e) => setFile(e.target.files?.[0] || null)}
              className="text-xs text-slate-300"
            />
          </div>
          <button type="submit" className="vigil-btn-primary text-xs py-2">
            Upload &amp; Index
          </button>
        </form>

        {docs.length === 0 ? (
          <EmptyState title="No knowledge documents yet" description="Upload security policies or playbooks to ground AI Copilot responses." />
        ) : (
          <div className="overflow-x-auto">
            <table className="vigil-table text-xs">
              <thead>
                <tr>
                  <th>Title</th>
                  <th>File</th>
                  <th>Category</th>
                  <th>Chunks</th>
                  <th>Action</th>
                </tr>
              </thead>
              <tbody>
                {docs.map((d) => (
                  <tr key={d.id}>
                    <td className="font-medium text-white">{d.title}</td>
                    <td className="font-mono text-slate-300">{d.filename}</td>
                    <td className="text-slate-300">{d.category}</td>
                    <td className="text-slate-300">{d.chunk_count}</td>
                    <td>
                      <button
                        type="button"
                        onClick={() => setConfirmDoc(d)}
                        className="rounded border border-rose-500/40 px-2.5 py-1 text-rose-300 hover:bg-rose-500/10"
                      >
                        Delete
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <ConfirmDialog
        open={confirmDoc !== null}
        title="Delete Knowledge Document"
        message={`Delete '${confirmDoc?.filename}' and its indexed chunks?`}
        confirmLabel="Delete"
        onConfirm={deleteDoc}
        onCancel={() => setConfirmDoc(null)}
      />
    </div>
  )
}
