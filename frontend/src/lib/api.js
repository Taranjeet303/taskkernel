const BASE = (import.meta.env.VITE_API_BASE || '/api').replace(/\/$/, '')

export class ApiError extends Error {
  constructor(message, status, code, details) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.code = code
    this.details = details
  }
}

export async function request(path, options = {}) {
  const headers = { ...(options.body ? { 'Content-Type': 'application/json' } : {}), ...(options.headers || {}) }
  let response
  try {
    response = await fetch(`${BASE}${path}`, { ...options, headers, credentials: 'same-origin' })
  } catch {
    throw new ApiError('Cannot reach TaskKernel. Check that Docker Compose is running and the API is healthy.', 0, 'NETWORK_ERROR')
  }
  let data = null
  try { data = await response.json() } catch { /* some responses have no JSON */ }
  if (!response.ok) {
    const problem = data?.error
    const generic = response.status === 429 ? 'Rate limit reached. Try again in a minute.' : `Request failed (${response.status}).`
    const error = new ApiError(problem?.message || generic, response.status, problem?.code, problem?.details)
    const retry = response.headers.get('Retry-After')
    if (retry) error.retryAfter = retry
    throw error
  }
  return data
}

const query = (params) => {
  const p = new URLSearchParams()
  Object.entries(params || {}).forEach(([k,v]) => { if (v !== undefined && v !== null && v !== '') p.set(k, String(v)) })
  const s = p.toString()
  return s ? `?${s}` : ''
}

export const api = {
  health: () => request('/health'),
  listScripts: (params) => request(`/scripts${query(params)}`),
  getScript: (id) => request(`/scripts/${encodeURIComponent(id)}`),
  createScript: (data) => request('/scripts', { method: 'POST', body: JSON.stringify(data) }),
  deleteScript: (id) => request(`/scripts/${encodeURIComponent(id)}`, { method: 'DELETE' }),
  runScript: (id) => request(`/scripts/${encodeURIComponent(id)}/run`, { method: 'POST' }),
  listExecutions: (params) => request(`/executions${query(params)}`),
  getExecution: (id) => request(`/executions/${encodeURIComponent(id)}`),
  getLogs: (id, params) => request(`/executions/${encodeURIComponent(id)}/logs${query(params)}`),
  getTrace: (id) => request(`/executions/${encodeURIComponent(id)}/trace`),
}

export const TERMINAL = new Set(['succeeded', 'failed', 'timed_out'])
export const statusText = (s) => String(s || 'unknown').replaceAll('_',' ')
export const prettyDate = (s) => s ? new Date(s).toLocaleString(undefined, {dateStyle:'medium', timeStyle:'short'}) : 'Not started'
export const shortId = (id) => id ? id.slice(0,8) : '—'
