const API_BASE = (import.meta.env.VITE_API_BASE_URL || '').replace(/\/$/, '')

export class ApiError extends Error {
  status: number
  constructor(status: number, message: string) {
    super(message)
    this.status = status
  }
}

type UnauthorizedHandler = () => void
let onUnauthorized: UnauthorizedHandler | null = null

export function setUnauthorizedHandler(handler: UnauthorizedHandler | null) {
  onUnauthorized = handler
}

export async function apiFetch<T>(path: string, init: RequestInit = {}): Promise<T> {
  const url = `${API_BASE}${path}`
  const headers = new Headers(init.headers || {})
  if (init.body && !(init.body instanceof FormData) && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json')
  }

  const res = await fetch(url, {
    ...init,
    headers,
    credentials: 'include',
  })

  if (res.status === 401) {
    if (onUnauthorized && !path.startsWith('/api/auth/login')) {
      onUnauthorized()
    }
    const errBody = await res.json().catch(() => ({}))
    throw new ApiError(401, errBody.detail || 'Authentication required')
  }

  if (!res.ok) {
    const errBody = await res.json().catch(() => ({}))
    const msg = typeof errBody.detail === 'string'
      ? errBody.detail
      : `Request failed with status ${res.status}`
    throw new ApiError(res.status, msg)
  }

  return res.json() as Promise<T>
}

export async function apiDownload(path: string, filename: string): Promise<void> {
  const res = await fetch(`${API_BASE}${path}`, { credentials: 'include' })
  if (res.status === 401 && onUnauthorized) {
    onUnauthorized()
    throw new ApiError(401, 'Session expired')
  }
  if (!res.ok) {
    throw new ApiError(res.status, `Download failed (${res.status})`)
  }
  const blob = await res.blob()
  const a = document.createElement('a')
  a.href = URL.createObjectURL(blob)
  a.download = filename
  document.body.appendChild(a)
  a.click()
  a.remove()
  URL.revokeObjectURL(a.href)
}
