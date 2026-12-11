import React from 'react'
import { MemoryRouter } from 'react-router-dom'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { vi, describe, it, expect, beforeEach } from 'vitest'
import { AuthProvider } from '../features/auth/AuthContext'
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
})
