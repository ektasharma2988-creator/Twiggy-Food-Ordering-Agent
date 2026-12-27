
const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || 'https://twiggy-backend-koxm.onrender.com'

export async function apiRequest(endpoint, options = {}) {
  const token = localStorage.getItem('twiggy_token')

  const headers = {
    'Content-Type': 'application/json',
    ...options.headers,
  }

  if (token) {
    headers.Authorization = `Bearer ${token}`
  }

  let response
  try {
    response = await fetch(`${API_BASE_URL}${endpoint}`, {
      ...options,
      headers,
    })
  } catch {
    throw new Error(
      `Cannot reach Twiggy backend at ${API_BASE_URL}. Check that the backend is running and that this browser can access 127.0.0.1.`
    )
  }

  const data = await response.json().catch(() => ({}))

  if (!response.ok) {
    const message =
      typeof data.detail === 'string'
        ? data.detail
        : Array.isArray(data.detail)
          ? data.detail.map((item) => item.msg || 'Invalid request.').join(' ')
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
