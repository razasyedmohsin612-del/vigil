import React, { useCallback, useEffect, useState } from 'react'
import { apiFetch } from '../services/api'
import type { PQCKeyItem } from '../types/api'
import { EmptyState } from '../components/ui'

export function PqcPage() {
  const [keys, setKeys] = useState<PQCKeyItem[]>([])
  const [ops, setOps] = useState<Array<{ id: number; algorithm: string; operation: string; status: string; summary: string; actor: string; created_at: string }>>([])
  const [algo, setAlgo] = useState<'ML-KEM-768' | 'ML-DSA-65'>('ML-KEM-768')
  const [label, setLabel] = useState('soc-demo-key')
  const [signMsg, setSignMsg] = useState('VIGIL PQC evidence attestation')
  const [demoOut, setDemoOut] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)

  const load = useCallback(async () => {
    try {
      const [k, o] = await Promise.all([
        apiFetch<PQCKeyItem[]>('/api/pqc/keys'),
        apiFetch<Array<{ id: number; algorithm: string; operation: string; status: string; summary: string; actor: string; created_at: string }>>('/api/pqc/operations'),
      ])
      setKeys(k)
      setOps(o)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load PQC data')
    }
  }, [])

  useEffect(() => {
    load()
  }, [load])

  async function generate(e: React.FormEvent) {
    e.preventDefault()
    setError(null)
    try {
      await apiFetch('/api/pqc/keys/generate', {
        method: 'POST',
        body: JSON.stringify({ algorithm: algo, label: label.trim() || 'demo-key' }),
      })
      setDemoOut(`Generated ${algo} keypair. Private key stored server-side only.`)
      load()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Key generation failed')
    }
  }

  async function runKem(keyId: number) {
    setError(null)
    try {
      const res = await apiFetch<{ shared_secret_match: boolean; ciphertext_bytes: number; shared_secret_sha256: string }>(
        '/api/pqc/kem/demonstrate',
        { method: 'POST', body: JSON.stringify({ key_id: keyId }) },
      )
      setDemoOut(`ML-KEM-768 encapsulation/decapsulation: shared_secret_match=${res.shared_secret_match}, ciphertext=${res.ciphertext_bytes}B, sha256=${res.shared_secret_sha256.slice(0, 16)}…`)
      load()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'KEM demo failed')
    }
  }

  async function runDsa(keyId: number) {
    setError(null)
    try {
      const s = await apiFetch<{ signature_b64: string }>('/api/pqc/dsa/sign', {
        method: 'POST',
        body: JSON.stringify({ key_id: keyId, message: signMsg }),
      })
      const v = await apiFetch<{ valid: boolean }>('/api/pqc/dsa/verify', {
        method: 'POST',
        body: JSON.stringify({ key_id: keyId, message: signMsg, signature_b64: s.signature_b64 }),
      })
      setDemoOut(`ML-DSA-65 sign & verify: valid=${v.valid}, signature=${s.signature_b64.slice(0, 24)}…`)
      load()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'DSA demo failed')
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold text-white">Post-Quantum Cryptography Lab</h1>
        <p className="text-xs text-slate-400">
          Demonstrates NIST FIPS 203 (ML-KEM-768 key encapsulation) and FIPS 204 (ML-DSA-65 digital signatures).
        </p>
      </div>

      <div className="rounded-lg border border-amber-500/30 bg-amber-500/10 px-4 py-3 text-xs text-amber-200">
        <strong>Demonstration Notice:</strong> These pure-Python NIST FIPS 203/204 implementations are for architectural
        demonstration and workflow validation, not a certified production cryptographic module. Private keys are never
        exposed to the browser.
      </div>

      {error && <div className="rounded-lg border border-rose-500/40 bg-rose-500/10 px-4 py-3 text-sm text-rose-300">{error}</div>}
      {demoOut && <div className="rounded-lg border border-aurora-cyan/40 bg-aurora-cyan/10 px-4 py-3 font-mono text-xs text-aurora-cyan">{demoOut}</div>}

      <div className="grid gap-4 md:grid-cols-2">
        <div className="rounded-xl border border-slate-800 bg-obsidian-900 p-4 text-xs">
          <h2 className="text-sm font-semibold text-white">ML-KEM-768 (Key Encapsulation)</h2>
          <p className="mt-1 text-slate-400">
            Establishes a shared secret key over an untrusted channel resistant to quantum Shor-algorithm attacks.
          </p>
        </div>
        <div className="rounded-xl border border-slate-800 bg-obsidian-900 p-4 text-xs">
          <h2 className="text-sm font-semibold text-white">ML-DSA-65 (Digital Signatures)</h2>
          <p className="mt-1 text-slate-400">
            Signs and verifies security evidence, audit digests, or telemetry payloads with quantum-resistant authenticity.
          </p>
        </div>
      </div>

      <div className="rounded-xl border border-slate-800 bg-obsidian-900 p-5 space-y-4">
        <form onSubmit={generate} className="flex flex-wrap gap-3 items-end">
          <div>
            <label className="block text-xs text-slate-400 mb-1">Algorithm</label>
            <select
              value={algo}
              onChange={(e) => setAlgo(e.target.value as 'ML-KEM-768' | 'ML-DSA-65')}
              className="rounded-lg border border-slate-700 bg-obsidian-950 px-3 py-2 text-xs text-white"
            >
              <option value="ML-KEM-768">ML-KEM-768</option>
              <option value="ML-DSA-65">ML-DSA-65</option>
            </select>
          </div>
          <div>
            <label className="block text-xs text-slate-400 mb-1">Key Label</label>
            <input
              required
              minLength={2}
              value={label}
              onChange={(e) => setLabel(e.target.value)}
              className="rounded-lg border border-slate-700 bg-obsidian-950 px-3 py-2 text-xs text-white"
            />
          </div>
          <div className="flex-1 min-w-[200px]">
            <label className="block text-xs text-slate-400 mb-1">Message for ML-DSA-65 Sign/Verify</label>
            <input
              value={signMsg}
              onChange={(e) => setSignMsg(e.target.value)}
              className="w-full rounded-lg border border-slate-700 bg-obsidian-950 px-3 py-2 text-xs text-white"
            />
          </div>
          <button type="submit" className="rounded-lg bg-aurora-cyan px-4 py-2 text-xs font-semibold text-obsidian-950">
            Generate Keypair
          </button>
        </form>

        {keys.length === 0 ? (
          <EmptyState title="No PQC keys generated yet" description="Generate an ML-KEM-768 or ML-DSA-65 keypair to run a demonstration." />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-slate-800 text-slate-400 uppercase">
                <tr>
                  <th className="py-2 pr-4">Algorithm</th>
                  <th className="py-2 pr-4">Label</th>
                  <th className="py-2 pr-4">Public Key Fingerprint</th>
                  <th className="py-2">Operation</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/80">
                {keys.map((k) => (
                  <tr key={k.id}>
                    <td className="py-2 pr-4 font-mono text-aurora-cyan">{k.algorithm}</td>
                    <td className="py-2 pr-4 text-white">{k.label}</td>
                    <td className="py-2 pr-4 font-mono text-slate-400">{k.fingerprint.slice(0, 24)}…</td>
                    <td className="py-2">
                      {k.algorithm === 'ML-KEM-768' ? (
                        <button type="button" onClick={() => runKem(k.id)} className="rounded border border-slate-600 px-2.5 py-1 text-slate-200 hover:border-aurora-cyan">
                          Run KEM Demo
                        </button>
                      ) : (
                        <button type="button" onClick={() => runDsa(k.id)} className="rounded border border-slate-600 px-2.5 py-1 text-slate-200 hover:border-aurora-cyan">
                          Sign &amp; Verify
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {ops.length > 0 && (
        <div className="rounded-xl border border-slate-800 bg-obsidian-900 p-5">
          <h2 className="text-sm font-semibold text-white mb-3">Recent PQC Operations</h2>
          <ul className="space-y-1.5 text-xs text-slate-300">
            {ops.slice(0, 15).map((o) => (
              <li key={o.id} className="font-mono">
                {o.created_at.replace('T', ' ').slice(0, 19)} · <span className="text-aurora-cyan">{o.algorithm}</span> · {o.operation} ({o.status}) — {o.summary}
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  )
}
