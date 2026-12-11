import React, { useCallback, useEffect, useState } from 'react'
import { apiFetch } from '../services/api'
import type { CopilotResponse, EvidenceRef, KnowledgeDoc } from '../types/api'
import { ConfirmDialog, EmptyState } from '../components/ui'

export function CopilotPage() {
  const [status, setStatus] = useState<{ configured: boolean; model: string; max_output_tokens: number } | null>(null)
  const [docs, setDocs] = useState<KnowledgeDoc[]>([])
  const [prompt, setPrompt] = useState('')
  const [aiResp, setAiResp] = useState<CopilotResponse | null>(null)
  const [asking, setAsking] = useState(false)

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

  async function askCopilot(e: React.FormEvent) {
    e.preventDefault()
    setAsking(true)
    setError(null)
    try {
      const res = await apiFetch<CopilotResponse>('/api/copilot/ask', {
        method: 'POST',
        body: JSON.stringify({ prompt }),
      })
      setAiResp(res)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Copilot request failed')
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
      <div>
        <h1 className="text-xl font-bold text-white">AI Security Copilot &amp; RAG Knowledge Base</h1>
        {status && (
          <p className="text-xs text-slate-400">
            Model: <code>{status.model}</code> · Max output tokens: {status.max_output_tokens} · OpenAI API:{' '}
            <strong className={status.configured ? 'text-emerald-300' : 'text-amber-300'}>
              {status.configured ? 'Configured' : 'Not configured (local RAG remains active)'}
            </strong>
          </p>
        )}
      </div>

      {error && <div className="rounded-lg border border-rose-500/40 bg-rose-500/10 px-4 py-3 text-sm text-rose-300">{error}</div>}
      {flash && <div className="rounded-lg border border-emerald-500/40 bg-emerald-500/10 px-4 py-3 text-sm text-emerald-300">{flash}</div>}

      <div className="rounded-xl border border-slate-800 bg-obsidian-900 p-5 space-y-4">
        <h2 className="text-base font-semibold text-white">Ask Security Copilot</h2>
        <form onSubmit={askCopilot} className="flex flex-wrap gap-2">
          <input
            required
            minLength={3}
            placeholder="Ask about active alerts, ransomware response, or investigation steps…"
            value={prompt}
            onChange={(e) => setPrompt(e.target.value)}
            className="flex-1 min-w-[240px] rounded-lg border border-slate-700 bg-obsidian-950 px-3 py-2 text-sm text-white"
          />
          <button
            type="submit"
            disabled={asking}
            className="rounded-lg bg-aurora-cyan px-4 py-2 text-xs font-semibold text-obsidian-950 disabled:opacity-60"
          >
            {asking ? 'Querying…' : 'Ask Copilot'}
          </button>
        </form>

        {aiResp && (
          <div className="rounded-lg border border-slate-800 bg-obsidian-950 p-4 text-xs space-y-3">
            {aiResp.status !== 'completed' || !aiResp.analysis ? (
              <p className="text-amber-300">Status: <code>{aiResp.status}</code> — {aiResp.reason}</p>
            ) : (
              <>
                <p className="text-sm text-white font-medium">{aiResp.analysis.summary}</p>
                <div>
                  <p className="font-semibold text-aurora-cyan">Observed Facts:</p>
                  <ul className="list-disc pl-4 text-slate-300">{aiResp.analysis.observed_facts.map((f, i) => <li key={i}>{f}</li>)}</ul>
                </div>
                <div>
                  <p className="font-semibold text-indigo-300">AI Interpretations (Advisory Only):</p>
                  <ul className="list-disc pl-4 text-slate-300">{aiResp.analysis.ai_interpretations.map((f, i) => <li key={i}>{f}</li>)}</ul>
                </div>
                <div>
                  <p className="font-semibold text-slate-200">Recommended Steps:</p>
                  <ul className="list-disc pl-4 text-slate-300">{aiResp.analysis.recommended_steps.map((f, i) => <li key={i}>{f}</li>)}</ul>
                </div>
              </>
            )}
            <div>
              <p className="font-semibold text-slate-300">Retrieved Evidence ({aiResp.evidence_refs.length}):</p>
              <ul className="list-disc pl-4 text-slate-400">
                {aiResp.evidence_refs.map((r, i) => (
                  <li key={i}><code>{r.ref_id}</code> {r.title}</li>
                ))}
              </ul>
            </div>
          </div>
        )}
      </div>

      <div className="rounded-xl border border-slate-800 bg-obsidian-900 p-5 space-y-4">
        <h2 className="text-base font-semibold text-white">Local-Embedding RAG Search</h2>
        <form onSubmit={searchRag} className="flex flex-wrap gap-2">
          <input
            required
            minLength={2}
            placeholder="Search playbooks, policies, and alerts…"
            value={ragQuery}
            onChange={(e) => setRagQuery(e.target.value)}
            className="flex-1 min-w-[240px] rounded-lg border border-slate-700 bg-obsidian-950 px-3 py-2 text-sm text-white"
          />
          <button type="submit" className="rounded-lg border border-slate-600 px-4 py-2 text-xs font-medium text-white hover:border-aurora-cyan">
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

      <div className="rounded-xl border border-slate-800 bg-obsidian-900 p-5 space-y-4">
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
              className="rounded-lg border border-slate-700 bg-obsidian-950 px-3 py-2 text-xs text-white"
            />
          </div>
          <div>
            <label className="block text-xs text-slate-400 mb-1">Category</label>
            <select
              value={category}
              onChange={(e) => setCategory(e.target.value)}
              className="rounded-lg border border-slate-700 bg-obsidian-950 px-3 py-2 text-xs text-white"
            >
              <option value="policy">policy</option>
              <option value="playbook">playbook</option>
              <option value="standard">standard</option>
            </select>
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
          <button type="submit" className="rounded-lg bg-aurora-cyan px-4 py-2 text-xs font-semibold text-obsidian-950">
            Upload &amp; Index
          </button>
        </form>

        {docs.length === 0 ? (
          <EmptyState title="No knowledge documents yet" description="Upload security policies or playbooks to ground AI Copilot responses." />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-slate-800 text-slate-400 uppercase">
                <tr>
                  <th className="py-2 pr-4">Title</th>
                  <th className="py-2 pr-4">File</th>
                  <th className="py-2 pr-4">Category</th>
                  <th className="py-2 pr-4">Chunks</th>
                  <th className="py-2">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/80">
                {docs.map((d) => (
                  <tr key={d.id}>
                    <td className="py-2 pr-4 font-medium text-white">{d.title}</td>
                    <td className="py-2 pr-4 font-mono text-slate-300">{d.filename}</td>
                    <td className="py-2 pr-4 text-slate-300">{d.category}</td>
                    <td className="py-2 pr-4 text-slate-300">{d.chunk_count}</td>
                    <td className="py-2">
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
