import React, { useState } from 'react'
import { Link } from 'react-router-dom'
import {
  Activity,
  ArrowRight,
  Bot,
  CheckCircle2,
  Cpu,
  KeyRound,
  Lock,
  Mail,
  Shield,
  ShieldCheck,
  Terminal,
  UserCheck,
} from 'lucide-react'
import { CyberNetworkBackground } from '../components/CyberBackground'
import { ThemeToggle } from '../components/ui'
import { apiFetch } from '../services/api'

const CAPABILITIES = [
  {
    icon: Activity,
    tag: 'Behavioral ML',
    title: 'Insider-Threat Detection',
    desc: 'Per-user personal baselines combined with explainable rules and an unsupervised Isolation Forest model.',
  },
  {
    icon: Shield,
    tag: 'Endpoint Defense',
    title: 'RansomGuard & macOS Agent',
    desc: 'Real-time protected-folder monitoring with offline queuing, burst detection, and analyst-approved containment.',
  },
  {
    icon: Terminal,
    tag: 'SOC Workflow',
    title: 'Correlation & Incident Management',
    desc: 'Deterministic alert-to-incident clustering, chronological timelines, investigation notes, and full audit trails.',
  },
  {
    icon: Bot,
    tag: 'Grounded AI',
    title: 'AI Security Copilot & RAG',
    desc: 'Evidence-grounded incident analysis over local-embedding knowledge documents and authorized operational telemetry.',
  },
  {
    icon: KeyRound,
    tag: 'Quantum Safe',
    title: 'Post-Quantum Cryptography',
    desc: 'NIST FIPS 203 (ML-KEM-768) and FIPS 204 (ML-DSA-65) demonstration workflows with server-side key protection.',
  },
  {
    icon: Lock,
    tag: 'Zero-Trust Access',
    title: 'Strict RBAC & Auditability',
    desc: 'Argon2id authentication, HTTP-only cookie sessions, Administrator/Analyst/Employee separation, and backend-derived actors.',
  },
]

const TEAM_MEMBERS = [
  {
    name: 'Syed Mohsin Raza',
    role: 'AI Engineer',
    initials: 'SM',
    ring: 'from-cyan-400/40 to-blue-500/20',
    text: 'text-aurora-cyan',
  },
  {
    name: 'Hareeza Fatima',
    role: 'Web Specialist',
    initials: 'HF',
    ring: 'from-blue-400/40 to-indigo-500/20',
    text: 'text-blue-300',
  },
  {
    name: 'Maryiam Shahid',
    role: 'Security Expert',
    initials: 'MS',
    ring: 'from-violet-400/40 to-cyan-500/20',
    text: 'text-violet-300',
  },
]

export function HomePage() {
  const [form, setForm] = useState({ name: '', email: '', company: '', subject: '', message: '', website: '' })
  const [status, setStatus] = useState<{ ok: boolean; text: string } | null>(null)
  const [submitting, setSubmitting] = useState(false)
  const [navOpen, setNavOpen] = useState(false)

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
      setForm({ name: '', email: '', company: '', subject: '', message: '', website: '' })
    } catch (err) {
      setStatus({ ok: false, text: err instanceof Error ? err.message : 'Submission failed' })
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="min-h-screen bg-obsidian-950 text-slate-100">
      <header className="sticky top-0 z-30 border-b border-cyan-500/10 bg-obsidian-950/80 backdrop-blur-xl">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-6 py-4">
          <Link to="/" className="flex items-center gap-3 font-semibold text-white">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl border border-cyan-400/30 bg-obsidian-900 shadow-glow-sm">
              <img src="/assets/vigil-logo.png" alt="VIGIL logo" className="h-7 w-7 rounded-lg object-contain" />
            </div>
            <div>
              <span className="font-display text-lg font-bold tracking-tight">VIGIL</span>
              <span className="ml-2 hidden sm:inline rounded border border-cyan-400/25 bg-cyan-400/10 px-1.5 py-0.5 text-[10px] font-mono uppercase tracking-wider text-aurora-cyan">
                Enterprise SOC
              </span>
            </div>
          </Link>

          <nav className="hidden md:flex items-center gap-7 text-sm font-medium text-slate-300" aria-label="Primary">
            <a href="#capabilities" className="transition-colors hover:text-aurora-cyan">Capabilities</a>
            <a href="#preview" className="transition-colors hover:text-aurora-cyan">Platform</a>
            <a href="#team" className="transition-colors hover:text-aurora-cyan">Team</a>
            <a href="#contact" className="transition-colors hover:text-aurora-cyan">Contact Us</a>
          </nav>

          <div className="flex items-center gap-2.5 sm:gap-3">
            <ThemeToggle />
            <button
              type="button"
              className="md:hidden rounded-lg border border-slate-700 px-2.5 py-1.5 text-xs text-slate-300"
              onClick={() => setNavOpen((v) => !v)}
              aria-label="Toggle navigation"
            >
              Menu
            </button>
            <Link to="/login" className="vigil-btn-primary text-xs sm:text-sm py-2 px-4">
              Sign in to Command Center
              <ArrowRight className="h-4 w-4" />
            </Link>
          </div>
        </div>
        {navOpen && (
          <div className="md:hidden border-t border-slate-800 px-6 py-3 flex flex-col gap-3 text-sm text-slate-300">
            <a href="#capabilities" onClick={() => setNavOpen(false)}>Capabilities</a>
            <a href="#preview" onClick={() => setNavOpen(false)}>Platform</a>
            <a href="#team" onClick={() => setNavOpen(false)}>Team</a>
            <a href="#contact" onClick={() => setNavOpen(false)}>Contact Us</a>
          </div>
        )}
      </header>

      <section className="relative overflow-hidden border-b border-slate-800/70">
        <CyberNetworkBackground variant="hero" />

        <div className="relative z-10 mx-auto grid max-w-6xl gap-12 px-6 py-16 lg:grid-cols-2 lg:items-center lg:py-24">
          <div>
            <div className="inline-flex items-center gap-2 rounded-full border border-cyan-400/30 bg-cyan-400/10 px-3.5 py-1 text-[11px] font-mono uppercase tracking-[0.18em] text-aurora-cyan shadow-glow-sm">
              <ShieldCheck className="h-3.5 w-3.5" />
              Intelligent Enterprise Threat Defense
            </div>
            <h1 className="mt-5 text-4xl font-bold tracking-tight text-white sm:text-5xl lg:leading-[1.12]">
              Explainable Insider Threat &amp; Endpoint Defense
            </h1>
            <p className="mt-5 text-base leading-relaxed text-slate-300">
              VIGIL unifies deterministic behavioral rules, personal user baselines, Isolation Forest anomaly detection,
              macOS RansomGuard monitoring, incident correlation, post-quantum cryptography, and evidence-grounded AI
              investigation into a single Security Operations Center.
            </p>

            <div className="mt-8 flex flex-wrap gap-4">
              <Link to="/login" className="vigil-btn-primary px-5 py-3">
                Launch Command Center
                <ArrowRight className="h-4 w-4" />
              </Link>
              <a href="#capabilities" className="vigil-btn-secondary px-5 py-3 text-sm">
                Explore Platform
              </a>
            </div>

            <div className="mt-8 flex flex-wrap items-center gap-6 border-t border-slate-800/80 pt-6 text-xs text-slate-400">
              <span className="inline-flex items-center gap-2">
                <Cpu className="h-4 w-4 text-aurora-cyan" />
                Local ML + Deterministic Rules
              </span>
              <span className="inline-flex items-center gap-2">
                <Lock className="h-4 w-4 text-violet-400" />
                NIST FIPS 203 &amp; 204 Ready
              </span>
            </div>
          </div>

          <div className="vigil-glass relative rounded-2xl p-3">
            <div className="absolute inset-x-6 top-0 h-px bg-gradient-to-r from-transparent via-cyan-400/70 to-transparent" />
            <div className="mb-2.5 flex items-center justify-between px-2 pt-1 text-[11px] font-mono text-slate-400">
              <span className="inline-flex items-center gap-2 text-aurora-cyan">
                <span className="h-2 w-2 rounded-full bg-emerald-400 animate-pulse" />
                VIGIL PLATFORM BRIEFING
              </span>
              <span>SOC · RANSOMGUARD · AI COPILOT</span>
            </div>
            <video
              controls
              playsInline
              preload="metadata"
              className="aspect-video w-full rounded-xl border border-slate-800 bg-black"
              src="/assets/vigil-intro.mp4"
            >
              Your browser does not support HTML5 video.
            </video>
          </div>
        </div>
      </section>

      <section id="capabilities" className="border-b border-slate-800/70 bg-obsidian-900/35 py-20">
        <div className="mx-auto max-w-6xl px-6">
          <div className="max-w-2xl">
            <p className="text-[11px] font-mono uppercase tracking-[0.2em] text-aurora-cyan">Core Capabilities</p>
            <h2 className="mt-2 text-3xl font-bold tracking-tight text-white">
              End-to-End Enterprise Threat Defense
            </h2>
            <p className="mt-2 text-sm text-slate-400">
              Engineered as a modular FastAPI monolith with React, TypeScript, Neon PostgreSQL, local RAG, and
              human-in-the-loop containment.
            </p>
          </div>

          <div className="mt-12 grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
            {CAPABILITIES.map((c) => {
              const Icon = c.icon
              return (
                <div key={c.title} className="vigil-glass vigil-glass-hover rounded-2xl p-6">
                  <div className="flex items-center justify-between">
                    <div className="flex h-10 w-10 items-center justify-center rounded-xl border border-cyan-400/25 bg-cyan-400/10 text-aurora-cyan">
                      <Icon className="h-5 w-5" />
                    </div>
                    <span className="rounded-full border border-slate-700/80 bg-obsidian-950/70 px-2.5 py-0.5 text-[10px] font-mono uppercase tracking-wider text-slate-400">
                      {c.tag}
                    </span>
                  </div>
                  <h3 className="mt-5 text-base font-semibold text-white">{c.title}</h3>
                  <p className="mt-2 text-sm leading-relaxed text-slate-400">{c.desc}</p>
                </div>
              )
            })}
          </div>
        </div>
      </section>

      <section id="preview" className="mx-auto max-w-6xl px-6 py-20">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <p className="text-[11px] font-mono uppercase tracking-[0.2em] text-aurora-cyan">Architecture &amp; Preview</p>
            <h2 className="mt-2 text-3xl font-bold tracking-tight text-white">How VIGIL Operates</h2>
          </div>
          <Link to="/login" className="text-xs font-semibold text-aurora-cyan hover:underline inline-flex items-center gap-1">
            Open Command Center <ArrowRight className="h-3.5 w-3.5" />
          </Link>
        </div>

        <div className="mt-10 grid gap-6 md:grid-cols-3">
          <div className="vigil-glass rounded-2xl p-6 border-t-2 border-t-cyan-400/70">
            <p className="text-xs font-mono uppercase tracking-wider text-aurora-cyan">01 · Collect &amp; Distinguish</p>
            <h3 className="mt-2 text-base font-semibold text-white">Provenance-Tracked Telemetry</h3>
            <p className="mt-2 text-sm leading-relaxed text-slate-400">
              Genuine macOS endpoint events are tagged <code className="text-teal-300">endpoint_agent</code> and
              strictly separated from <code className="text-indigo-300">simulated</code> baseline telemetry.
            </p>
          </div>
          <div className="vigil-glass rounded-2xl p-6 border-t-2 border-t-blue-400/70">
            <p className="text-xs font-mono uppercase tracking-wider text-blue-400">02 · Score &amp; Correlate</p>
            <h3 className="mt-2 text-base font-semibold text-white">Deterministic + ML Scoring</h3>
            <p className="mt-2 text-sm leading-relaxed text-slate-400">
              Core threat detection runs locally without OpenAI dependency. Related alerts cluster deterministically
              into incidents with plain-English explanations.
            </p>
          </div>
          <div className="vigil-glass rounded-2xl p-6 border-t-2 border-t-violet-400/70">
            <p className="text-xs font-mono uppercase tracking-wider text-violet-400">03 · Investigate &amp; Contain</p>
            <h3 className="mt-2 text-base font-semibold text-white">Human-Approved Containment</h3>
            <p className="mt-2 text-sm leading-relaxed text-slate-400">
              Analysts inspect unified timelines, query the grounded AI Copilot, and approve containment actions with
              complete audit attribution.
            </p>
          </div>
        </div>

        <div className="vigil-glass mt-8 overflow-hidden rounded-2xl">
          <div className="flex items-center justify-between border-b border-slate-800/80 px-5 py-3 text-[11px] font-mono text-slate-400">
            <span className="text-aurora-cyan">COMMAND CENTER PREVIEW</span>
            <span>OVERVIEW · INCIDENTS · COPILOT</span>
          </div>
          <div className="grid gap-px bg-slate-800/60 sm:grid-cols-4">
            {[
              ['INSIDER THREAT', 'Personal baselines + Isolation Forest'],
              ['RANSOMGUARD', 'Protected-folder burst detection'],
              ['AI COPILOT', 'RAG-grounded investigation'],
              ['PQC LAB', 'ML-KEM-768 · ML-DSA-65'],
            ].map(([k, v]) => (
              <div key={k} className="bg-obsidian-900/90 px-5 py-6">
                <p className="text-[10px] font-mono tracking-widest text-aurora-cyan">{k}</p>
                <p className="mt-2 text-sm text-slate-300">{v}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      <section id="team" className="border-t border-slate-800/70 bg-obsidian-900/35 py-20">
        <div className="mx-auto max-w-6xl px-6">
          <div className="text-center max-w-2xl mx-auto">
            <p className="text-[11px] font-mono uppercase tracking-[0.2em] text-aurora-cyan">Engineering Leadership</p>
            <h2 className="mt-2 text-3xl font-bold tracking-tight text-white">Meet Our Team</h2>
            <p className="mt-2 text-sm text-slate-400">
              The specialists behind VIGIL&apos;s threat intelligence, security architecture, and web platform.
            </p>
          </div>

          <div className="mt-12 grid gap-6 sm:grid-cols-3">
            {TEAM_MEMBERS.map((member) => (
              <div
                key={member.name}
                className="vigil-glass vigil-glass-hover group relative overflow-hidden rounded-2xl p-7 text-center"
              >
                <div className={`mx-auto flex h-20 w-20 items-center justify-center rounded-full bg-gradient-to-br ${member.ring} p-px`}>
                  <div className={`flex h-full w-full items-center justify-center rounded-full bg-obsidian-950 text-lg font-bold tracking-wider ${member.text}`}>
                    {member.initials}
                  </div>
                </div>
                <h3 className="mt-5 text-lg font-semibold text-white">{member.name}</h3>
                <p className="mt-1.5 inline-flex items-center gap-1.5 rounded-full border border-slate-700/80 bg-obsidian-950/70 px-3 py-1 text-xs font-mono uppercase tracking-wider text-aurora-cyan">
                  <UserCheck className="h-3.5 w-3.5" />
                  {member.role}
                </p>
              </div>
            ))}
          </div>
        </div>
      </section>

      <section id="contact" className="border-t border-slate-800/70 py-20">
        <div className="mx-auto max-w-3xl px-6">
          <div className="vigil-glass relative overflow-hidden rounded-2xl p-7 sm:p-10">
            <div className="absolute inset-x-0 top-0 h-px bg-gradient-to-r from-transparent via-cyan-400/60 to-transparent" />
            <div className="flex items-center gap-2 text-[11px] font-mono uppercase tracking-[0.2em] text-aurora-cyan">
              <Mail className="h-3.5 w-3.5" />
              Contact Us
            </div>
            <h2 className="mt-2 text-2xl font-bold text-white">Contact Security Engineering</h2>
            <p className="mt-1.5 text-sm text-slate-400">
              Request an enterprise deployment walkthrough, security architecture review, or platform demonstration.
            </p>

            <form onSubmit={handleContact} className="mt-6 space-y-4">
              {/* Honeypot field for basic bot protection */}
              <div className="sr-only" aria-hidden="true">
                <label htmlFor="contact-website">Website</label>
                <input
                  id="contact-website"
                  name="website"
                  type="text"
                  tabIndex={-1}
                  autoComplete="off"
                  value={form.website}
                  onChange={(e) => setForm({ ...form, website: e.target.value })}
                />
              </div>
              <div className="grid gap-4 sm:grid-cols-2">
                <div>
                  <label htmlFor="contact-name" className="block text-xs font-medium text-slate-300 mb-1.5">
                    Name
                  </label>
                  <input
                    id="contact-name"
                    required
                    minLength={2}
                    placeholder="Your name"
                    value={form.name}
                    onChange={(e) => setForm({ ...form, name: e.target.value })}
                    className="vigil-input"
                  />
                </div>
                <div>
                  <label htmlFor="contact-email" className="block text-xs font-medium text-slate-300 mb-1.5">
                    Email
                  </label>
                  <input
                    id="contact-email"
                    required
                    type="email"
                    placeholder="work@company.com"
                    value={form.email}
                    onChange={(e) => setForm({ ...form, email: e.target.value })}
                    className="vigil-input"
                  />
                </div>
              </div>

              <div className="grid gap-4 sm:grid-cols-2">
                <div>
                  <label htmlFor="contact-company" className="block text-xs font-medium text-slate-300 mb-1.5">
                    Organization (optional)
                  </label>
                  <input
                    id="contact-company"
                    placeholder="Organization"
                    value={form.company}
                    onChange={(e) => setForm({ ...form, company: e.target.value })}
                    className="vigil-input"
                  />
                </div>
                <div>
                  <label htmlFor="contact-subject" className="block text-xs font-medium text-slate-300 mb-1.5">
                    Subject
                  </label>
                  <input
                    id="contact-subject"
                    placeholder="Subject"
                    value={form.subject}
                    onChange={(e) => setForm({ ...form, subject: e.target.value })}
                    className="vigil-input"
                  />
                </div>
              </div>

              <div>
                <label htmlFor="contact-message" className="block text-xs font-medium text-slate-300 mb-1.5">
                  Message
                </label>
                <textarea
                  id="contact-message"
                  required
                  minLength={10}
                  rows={4}
                  placeholder="How can VIGIL help your security team?"
                  value={form.message}
                  onChange={(e) => setForm({ ...form, message: e.target.value })}
                  className="vigil-input"
                />
              </div>

              {status && (
                <div
                  role="status"
                  className={`flex items-center gap-2 rounded-xl border px-4 py-3 text-sm ${
                    status.ok
                      ? 'border-emerald-500/35 bg-emerald-500/10 text-emerald-300'
                      : 'border-rose-500/35 bg-rose-500/10 text-rose-300'
                  }`}
                >
                  {status.ok && <CheckCircle2 className="h-4 w-4 shrink-0" />}
                  <span>{status.text}</span>
                </div>
              )}

              <button type="submit" disabled={submitting} className="vigil-btn-primary px-6 py-2.5">
                {submitting ? 'Sending…' : 'Send Message'}
              </button>
            </form>
          </div>
        </div>
      </section>

      <footer className="border-t border-slate-800/80 bg-obsidian-950 py-10">
        <div className="mx-auto flex max-w-6xl flex-col items-center justify-between gap-4 px-6 text-xs text-slate-500 sm:flex-row">
          <div className="flex items-center gap-2.5">
            <img src="/assets/vigil-logo.png" alt="VIGIL logo" className="h-6 w-6 rounded object-contain" />
            <span className="font-semibold text-slate-300">VIGIL</span>
            <span>· Intelligent Enterprise Threat Defense Platform</span>
          </div>
          <div className="flex flex-wrap items-center gap-5 text-slate-400">
            <a href="#capabilities" className="hover:text-aurora-cyan">Capabilities</a>
            <a href="#team" className="hover:text-aurora-cyan">Team</a>
            <a href="#contact" className="hover:text-aurora-cyan">Contact Us</a>
            <Link to="/login" className="hover:text-aurora-cyan">Command Center</Link>
          </div>
        </div>
      </footer>
    </div>
  )
}
