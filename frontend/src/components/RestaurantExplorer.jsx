
import { useEffect, useState } from 'react'
import { apiRequest } from '../api'
import { dietLabels } from '../diet'
import { CITY_RADIUS_KM, distanceKm, useLiveLocation } from '../geo'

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
      })

      if (location) {
        params.set('lat', location.latitude)
        params.set('lng', location.longitude)
        params.set('radius_km', radius)
      }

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

  const [nearMe, setNearMe] = useState(false)
  const { position, error: locationError } = useLiveLocation(nearMe)
  const [centres, setCentres] = useState(null)

  useEffect(() => {
    apiRequest('/api/cities')
      .then((result) => setCentres(result.centres))
      .catch(() => setCentres(null))
  }, [])

  // Distances are worked out in the browser, so the location is not sent to Twiggy.
  const centre = centres?.[city]
  const inCity =
    !location && position && centre && distanceKm(position, { lat: centre[0], lng: centre[1] }) <= CITY_RADIUS_KM

  const visibleRestaurants = inCity
    ? restaurants
        .map((restaurant) => ({
          ...restaurant,
          awayKm: distanceKm(position, { lat: restaurant.latitude, lng: restaurant.longitude }),
        }))
        .sort((a, b) => a.awayKm - b.awayKm)
    : restaurants

  const place = location ? `within ${radius} km of you` : `in ${city}`

  let locationStatus = ''
  if (nearMe) {
    if (locationError) locationStatus = locationError
    else if (!position) locationStatus = 'Finding your location...'
    else if (!inCity) locationStatus = `You are not in ${city}, so restaurants are not sorted by distance.`
    else locationStatus = 'Nearest first, updating as you move. Restaurant positions are sample data.'
  }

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
      <div className="mb-5 flex items-center justify-between">
        <h3 className="text-xl font-bold">
          Restaurants {place}
          <span className="block text-sm font-semibold text-stone-600">
            Food preference: {dietLabels[diet]}
          </span>
        </h3>

        <span className="font-semibold text-orange-600">
          {loading
            ? 'Loading...'
            : `${visibleRestaurants.length} found`}
        </span>
      </div>

      {!location && (
      <div className="mb-5">
        <button
          type="button"
          aria-pressed={nearMe}
          onClick={() => setNearMe((value) => !value)}
          className={`rounded-full border-2 border-orange-600 px-4 py-2 text-sm font-bold ${nearMe ? 'bg-orange-600 text-white' : 'bg-white text-orange-700'}`}
        >
          📍 Nearest to me
        </button>
        {locationStatus && <p className="mt-2 text-sm text-stone-600" role="status">{locationStatus}</p>}
      </div>
      )}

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
            ? `No orderable restaurants ${place} match these filters.`
            : `No ${selectedCategory} dishes ${place} match these filters. Try another category or select All.`}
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
                  {location && <b className="text-orange-700"> · {restaurant.distance_km} km away</b>}
                  {!location && restaurant.awayKm !== undefined && (
                    <b className="text-orange-700"> · {restaurant.awayKm.toFixed(1)} km from you</b>
                  )}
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
