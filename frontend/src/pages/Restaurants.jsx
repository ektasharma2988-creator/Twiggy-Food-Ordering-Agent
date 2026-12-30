
import { useEffect, useState } from 'react'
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
  place,
  search,
  setSearch,
  selectedCategory,
  setSelectedCategory,
  diet,
}) {
  const [radius, setRadius] = useState(() => Number(localStorage.getItem('twiggy_radius')) || 5)
  const { location, city } = place

  // Genie reads this, so both pages search the same distance.
  useEffect(() => {
    localStorage.setItem('twiggy_radius', String(radius))
  }, [radius])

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

      <div className="mt-8 flex flex-wrap items-center gap-3" role="group" aria-label="Distance">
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
        <span className="text-sm text-stone-600">of {location.label}</span>
      </div>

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

          <NearbyRestaurants
            origin={location}
            radius={radius}
            search={search}
            category={selectedCategory}
          />
    </div>
  )
}

export default Restaurants
