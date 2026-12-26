
import { useEffect, useState } from 'react'
import AuthModal from './components/AuthModal'
import RestaurantExplorer from './components/RestaurantExplorer'
import RestaurantMenuModal from './components/RestaurantMenuModal'
import { apiRequest, clearSession } from './api'

const categories = [
  'All',
  'North Indian',
  'South Indian',
  'Chinese',
  'Pizza',
  'Biryani',
  'Healthy',
  'Desserts',
]

function App() {
  const [search, setSearch] = useState('')
  const [selectedCategory, setSelectedCategory] = useState('All')
  const [authMode, setAuthMode] = useState(null)
  const [user, setUser] = useState(null)
  const [sessionLoading, setSessionLoading] = useState(true)

  // Centralized food preference.
  const [diet, setDiet] = useState('all')

  // Restaurant menu popup.
  const [selectedRestaurant, setSelectedRestaurant] = useState(null)

  // Genie chat.
  const [genieOpen, setGenieOpen] = useState(false)
  const [genieMessage, setGenieMessage] = useState('')
  const [genieMessages, setGenieMessages] = useState([
    {
      role: 'assistant',
      text: 'Hi! I am Genie. Tell me what you are craving, your food preferences, or your budget. I will help you find something delicious!',
    },
  ])
  const [genieLoading, setGenieLoading] = useState(false)
  const [genieError, setGenieError] = useState('')

  // Restore the logged-in user's session.
  useEffect(() => {
    async function restoreSession() {
      const token = localStorage.getItem('twiggy_token')

      if (!token) {
        setSessionLoading(false)
        return
      }

      try {
        const profile = await apiRequest('/api/auth/me')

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

  // Listen for View Menu clicks.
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

  // Successful login or signup.
  function handleAuthSuccess(loggedInUser) {
    setUser(loggedInUser)
    setAuthMode(null)
  }

  // Logout the current user.
  function handleLogout() {
    clearSession()
    setUser(null)
    setSelectedRestaurant(null)
    setGenieOpen(false)
    setSearch('')
    setSelectedCategory('All')
    setDiet('all')
  }

  // Send a message to Genie.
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
      const response = await apiRequest('/genie/chat', {
        method: 'POST',
        body: JSON.stringify({ message }),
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

  return (
    <div className="min-h-screen bg-orange-50 text-stone-900">

      {/* NAVIGATION BAR */}
      <header className="sticky top-0 z-50 border-b border-orange-100 bg-white">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-6 py-4">

          <a
            href="/"
            className="text-3xl font-black tracking-tight text-orange-600"
          >
            Twiggy<span className="text-stone-900">.</span>
          </a>

          {user && (
            <div className="hidden items-center gap-8 font-medium md:flex">
              <a href="#restaurants" className="hover:text-orange-600">
                Restaurants
              </a>

              <a href="#categories" className="hover:text-orange-600">
                Categories
              </a>

              <a href="#genie" className="hover:text-orange-600">
                Ask Genie AI
              </a>
            </div>
          )}

          <div className="flex items-center gap-3">

            {sessionLoading ? (
              <span className="text-sm text-stone-500">
                Checking session...
              </span>
            ) : user ? (
              <>
                <span className="hidden font-semibold sm:inline">
                  Hi, {user.name}
                </span>

                <button
                  onClick={handleLogout}
                  className="rounded-xl border border-orange-200 px-4 py-2 font-semibold hover:bg-orange-50"
                >
                  Logout
                </button>
              </>
            ) : (
              <>
                <button
                  onClick={() => setAuthMode('login')}
                  className="rounded-xl border border-orange-200 px-4 py-2 font-semibold hover:bg-orange-50"
                >
                  Login
                </button>

                <button
                  onClick={() => setAuthMode('signup')}
                  className="rounded-xl bg-orange-600 px-4 py-2 font-semibold text-white hover:bg-orange-700"
                >
                  Sign Up
                </button>
              </>
            )}

          </div>
        </div>
      </header>

      <main className="mx-auto max-w-7xl px-6">

        {/* HERO SECTION */}
        <section className="grid items-center gap-10 py-16 md:grid-cols-2 md:py-24">

          <div>
            <span className="rounded-full bg-orange-100 px-4 py-2 text-sm font-bold text-orange-700">
              YOUR FOOD, YOUR WAY
            </span>

            <h1 className="mt-7 text-5xl font-black leading-tight md:text-6xl">
              Delicious food.
              <span className="block text-orange-600">
                Delivered with love.
              </span>
            </h1>

            <p className="mt-6 max-w-lg text-lg leading-8 text-stone-600">
              Discover amazing restaurants, explore delicious dishes and let
              Genie AI help you find exactly what you are craving.
            </p>

            {sessionLoading ? (
              <p className="mt-8 text-stone-500">
                Checking your account...
              </p>
            ) : user ? (
              <a
                href="#restaurants"
                className="mt-8 inline-block rounded-xl bg-orange-600 px-7 py-4 font-bold text-white shadow-lg shadow-orange-200 hover:bg-orange-700"
              >
                Explore Restaurants →
              </a>
            ) : (
              <div className="mt-8 flex flex-wrap gap-3">
                <button
                  onClick={() => setAuthMode('signup')}
                  className="rounded-xl bg-orange-600 px-7 py-4 font-bold text-white shadow-lg shadow-orange-200 hover:bg-orange-700"
                >
                  Get Started →
                </button>

                <button
                  onClick={() => setAuthMode('login')}
                  className="rounded-xl border border-orange-300 bg-white px-7 py-4 font-bold text-orange-700 hover:bg-orange-50"
                >
                  Login
                </button>
              </div>
            )}

            {!user && !sessionLoading && (
              <p className="mt-4 text-sm text-stone-500">
                Sign up or log in to explore restaurants and order food.
              </p>
            )}
          </div>

          <div className="flex items-center justify-center">
            <div className="flex h-80 w-80 items-center justify-center rounded-full bg-orange-200 text-9xl shadow-inner md:h-96 md:w-96">
              🍱
            </div>
          </div>

        </section>

        {/* AUTHENTICATED USER CONTENT */}
        {sessionLoading ? (
          <div className="mb-16 rounded-2xl bg-white p-10 text-center text-stone-500">
            Preparing your Twiggy experience...
          </div>
        ) : user ? (
          <>
            {/* SEARCH SECTION */}
            <section className="rounded-3xl bg-white p-6 shadow-sm">

              <h2 className="text-2xl font-bold">
                What are you craving today?
              </h2>

              <input
                type="text"
                value={search}
                onChange={(event) => setSearch(event.target.value)}
                placeholder="Search restaurants or cuisines..."
                className="mt-5 w-full rounded-xl border border-stone-200 bg-stone-50 px-5 py-4 outline-none focus:border-orange-500 focus:ring-2 focus:ring-orange-100"
              />

            </section>

            {/* CATEGORIES SECTION */}
            <section id="categories" className="py-12">

              <h2 className="text-2xl font-bold">
                Explore Categories
              </h2>

              <div className="mt-6 flex flex-wrap gap-3">

                {categories.map((category) => (
                  <button
                    key={category}
                    onClick={() => setSelectedCategory(category)}
                    className={`rounded-full px-5 py-3 font-semibold transition ${
                      selectedCategory === category
                        ? 'bg-orange-600 text-white'
                        : 'bg-white text-stone-700 hover:bg-orange-100'
                    }`}
                  >
                    {category}
                  </button>
                ))}

              </div>
            </section>

            {/* LIVE RESTAURANT CATALOGUE */}
            <RestaurantExplorer
              search={search}
              selectedCategory={selectedCategory}
              diet={diet}
              setDiet={setDiet}
            />

            {/* GENIE AI SECTION */}
            <section
              id="genie"
              className="mb-16 rounded-3xl bg-stone-900 p-8 text-white md:p-12"
            >

              <div className="flex flex-col items-center gap-6 text-center md:flex-row md:text-left">

                <div className="text-7xl">
                  🧞
                </div>

                <div className="flex-1">
                  <h2 className="text-3xl font-bold">
                    Meet Genie AI
                  </h2>

                  <p className="mt-3 text-stone-300">
                    Tell Genie what you want. Get personalized food recommendations
                    based on your taste, diet and budget.
                  </p>
                </div>

                <button
                  onClick={() => setGenieOpen(true)}
                  className="rounded-xl bg-orange-500 px-7 py-4 font-bold text-white hover:bg-orange-600"
                >
                  Talk to Genie
                </button>

              </div>
            </section>
          </>
        ) : (
          /* GUEST MESSAGE */
          <section className="mb-16 rounded-3xl border border-orange-100 bg-white p-10 text-center shadow-sm">
            <div className="text-6xl">🔐</div>

            <h2 className="mt-5 text-2xl font-black">
              Your food journey starts here!
            </h2>

            <p className="mx-auto mt-3 max-w-xl text-stone-600">
              Please create an account or log in to browse restaurants,
              explore menus, apply food preferences and order your
              favourite dishes.
            </p>

            <button
              onClick={() => setAuthMode('signup')}
              className="mt-7 rounded-xl bg-orange-600 px-7 py-4 font-bold text-white hover:bg-orange-700"
            >
              Sign Up to Explore
            </button>
          </section>
        )}

      </main>

      {/* FOOTER */}
      <footer className="bg-white py-8 text-center text-sm text-stone-500">
        © 2026 Twiggy. Made with ❤️ for food lovers.
      </footer>

      {/* LOGIN AND SIGNUP MODAL */}
      {authMode && (
        <AuthModal
          mode={authMode}
          onClose={() => setAuthMode(null)}
          onSuccess={handleAuthSuccess}
        />
      )}

      {/* RESTAURANT MENU MODAL */}
      {user && selectedRestaurant && (
        <RestaurantMenuModal
          restaurant={selectedRestaurant}
          diet={diet}
          onClose={() => setSelectedRestaurant(null)}
        />
      )}

      {/* GENIE CHAT PANEL */}
      {user && genieOpen && (
        <div className="fixed inset-0 z-[100] flex items-end justify-center bg-black/40 p-3 sm:items-center">

          <div className="flex max-h-[85vh] w-full max-w-lg flex-col overflow-hidden rounded-2xl bg-white shadow-2xl">

            <div className="flex items-center justify-between bg-stone-900 px-5 py-4 text-white">

              <div>
                <h2 className="text-xl font-bold">
                  🧞 Genie AI
                </h2>

                <p className="text-sm text-stone-300">
                  Your personal food assistant
                </p>
              </div>

              <button
                onClick={() => setGenieOpen(false)}
                className="rounded-lg px-3 py-2 text-xl hover:bg-stone-700"
                aria-label="Close Genie chat"
              >
                ✕
              </button>

            </div>

            <div className="flex min-h-64 flex-1 flex-col gap-3 overflow-y-auto bg-orange-50 p-4">

              {genieMessages.map((message, index) => (
                <div
                  key={index}
                  className={`max-w-[85%] whitespace-pre-wrap rounded-2xl px-4 py-3 text-sm ${
                    message.role === 'user'
                      ? 'self-end bg-orange-600 text-white'
                      : 'self-start border border-orange-100 bg-white text-stone-800'
                  }`}
                >
                  {message.text}
                </div>
              ))}

              {genieLoading && (
                <div className="self-start rounded-2xl bg-white px-4 py-3 text-sm text-stone-500">
                  Genie is thinking...
                </div>
              )}

              {genieError && (
                <p className="rounded-lg bg-red-100 p-3 text-sm text-red-700">
                  {genieError}
                </p>
              )}

            </div>

            <form
              onSubmit={handleGenieSend}
              className="flex gap-2 border-t border-stone-200 bg-white p-4"
            >

              <input
                type="text"
                value={genieMessage}
                onChange={(event) => setGenieMessage(event.target.value)}
                placeholder="e.g. Suggest vegetarian food under ₹300"
                className="min-w-0 flex-1 rounded-xl border border-stone-300 px-4 py-3 outline-none focus:border-orange-500"
              />

              <button
                type="submit"
                disabled={genieLoading || !genieMessage.trim()}
                className="rounded-xl bg-orange-600 px-5 py-3 font-bold text-white hover:bg-orange-700 disabled:cursor-not-allowed disabled:opacity-50"
              >
                Send
              </button>

            </form>

          </div>
        </div>
      )}

    </div>
  )
}

export default App
