
import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { apiRequest, saveSession } from '../api'
import CodeLogin from '../components/CodeLogin'
import LocationPicker from '../components/LocationPicker'
import { dietLabels } from '../diet'

const LAST_PLACE = 'twiggy_last_place'

// Login and sign-up, and the only page where the location is chosen or changed.
function Login({ mode, user, place, onSuccess, onPlaceSaved }) {
  const navigate = useNavigate()
  const activeMode = mode
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const [form, setForm] = useState({
    name: '',
    email: '',
    password: '',
    diet: '',
    budget: 500,
  })

  // A place chosen during this visit. Nothing is overwritten without one.
  const [picked, setPicked] = useState(null)
  const [changing, setChanging] = useState(false)
  const [lastLabel] = useState(() => {
    try {
      return localStorage.getItem(LAST_PLACE) || ''
    } catch {
      return ''
    }
  })

  const saved = place?.location
  const shown = picked || saved
  const shownLabel = shown?.label || (activeMode === 'login' && lastLabel) || ''
  const picking = changing || (!shownLabel && !picked)

  function choose(found) {
    setPicked(found)
    setChanging(false)
    setError('')
  }

  async function saveForSignedInUser() {
    setError('')
    setLoading(true)
    try {
      onPlaceSaved(await apiRequest('/api/me/location', { method: 'PUT', body: JSON.stringify(picked) }))
      navigate('/restaurants')
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  const locationSection = (
    <section className="rounded-2xl border-2 border-[#2b1b3d] p-4">
      <h3 className="font-bold">Your location</h3>
      {shownLabel && (
        <p className="mt-2" role="status">
          📍 <b>{shownLabel}</b>
          <span className="block text-xs text-stone-500">
            {picked ? 'Will be saved to your account.' : saved ? 'Saved on your account.' : 'Last used on this device. Your saved location loads when you log in.'}
          </span>
        </p>
      )}
      {!picking && (
        <button type="button" onClick={() => setChanging(true)} className="mt-2 text-sm font-bold text-orange-700 underline">
          Update Location
        </button>
      )}
      {picking && (
        <div className="mt-3">
          <LocationPicker onChoose={choose} />
          {changing && (
            <button type="button" onClick={() => setChanging(false)} className="mt-2 text-sm font-bold text-stone-600 underline">
              Cancel
            </button>
          )}
        </div>
      )}
    </section>
  )

  if (user) {
    return (
      <div className="mx-auto max-w-md py-10">
        <div className="card rounded-3xl bg-white p-7">
          <h1 className="mb-2 text-3xl font-black text-orange-600">
            {saved ? 'Your location' : 'Where are you?'}
          </h1>
          <p className="mb-5 text-sm text-stone-500">
            {saved ? 'Restaurants and Genie use this place.' : 'Choose a location to see restaurants near you.'}
          </p>
          {locationSection}
          {error && <p role="alert" className="mt-4 rounded-xl bg-red-50 p-3 text-sm text-red-600">{error}</p>}
          <button
            type="button"
            onClick={saveForSignedInUser}
            disabled={!picked || loading}
            className="mt-5 w-full rounded-xl bg-orange-600 py-4 font-bold text-white disabled:opacity-50"
          >
            {loading ? 'Saving...' : 'Save location'}
          </button>
        </div>
      </div>
    )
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
    const isSignup = activeMode === 'signup'
    if (isSignup && !picked) {
      setError('Choose your location before creating an account.')
      return
    }
    setLoading(true)

    try {
      const payload = isSignup
        ? {
            name: form.name,
            email: form.email,
            password: form.password,
            location: picked,
            diet: form.diet,
            budget: Number(form.budget),
            allergens: [],
          }
        : {
            email: form.email,
            password: form.password,
          }

      const result = await apiRequest(isSignup ? '/api/auth/register' : '/api/auth/login', {
        method: 'POST',
        body: JSON.stringify(payload),
      })

      saveSession(result)
      // A location picked while logging in replaces the saved one.
      await onSuccess(result.user, isSignup ? null : picked, isSignup)
    } catch (err) {
      setError(err.message)
      setLoading(false)
    }
  }

  return (
    <div className="mx-auto max-w-md py-10">
      <div className="card rounded-3xl bg-white p-7">
        <div className="mb-6">
          <h1 className="text-3xl font-black text-orange-600">
            {activeMode === 'signup' ? 'Join Twiggy!' : 'Welcome Back!'}
          </h1>
          <p className="mt-2 text-sm text-stone-500">
            {activeMode === 'signup'
              ? 'Create your food-loving account.'
              : 'Login to continue ordering.'}
          </p>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          {locationSection}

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

        {activeMode === 'login' && <CodeLogin onSuccess={(account) => onSuccess(account, picked)} />}

        <p className="mt-6 text-center text-sm text-stone-600">
          {activeMode === 'signup'
            ? 'Already have an account?'
            : "Don't have an account?"}

          <button
            type="button"
            onClick={() => {
              setError('')
              navigate(activeMode === 'signup' ? '/login' : '/signup')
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

export default Login
