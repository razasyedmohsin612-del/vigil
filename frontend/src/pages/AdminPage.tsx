import React, { useCallback, useEffect, useState } from 'react'
import { useAuth } from '../features/auth/AuthContext'
import { apiFetch } from '../services/api'
import type { DeviceItem, Organization, Role, User } from '../types/api'
import { Banner, CustomSelect, PageHeader } from '../components/ui'

interface ContactRow {
  id: number
  at: string
  name: string
  email: string
  company: string
  subject: string
  message: string
}

export function AdminPage() {
  const { user: currentUser } = useAuth()
  const [users, setUsers] = useState<User[]>([])
  const [org, setOrg] = useState<Organization | null>(null)
  const [devices, setDevices] = useState<DeviceItem[]>([])
  const [orgName, setOrgName] = useState('')
  const [userForm, setUserForm] = useState({ email: '', full_name: '', password: '', role: 'security_analyst' as Role })
  const [agentForm, setAgentForm] = useState({ device_key: '', hostname: '', os_version: '' })
  const [newAgentKey, setNewAgentKey] = useState<string | null>(null)
  const [contacts, setContacts] = useState<ContactRow[]>([])
  const [error, setError] = useState<string | null>(null)
  const [flash, setFlash] = useState<string | null>(null)

  const load = useCallback(async () => {
    setError(null)
    try {
      const [u, o, d, c] = await Promise.all([
        apiFetch<User[]>('/api/users'),
        apiFetch<Organization>('/api/organization'),
        apiFetch<DeviceItem[]>('/api/devices'),
        apiFetch<ContactRow[]>('/api/contact'),
      ])
      setUsers(u)
      setOrg(o)
      setOrgName(o.name)
      setDevices(d)
      setContacts(c)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load administration data')
    }
  }, [])

  useEffect(() => {
    load()
  }, [load])

  async function createUser(e: React.FormEvent) {
    e.preventDefault()
    setError(null)
    try {
      await apiFetch('/api/users', { method: 'POST', body: JSON.stringify(userForm) })
      setUserForm({ email: '', full_name: '', password: '', role: 'security_analyst' })
      setFlash('User provisioned.')
      load()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'User creation failed')
    }
  }

  async function toggleUser(u: User) {
    try {
      await apiFetch(`/api/users/${u.id}`, {
        method: 'PATCH',
        body: JSON.stringify({ is_active: !u.is_active }),
      })
      setFlash(`Updated ${u.email}.`)
      load()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Update failed')
    }
  }

  async function saveOrg(e: React.FormEvent) {
    e.preventDefault()
    try {
      await apiFetch('/api/organization', { method: 'PATCH', body: JSON.stringify({ name: orgName }) })
      setFlash('Organization updated.')
      load()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Organization update failed')
    }
  }

  async function registerAgent(e: React.FormEvent) {
    e.preventDefault()
    setNewAgentKey(null)
    try {
      const res = await apiFetch<{ device_key: string; api_key: string }>('/api/agents/register', {
        method: 'POST',
        body: JSON.stringify({ ...agentForm, os_name: 'macOS' }),
      })
      setNewAgentKey(`Registered ${res.device_key}. Save this one-time agent key: ${res.api_key}`)
      setAgentForm({ device_key: '', hostname: '', os_version: '' })
      load()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Agent registration failed')
    }
  }

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Governance"
        title="Administration"
        subtitle="User provisioning, RBAC roles, organization settings, and macOS device registration"
      />

      {error && <Banner kind="error">{error}</Banner>}
      {flash && <Banner kind="ok">{flash}</Banner>}
      {newAgentKey && <Banner kind="info"><span className="font-mono text-xs">{newAgentKey}</span></Banner>}

      {org && (
        <form onSubmit={saveOrg} className="vigil-glass rounded-xl p-5 flex flex-wrap items-end gap-3">
          <div>
            <label className="block text-xs text-slate-400 mb-1">Organization Name ({org.slug})</label>
            <input
              required
              minLength={2}
              value={orgName}
              onChange={(e) => setOrgName(e.target.value)}
              className="vigil-input"
            />
          </div>
          <button type="submit" className="vigil-btn-secondary">
            Save Organization
          </button>
        </form>
      )}

      <div className="vigil-glass rounded-xl p-5 space-y-4">
        <h2 className="text-base font-semibold text-white">Users &amp; Roles</h2>
        <form onSubmit={createUser} className="grid gap-3 sm:grid-cols-5 items-end">
          <input required type="email" placeholder="user@company.com" value={userForm.email} onChange={(e) => setUserForm({ ...userForm, email: e.target.value })} className="vigil-input text-xs" />
          <input required minLength={2} placeholder="Full Name" value={userForm.full_name} onChange={(e) => setUserForm({ ...userForm, full_name: e.target.value })} className="vigil-input text-xs" />
          <input required minLength={12} type="password" placeholder="Password (min 12 chars)" value={userForm.password} onChange={(e) => setUserForm({ ...userForm, password: e.target.value })} className="vigil-input text-xs" />
          <CustomSelect
            ariaLabel="User role"
            value={userForm.role}
            onChange={(v) => setUserForm({ ...userForm, role: v as Role })}
            size="xs"
            options={[
              { value: 'security_analyst', label: 'Security Analyst' },
              { value: 'employee', label: 'Employee' },
              { value: 'administrator', label: 'Administrator' },
            ]}
          />
          <button type="submit" className="vigil-btn-primary text-xs py-2">Provision User</button>
        </form>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-slate-800 text-slate-400 uppercase">
              <tr>
                <th className="py-2 pr-4">Name</th>
                <th className="py-2 pr-4">Email</th>
                <th className="py-2 pr-4">Role</th>
                <th className="py-2 pr-4">Status</th>
                <th className="py-2">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/80">
              {users.map((u) => (
                <tr key={u.id}>
                  <td className="py-2 pr-4 text-white">{u.full_name}</td>
                  <td className="py-2 pr-4 text-slate-300">{u.email}</td>
                  <td className="py-2 pr-4 font-mono text-aurora-cyan">{u.role}</td>
                  <td className="py-2 pr-4">{u.is_active ? 'Active' : 'Inactive'}</td>
                  <td className="py-2">
                    {currentUser?.id === u.id ? (
                      <span className="text-slate-500">Current session</span>
                    ) : (
                      <button type="button" onClick={() => toggleUser(u)} className="rounded border border-slate-600 px-2.5 py-1 text-slate-200 hover:border-aurora-cyan">
                        {u.is_active ? 'Deactivate' : 'Activate'}
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      <div className="vigil-glass rounded-xl p-5 space-y-4">
        <h2 className="text-base font-semibold text-white">Register macOS Endpoint Agent ({devices.length} devices)</h2>
        <form onSubmit={registerAgent} className="grid gap-3 sm:grid-cols-4 items-end">
          <input required minLength={2} placeholder="MAC-ENG-001" value={agentForm.device_key} onChange={(e) => setAgentForm({ ...agentForm, device_key: e.target.value })} className="vigil-input text-xs" />
          <input placeholder="Hostname" value={agentForm.hostname} onChange={(e) => setAgentForm({ ...agentForm, hostname: e.target.value })} className="vigil-input text-xs" />
          <input placeholder="macOS 15.2" value={agentForm.os_version} onChange={(e) => setAgentForm({ ...agentForm, os_version: e.target.value })} className="vigil-input text-xs" />
          <button type="submit" className="vigil-btn-primary text-xs py-2">Register Agent</button>
        </form>
      </div>

      <div className="vigil-glass rounded-xl p-5 space-y-4">
        <h2 className="text-base font-semibold text-white">Website Contact Messages</h2>
        {contacts.length === 0 ? (
          <p className="text-xs text-slate-400">No contact submissions yet.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="vigil-table text-xs">
              <thead>
                <tr>
                  <th>When</th>
                  <th>Name</th>
                  <th>Email</th>
                  <th>Subject</th>
                  <th>Message</th>
                </tr>
              </thead>
              <tbody>
                {contacts.map((row) => (
                  <tr key={row.id}>
                    <td className="font-mono text-slate-400">{row.at.replace('T', ' ').slice(0, 19)}</td>
                    <td className="text-white">{row.name}</td>
                    <td className="text-slate-300">{row.email}</td>
                    <td className="text-slate-300">{row.subject || '—'}</td>
                    <td className="max-w-xs truncate text-slate-400">{row.message}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  )
}
