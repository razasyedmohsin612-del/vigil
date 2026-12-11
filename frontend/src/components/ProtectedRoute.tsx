import React from 'react'
import { Navigate, useLocation } from 'react-router-dom'
import { useAuth } from '../features/auth/AuthContext'
import type { Role } from '../types/api'

export function ProtectedRoute({
  children,
  allowedRoles,
}: {
  children: React.ReactNode
  allowedRoles?: Role[]
}) {
  const { user, loading, sessionExpired } = useAuth()
  const location = useLocation()

  if (loading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-obsidian-950 text-slate-300">
        <div className="flex items-center gap-3 text-sm">
          <span className="h-4 w-4 animate-spin rounded-full border-2 border-aurora-cyan border-t-transparent" />
          Verifying session…
        </div>
      </div>
    )
  }

  if (!user) {
    const query = sessionExpired ? '?reason=session_expired' : ''
    return <Navigate to={`/login${query}`} state={{ from: location.pathname }} replace />
  }

  if (allowedRoles && !allowedRoles.includes(user.role)) {
    const fallback = user.role === 'employee' ? '/app/employee' : '/app/overview'
    return <Navigate to={fallback} replace />
  }

  return <>{children}</>
}
