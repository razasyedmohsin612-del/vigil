import React, { useState } from 'react'
import { Link } from 'react-router-dom'
import { Activity, Bot, KeyRound, Lock, Shield, Terminal } from 'lucide-react'
import { apiFetch } from '../services/api'

const CAPABILITIES = [
  {
    icon: Activity,
    title: 'Insider-Threat Scoring',
    desc: 'Per-user personal baselines combined with explainable rules and an unsupervised Isolation Forest model.',
  },
  {
    icon: Shield,
    title: 'RansomGuard & macOS Agent',
    desc: 'Polling-based protected-folder monitoring with offline queuing, burst detection, and analyst-approved containment.',
  },
  {
    icon: Terminal,
    title: 'Correlation & Investigation',
    desc: 'Deterministic alert-to-incident clustering, chronological timelines, investigation notes, and audit trails.',
  },
  {
    icon: Bot,
    title: 'AI Security Copilot & RAG',
    desc: 'Grounded incident analysis over local-embedding knowledge documents and authorized operational evidence.',
  },
  {
    icon: KeyRound,
    title: 'Post-Quantum Cryptography',
    desc: 'NIST FIPS 203 (ML-KEM-768) and FIPS 204 (ML-DSA-65) demonstration workflows with server-side key protection.',
  },
  {
    icon: Lock,
    title: 'Strict RBAC & Auditability',
    desc: 'Argon2id authentication, HTTP-only sessions, Administrator/Analyst/Employee separation, and backend-derived actors.',
  },
]

export function HomePage() {
  const [form, setForm] = useState({ name: '', email: '', company: '', subject: '', message: '' })
  const [status, setStatus] = useState<{ ok: boolean; text: string } | null>(null)
  const [submitting, setSubmitting] = useState(false)

  async function handleContact(e: React.FormEvent) {
    e.preventDefault()
    setSubmitting(true)
    setStatus(null)
    try {
      const res = await apiFetch<{ ok: boolean; message: string }>('/api/contact', {
        method: 'POST',
        body: JSON.stringify(form),
      })
      setStatus({ ok: true, text: res.message })
      setForm({ name: '', email: '', company: '', subject: '', message: '' })
    } catch (err) {
      setStatus({ ok: false, text: err instanceof Error ? err.message : 'Submission failed' })
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="min-h-screen bg-obsidian-950 text-slate-100">
      <header className="border-b border-slate-800/80 bg-obsidian-900/80 backdrop-blur sticky top-0 z-30">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-6 py-4">
          <Link to="/" className="flex items-center gap-3 font-semibold text-white">
            <img src="/assets/vigil-logo.png" alt="VIGIL logo" className="h-9 w-9 rounded-lg object-contain bg-obsidian-950" />
            <span className="text-lg tracking-tight">VIGIL</span>
          </Link>
          <nav className="hidden md:flex items-center gap-6 text-sm text-slate-300">
            <a href="#capabilities" className="hover:text-white">Capabilities</a>
            <a href="#architecture" className="hover:text-white">How It Works</a>
            <a href="#contact" className="hover:text-white">Contact</a>
          </nav>
          <div className="flex items-center gap-3">
            <Link
              to="/login"
              className="rounded-lg bg-aurora-cyan px-4 py-2 text-sm font-semibold text-obsidian-950 hover:bg-cyan-300 transition-colors"
            >
              Sign in to Command Center
            </Link>
          </div>
        </div>
      </header>

      <section className="mx-auto max-w-6xl px-6 py-16 lg:py-24 grid gap-12 lg:grid-cols-2 lg:items-center">
        <div>
          <p className="inline-flex items-center gap-2 rounded-full border border-aurora-cyan/30 bg-aurora-cyan/10 px-3 py-1 text-xs font-mono uppercase tracking-wider text-aurora-cyan">
            Intelligent Enterprise Threat Defense
          </p>
          <h1 className="mt-5 text-4xl font-bold tracking-tight text-white sm:text-5xl">
            Explainable Insider Threat &amp; Endpoint Defense
          </h1>
          <p className="mt-5 text-base leading-relaxed text-slate-300">
            VIGIL unifies deterministic behavioral rules, personal user baselines, Isolation Forest anomaly detection,
            macOS RansomGuard monitoring, incident correlation, and evidence-grounded AI investigation into a single
            security operations platform.
          </p>
          <div className="mt-8 flex flex-wrap gap-4">
            <Link
              to="/login"
              className="rounded-lg bg-aurora-cyan px-5 py-2.5 text-sm font-semibold text-obsidian-950 hover:bg-cyan-300 transition-colors"
            >
              Launch Command Center
            </Link>
            <a
              href="#capabilities"
              className="rounded-lg border border-slate-700 px-5 py-2.5 text-sm font-medium text-slate-200 hover:border-slate-500"
            >
              Explore Platform
            </a>
          </div>
        </div>

        <div className="rounded-xl border border-slate-800 bg-obsidian-900 p-3 shadow-2xl">
          <video
            controls
            playsInline
            preload="metadata"
            className="w-full rounded-lg bg-black aspect-video"
            src="/assets/vigil-intro.mp4"
          >
            Your browser does not support HTML5 video.
          </video>
          <p className="mt-2 px-1 text-xs text-slate-400">
            VIGIL Platform Overview — Insider Threat, RansomGuard, and SOC Investigation
          </p>
        </div>
      </section>

      <section id="capabilities" className="border-t border-slate-800/80 bg-obsidian-900/40 py-16">
        <div className="mx-auto max-w-6xl px-6">
          <h2 className="text-2xl font-bold text-white">Core Platform Capabilities</h2>
          <p className="mt-2 text-sm text-slate-400">
            Built as a modular FastAPI monolith with React, TypeScript, Neon PostgreSQL, and local RAG.
          </p>
          <div className="mt-10 grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
            {CAPABILITIES.map((c) => {
              const Icon = c.icon
              return (
                <div key={c.title} className="rounded-xl border border-slate-800 bg-obsidian-900 p-6">
                  <Icon className="h-5 w-5 text-aurora-cyan" />
                  <h3 className="mt-4 text-base font-semibold text-white">{c.title}</h3>
                  <p className="mt-2 text-sm leading-relaxed text-slate-400">{c.desc}</p>
                </div>
              )
            })}
          </div>
        </div>
      </section>

      <section id="architecture" className="mx-auto max-w-6xl px-6 py-16">
        <h2 className="text-2xl font-bold text-white">How VIGIL Operates</h2>
        <div className="mt-8 grid gap-6 md:grid-cols-3">
          <div className="border-l-2 border-aurora-cyan pl-4">
            <p className="text-xs font-mono uppercase text-aurora-cyan">01. Collect &amp; Distinguish</p>
            <h3 className="mt-1 text-base font-semibold text-white">Provenance-Tracked Telemetry</h3>
            <p className="mt-2 text-sm text-slate-400">
              Genuine macOS endpoint events are tagged <code className="text-teal-300">endpoint_agent</code> and
              separated from <code className="text-indigo-300">simulated</code> baselines.
            </p>
          </div>
          <div className="border-l-2 border-aurora-teal pl-4">
            <p className="text-xs font-mono uppercase text-aurora-teal">02. Score &amp; Correlate</p>
            <h3 className="mt-1 text-base font-semibold text-white">Deterministic + ML Scoring</h3>
            <p className="mt-2 text-sm text-slate-400">
              Core detection runs locally without OpenAI. Related alerts cluster deterministically into incidents with
              plain-English reasons.
            </p>
          </div>
          <div className="border-l-2 border-aurora-indigo pl-4">
            <p className="text-xs font-mono uppercase text-aurora-indigo">03. Investigate &amp; Contain</p>
            <h3 className="mt-1 text-base font-semibold text-white">Human-Approved Containment</h3>
            <p className="mt-2 text-sm text-slate-400">
              Analysts review timelines, query the grounded AI Copilot, and approve containment actions with full audit
              attribution.
            </p>
          </div>
        </div>
      </section>

      <section id="contact" className="border-t border-slate-800/80 bg-obsidian-900/40 py-16">
        <div className="mx-auto max-w-2xl px-6">
          <h2 className="text-2xl font-bold text-white">Contact Security Engineering</h2>
          <p className="mt-2 text-sm text-slate-400">
            Request an enterprise deployment walkthrough or architecture review.
          </p>
          <form onSubmit={handleContact} className="mt-6 space-y-4">
            <div className="grid gap-4 sm:grid-cols-2">
              <input
                required
                minLength={2}
                placeholder="Your name"
                value={form.name}
                onChange={(e) => setForm({ ...form, name: e.target.value })}
                className="rounded-lg border border-slate-700 bg-obsidian-950 px-3.5 py-2.5 text-sm text-white placeholder-slate-500 focus:border-aurora-cyan focus:outline-none"
              />
              <input
                required
                type="email"
                placeholder="Work email"
                value={form.email}
                onChange={(e) => setForm({ ...form, email: e.target.value })}
                className="rounded-lg border border-slate-700 bg-obsidian-950 px-3.5 py-2.5 text-sm text-white placeholder-slate-500 focus:border-aurora-cyan focus:outline-none"
              />
            </div>
            <div className="grid gap-4 sm:grid-cols-2">
              <input
                placeholder="Organization"
                value={form.company}
                onChange={(e) => setForm({ ...form, company: e.target.value })}
                className="rounded-lg border border-slate-700 bg-obsidian-950 px-3.5 py-2.5 text-sm text-white placeholder-slate-500 focus:border-aurora-cyan focus:outline-none"
              />
              <input
                placeholder="Subject"
                value={form.subject}
                onChange={(e) => setForm({ ...form, subject: e.target.value })}
                className="rounded-lg border border-slate-700 bg-obsidian-950 px-3.5 py-2.5 text-sm text-white placeholder-slate-500 focus:border-aurora-cyan focus:outline-none"
              />
            </div>
            <textarea
              required
              minLength={10}
              rows={4}
              placeholder="How can VIGIL help your security team?"
              value={form.message}
              onChange={(e) => setForm({ ...form, message: e.target.value })}
              className="w-full rounded-lg border border-slate-700 bg-obsidian-950 px-3.5 py-2.5 text-sm text-white placeholder-slate-500 focus:border-aurora-cyan focus:outline-none"
            />
            {status && (
              <p className={`text-sm ${status.ok ? 'text-emerald-400' : 'text-rose-400'}`}>{status.text}</p>
            )}
            <button
              type="submit"
              disabled={submitting}
              className="rounded-lg bg-aurora-cyan px-5 py-2.5 text-sm font-semibold text-obsidian-950 hover:bg-cyan-300 disabled:opacity-60"
            >
              {submitting ? 'Sending…' : 'Send Message'}
            </button>
          </form>
        </div>
      </section>

      <footer className="border-t border-slate-800/80 py-8 text-center text-xs text-slate-500">
        <p>VIGIL — Intelligent Enterprise Threat Defense Platform · Security Operations &amp; Threat Intelligence</p>
      </footer>
    </div>
  )
}
