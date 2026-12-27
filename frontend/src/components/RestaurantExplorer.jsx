
import { useEffect, useState } from 'react'
import { apiRequest } from '../api'

function RestaurantExplorer({
  city,
  search,
  selectedCategory,
  diet,
  setDiet,
}) {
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
      {/* FILTERS */}
      <div className="mb-8 grid gap-4 card rounded-2xl bg-white p-5 sm:grid-cols-3">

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
          {selectedCategory === 'All'
            ? `No restaurants in ${city} match these filters.`
            : `No ${selectedCategory} dishes in ${city} match these filters. Try another category or select All.`}
        </div>
      )}

      {!loading && !error && visibleRestaurants.length > 0 && (
        <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
          {visibleRestaurants.map((restaurant) => (
            <article
              key={restaurant.id}
              className="card flex flex-col overflow-hidden rounded-2xl bg-white"
            >
              <img
                src={restaurant.image_url || '/vite.svg'}
                alt={`${restaurant.name} restaurant`}
                loading="lazy"
                onError={(event) => {
                  event.currentTarget.onerror = null
                  event.currentTarget.src = '/vite.svg'
                }}
                className="h-36 w-full border-b-2 border-[#2b1b3d] object-cover"
              />

              <div className="flex flex-1 flex-col p-5">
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

                <p className="mb-5 mt-3 text-xs text-stone-500">
                  {restaurant.address}
                </p>

                {restaurant.matched_dishes && (
                  <ul className="mb-5 space-y-1 text-sm">
                    {restaurant.matched_dishes.slice(0, 3).map((dish) => (
                      <li key={dish.id} className="flex justify-between gap-3">
                        <span>{dish.name}</span>
                        <span className="font-bold">₹{dish.price}</span>
                      </li>
                    ))}
                    {restaurant.matched_dishes.length > 3 && (
                      <li className="text-stone-500">
                        and {restaurant.matched_dishes.length - 3} more on the menu
                      </li>
                    )}
                  </ul>
                )}

                <button
                  onClick={() =>
                    window.dispatchEvent(
                      new CustomEvent('twiggy:open-menu', {
                        detail: { ...restaurant, category: selectedCategory, maxPrice },
                      })
                    )
                  }
                  className="pop mt-auto w-full rounded-full bg-orange-600 py-3 font-bold text-white hover:bg-orange-700"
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
