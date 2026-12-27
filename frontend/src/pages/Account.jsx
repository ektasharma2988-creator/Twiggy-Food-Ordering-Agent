
import { useEffect, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { apiRequest } from '../api'
import { dietLabels } from '../diet'

function Account({ user, onLogout, onUserChange }) {
  // Only accounts created before the city dropdown can have an unsupported city.
  const [cities, setCities] = useState([])
  const [cityError, setCityError] = useState('')

  useEffect(() => {
    apiRequest('/api/cities')
      .then((result) => setCities(result.cities))
      .catch((error) => setCityError(error.message))
  }, [])

  async function saveCity(city) {
    try {
      onUserChange(await apiRequest('/api/auth/me', {
        method: 'PUT',
        body: JSON.stringify({ city }),
      }))
    } catch (error) {
      setCityError(error.message)
    }
  }

  const [searchParams] = useSearchParams()
  const trackConfirmationId = searchParams.get('track')
  const [trackedOrder, setTrackedOrder] = useState(null)
  const [trackingError, setTrackingError] = useState('')

  useEffect(() => {
    if (!trackConfirmationId) return

    let cancelled = false
    async function trackOrder() {
      setTrackingError('')
      try {
        const order = await apiRequest(`/api/orders/${trackConfirmationId}`)
        if (!cancelled) setTrackedOrder(order)
      } catch (error) {
        if (!cancelled) setTrackingError(error.message || 'Unable to track order.')
      }
    }
    trackOrder()
    return () => { cancelled = true }
  }, [trackConfirmationId])

  return (
    <div className="mx-auto max-w-3xl py-10">
      <section className="card rounded-3xl bg-white p-8 md:p-10">
        <div className="text-center">
          <div className="mx-auto flex h-24 w-24 items-center justify-center rounded-full bg-orange-100 text-5xl">
            👤
          </div>

          <h1 className="mt-5 text-3xl font-black">
            My Account
          </h1>

          <p className="mt-2 text-stone-500">
            Manage your Twiggy account
          </p>
        </div>

        <div className="mt-10 space-y-5">
          <div className="rounded-xl bg-orange-50 p-5">
            <p className="text-sm font-semibold text-stone-500">
              Name
            </p>
            <p className="mt-1 text-lg font-bold">
              {user?.name || 'Not available'}
            </p>
          </div>

          <div className="rounded-xl bg-orange-50 p-5">
            <p className="text-sm font-semibold text-stone-500">
              Email
            </p>
            <p className="mt-1 break-all text-lg font-bold">
              {user?.email || 'Not available'}
            </p>
          </div>

          <div className="rounded-xl bg-orange-50 p-5">
            <p className="text-sm font-semibold text-stone-500">
              City
            </p>
            <p className="mt-1 text-lg font-bold">{user.city}</p>
            {cities.length > 0 && !cities.includes(user.city) && (
              <select
                aria-label="Choose a supported city"
                defaultValue=""
                onChange={(event) => saveCity(event.target.value)}
                className="mt-3 w-full rounded-xl border bg-white p-3"
              >
                <option value="" disabled>
                  Twiggy is not in this city. Choose a supported one.
                </option>
                {cities.map((city) => (
                  <option key={city} value={city}>{city}</option>
                ))}
              </select>
            )}
            {cityError && <p className="mt-2 text-sm text-red-700">{cityError}</p>}
          </div>

          <div className="rounded-xl bg-orange-50 p-5">
            <p className="text-sm font-semibold text-stone-500">
              Food preference
            </p>
            <p className="mt-1 text-lg font-bold">{dietLabels[user.diet]}</p>
          </div>

          <div className="rounded-xl bg-orange-50 p-5">
            <p className="text-sm font-semibold text-stone-500">
              Account ID
            </p>
            <p className="mt-1 break-all text-lg font-bold">
              {user?.id || user?.user_id || 'Not available'}
            </p>
          </div>
        </div>

        {trackConfirmationId && (
          <section className="mt-8 rounded-xl border border-orange-200 bg-orange-50 p-5">
            <h2 className="text-xl font-black">Track Order</h2>
            {trackingError && <p className="mt-3 text-red-700">{trackingError}</p>}
            {!trackedOrder && !trackingError && <p className="mt-3 text-stone-500">Loading order status...</p>}
            {trackedOrder && (
              <div className="mt-3 space-y-2 text-sm">
                <p><b>Confirmation:</b> {trackedOrder.confirmation_id}</p>
                <p><b>Status:</b> {trackedOrder.status}</p>
                <p><b>Total:</b> ₹{trackedOrder.total}</p>
                <p className="text-stone-500">Tracking shown here is simulated application status, not live GPS tracking.</p>
              </div>
            )}
          </section>
        )}

        <button
          onClick={onLogout}
          className="mt-8 w-full rounded-xl border border-red-200 px-6 py-4 font-bold text-red-600 hover:bg-red-50"
        >
          Logout
        </button>
      </section>
    </div>
  )
}

export default Account
