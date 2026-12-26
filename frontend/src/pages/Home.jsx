
function Home({ user, onExplore, onSignup, onLogin }) {
  return (
    <div className="py-12 md:py-20">
      <section className="grid items-center gap-12 md:grid-cols-2">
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

          {user ? (
            <button
              onClick={onExplore}
              className="mt-8 rounded-xl bg-orange-600 px-7 py-4 font-bold text-white shadow-lg shadow-orange-200 hover:bg-orange-700"
            >
              Explore Restaurants →
            </button>
          ) : (
            <div className="mt-8 flex flex-wrap gap-3">
              <button
                onClick={onSignup}
                className="rounded-xl bg-orange-600 px-7 py-4 font-bold text-white hover:bg-orange-700"
              >
                Get Started →
              </button>

              <button
                onClick={onLogin}
                className="rounded-xl border border-orange-300 bg-white px-7 py-4 font-bold text-orange-700 hover:bg-orange-50"
              >
                Login
              </button>
            </div>
          )}

          {!user && (
            <p className="mt-4 text-sm text-stone-500">
              Sign up or log in to explore restaurants and order food.
            </p>
          )}
        </div>

        <div className="grid grid-cols-2 gap-3">
          {[
            ['biryani', 'Biryani'],
            ['dosa', 'Masala Dosa'],
            ['thali', 'Indian Thali'],
            ['paneer', 'Paneer Tikka'],
          ].map(([image, label]) => (
            <figure key={image} className="overflow-hidden rounded-2xl bg-white shadow-sm">
              <img
                src={`/images/dishes/${image}.svg`}
                alt={label}
                loading="lazy"
                className="h-36 w-full object-cover md:h-44"
              />
              <figcaption className="px-3 py-2 text-center text-sm font-bold">
                {label}
              </figcaption>
            </figure>
          ))}
        </div>
      </section>

      <section className="mt-16">
        <h2 className="text-2xl font-black">Indian favourites</h2>
        <div className="mt-5 grid gap-4 sm:grid-cols-2 md:grid-cols-3">
          {[
            ['biryani', 'Biryani'],
            ['dosa', 'Masala Dosa'],
            ['thali', 'Indian Thali'],
            ['paneer', 'Paneer Tikka'],
            ['chole', 'Chole'],
            ['gulab-jamun', 'Gulab Jamun'],
          ].map(([image, label]) => (
            <img
              key={image}
              src={`/images/dishes/${image}.svg`}
              alt={`${label} dish`}
              loading="lazy"
              className="h-52 w-full rounded-2xl object-cover shadow-sm"
            />
          ))}
        </div>
      </section>

      <section className="mt-16 grid gap-6 md:grid-cols-3">
        <div className="rounded-2xl bg-white p-7 shadow-sm">
          <div className="text-4xl">🍽️</div>
          <h2 className="mt-4 text-xl font-bold">Explore Restaurants</h2>
          <p className="mt-2 text-stone-600">
            Discover restaurants, cuisines and delicious dishes.
          </p>
        </div>

        <div className="rounded-2xl bg-white p-7 shadow-sm">
          <div className="text-4xl">🧞</div>
          <h2 className="mt-4 text-xl font-bold">Genie AI</h2>
          <p className="mt-2 text-stone-600">
            Get personalized food recommendations with AI.
          </p>
        </div>

        <div className="rounded-2xl bg-white p-7 shadow-sm">
          <div className="text-4xl">🛵</div>
          <h2 className="mt-4 text-xl font-bold">Easy Ordering</h2>
          <p className="mt-2 text-stone-600">
            Manage your cart and place your food orders conveniently.
          </p>
        </div>
      </section>
    </div>
  )
}

export default Home
