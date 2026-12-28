
import { useEffect, useState } from 'react'
import { apiRequest, saveSession } from '../api'
import { dietLabels } from '../diet'
import { getPosition, nearestCity } from '../geo'

function AuthModal({ mode, onClose, onSuccess }) {
  const [activeMode, setActiveMode] = useState(mode)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const [form, setForm] = useState({
    name: '',
    email: '',
    password: '',
    city: '',
    diet: '',
    budget: 500,
  })

  const [cities, setCities] = useState([])
  const [centres, setCentres] = useState({})
  const [locationNote, setLocationNote] = useState('')

  useEffect(() => {
    apiRequest('/api/cities')
      .then((result) => {
        setCities(result.cities)
        setCentres(result.centres || {})
      })
      .catch((err) => setError(err.message))
  }, [])

  async function detectCity() {
    setLocationNote('Finding your city...')
    try {
      const city = nearestCity(await getPosition(), centres)
      if (city) setForm((current) => ({ ...current, city }))
      setLocationNote(city ? `Selected ${city}. You can change it.` : 'You are not near a Twiggy city. Please choose one.')
    } catch (problem) {
      setLocationNote(problem.message)
    }
  }

  function updateField(event) {
    const { name, value } = event.target

    setForm((previous) => ({
      ...previous,
      [name]: value,
    }))
  }

  async function handleSubmit(event) {
    event.preventDefault()
    setError('')
    setLoading(true)

    try {
      const isSignup = activeMode === 'signup'

      const endpoint = isSignup
        ? '/api/auth/register'
        : '/api/auth/login'

      const payload = isSignup
        ? {
            name: form.name,
            email: form.email,
            password: form.password,
            city: form.city,
            diet: form.diet,
            budget: Number(form.budget),
            allergens: [],
          }
        : {
            email: form.email,
            password: form.password,
          }

      const result = await apiRequest(endpoint, {
        method: 'POST',
        body: JSON.stringify(payload),
      })

      saveSession(result)
      onSuccess(result.user)
      onClose()
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div
      className="fixed inset-0 z-[100] flex items-center justify-center bg-black/60 p-4"
      onClick={onClose}
    >
      <div
        className="w-full max-w-md card max-h-[92vh] overflow-y-auto rounded-3xl bg-white p-7"
        onClick={(event) => event.stopPropagation()}
      >
        <div className="mb-6 flex items-center justify-between">
          <div>
            <h2 className="text-3xl font-black text-orange-600">
              {activeMode === 'signup' ? 'Join Twiggy!' : 'Welcome Back!'}
            </h2>
            <p className="mt-2 text-sm text-stone-500">
              {activeMode === 'signup'
                ? 'Create your food-loving account.'
                : 'Login to continue ordering.'}
            </p>
          </div>

          <button
            onClick={onClose}
            className="rounded-full bg-stone-100 px-3 py-2 text-xl"
            aria-label="Close"
          >
            ×
          </button>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          {activeMode === 'signup' && (
            <>
              <input
                name="name"
                value={form.name}
                onChange={updateField}
                placeholder="Full name"
                required
                minLength={2}
                maxLength={100}
                className="w-full rounded-xl border p-3 outline-none focus:border-orange-500"
              />

              <select
                name="city"
                aria-label="Your city"
                value={form.city}
                onChange={updateField}
                required
                className="w-full rounded-xl border p-3 outline-none focus:border-orange-500"
              >
                <option value="" disabled>
                  Select your city
                </option>
                {cities.map((city) => (
                  <option key={city} value={city}>
                    {city}
                  </option>
                ))}
              </select>
              <button type="button" onClick={detectCity} className="text-sm font-bold text-orange-600">
                📍 Use my current location
              </button>
              {locationNote && <p className="text-xs text-stone-500" role="status">{locationNote}</p>}

              <select
                name="diet"
                aria-label="Food preference"
                value={form.diet}
                onChange={updateField}
                required
                className="w-full rounded-xl border p-3"
              >
                <option value="" disabled>
                  Select your food preference
                </option>
                {Object.entries(dietLabels).map(([value, label]) => (
                  <option key={value} value={value}>
                    {label}
                  </option>
                ))}
              </select>

              <input
                type="number"
                name="budget"
                value={form.budget}
                onChange={updateField}
                placeholder="Food budget (₹)"
                min="0"
                required
                className="w-full rounded-xl border p-3 outline-none focus:border-orange-500"
              />
            </>
          )}

          <input
            type="email"
            name="email"
            value={form.email}
            onChange={updateField}
            placeholder="Email address"
            required
            autoComplete="email"
            className="w-full rounded-xl border p-3 outline-none focus:border-orange-500"
          />

          <input
            type="password"
            name="password"
            value={form.password}
            onChange={updateField}
            placeholder="Password (minimum 8 characters)"
            required
            minLength={8}
            maxLength={128}
            autoComplete={
              activeMode === 'signup' ? 'new-password' : 'current-password'
            }
            className="w-full rounded-xl border p-3 outline-none focus:border-orange-500"
          />

          {error && (
            <p
              role="alert"
              className="rounded-xl bg-red-50 p-3 text-sm text-red-600"
            >
              {error}
            </p>
          )}

          <button
            type="submit"
            disabled={loading}
            className="w-full rounded-xl bg-orange-600 py-4 font-bold text-white hover:bg-orange-700 disabled:opacity-50"
          >
            {loading
              ? 'Please wait...'
              : activeMode === 'signup'
                ? 'Create Account'
                : 'Login'}
          </button>
        </form>

        <p className="mt-6 text-center text-sm text-stone-600">
          {activeMode === 'signup'
            ? 'Already have an account?'
            : "Don't have an account?"}

          <button
            onClick={() => {
              setActiveMode(activeMode === 'signup' ? 'login' : 'signup')
              setError('')
            }}
            className="ml-2 font-bold text-orange-600"
          >
            {activeMode === 'signup' ? 'Login' : 'Sign Up'}
          </button>
        </p>
      </div>
    </div>
  )
}

export default AuthModal
