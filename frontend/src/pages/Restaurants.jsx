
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
  search,
  setSearch,
  selectedCategory,
  setSelectedCategory,
  diet,
  setDiet,
}) {
  return (
    <div className="py-10">
      <section className="rounded-3xl bg-white p-6 shadow-sm">
        <span className="text-sm font-bold uppercase tracking-wider text-orange-600">
          Discover delicious food
        </span>

        <h1 className="mt-2 text-3xl font-black md:text-4xl">
          Explore Restaurants
        </h1>

        <p className="mt-3 text-stone-600">
          Find your favourite restaurants and dishes in one place.
        </p>

        <input
          type="text"
          value={search}
          onChange={(event) => setSearch(event.target.value)}
          placeholder="Search restaurants or cuisines..."
          className="mt-6 w-full rounded-xl border border-stone-200 bg-stone-50 px-5 py-4 outline-none focus:border-orange-500 focus:ring-2 focus:ring-orange-100"
        />
      </section>

      <section className="py-10">
        <h2 className="text-2xl font-bold">Explore by Cuisine</h2>

        <div className="mt-5 flex flex-wrap gap-3">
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

      <RestaurantExplorer
        search={search}
        selectedCategory={selectedCategory}
        diet={diet}
        setDiet={setDiet}
      />
    </div>
  )
}

export default Restaurants
