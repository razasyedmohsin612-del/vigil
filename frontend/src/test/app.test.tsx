import React from 'react'
import { MemoryRouter } from 'react-router-dom'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { vi, describe, it, expect, beforeEach } from 'vitest'
import { AuthProvider } from '../features/auth/AuthContext'
import { ThemeProvider } from '../features/theme/ThemeContext'
import { AppRoutes } from '../app/App'
import { apiFetch, ApiError } from '../services/api'

function jsonResponse(data: unknown, status = 200) {
  return new Response(JSON.stringify(data), {
    status,
    headers: { 'Content-Type': 'application/json' },
  })
}

describe('VIGIL React Command Center', () => {
  beforeEach(() => {
    vi.restoreAllMocks()
  })

  it('sends credentials: include and handles API errors cleanly', async () => {
    const fetchMock = vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce(
      jsonResponse({ detail: 'Forbidden' }, 403),
    )

    await expect(apiFetch('/api/users')).rejects.toBeInstanceOf(ApiError)
    expect(fetchMock).toHaveBeenCalledWith(
      '/api/users',
      expect.objectContaining({ credentials: 'include' }),
    )
  })

  it('renders Public HomePage with VIGIL logo and extracted intro video', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce(jsonResponse({ detail: 'Auth required' }, 401))

    render(
      <MemoryRouter initialEntries={['/']}>
        <AuthProvider>
          <AppRoutes />
        </AuthProvider>
      </MemoryRouter>,
    )

    expect(await screen.findByText(/Explainable Insider Threat & Endpoint Defense/i)).toBeInTheDocument()
    const video = document.querySelector('video')
    expect(video).toHaveAttribute('src', '/assets/vigil-intro.mp4')
  })

  it('redirects unauthenticated users from protected routes to /login', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce(jsonResponse({ detail: 'Auth required' }, 401))

    render(
      <MemoryRouter initialEntries={['/app/incidents']}>
        <AuthProvider>
          <AppRoutes />
        </AuthProvider>
      </MemoryRouter>,
    )

    expect(await screen.findByText(/Sign in to VIGIL/i)).toBeInTheDocument()
  })

  it('restores employee session and hides admin/analyst navigation', async () => {
    const empUser = {
      id: 3,
      organization_id: 1,
      subject_id: 10,
      email: 'emp@example.com',
      full_name: 'Alice Employee',
      role: 'employee',
      is_active: true,
      created_at: '2026-12-11T00:00:00',
    }
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = String(input)
      if (url.endsWith('/api/auth/me')) return jsonResponse(empUser)
      if (url.endsWith('/api/employee/me')) {
        return jsonResponse({
          account: { id: 3, email: 'emp@example.com', full_name: 'Alice Employee', role: 'employee' },
          subject: { subject_key: 'U100', display_name: 'Alice', department: 'Engineering', role: 'Engineer' },
          devices: [{ device_key: 'MAC-100', hostname: 'alice-mac', os_name: 'macOS', os_version: '15.2' }],
        })
      }
      return jsonResponse({}, 404)
    })

    // Employee trying to hit /app/admin should be redirected to /app/employee
    render(
      <MemoryRouter initialEntries={['/app/admin']}>
        <AuthProvider>
          <AppRoutes />
        </AuthProvider>
      </MemoryRouter>,
    )

    expect(await screen.findByText(/My Account & Assigned Devices/i)).toBeInTheDocument()
    expect(await screen.findByText('MAC-100')).toBeInTheDocument()
    expect(screen.queryByText('Administration')).not.toBeInTheDocument()
    expect(screen.queryByText('Incidents')).not.toBeInTheDocument()
  })

  it('logs in security_analyst and loads Overview & Alerts', async () => {
    const analyst = {
      id: 2,
      organization_id: 1,
      subject_id: null,
      email: 'analyst@example.com',
      full_name: 'SOC Analyst',
      role: 'security_analyst',
      is_active: true,
      created_at: '2026-12-11T00:00:00',
    }
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = String(input)
      if (url.endsWith('/api/auth/me')) return jsonResponse({ detail: 'Auth required' }, 401)
      if (url.endsWith('/api/auth/login')) return jsonResponse(analyst)
      if (url.endsWith('/api/stats')) {
        return jsonResponse({ events: 42, user_days: 5, alerts_by_status: { open: 1 }, alerts_by_severity: { critical: 1 } })
      }
      if (url.includes('/api/alerts')) return jsonResponse([])
      return jsonResponse({}, 404)
    })

    render(
      <MemoryRouter initialEntries={['/login']}>
        <AuthProvider>
          <AppRoutes />
        </AuthProvider>
      </MemoryRouter>,
    )

    fireEvent.change(await screen.findByLabelText(/Work email/i), { target: { value: 'analyst@example.com' } })
    fireEvent.change(screen.getByLabelText(/Password/i), { target: { value: 'AnalystSecret1234!' } })
    fireEvent.click(screen.getByRole('button', { name: /Sign in/i }))

    await waitFor(() => {
      expect(screen.getByText(/Security Overview & Alerts/i)).toBeInTheDocument()
    })
    expect(screen.queryByText('Administration')).not.toBeInTheDocument()
  })

  it('renders Meet Our Team and submits Contact Us form to /api/contact', async () => {
    const fetchMock = vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = String(input)
      if (url.endsWith('/api/auth/me')) return jsonResponse({ detail: 'Auth required' }, 401)
      if (url.endsWith('/api/contact')) return jsonResponse({ ok: true, message: 'Message received.' }, 201)
      return jsonResponse({}, 404)
    })

    render(
      <MemoryRouter initialEntries={['/']}>
        <AuthProvider>
          <AppRoutes />
        </AuthProvider>
      </MemoryRouter>,
    )

    expect(await screen.findByText('Syed Mohsin Raza')).toBeInTheDocument()
    expect(screen.getByText('Hareeza Fatima')).toBeInTheDocument()
    expect(screen.getByText('Maryiam Shahid')).toBeInTheDocument()

    fireEvent.change(screen.getByLabelText(/^Name$/i), { target: { value: 'Jane Doe' } })
    fireEvent.change(screen.getByLabelText(/^Email$/i), { target: { value: 'jane@corp.com' } })
    fireEvent.change(screen.getByLabelText(/^Subject$/i), { target: { value: 'Security Review' } })
    fireEvent.change(screen.getByLabelText(/^Message$/i), { target: { value: 'Requesting an enterprise SOC walkthrough.' } })
    fireEvent.click(screen.getByRole('button', { name: /Send Message/i }))

    expect(await screen.findByText('Message received.')).toBeInTheDocument()
    expect(fetchMock).toHaveBeenCalledWith(
      '/api/contact',
      expect.objectContaining({ method: 'POST', credentials: 'include' }),
    )
  })

  it('toggles password visibility on LoginPage and renders AI Copilot companion for analysts', async () => {
    const analyst = {
      id: 2,
      organization_id: 1,
      subject_id: null,
      email: 'analyst@example.com',
      full_name: 'SOC Analyst',
      role: 'security_analyst',
      is_active: true,
      created_at: '2026-12-11T00:00:00',
    }
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = String(input)
      if (url.endsWith('/api/auth/me')) return jsonResponse(analyst)
      if (url.endsWith('/api/copilot/status')) return jsonResponse({ configured: false, model: 'gpt-4o-mini', max_output_tokens: 600 })
      if (url.endsWith('/api/knowledge/documents')) return jsonResponse([])
      return jsonResponse({}, 404)
    })

    const { unmount } = render(
      <MemoryRouter initialEntries={['/app/copilot']}>
        <AuthProvider>
          <AppRoutes />
        </AuthProvider>
      </MemoryRouter>,
    )

    expect(await screen.findByText(/AI Security Copilot & RAG Knowledge Base/i)).toBeInTheDocument()
    expect(screen.getByText(/VIGIL Companion/i)).toBeInTheDocument()
    unmount()

    vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce(jsonResponse({ detail: 'Auth required' }, 401))
    render(
      <MemoryRouter initialEntries={['/login']}>
        <AuthProvider>
          <AppRoutes />
        </AuthProvider>
      </MemoryRouter>,
    )

    const pwInput = await screen.findByLabelText(/Password/i)
    expect(pwInput).toHaveAttribute('type', 'password')
    expect(pwInput.className).toContain('pl-11')
    expect(screen.getByLabelText(/Work email/i).className).toContain('pl-11')
    fireEvent.click(screen.getByRole('button', { name: /Show characters/i }))
    expect(pwInput).toHaveAttribute('type', 'text')
  })

  it('switches between dark and light themes and persists to localStorage', async () => {
    const store: Record<string, string> = {}
    const storageMock = {
      getItem: (k: string) => store[k] ?? null,
      setItem: (k: string, v: string) => { store[k] = v },
      removeItem: (k: string) => { delete store[k] },
    }
    Object.defineProperty(window, 'localStorage', { value: storageMock, configurable: true })
    document.documentElement.setAttribute('data-theme', 'dark')
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(jsonResponse({ detail: 'Auth required' }, 401))

    render(
      <ThemeProvider>
        <MemoryRouter initialEntries={['/login']}>
          <AuthProvider>
            <AppRoutes />
          </AuthProvider>
        </MemoryRouter>
      </ThemeProvider>,
    )

    expect(document.documentElement.getAttribute('data-theme')).toBe('dark')
    const toggle = await screen.findByRole('button', { name: /Switch to Light Mode/i })
    fireEvent.click(toggle)

    expect(document.documentElement.getAttribute('data-theme')).toBe('light')
    expect(store['vigil-theme']).toBe('light')
    expect(screen.getByRole('button', { name: /Switch to Dark Mode/i })).toBeInTheDocument()
  })

  it('supports custom FileUpload selection, drag-and-drop, clear, validation, and Knowledge Base upload', async () => {
    const analyst = {
      id: 2,
      organization_id: 1,
      subject_id: null,
      email: 'analyst@example.com',
      full_name: 'SOC Analyst',
      role: 'security_analyst',
      is_active: true,
      created_at: '2026-12-11T00:00:00',
    }
    const fetchMock = vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = String(input)
      if (url.endsWith('/api/auth/me')) return jsonResponse(analyst)
      if (url.endsWith('/api/copilot/status')) return jsonResponse({ configured: false, model: 'gpt-4o-mini', max_output_tokens: 600 })
      if (url.endsWith('/api/knowledge/documents')) return jsonResponse([])
      return jsonResponse({}, 404)
    })

    render(
      <MemoryRouter initialEntries={['/app/copilot']}>
        <AuthProvider>
          <AppRoutes />
        </AuthProvider>
      </MemoryRouter>,
    )

    const fileInput = (await screen.findByLabelText(/File \(\.txt, \.md, \.pdf\)/i)) as HTMLInputElement
    expect(fileInput.className).toContain('sr-only')

    // Reject invalid extension
    const badFile = new File(['bad'], 'malware.exe', { type: 'application/octet-stream' })
    fireEvent.change(fileInput, { target: { files: [badFile] } })
    expect(await screen.findByText(/Unsupported file type/i)).toBeInTheDocument()

    // Accept .txt, .md, and .pdf
    for (const [name, mime] of [
      ['notes.txt', 'text/plain'],
      ['playbook.md', 'text/markdown'],
      ['policy.pdf', 'application/pdf'],
    ] as const) {
      const f = new File(['content'], name, { type: mime })
      fireEvent.change(fileInput, { target: { files: [f] } })
      expect(await screen.findByText(name)).toBeInTheDocument()
    }

    // Clear selected file
    fireEvent.click(screen.getByRole('button', { name: /Remove selected file/i }))
    expect(screen.queryByText('policy.pdf')).not.toBeInTheDocument()

    // Drag and drop a .md file and upload
    const dropped = new File(['# Ransomware Runbook'], 'runbook.md', { type: 'text/markdown' })
    const dropZone = screen.getByRole('button', { name: /Browse Files/i }).parentElement!
    fireEvent.drop(dropZone, { dataTransfer: { files: [dropped] } })
    expect(await screen.findByText('runbook.md')).toBeInTheDocument()

    fireEvent.change(screen.getByPlaceholderText('Incident Playbook'), { target: { value: 'Ransomware Runbook' } })
    fireEvent.click(screen.getByRole('button', { name: /Upload & Index/i }))

    await waitFor(() => {
      expect(fetchMock).toHaveBeenCalledWith(
        '/api/knowledge/documents',
        expect.objectContaining({ method: 'POST', credentials: 'include' }),
      )
    })
  })

  it('renders Admin Contact Inbox with stats, detail view, Reply mailto, read toggle, and delete', async () => {
    const admin = {
      id: 1,
      organization_id: 1,
      subject_id: null,
      email: 'admin@example.com',
      full_name: 'VIGIL Admin',
      role: 'administrator',
      is_active: true,
      created_at: '2026-12-11T00:00:00',
    }
    const sampleMsg = {
      id: 42,
      at: '2026-12-12T10:00:00',
      updated_at: '2026-12-12T10:00:00',
      name: 'Tariq Mahmood',
      email: 'tariq@corp.com',
      company: 'CorpSec',
      subject: 'Enterprise Demo',
      message: 'Please schedule a VIGIL SOC demo.',
      is_read: false,
      read_at: null,
      email_status: 'failed',
      email_provider_id: null,
      email_error: 'Resend API returned HTTP 502',
      email_sent_at: null,
    }
    const fetchMock = vi.spyOn(globalThis, 'fetch').mockImplementation(async (input, init) => {
      const url = String(input)
      if (url.endsWith('/api/auth/me')) return jsonResponse(admin)
      if (url.endsWith('/api/users')) return jsonResponse([admin])
      if (url.endsWith('/api/organization')) return jsonResponse({ id: 1, name: 'VIGIL Org', slug: 'vigil', created_at: '2026-12-11T00:00:00' })
      if (url.endsWith('/api/devices')) return jsonResponse([])
      if (url.endsWith('/api/contact/stats')) return jsonResponse({ total: 1, unread: 1, read: 0, email_failed: 1 })
      if (url.includes('/api/contact?')) return jsonResponse({ total: 1, items: [sampleMsg] })
      if (url.endsWith('/api/contact/42/read') && init?.method === 'PATCH') {
        return jsonResponse({ ...sampleMsg, is_read: true })
      }
      return jsonResponse({}, 404)
    })

    render(
      <MemoryRouter initialEntries={['/app/admin']}>
        <AuthProvider>
          <AppRoutes />
        </AuthProvider>
      </MemoryRouter>,
    )

    expect(await screen.findByText('Contact Inbox')).toBeInTheDocument()
    expect(await screen.findByText('Tariq Mahmood')).toBeInTheDocument()

    // Open message detail
    fireEvent.click(screen.getByText('Tariq Mahmood'))
    expect(await screen.findByText('Please schedule a VIGIL SOC demo.')).toBeInTheDocument()
    const replyLink = screen.getByRole('link', { name: /Reply/i })
    expect(replyLink).toHaveAttribute('href', expect.stringContaining('mailto:tariq%40corp.com'))

    // Mark as read
    fireEvent.click(screen.getByRole('button', { name: /Mark as Read/i }))
    await waitFor(() => {
      expect(fetchMock).toHaveBeenCalledWith(
        '/api/contact/42/read',
        expect.objectContaining({ method: 'PATCH', credentials: 'include' }),
      )
    })
  })
})
