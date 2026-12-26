
const API_BASE_URL = 'http://127.0.0.1:8010'

export async function apiRequest(endpoint, options = {}) {
  const token = localStorage.getItem('twiggy_token')

  const headers = {
    'Content-Type': 'application/json',
    ...options.headers,
  }

  if (token) {
    headers.Authorization = `Bearer ${token}`
  }

  const response = await fetch(`${API_BASE_URL}${endpoint}`, {
    ...options,
    headers,
  })

  const data = await response.json().catch(() => ({}))

  if (!response.ok) {
    const message =
      typeof data.detail === 'string'
        ? data.detail
        : 'Something went wrong. Please try again.'

    throw new Error(message)
  }

  return data
}

export function saveSession(data) {
  localStorage.setItem('twiggy_token', data.access_token)
  localStorage.setItem('twiggy_user', JSON.stringify(data.user))
}

export function clearSession() {
  localStorage.removeItem('twiggy_token')
  localStorage.removeItem('twiggy_user')
}
