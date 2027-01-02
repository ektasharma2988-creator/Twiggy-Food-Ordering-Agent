
import { useEffect, useState } from 'react'
import {
  Routes,
  Route,
  NavLink,
  Navigate,
  useNavigate,
  useLocation,
} from 'react-router-dom'

import Doodle from './components/Doodle'
import RestaurantMenuModal from './components/RestaurantMenuModal'

import Home from './pages/Home'
import Restaurants from './pages/Restaurants'
import Genie from './pages/Genie'
import Account from './pages/Account'
import Cart from './pages/Cart'
import Track from './pages/Track'
import Staff from './pages/Staff'
import Login from './pages/Login'

import { apiRequest, clearSession } from './api'

function App() {
  const navigate = useNavigate()
  const { pathname } = useLocation()

  const [search, setSearch] = useState('')
  const [selectedCategory, setSelectedCategory] = useState('All')
  // The saved location: undefined until loaded, then { location, city }.
  const [place, setPlace] = useState(undefined)
  // Delivery address Genie searches around; empty means the saved location.
  const [genieAddress, setGenieAddress] = useState('')

  const [user, setUser] = useState(null)
  const [sessionLoading, setSessionLoading] = useState(true)

  const [selectedRestaurant, setSelectedRestaurant] = useState(null)
  const [cartCount, setCartCount] = useState(0)

  // Genie AI state
  const [genieMessage, setGenieMessage] = useState('')
  const [genieMessages, setGenieMessages] = useState([
    {
      role: 'assistant',
      text: 'Hi! I am Genie. Tell me what you are craving, your food preferences, or your budget. I will help you find something delicious!',
    },
  ])

  const [genieLoading, setGenieLoading] = useState(false)
  const [genieError, setGenieError] = useState('')

  // Restore existing login session
  useEffect(() => {
    async function restoreSession() {
      const token = localStorage.getItem('twiggy_token')

      if (!token) {
        setSessionLoading(false)
        return
      }

      try {
        const profile = await apiRequest('/api/auth/me')
        setPlace(await apiRequest('/api/me/location').catch(() => ({ location: null })))

        setUser(profile)
        localStorage.setItem('twiggy_user', JSON.stringify(profile))
      } catch {
        clearSession()
        setUser(null)
      } finally {
        setSessionLoading(false)
      }
    }

    restoreSession()
  }, [])

  useEffect(() => {
    async function refreshCartCount() {
      if (!user) {
        setCartCount(0)
        return
      }
      try {
        const cart = await apiRequest('/api/cart')
        setCartCount(cart.count || 0)
      } catch {
        setCartCount(0)
      }
    }

    refreshCartCount()
    window.addEventListener('twiggy:cart-updated', refreshCartCount)
    return () => window.removeEventListener('twiggy:cart-updated', refreshCartCount)
  }, [user])

  // Listen for restaurant menu events
  useEffect(() => {
    function handleOpenMenu(event) {
      if (!user) return

      setSelectedRestaurant(event.detail)
    }

    window.addEventListener('twiggy:open-menu', handleOpenMenu)

    return () => {
      window.removeEventListener('twiggy:open-menu', handleOpenMenu)
    }
  }, [user])

  // Keep the label so the login page can show it after logout.
  function handlePlaceSaved(saved) {
    setPlace(saved)
    try {
      if (saved.location) localStorage.setItem('twiggy_last_place', saved.location.label)
    } catch {
      // Storage is only a convenience; the account holds the location.
    }
    if (saved.city) setUser((current) => current && { ...current, city: saved.city })
  }

  // Successful login or signup
  async function handleAuthSuccess(loggedInUser, newPlace, isNew = false) {
    let saved
    try {
      saved = newPlace
        ? await apiRequest('/api/me/location', { method: 'PUT', body: JSON.stringify(newPlace) })
        : await apiRequest('/api/me/location')
    } catch {
      saved = { location: null }
    }
    setUser(loggedInUser)
    handlePlaceSaved(saved)
    // A new account is offered verification first, when codes are set up.
    const offer = isNew
      && await apiRequest('/api/auth/code-channels').then((r) => r.channels.length > 0).catch(() => false)
    navigate(offer ? '/account' : saved.location ? '/restaurants' : '/login')
  }

  // Logout
  function handleLogout() {
    clearSession()

    setUser(null)
    setPlace(undefined)
    setGenieAddress('')
    setSelectedRestaurant(null)

    setSearch('')
    setSelectedCategory('All')

    setGenieMessage('')
    setGenieMessages([
      {
        role: 'assistant',
        text: 'Hi! I am Genie. Tell me what you are craving, your food preferences, or your budget. I will help you find something delicious!',
      },
    ])

    setGenieError('')

    navigate('/')
  }

  // Send message to Genie backend
  async function handleGenieSend(event) {
    event.preventDefault()

    const message = genieMessage.trim()

    if (!message || genieLoading || !user) return

    setGenieMessages((previous) => [
      ...previous,
      { role: 'user', text: message },
    ])

    setGenieMessage('')
    setGenieError('')
    setGenieLoading(true)

    try {
      // Genie reads the saved location from the account.
      const response = await apiRequest('/genie/chat', {
        method: 'POST',
        body: JSON.stringify({
          message,
          radius_km: Number(localStorage.getItem('twiggy_radius')) || 5,
          cuisine: selectedCategory,
          address_id: genieAddress ? Number(genieAddress) : null,
        }),
      })

      setGenieMessages((previous) => [
        ...previous,
        { role: 'assistant', text: response.reply },
      ])
    } catch (error) {
      setGenieError(
        error.message || 'Unable to contact Genie. Please try again.'
      )
    } finally {
      setGenieLoading(false)
    }
  }

  // Navigation styling
  const navLinkClass = ({ isActive }) =>
    `rounded-full px-3 py-2 font-bold transition ${
      isActive
        ? 'bg-orange-100 text-orange-700'
        : 'text-stone-700 hover:bg-orange-50 hover:text-orange-600'
    }`

  // Show loading screen while checking login
  if (sessionLoading) {
    return (
      <div className="flex min-h-screen items-center justify-center">
        <div className="text-center">
          <Doodle name="biryani" className="float mx-auto w-24" />
          <p className="mt-4 font-semibold text-stone-600">
            Preparing your Twiggy experience...
          </p>
        </div>
      </div>
    )
  }

  return (
    <div className="min-h-screen">

      {/* TOP NAVIGATION */}
      <header className="sticky top-0 z-50 border-b-2 border-[#2b1b3d] bg-white">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-6 py-4">

          <NavLink
            to="/"
            className="font-display flex items-center gap-2 text-3xl font-extrabold text-orange-600"
          >
            <Doodle name="samosa" className="w-10 text-[#2b1b3d]" />
            Twiggy
          </NavLink>

          {user && (
            <nav className="flex flex-wrap items-center gap-2 text-sm md:gap-4 md:text-base">

              <NavLink to="/" end className={navLinkClass}>
                Home
              </NavLink>

              <NavLink to="/restaurants" className={navLinkClass}>
                Explore Restaurants
              </NavLink>

              <NavLink to="/genie" className={navLinkClass}>
                🧞 Genie AI
              </NavLink>

              <NavLink to="/account" className={navLinkClass}>
                My Account
              </NavLink>

              <NavLink to="/cart" className={navLinkClass}>
                Cart ({cartCount})
              </NavLink>

            </nav>
          )}

          <div className="flex items-center gap-3">

            {user ? (
              <>
                <span className="rounded-full bg-orange-100 px-3 py-1 text-sm font-bold text-orange-700">
                  📍 {place?.location?.locality && place.location.locality !== user.city ? `${place.location.locality}, ` : ''}{user.city}
                </span>

                <span className="hidden font-semibold sm:inline">
                  Hi, {user.name}
                </span>

                <button
                  onClick={handleLogout}
                  className="pop rounded-full bg-white px-4 py-2 font-bold"
                >
                  Logout
                </button>
              </>
            ) : (
              <>
                <button
                  onClick={() => navigate('/login')}
                  className="pop rounded-full bg-white px-4 py-2 font-bold"
                >
                  Login
                </button>

                <button
                  onClick={() => navigate('/signup')}
                  className="pop rounded-full bg-orange-600 px-4 py-2 font-bold text-white"
                >
                  Sign Up
                </button>
              </>
            )}

          </div>
        </div>
      </header>

      {/* PAGE CONTENT */}
      <main className="mx-auto min-h-[75vh] max-w-7xl px-6">

        <Routes>

          {/* HOME PAGE */}
          <Route
            path="/"
            element={
              <Home
                user={user}
                onExplore={(category) => {
                  setSearch('')
                  setSelectedCategory(category)
                  navigate('/restaurants')
                }}
                onSignup={() => navigate('/signup')}
                onLogin={() => navigate('/login')}
              />
            }
          />

          {['login', 'signup'].map((mode) => (
            <Route
              key={mode}
              path={`/${mode}`}
              element={
                <Login
                  key={mode}
                  mode={mode}
                  user={user}
                  place={place}
                  onSuccess={handleAuthSuccess}
                  onPlaceSaved={handlePlaceSaved}
                />
              }
            />
          ))}

          {/* RESTAURANTS PAGE */}
          <Route
            path="/restaurants"
            element={
              !user ? (
                <Navigate to="/" replace />
              ) : !place?.location ? (
                <Navigate to="/login" replace />
              ) : (
                <Restaurants
                  place={place}
                  search={search}
                  setSearch={setSearch}
                  selectedCategory={selectedCategory}
                  setSelectedCategory={setSelectedCategory}
                  diet={user.diet}
                />
              )
            }
          />

          {/* GENIE AI PAGE */}
          <Route
            path="/genie"
            element={
              user ? (
                <Genie
                  city={place?.location?.label || user.city}
                  addressId={genieAddress}
                  setAddressId={setGenieAddress}
                  messages={genieMessages}
                  message={genieMessage}
                  setMessage={setGenieMessage}
                  onSend={handleGenieSend}
                  loading={genieLoading}
                  error={genieError}
                />
              ) : (
                <Navigate to="/" replace />
              )
            }
          />

          {/* MY ACCOUNT PAGE */}
          <Route
            path="/account"
            element={
              user ? (
                <Account
                  user={user}
                  place={place}
                  onLogout={handleLogout}
                />
              ) : (
                <Navigate to="/" replace />
              )
            }
          />

          <Route
            path="/cart"
            element={user ? <Cart /> : <Navigate to="/" replace />}
          />

          <Route
            path="/track/:id"
            element={user ? <Track /> : <Navigate to="/" replace />}
          />

          {/* Protected by the staff key, not by a customer login */}
          <Route path="/staff" element={<Staff />} />

          {/* UNKNOWN URL */}
          <Route
            path="*"
            element={<Navigate to="/" replace />}
          />

        </Routes>

        {/* GUEST MESSAGE */}
        {!user && !['/staff', '/login', '/signup'].includes(pathname) && (
          <section className="card mb-16 rounded-[2rem] bg-[#ffb100] p-8 text-center">
            <Doodle name="scooter" accent="#fff" className="mx-auto w-24" />

            <h2 className="mt-4 text-2xl font-black">
              Your next meal is a sign-up away
            </h2>

            <p className="mx-auto mt-3 max-w-xl">
              Sign up or log in to explore restaurants, view menus,
              use Genie AI and order your favourite dishes.
            </p>

            <button
              onClick={() => navigate('/signup')}
              className="pop mt-6 rounded-full bg-white px-7 py-4 font-extrabold"
            >
              Sign up to explore
            </button>
          </section>
        )}

      </main>

      {/* FOOTER */}
      <footer className="border-t-2 border-[#2b1b3d] bg-white py-8 text-center text-sm text-stone-600">
        © 2026 Twiggy. Made with ❤️ for food lovers.
      </footer>

      {/* RESTAURANT MENU */}
      {user && selectedRestaurant && (
        <RestaurantMenuModal
          restaurant={selectedRestaurant}
          diet={user.diet}
          onClose={() => setSelectedRestaurant(null)}
        />
      )}

    </div>
  )
}

export default App
