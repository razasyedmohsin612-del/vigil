import React, { useState } from 'react'
import { Link, NavLink, Outlet, useNavigate } from 'react-router-dom'
import {
  Activity,
  Bot,
  ChevronLeft,
  ChevronRight,
  FileText,
  FolderLock,
  KeyRound,
  LogOut,
  Menu,
  ShieldAlert,
  ShieldCheck,
  UserCheck,
  Users,
  X,
} from 'lucide-react'
import { useAuth } from '../features/auth/AuthContext'
import { ThemeToggle } from '../components/ui'
import type { Role } from '../types/api'

interface NavItem {
  to: string
  label: string
  roles: Role[]
  icon: React.ComponentType<{ className?: string }>
}

interface NavGroup {
  label: string
  items: NavItem[]
}

const NAV_GROUPS: NavGroup[] = [
  {
    label: 'Operations',
    items: [
      { to: '/app/overview', label: 'Overview & Alerts', roles: ['administrator', 'security_analyst'], icon: Activity },
      { to: '/app/incidents', label: 'Incidents', roles: ['administrator', 'security_analyst'], icon: ShieldAlert },
      { to: '/app/endpoints', label: 'Endpoints & RansomGuard', roles: ['administrator', 'security_analyst'], icon: FolderLock },
    ],
  },
  {
    label: 'Intelligence',
    items: [
      { to: '/app/copilot', label: 'AI Copilot & RAG', roles: ['administrator', 'security_analyst'], icon: Bot },
      { to: '/app/pqc', label: 'PQC Lab', roles: ['administrator', 'security_analyst'], icon: KeyRound },
    ],
  },
  {
    label: 'Governance',
    items: [
      { to: '/app/reports', label: 'Audit & Reports', roles: ['administrator', 'security_analyst'], icon: FileText },
      { to: '/app/admin', label: 'Administration', roles: ['administrator'], icon: Users },
      { to: '/app/employee', label: 'My Account & Devices', roles: ['employee', 'security_analyst', 'administrator'], icon: UserCheck },
    ],
  },
]

export function CommandLayout() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  const [mobileOpen, setMobileOpen] = useState(false)
  const [collapsed, setCollapsed] = useState(false)

  async function handleLogout() {
    await logout()
    navigate('/login?reason=logged_out', { replace: true })
  }

  const initials = (user?.full_name || 'V')
    .split(' ')
    .filter(Boolean)
    .slice(0, 2)
    .map((p) => p[0]?.toUpperCase())
    .join('')

  function renderNav(compact: boolean) {
    return (
      <nav className={`${compact ? 'px-2' : 'px-3'} py-4 space-y-5`} aria-label="Command Center navigation">
        {NAV_GROUPS.map((group) => {
          const visible = group.items.filter((item) => (user ? item.roles.includes(user.role) : false))
          if (visible.length === 0) return null
          return (
            <div key={group.label}>
              {!compact && (
                <p className="mb-2 px-3 text-[10px] font-mono uppercase tracking-[0.18em] text-slate-500">
                  {group.label}
                </p>
              )}
              <div className="space-y-1">
                {visible.map((item) => {
                  const Icon = item.icon
                  return (
                    <NavLink
                      key={item.to}
                      to={item.to}
                      title={item.label}
                      onClick={() => setMobileOpen(false)}
                      className={({ isActive }) =>
                        `group relative flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition-all ${
                          compact ? 'justify-center px-2' : ''
                        } ${
                          isActive
                            ? 'bg-cyan-400/12 text-aurora-cyan'
                            : 'text-slate-300 hover:bg-slate-800/60 hover:text-white'
                        }`
                      }
                    >
                      {({ isActive }) => (
                        <>
                          {isActive && (
                            <span className="absolute left-0 top-1/2 h-5 w-0.5 -translate-y-1/2 rounded-full bg-aurora-cyan shadow-glow-sm" />
                          )}
                          <Icon className="h-4 w-4 shrink-0" />
                          {!compact && <span className="truncate">{item.label}</span>}
                        </>
                      )}
                    </NavLink>
                  )
                })}
              </div>
            </div>
          )
        })}
      </nav>
    )
  }

  const sidebarInner = (compact: boolean, showClose: boolean) => (
    <div
      className={`flex h-full flex-col justify-between border-r border-cyan-500/10 bg-obsidian-900/95 backdrop-blur-xl ${
        compact ? 'w-[76px]' : 'w-64'
      } transition-[width] duration-300`}
    >
      <div className="min-h-0 overflow-y-auto">
        <div className={`flex items-center border-b border-cyan-500/10 ${compact ? 'justify-center px-2 py-4' : 'justify-between px-4 py-4'}`}>
          <Link to="/" className="flex items-center gap-2.5 text-white">
            <img src="/assets/vigil-logo.png" alt="VIGIL logo" className="h-8 w-8 rounded-lg object-contain" />
            {!compact && (
              <span className="font-display font-semibold tracking-tight">
                VIGIL
                <span className="ml-2 text-[11px] font-mono uppercase tracking-wider text-aurora-cyan">SOC</span>
              </span>
            )}
          </Link>
          {showClose && (
            <button type="button" className="text-slate-400 hover:text-white" onClick={() => setMobileOpen(false)} aria-label="Close navigation">
              <X className="h-5 w-5" />
            </button>
          )}
        </div>
        {renderNav(compact)}
      </div>

      <div className={`border-t border-cyan-500/10 ${compact ? 'p-2' : 'p-4'} space-y-3`}>
        {user && (
          <div className={`flex items-center gap-3 ${compact ? 'justify-center' : ''}`}>
            <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg border border-cyan-400/30 bg-cyan-400/10 text-xs font-bold text-aurora-cyan">
              {initials}
            </div>
            {!compact && (
              <div className="min-w-0 text-xs">
                <p className="truncate font-semibold text-white">{user.full_name}</p>
                <p className="truncate text-slate-400">{user.email}</p>
                <span className="mt-1 inline-flex items-center gap-1 rounded border border-aurora-teal/30 bg-aurora-teal/10 px-2 py-0.5 text-[11px] font-mono uppercase text-aurora-teal">
                  <ShieldCheck className="h-3 w-3" />
                  {user.role.replace('_', ' ')}
                </span>
              </div>
            )}
          </div>
        )}
        <button
          type="button"
          onClick={handleLogout}
          title="Sign out"
          className={`flex w-full items-center gap-2 rounded-lg border border-slate-700 bg-obsidian-950 px-3 py-2 text-xs font-medium text-slate-300 hover:border-rose-500/50 hover:text-rose-300 ${
            compact ? 'justify-center px-2' : 'justify-center'
          }`}
        >
          <LogOut className="h-3.5 w-3.5" />
          {!compact && 'Sign out'}
        </button>
      </div>
    </div>
  )

  return (
    <div className="flex min-h-screen bg-obsidian-950 text-slate-100">
      <aside className="relative hidden lg:block shrink-0">
        {sidebarInner(collapsed, false)}
        <button
          type="button"
          onClick={() => setCollapsed((v) => !v)}
          aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
          className="absolute -right-3 top-20 z-20 flex h-6 w-6 items-center justify-center rounded-full border border-cyan-500/25 bg-obsidian-850 text-slate-300 hover:text-white"
        >
          {collapsed ? <ChevronRight className="h-3.5 w-3.5" /> : <ChevronLeft className="h-3.5 w-3.5" />}
        </button>
      </aside>

      {mobileOpen && (
        <div className="fixed inset-0 z-40 flex lg:hidden">
          <div className="fixed inset-0 bg-black/60 backdrop-blur-sm" onClick={() => setMobileOpen(false)} />
          <div className="relative z-50 flex">{sidebarInner(false, true)}</div>
        </div>
      )}

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="flex items-center justify-between border-b border-cyan-500/10 bg-obsidian-900/70 px-4 py-3 backdrop-blur lg:px-6">
          <div className="flex items-center gap-3">
            <button
              type="button"
              className="lg:hidden rounded-lg border border-slate-700 p-1.5 text-slate-300 hover:text-white"
              onClick={() => setMobileOpen(true)}
              aria-label="Open navigation"
            >
              <Menu className="h-5 w-5" />
            </button>
            <span className="text-xs font-mono uppercase tracking-widest text-slate-400">
              Enterprise Threat Defense Command Center
            </span>
          </div>
          <div className="flex items-center gap-3 text-xs text-slate-400">
            <span className="hidden sm:inline">Org #{user?.organization_id}</span>
            <ThemeToggle />
            <Link to="/" className="text-slate-300 hover:text-aurora-cyan">
              Public Site
            </Link>
          </div>
        </header>

        <main className="relative flex-1 overflow-x-hidden p-4 lg:p-6">
          <div className="pointer-events-none absolute inset-0 bg-[radial-gradient(ellipse_at_top,rgba(34,211,238,0.05),transparent_45%)]" />
          <div className="relative">
            <Outlet />
          </div>
        </main>
      </div>
    </div>
  )
}
