import { Link, Navigate, useSearchParams } from 'react-router-dom'
import Verification from '../components/Verification'
import { dietLabels } from '../diet'

function Account({ user, place, onLogout }) {
  const [searchParams] = useSearchParams()
  const trackConfirmationId = searchParams.get('track')

  // Old tracking links now open the tracking page.
  if (trackConfirmationId) {
    return <Navigate to={`/track/${encodeURIComponent(trackConfirmationId)}`} replace />
  }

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

          <Verification />

          {/* Location, changed only on the login page */}
          <div className="rounded-xl bg-orange-50 p-5">
            <p className="text-sm font-semibold text-stone-500">
              Location
            </p>

            <p className="mt-1 text-lg font-bold">
              {place?.location?.label || 'Not selected'}
            </p>

            <Link to="/login" className="mt-2 inline-block text-sm font-bold text-orange-700 underline">
              Change it on the login page
            </Link>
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
