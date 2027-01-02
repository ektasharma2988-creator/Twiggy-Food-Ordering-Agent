
import { useEffect, useState } from 'react'
import { apiRequest } from '../api'
import { dietLabels } from '../diet'

function Heading({ title, count }) {
  return (
    <div className="mb-4 flex items-center justify-between gap-3">
      <h3 className="text-xl font-bold">{title}</h3>
      <span className="font-semibold text-orange-600">{count} found</span>
    </div>
  )
}

function Cards({ restaurants, selectedCategory, maxPrice }) {
  return (
        <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
          {restaurants.map((restaurant) => (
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
                  {restaurant.is_sample && !restaurant.is_demo && (
                    <span className="ml-2 rounded-full bg-stone-200 px-2 py-0.5 text-xs">Sample</span>
                  )}
                  {restaurant.is_demo && (
                    <span className="ml-2 rounded-full bg-stone-200 px-2 py-0.5 text-xs">Demo</span>
                  )}
                </h3>

                <p className="mt-2 text-sm text-stone-500">
                  {restaurant.cuisine}
                </p>

                <p className="mt-2 text-sm text-stone-500">
                  {restaurant.city}
                  {restaurant.distance_km !== null && <b className="text-orange-700"> · {restaurant.distance_km} km away</b>}
                </p>

                <div className="mt-4 flex flex-wrap items-center justify-between gap-2 text-sm">
                  <span className="font-bold text-green-700">
                    ★ {Number(restaurant.rating).toFixed(1)}
                  </span>

                  <span>
                    {restaurant.distance_km === null ? 'Prep ' : 'About '}{restaurant.eta_minutes} min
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
  )
}

function RestaurantExplorer({
  city,
  location,
  radius,
  search,
  selectedCategory,
  diet,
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
        lat: location.latitude,
        lng: location.longitude,
        radius_km: radius,
        include_city: 'true',
      })

      if (selectedCategory !== 'All') {
        params.set('dish_cuisine', selectedCategory)
      }

      if (search.trim()) {
        params.set('search', search.trim())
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
  }, [city, location, radius, diet, maxPrice, minRating, selectedCategory, search])

  const measured = restaurants.filter((item) => item.distance_km !== null)
  const unmeasured = restaurants.filter((item) => item.distance_km === null)
  const what = selectedCategory === 'All' ? '' : `${selectedCategory} `

  return (
    <section id="restaurants" className="pb-16">
      {/* FILTERS */}
      <div className="mb-8 grid gap-4 card rounded-2xl bg-white p-5 sm:grid-cols-2">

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
      <p className="mb-5 text-sm font-semibold text-stone-600">Food preference: {dietLabels[diet]}</p>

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

      {!loading && !error && (
        <>
          {restaurants.length === 0 && (
            <p className="rounded-2xl bg-white p-8 text-center text-stone-600">
              No {what}restaurants deliver to {location.label} within {radius} km with these filters.
            </p>
          )}

          {measured.length > 0 && (
            <>
              <Heading title={`Within ${radius} km of you`} count={measured.length} />
              <Cards restaurants={measured} selectedCategory={selectedCategory} maxPrice={maxPrice} />
            </>
          )}

          {unmeasured.length > 0 && (
            <div className="mt-10">
              <Heading title={`Sample restaurants in ${city}`} count={unmeasured.length} />
              <p className="mb-4 text-sm text-stone-600">
                Made-up listings for trying the app. They have no location, so the distance filter does not apply.
              </p>
              <Cards restaurants={unmeasured} selectedCategory={selectedCategory} maxPrice={maxPrice} />
            </div>
          )}
        </>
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
