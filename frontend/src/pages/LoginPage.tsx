import React, { useEffect, useState } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import { Lock } from 'lucide-react'
import { useAuth } from '../features/auth/AuthContext'

export function LoginPage() {
  const { user, login } = useAuth()
  const navigate = useNavigate()
  const [params] = useSearchParams()
  const reason = params.get('reason')

  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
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
      setError(err instanceof Error ? err.message : 'Sign in failed')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="flex min-h-screen flex-col bg-obsidian-950 text-slate-100">
      <header className="border-b border-slate-800/80 bg-obsidian-900/70 px-6 py-4 flex items-center justify-between">
        <Link to="/" className="flex items-center gap-2.5 font-semibold text-white">
          <img src="/assets/vigil-logo.png" alt="VIGIL logo" className="h-8 w-8 rounded-lg object-contain" />
          <span>VIGIL</span>
        </Link>
        <Link to="/" className="text-xs text-slate-400 hover:text-white">
          Back to Public Site
        </Link>
      </header>

      <main className="flex flex-1 items-center justify-center p-6">
        <div className="w-full max-w-md rounded-xl border border-slate-800 bg-obsidian-900 p-8 shadow-2xl">
          <div className="flex items-center gap-2 text-aurora-cyan text-xs font-mono uppercase tracking-wider">
            <Lock className="h-3.5 w-3.5" />
            Authenticated Session
          </div>
          <h1 className="mt-2 text-2xl font-bold text-white">Sign in to VIGIL</h1>
          <p className="mt-1 text-sm text-slate-400">Enterprise Security Command Center</p>

          {reason === 'session_expired' && (
            <div className="mt-4 rounded-lg border border-amber-500/30 bg-amber-500/10 px-3.5 py-2.5 text-xs text-amber-200">
              Your session has expired or is invalid. Please sign in again.
            </div>
          )}
          {reason === 'logged_out' && (
            <div className="mt-4 rounded-lg border border-cyan-500/30 bg-cyan-500/10 px-3.5 py-2.5 text-xs text-cyan-200">
              You have been signed out securely.
            </div>
          )}

          <form onSubmit={handleSubmit} className="mt-6 space-y-4">
            <div>
              <label htmlFor="login-email" className="block text-xs font-medium text-slate-300">
                Work email
              </label>
              <input
                id="login-email"
                type="email"
                required
                autoComplete="username"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="analyst@company.com"
                className="mt-1.5 w-full rounded-lg border border-slate-700 bg-obsidian-950 px-3.5 py-2.5 text-sm text-white placeholder-slate-500 focus:border-aurora-cyan focus:outline-none"
              />
            </div>

            <div>
              <label htmlFor="login-password" className="block text-xs font-medium text-slate-300">
                Password
              </label>
              <input
                id="login-password"
                type="password"
                required
                autoComplete="current-password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="Enter password"
                className="mt-1.5 w-full rounded-lg border border-slate-700 bg-obsidian-950 px-3.5 py-2.5 text-sm text-white placeholder-slate-500 focus:border-aurora-cyan focus:outline-none"
              />
            </div>

            {error && (
              <div role="alert" className="rounded-lg border border-rose-500/40 bg-rose-500/10 px-3.5 py-2.5 text-xs text-rose-300">
                {error}
              </div>
            )}

            <button
              type="submit"
              disabled={submitting}
              className="w-full rounded-lg bg-aurora-cyan py-2.5 text-sm font-semibold text-obsidian-950 hover:bg-cyan-300 disabled:opacity-60 transition-colors"
            >
              {submitting ? 'Signing in…' : 'Sign in'}
            </button>
          </form>
        </div>
      </main>
    </div>
  )
}
