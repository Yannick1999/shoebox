/**
 * Thin fetch wrapper around the backend.
 * All requests go through Vite's /api proxy to localhost:8000 in dev.
 */

async function request(path, opts = {}) {
  const res = await fetch(`/api${path}`, {
    headers: { 'Content-Type': 'application/json', ...(opts.headers ?? {}) },
    ...opts,
  })
  if (!res.ok && res.status !== 204) {
    let body = null
    try { body = await res.json() } catch { /* not json */ }
    const error = new Error(body?.detail || body?.title || `HTTP ${res.status}`)
    error.status = res.status
    error.body = body
    throw error
  }
  if (res.status === 204) return null
  return res.json()
}

async function uploadFiles(files) {
  const formData = new FormData()
  for (const f of files) {
    formData.append('files', f, f.name)
  }
  // NOTE: don't set Content-Type — the browser adds the multipart boundary.
  const res = await fetch('/api/process', { method: 'POST', body: formData })
  if (!res.ok) {
    let body = null
    try { body = await res.json() } catch { /* not json */ }
    const error = new Error(body?.detail || body?.title || `HTTP ${res.status}`)
    error.status = res.status
    error.body = body
    throw error
  }
  return res.json()
}

export const api = {
  health: () => request('/health'),
  processDemo: () => request('/process?demo=true', { method: 'POST' }),
  processUpload: uploadFiles,
  getReport: () => request('/report'),
  patchTransaction: (id, category, userOverridden = true) =>
    request(`/transactions/${id}`, {
      method: 'PATCH',
      body: JSON.stringify({ category, user_overridden: userOverridden }),
    }),
  reset: () => request('/state', { method: 'DELETE' }),
}
