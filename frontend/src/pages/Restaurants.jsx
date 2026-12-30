
import { useEffect, useState } from 'react'
import { apiRequest } from '../api'
import LocationPicker from '../components/LocationPicker'
import NearbyRestaurants from '../components/NearbyRestaurants'
import RestaurantExplorer from '../components/RestaurantExplorer'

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

function Restaurants({
  city,
  search,
  setSearch,
  selectedCategory,
  setSelectedCategory,
  diet,
}) {
  const [view, setView] = useState('order')
  const [location, setLocation] = useState(null)
  const [radius, setRadius] = useState(() => Number(localStorage.getItem('twiggy_radius')) || 5)

  // Genie reads this, so both pages search the same distance.
  useEffect(() => {
    localStorage.setItem('twiggy_radius', String(radius))
  }, [radius])

  function changeLocation(place) {
    setLocation(place)
    if (!place) apiRequest('/api/me/location', { method: 'DELETE' }).catch(() => {})
  }

  useEffect(() => {
    apiRequest('/api/me/location')
      // Do not overwrite a place picked while this was loading.
      .then((result) => setLocation((chosen) => chosen ?? result.location))
      .catch(() => {})
  }, [])

  return (
    <div className="py-10">
      <section className="card rounded-3xl bg-[#ffb100] p-6">
        <h1 className="mt-2 text-3xl font-black md:text-4xl">
          Explore Restaurants
        </h1>

        <p className="mt-3 ">
          Find your favourite restaurants and dishes in one place.
        </p>

        <input
          type="text"
          value={search}
          onChange={(event) => setSearch(event.target.value)}
          placeholder="Search restaurants or cuisines..."
          className="mt-6 w-full rounded-full border-2 border-[#2b1b3d] bg-white px-5 py-4 outline-none focus:border-orange-500 focus:ring-2 focus:ring-orange-100"
        />
      </section>

      <div className="my-8 flex flex-wrap gap-3">
        {[['order', location ? 'Order nearby' : `Order in ${city}`], ['nearby', '📍 Near me (live GPS)']].map(([id, label]) => (
          <button
            key={id}
            type="button"
            aria-pressed={view === id}
            onClick={() => setView(id)}
            className={`pop rounded-full px-5 py-3 font-bold ${view === id ? 'bg-orange-600 text-white' : 'bg-white'}`}
          >
            {label}
          </button>
        ))}
      </div>

      {view === 'nearby' ? (
        <NearbyRestaurants search={search} />
      ) : (
        <>
          <LocationPicker location={location} onChange={changeLocation} />

          {location && (
            <div className="flex flex-wrap items-center gap-3" role="group" aria-label="Distance">
              <span className="font-bold">Within</span>
              {[1, 3, 5, 10].map((km) => (
                <button
                  key={km}
                  type="button"
                  aria-pressed={radius === km}
                  onClick={() => setRadius(km)}
                  className={`pop rounded-full px-4 py-2 font-bold ${radius === km ? 'bg-orange-600 text-white' : 'bg-white'}`}
                >
                  {km} km
                </button>
              ))}
            </div>
          )}

          <section className="py-10">
            <h2 className="text-2xl font-bold">Explore by Cuisine</h2>

            <div className="mt-5 flex flex-wrap gap-3">
              {categories.map((category) => (
                <button
                  key={category}
                  onClick={() => setSelectedCategory(category)}
                  className={`pop rounded-full px-5 py-3 font-bold ${
                    selectedCategory === category
                      ? 'bg-orange-600 text-white'
                      : 'bg-white hover:bg-orange-100'
                  }`}
                >
                  {category}
                </button>
              ))}
            </div>
          </section>

          <RestaurantExplorer
            city={city}
            location={location}
            radius={radius}
            search={search}
            selectedCategory={selectedCategory}
            diet={diet}
          />
        </>
      )}
    </div>
  )
}

export default Restaurants
