import React, { useEffect, useState } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import { ArrowLeft, Eye, EyeOff, Lock, Mail, ShieldCheck } from 'lucide-react'
import { CyberNetworkBackground } from '../components/CyberBackground'
import { ThemeToggle } from '../components/ui'
import { ShieldEmblem } from '../components/VigilRobot'
import { useAuth } from '../features/auth/AuthContext'
import { ApiError } from '../services/api'

export function LoginPage() {
  const { user, login } = useAuth()
  const navigate = useNavigate()
  const [params] = useSearchParams()
  const reason = params.get('reason')

  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)

  useEffect(() => {
    if (user) {
      navigate(user.role === 'employee' ? '/app/employee' : '/app/overview', { replace: true })
    }
  }, [user, navigate])

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault()
    setError(null)
    setSubmitting(true)
    try {
      const me = await login(email.trim(), password)
      navigate(me.role === 'employee' ? '/app/employee' : '/app/overview', { replace: true })
    } catch (err) {
      if (err instanceof ApiError) {
        if (err.status === 401) setError('Invalid email or password. Check your credentials and try again.')
        else if (err.status === 429) setError(err.message)
        else setError(err.message || 'A server error prevented sign-in. Please try again.')
      } else {
        setError('Unable to reach VIGIL. Check your connection and try again.')
      }
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="relative flex min-h-screen flex-col overflow-hidden bg-obsidian-950 text-slate-100">
      <CyberNetworkBackground variant="login" />

      <div className="relative z-10 flex items-center justify-between px-5 py-5 sm:px-8">
        <Link to="/" className="flex items-center gap-3 text-white">
          <img src="/assets/vigil-logo.png" alt="VIGIL logo" className="h-8 w-8 rounded-lg object-contain" />
          <span className="font-display text-lg font-bold tracking-tight">VIGIL</span>
        </Link>
        <div className="flex items-center gap-2.5">
          <ThemeToggle />
          <Link
            to="/"
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700/60 bg-obsidian-900/40 px-3 py-1.5 text-xs text-slate-300 backdrop-blur hover:border-cyan-400/40 hover:text-white"
          >
            <ArrowLeft className="h-3.5 w-3.5" />
            Back to Public Site
          </Link>
        </div>
      </div>

      <main className="relative z-10 flex flex-1 items-center justify-center px-4 pb-12">
        <div className="w-full max-w-[420px]">
          <div className="mb-5">
            <ShieldEmblem size={96} />
          </div>

          <div className="vigil-glass relative overflow-hidden rounded-2xl p-7 sm:p-8">
            <div className="absolute inset-x-0 top-0 h-px bg-gradient-to-r from-transparent via-cyan-400/70 to-transparent" />
            <div className="absolute -right-16 -top-16 h-40 w-40 rounded-full bg-cyan-400/10 blur-3xl" />

            <div className="relative text-center">
              <p className="text-[11px] font-mono uppercase tracking-[0.22em] text-aurora-cyan">VIGIL</p>
              <h1 className="mt-1.5 font-display text-2xl font-bold tracking-tight text-white">Sign in to VIGIL</h1>
              <p className="mt-1.5 text-xs font-medium uppercase tracking-[0.16em] text-slate-400">
                Security Operations Center
              </p>
            </div>

            {reason === 'session_expired' && (
              <div className="mt-5 rounded-xl border border-amber-500/35 bg-amber-500/10 px-3.5 py-2.5 text-xs text-amber-200">
                Your session has expired or is invalid. Please sign in again.
              </div>
            )}
            {reason === 'logged_out' && (
              <div className="mt-5 rounded-xl border border-cyan-500/35 bg-cyan-500/10 px-3.5 py-2.5 text-xs text-cyan-200">
                You have been signed out securely.
              </div>
            )}

            <form onSubmit={handleSubmit} className="relative mt-6 space-y-4">
              <div>
                <label htmlFor="login-email" className="block text-xs font-medium text-slate-300">
                  Work email
                </label>
                <div className="relative mt-1.5">
                  <Mail className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
                  <input
                    id="login-email"
                    type="email"
                    required
                    autoComplete="username"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="analyst@company.com"
                    className="vigil-input pl-11 pr-4"
                  />
                </div>
              </div>

              <div>
                <label htmlFor="login-password" className="block text-xs font-medium text-slate-300">
                  Password
                </label>
                <div className="relative mt-1.5">
                  <Lock className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
                  <input
                    id="login-password"
                    type={showPassword ? 'text' : 'password'}
                    required
                    autoComplete="current-password"
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="Enter password"
                    className="vigil-input pl-11 pr-11"
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword((prev) => !prev)}
                    aria-label={showPassword ? 'Hide characters' : 'Show characters'}
                    className="absolute inset-y-0 right-0 flex w-10 items-center justify-center text-slate-400 transition-colors hover:text-aurora-cyan"
                  >
                    {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                  </button>
                </div>
              </div>

              {error && (
                <div role="alert" className="rounded-xl border border-rose-500/40 bg-rose-500/10 px-3.5 py-2.5 text-xs text-rose-300">
                  {error}
                </div>
              )}

              <button type="submit" disabled={submitting} className="vigil-btn-primary w-full py-2.5">
                {submitting ? (
                  <>
                    <span className="h-4 w-4 animate-spin rounded-full border-2 border-current border-t-transparent" />
                    Authenticating…
                  </>
                ) : (
                  'Sign in'
                )}
              </button>
            </form>

            <div className="relative mt-6 flex items-center justify-between border-t border-slate-800/80 pt-4 text-[11px] text-slate-500">
              <span className="inline-flex items-center gap-1.5">
                <ShieldCheck className="h-3.5 w-3.5 text-emerald-400" />
                HTTP-only cookie session
              </span>
              <span>RBAC enforced</span>
            </div>
          </div>
        </div>
      </main>
    </div>
  )
}
