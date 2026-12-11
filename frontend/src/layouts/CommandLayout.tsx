import React, { useState } from 'react'
import { Link, NavLink, Outlet, useNavigate } from 'react-router-dom'
import {
  Activity,
  Bot,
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
import type { Role } from '../types/api'

interface NavItem {
  to: string
  label: string
  roles: Role[]
  icon: React.ComponentType<{ className?: string }>
}

const NAV_ITEMS: NavItem[] = [
  { to: '/app/overview', label: 'Overview & Alerts', roles: ['administrator', 'security_analyst'], icon: Activity },
  { to: '/app/incidents', label: 'Incidents', roles: ['administrator', 'security_analyst'], icon: ShieldAlert },
  { to: '/app/endpoints', label: 'Endpoints & RansomGuard', roles: ['administrator', 'security_analyst'], icon: FolderLock },
  { to: '/app/copilot', label: 'AI Copilot & RAG', roles: ['administrator', 'security_analyst'], icon: Bot },
  { to: '/app/pqc', label: 'PQC Lab', roles: ['administrator', 'security_analyst'], icon: KeyRound },
  { to: '/app/reports', label: 'Audit & Reports', roles: ['administrator', 'security_analyst'], icon: FileText },
  { to: '/app/admin', label: 'Administration', roles: ['administrator'], icon: Users },
  { to: '/app/employee', label: 'My Account & Devices', roles: ['employee', 'security_analyst', 'administrator'], icon: UserCheck },
]

export function CommandLayout() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  const [mobileOpen, setMobileOpen] = useState(false)

  const visibleItems = NAV_ITEMS.filter((item) => (user ? item.roles.includes(user.role) : false))

  async function handleLogout() {
    await logout()
    navigate('/login?reason=logged_out', { replace: true })
  }

  const sidebarContent = (
    <div className="flex h-full flex-col justify-between bg-obsidian-900 border-r border-slate-800/80 w-64">
      <div>
        <div className="flex items-center justify-between px-5 py-4 border-b border-slate-800/80">
          <Link to="/" className="flex items-center gap-2.5 text-white font-semibold tracking-tight">
            <img src="/assets/vigil-logo.png" alt="VIGIL logo" className="h-8 w-8 rounded-lg object-contain bg-obsidian-950" />
            <span>VIGIL</span>
            <span className="text-[11px] font-mono uppercase tracking-wider text-aurora-cyan">SOC</span>
          </Link>
          <button
            type="button"
            className="lg:hidden text-slate-400 hover:text-white"
            onClick={() => setMobileOpen(false)}
            aria-label="Close navigation"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <nav className="px-3 py-4 space-y-1" aria-label="Command Center navigation">
          {visibleItems.map((item) => {
            const Icon = item.icon
            return (
              <NavLink
                key={item.to}
                to={item.to}
                onClick={() => setMobileOpen(false)}
                className={({ isActive }) =>
                  `flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition-colors ${
                    isActive
                      ? 'bg-aurora-cyan/15 text-aurora-cyan border border-aurora-cyan/30'
                      : 'text-slate-300 hover:bg-slate-800/60 hover:text-white border border-transparent'
                  }`
                }
              >
                <Icon className="h-4 w-4 shrink-0" />
                <span>{item.label}</span>
              </NavLink>
            )
          })}
        </nav>
      </div>

      <div className="border-t border-slate-800/80 p-4 space-y-3">
        {user && (
          <div className="text-xs">
            <p className="font-semibold text-white truncate">{user.full_name}</p>
            <p className="text-slate-400 truncate">{user.email}</p>
            <span className="mt-1.5 inline-flex items-center gap-1 rounded border border-aurora-teal/30 bg-aurora-teal/10 px-2 py-0.5 text-[11px] font-mono uppercase text-aurora-teal">
              <ShieldCheck className="h-3 w-3" />
              {user.role.replace('_', ' ')}
            </span>
          </div>
        )}
        <button
          type="button"
          onClick={handleLogout}
          className="flex w-full items-center justify-center gap-2 rounded-lg border border-slate-700 bg-obsidian-950 px-3 py-2 text-xs font-medium text-slate-300 hover:border-rose-500/50 hover:text-rose-300 transition-colors"
        >
          <LogOut className="h-3.5 w-3.5" />
          Sign out
        </button>
      </div>
    </div>
  )

  return (
    <div className="flex min-h-screen bg-obsidian-950 text-slate-100">
      <aside className="hidden lg:block shrink-0">{sidebarContent}</aside>

      {mobileOpen && (
        <div className="fixed inset-0 z-40 flex lg:hidden">
          <div className="fixed inset-0 bg-black/60" onClick={() => setMobileOpen(false)} />
          <div className="relative z-50 flex">{sidebarContent}</div>
        </div>
      )}

      <div className="flex flex-1 flex-col min-w-0">
        <header className="flex items-center justify-between border-b border-slate-800/80 bg-obsidian-900/70 backdrop-blur px-4 py-3 lg:px-6">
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
            <Link to="/" className="text-slate-300 hover:text-aurora-cyan">
              Public Site
            </Link>
          </div>
        </header>

        <main className="flex-1 p-4 lg:p-6 overflow-x-hidden">
          <Outlet />
        </main>
      </div>
    </div>
  )
}
