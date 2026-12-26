
import { useEffect, useState } from 'react'
import { apiRequest } from '../api'

const cities = [
  'Hyderabad',
  'Bengaluru',
  'Mumbai',
  'Delhi NCR',
  'Chennai',
  'Pune',
  'Kolkata',
  'Ahmedabad',
  'Jaipur',
  'Lucknow',
  'Kochi',
  'Chandigarh',
]

function RestaurantExplorer({
  search,
  selectedCategory,
  diet,
  setDiet,
}) {
  const [city, setCity] = useState('Hyderabad')
  const [maxPrice, setMaxPrice] = useState('')
  const [minRating, setMinRating] = useState('0')

  const [restaurants, setRestaurants] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    let cancelled = false

    async function loadRestaurants() {
      setLoading(true)
      setError('')

      const params = new URLSearchParams({
        city,
        min_rating: minRating,
        limit: '200',
      })

      if (selectedCategory !== 'All') {
        params.set('dish_cuisine', selectedCategory)
      }

      if (search.trim()) {
        params.set('search', search.trim())
      }

      // Vegetarian and non-vegetarian filtering.
      if (diet === 'veg') {
        params.set('veg', 'true')
      } else if (diet === 'nonveg') {
        params.set('veg', 'false')
      } else if (diet === 'jain') {
        params.set('jain', 'true')
      }

      if (maxPrice !== '') {
        params.set('max_price', maxPrice)
      }

      try {
        const result = await apiRequest(
          `/api/restaurants?${params.toString()}`
        )

        const restaurantList = result.restaurants || []

        if (!cancelled) {
          setRestaurants(restaurantList)
        }
      } catch (err) {
        if (!cancelled) {
          setError(err.message || 'Unable to load restaurants.')
          setRestaurants([])
        }
      } finally {
        if (!cancelled) {
          setLoading(false)
        }
      }
    }

    loadRestaurants()

    return () => {
      cancelled = true
    }
  }, [city, diet, maxPrice, minRating, selectedCategory, search])

  const visibleRestaurants = restaurants

  return (
    <section id="restaurants" className="pb-16">
      <div className="mb-7">
        <h2 className="text-3xl font-bold">
          Explore Restaurants
        </h2>

        <p className="mt-2 text-stone-500">
          Discover restaurants from our live Twiggy catalogue.
        </p>
      </div>

      {/* FILTERS */}
      <div className="mb-8 grid gap-4 rounded-2xl bg-white p-5 shadow-sm sm:grid-cols-2 lg:grid-cols-4">

        {/* CITY */}
        <div>
          <label className="mb-2 block text-sm font-semibold">
            Select City
          </label>

          <select
            value={city}
            onChange={(event) => setCity(event.target.value)}
            className="w-full rounded-xl border p-3"
          >
            {cities.map((item) => (
              <option key={item} value={item}>
                {item}
              </option>
            ))}
          </select>
        </div>

        {/* FOOD PREFERENCE */}
        <div>
          <label className="mb-2 block text-sm font-semibold">
            Food Preference
          </label>

          <select
            value={diet}
            onChange={(event) => setDiet(event.target.value)}
            className="w-full rounded-xl border p-3"
          >
            <option value="all">All Food</option>
            <option value="veg">Vegetarian</option>
            <option value="nonveg">Non-Vegetarian</option>
            <option value="jain">Jain</option>
          </select>
        </div>

        {/* MAXIMUM PRICE */}
        <div>
          <label className="mb-2 block text-sm font-semibold">
            Maximum Dish Price (₹)
          </label>

          <input
            type="number"
            min="0"
            placeholder="Example: 300"
            value={maxPrice}
            onChange={(event) => setMaxPrice(event.target.value)}
            className="w-full rounded-xl border p-3"
          />
        </div>

        {/* MINIMUM RATING */}
        <div>
          <label className="mb-2 block text-sm font-semibold">
            Minimum Rating
          </label>

          <select
            value={minRating}
            onChange={(event) => setMinRating(event.target.value)}
            className="w-full rounded-xl border p-3"
          >
            <option value="0">All Ratings</option>
            <option value="3">3+ Stars</option>
            <option value="4">4+ Stars</option>
            <option value="4.5">4.5+ Stars</option>
          </select>
        </div>
      </div>

      {/* RESULTS */}
      <div className="mb-5 flex items-center justify-between">
        <h3 className="text-xl font-bold">
          Restaurants in {city}
        </h3>

        <span className="font-semibold text-orange-600">
          {loading
            ? 'Loading...'
            : `${visibleRestaurants.length} found`}
        </span>
      </div>

      {loading && (
        <div className="rounded-2xl bg-white p-10 text-center">
          Loading restaurants from Twiggy...
        </div>
      )}

      {error && (
        <div className="rounded-xl bg-red-50 p-5 text-red-700">
          {error}
        </div>
      )}

      {!loading && !error && visibleRestaurants.length === 0 && (
        <div className="rounded-2xl bg-white p-10 text-center text-stone-500">
          No restaurants found. Try changing your city or filters.
        </div>
      )}

      {!loading && !error && visibleRestaurants.length > 0 && (
        <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
          {visibleRestaurants.map((restaurant) => (
            <article
              key={restaurant.id}
              className="overflow-hidden rounded-2xl bg-white shadow-sm transition hover:-translate-y-1 hover:shadow-lg"
            >
              <img
                src={restaurant.image_url || '/vite.svg'}
                alt={`${restaurant.name} restaurant`}
                loading="lazy"
                onError={(event) => {
                  event.currentTarget.onerror = null
                  event.currentTarget.src = '/vite.svg'
                }}
                className="h-36 w-full object-cover"
              />

              <div className="p-5">
                <h3 className="text-xl font-bold">
                  {restaurant.name}
                </h3>

                <p className="mt-2 text-sm text-stone-500">
                  {restaurant.cuisine}
                </p>

                <p className="mt-2 text-sm text-stone-500">
                  {restaurant.city}
                </p>

                <div className="mt-4 flex flex-wrap items-center justify-between gap-2 text-sm">
                  <span className="font-bold text-green-700">
                    ★ {Number(restaurant.rating).toFixed(1)}
                  </span>

                  <span>
                    {restaurant.eta_minutes} min
                  </span>

                  <span className="text-green-700">
                    {restaurant.is_open ? 'Open' : 'Closed'}
                  </span>
                </div>

                <p className="mt-3 text-xs text-stone-500">
                  {restaurant.address}
                </p>

                <button
                  onClick={() =>
                    window.dispatchEvent(
                      new CustomEvent('twiggy:open-menu', {
                        detail: restaurant,
                      })
                    )
                  }
                  className="mt-5 w-full rounded-xl bg-orange-600 py-3 font-bold text-white hover:bg-orange-700"
                >
                  View Menu
                </button>
              </div>
            </article>
          ))}
        </div>
      )}

      <p className="mt-6 text-xs text-stone-500">
        Jain filtering checks available dishes marked Jain-friendly
        in the restaurant menu. Catalogue records are sample data
        and are not verified real-world listings.
      </p>
    </section>
  )
}

export default RestaurantExplorer
