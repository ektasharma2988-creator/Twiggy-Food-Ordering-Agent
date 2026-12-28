import { lazy, Suspense, useEffect, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { apiRequest } from '../api'
import { dietLabels } from '../diet'

const TrackingMap = lazy(() => import('../components/TrackingMap'))

function Account({ user, onLogout, onUserChange }) {
  const [cities, setCities] = useState([])
  const [cityError, setCityError] = useState('')
  const [citiesLoading, setCitiesLoading] = useState(true)

  const [searchParams] = useSearchParams()
  const trackConfirmationId = searchParams.get('track')

  const [trackedOrder, setTrackedOrder] = useState(null)
  const [trackingError, setTrackingError] = useState('')

  // Load all supported cities
  useEffect(() => {
    let cancelled = false

    async function loadCities() {
      try {
        const result = await apiRequest('/api/cities')

        if (!cancelled) {
          setCities(Array.isArray(result.cities) ? result.cities : [])
        }
      } catch (error) {
        if (!cancelled) {
          setCityError(error.message || 'Unable to load cities.')
        }
      } finally {
        if (!cancelled) {
          setCitiesLoading(false)
        }
      }
    }

    loadCities()

    return () => {
      cancelled = true
    }
  }, [])

  // Save selected city
  async function saveCity(city) {
    if (!city || city === user?.city) return

    setCityError('')

    try {
      const updatedUser = await apiRequest('/api/auth/me', {
        method: 'PUT',
        body: JSON.stringify({ city }),
      })

      onUserChange(updatedUser)
    } catch (error) {
      setCityError(error.message || 'Unable to update city.')
    }
  }

  // Track order using confirmation ID
  useEffect(() => {
    if (!trackConfirmationId) return

    let cancelled = false

    async function trackOrder() {
      setTrackingError('')
      setTrackedOrder(null)

      try {
        const order = await apiRequest(
          `/api/orders/${trackConfirmationId}`
        )

        if (!cancelled) {
          setTrackedOrder(order)
        }
      } catch (error) {
        if (!cancelled) {
          setTrackingError(
            error.message || 'Unable to track order.'
          )
        }
      }
    }

    trackOrder()

    return () => {
      cancelled = true
    }
  }, [trackConfirmationId])

  return (
    <div className="mx-auto max-w-3xl py-10">
      <section className="card rounded-3xl bg-white p-8 md:p-10">

        {/* Account Header */}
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

        {/* Account Information */}
        <div className="mt-10 space-y-5">

          {/* Name */}
          <div className="rounded-xl bg-orange-50 p-5">
            <p className="text-sm font-semibold text-stone-500">
              Name
            </p>

            <p className="mt-1 text-lg font-bold">
              {user?.name || 'Not available'}
            </p>
          </div>

          {/* Email */}
          <div className="rounded-xl bg-orange-50 p-5">
            <p className="text-sm font-semibold text-stone-500">
              Email
            </p>

            <p className="mt-1 break-all text-lg font-bold">
              {user?.email || 'Not available'}
            </p>
          </div>

          {/* City Dropdown */}
          <div className="rounded-xl bg-orange-50 p-5">
            <p className="text-sm font-semibold text-stone-500">
              City
            </p>

            <p className="mt-1 text-lg font-bold">
              {user?.city || 'Not selected'}
            </p>

            <label className="mb-2 mt-4 block text-sm font-semibold text-stone-600">
              Select Your City
            </label>

            <select
              aria-label="Select your city"
              value={user?.city || ''}
              onChange={(event) => saveCity(event.target.value)}
              disabled={citiesLoading || cities.length === 0}
              className="w-full rounded-xl border border-orange-200 bg-white p-3 outline-none focus:border-orange-500 disabled:opacity-60"
            >
              <option value="" disabled>
                {citiesLoading
                  ? 'Loading cities...'
                  : 'Choose your city'}
              </option>

              {cities.map((city) => (
                <option key={city} value={city}>
                  {city}
                </option>
              ))}
            </select>

            {cityError && (
              <p className="mt-2 text-sm text-red-700">
                {cityError}
              </p>
            )}

            {!citiesLoading && cities.length === 0 && !cityError && (
              <p className="mt-2 text-sm text-stone-500">
                No cities are currently available.
              </p>
            )}
          </div>

          {/* Food Preference */}
          <div className="rounded-xl bg-orange-50 p-5">
            <p className="text-sm font-semibold text-stone-500">
              Food preference
            </p>

            <p className="mt-1 text-lg font-bold">
              {dietLabels[user?.diet] || 'Not available'}
            </p>
          </div>

          {/* Account ID */}
          <div className="rounded-xl bg-orange-50 p-5">
            <p className="text-sm font-semibold text-stone-500">
              Account ID
            </p>

            <p className="mt-1 break-all text-lg font-bold">
              {user?.id || user?.user_id || 'Not available'}
            </p>
          </div>
        </div>

        {/* Track Order */}
        {trackConfirmationId && (
          <section className="mt-8 rounded-xl border border-orange-200 bg-orange-50 p-5">
            <h2 className="text-xl font-black">
              Track Order
            </h2>

            {trackingError && (
              <p className="mt-3 text-red-700">
                {trackingError}
              </p>
            )}

            {!trackedOrder && !trackingError && (
              <p className="mt-3 text-stone-500">
                Loading order status...
              </p>
            )}

            {trackedOrder && (
              <div className="mt-3 space-y-2 text-sm">
                <p>
                  <b>Confirmation:</b>{' '}
                  {trackedOrder.confirmation_id}
                </p>

                <p>
                  <b>Status:</b> {trackedOrder.status}
                </p>

                <p>
                  <b>Total:</b> ₹{trackedOrder.total}
                </p>

                {trackedOrder.restaurant && (
                  <Suspense fallback={<p>Loading map...</p>}>
                    <TrackingMap order={trackedOrder} />
                  </Suspense>
                )}
              </div>
            )}
          </section>
        )}

        {/* Logout */}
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
