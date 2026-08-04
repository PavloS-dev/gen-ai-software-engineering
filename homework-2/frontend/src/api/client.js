const BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000'

export class ApiError extends Error {
  constructor(message, status) {
    super(message)
    this.status = status
  }
}

function detailToMessage(detail) {
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail)) {
    return detail
      .map((e) => `${(e.loc || []).slice(1).join('.')}: ${e.msg}`)
      .join('; ')
  }
  return 'Request failed'
}

async function request(path, options = {}) {
  const response = await fetch(`${BASE_URL}${path}`, {
    headers: options.body instanceof FormData ? undefined : { 'Content-Type': 'application/json' },
    ...options,
  })

  if (!response.ok) {
    let detail = response.statusText
    try {
      const body = await response.json()
      detail = detailToMessage(body.detail)
    } catch {
      // response had no JSON body; fall back to statusText
    }
    throw new ApiError(detail, response.status)
  }

  if (response.status === 204) return null
  return response.json()
}

function toQueryString(params) {
  const query = new URLSearchParams()
  Object.entries(params || {}).forEach(([key, value]) => {
    if (value !== undefined && value !== null && value !== '') query.set(key, value)
  })
  const qs = query.toString()
  return qs ? `?${qs}` : ''
}

export function listTickets(filters = {}) {
  return request(`/tickets${toQueryString(filters)}`)
}

export function getTicket(id) {
  return request(`/tickets/${id}`)
}

export function createTicket(payload, autoClassify = false) {
  return request(`/tickets${toQueryString({ auto_classify: autoClassify || undefined })}`, {
    method: 'POST',
    body: JSON.stringify(payload),
  })
}

export function updateTicket(id, payload) {
  return request(`/tickets/${id}`, {
    method: 'PUT',
    body: JSON.stringify(payload),
  })
}

export function deleteTicket(id) {
  return request(`/tickets/${id}`, { method: 'DELETE' })
}

export function autoClassifyTicket(id) {
  return request(`/tickets/${id}/auto-classify`, { method: 'POST' })
}

export function importTickets(file, format, autoClassify = false) {
  const formData = new FormData()
  formData.append('file', file)
  return request(`/tickets/import${toQueryString({ format, auto_classify: autoClassify || undefined })}`, {
    method: 'POST',
    body: formData,
  })
}
