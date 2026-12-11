import React, { createContext, useCallback, useContext, useEffect, useState } from 'react'
import { apiFetch, setUnauthorizedHandler } from '../../services/api'
import type { Role, User } from '../../types/api'

interface AuthContextValue {
  user: User | null
  loading: boolean
  sessionExpired: boolean
  login: (email: string, password: string) => Promise<User>
  logout: () => Promise<void>
  refresh: () => Promise<void>
  hasRole: (...roles: Role[]) => boolean
}

const AuthContext = createContext<AuthContextValue | null>(null)

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null)
  const [loading, setLoading] = useState(true)
  const [sessionExpired, setSessionExpired] = useState(false)

  const handleUnauthorized = useCallback(() => {
    setUser((prev) => {
      if (prev !== null) setSessionExpired(true)
      return null
    })
  }, [])

  useEffect(() => {
    setUnauthorizedHandler(handleUnauthorized)
    return () => setUnauthorizedHandler(null)
  }, [handleUnauthorized])

  const refresh = useCallback(async () => {
    setLoading(true)
    try {
      const me = await apiFetch<User>('/api/auth/me')
      setUser(me)
      setSessionExpired(false)
    } catch {
      setUser(null)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    refresh()
  }, [refresh])

  const login = useCallback(async (email: string, password: string): Promise<User> => {
    const me = await apiFetch<User>('/api/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    })
    setUser(me)
    setSessionExpired(false)
    return me
  }, [])

  const logout = useCallback(async () => {
    try {
      await apiFetch<{ ok: boolean }>('/api/auth/logout', { method: 'POST' })
    } finally {
      setUser(null)
      setSessionExpired(false)
    }
  }, [])

  const hasRole = useCallback(
    (...roles: Role[]) => (user ? roles.includes(user.role) : false),
    [user],
  )

  return (
    <AuthContext.Provider value={{ user, loading, sessionExpired, login, logout, refresh, hasRole }}>
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider')
  return ctx
}
