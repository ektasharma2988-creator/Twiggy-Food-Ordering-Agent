
import { useEffect, useState } from 'react'
import { apiRequest } from '../api'

function RestaurantMenuModal({ restaurant, diet, onClose }) {
  const [menu, setMenu] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [quantities, setQuantities] = useState({})
  const [addingDish, setAddingDish] = useState(null)
  const [message, setMessage] = useState('')

  useEffect(() => {
    let cancelled = false

    async function loadMenu() {
      try {
        setLoading(true)
        setError('')

        const result = await apiRequest(
          `/api/restaurants/${restaurant.id}/menu`
        )

        if (!cancelled) {
          setMenu(result.menu || [])
        }
      } catch (err) {
        if (!cancelled) {
          setError(err.message || 'Unable to load this menu.')
        }
      } finally {
        if (!cancelled) {
          setLoading(false)
        }
      }
    }

    loadMenu()

    return () => {
      cancelled = true
    }
  }, [restaurant.id])

  // Apply the selected food preference to menu dishes.
  const visibleMenu = menu.filter((dish) => {
    if (dish.available !== true) {
      return false
    }

    // Keep to the cuisine and price picked on the restaurants page.
    const { category = 'All', maxPrice = '' } = restaurant

    if (category !== 'All' && dish.cuisine !== category) {
      return false
    }

    if (maxPrice !== '' && dish.price > Number(maxPrice)) {
      return false
    }

    if (diet === 'veg') {
      return dish.is_veg === true
    }

    if (diet === 'nonveg') {
      return dish.is_veg === false
    }

    if (diet === 'jain') {
      return dish.is_jain_friendly === true
    }

    return true
  })

  function updateQuantity(dishId, quantity) {
    setQuantities((previous) => ({
      ...previous,
      [dishId]: Math.max(1, Math.min(20, Number(quantity) || 1)),
    }))
  }

  async function handleAddToCart(dish) {
    // Extra protection: do not add a dish that violates
    // the currently selected food preference.
    const matchesDiet =
      diet === 'all' ||
      (diet === 'veg' && dish.is_veg === true) ||
      (diet === 'nonveg' && dish.is_veg === false) ||
      (diet === 'jain' && dish.is_jain_friendly === true)

    if (!matchesDiet) {
      setMessage('This dish does not match your selected food preference.')
      return
    }

    if (!dish.available) {
      setMessage('Sorry, this dish is currently unavailable.')
      return
    }

    const token = localStorage.getItem('twiggy_token')

    if (!token) {
      setMessage('Please log in before adding food to your cart.')
      return
    }

    try {
      setAddingDish(dish.id)
      setMessage('')

      const quantity = quantities[dish.id] || 1

      await apiRequest('/api/cart/items', {
        method: 'POST',
        body: JSON.stringify({
          dish_id: dish.id,
          quantity,
        }),
      })

      setMessage(`${dish.name} added to your cart successfully!`)

      window.dispatchEvent(new CustomEvent('twiggy:cart-updated'))
    } catch (err) {
      setMessage(err.message || 'Unable to add this dish to your cart.')
    } finally {
      setAddingDish(null)
    }
  }

  const preferenceLabels = {
    all: 'All Food',
    veg: 'Vegetarian',
    nonveg: 'Non-Vegetarian',
    jain: 'Jain',
  }

  return (
    <div
      className="fixed inset-0 z-[100] flex items-center justify-center bg-black/60 p-4"
      onClick={onClose}
    >
      <div
        className="max-h-[90vh] w-full max-w-3xl overflow-y-auto card rounded-3xl bg-white p-6"
        onClick={(event) => event.stopPropagation()}
      >
        {/* RESTAURANT HEADER */}
        <div className="flex items-start justify-between gap-4">
          <div>
            <h2 className="text-2xl font-black">
              {restaurant.name}
            </h2>

            <p className="mt-1 text-sm text-stone-500">
              {restaurant.cuisine} · {restaurant.city}
            </p>

            <p className="mt-2 text-sm text-green-700">
              ★ {Number(restaurant.rating).toFixed(1)}
              {' · '}
              {restaurant.eta_minutes} min delivery estimate
            </p>

            <p className="mt-2 text-sm font-semibold text-orange-600">
              Food preference: {preferenceLabels[diet] || 'All Food'}
              {restaurant.category !== 'All' && ` · ${restaurant.category} only`}
            </p>
          </div>

          <button
            onClick={onClose}
            className="rounded-xl bg-stone-100 px-4 py-2 font-bold hover:bg-stone-200"
          >
            ✕
          </button>
        </div>

        <div className="my-6 border-t border-stone-200" />

        {/* STATUS MESSAGE */}
        {message && (
          <div className="mb-5 rounded-xl bg-orange-50 p-4 text-sm font-semibold text-orange-800">
            {message}
          </div>
        )}

        {/* LOADING */}
        {loading && (
          <p className="py-10 text-center text-stone-500">
            Loading restaurant menu...
          </p>
        )}

        {/* ERROR */}
        {error && (
          <p className="rounded-xl bg-red-50 p-5 text-red-700">
            {error}
          </p>
        )}

        {/* EMPTY MENU */}
        {!loading && !error && menu.length === 0 && (
          <p className="py-10 text-center text-stone-500">
            No dishes are currently available.
          </p>
        )}

        {/* NO MATCHING DISHES */}
        {!loading && !error && menu.length > 0 && visibleMenu.length === 0 && (
          <div className="rounded-2xl bg-orange-50 p-8 text-center">
            <p className="text-lg font-bold text-stone-800">
              No {preferenceLabels[diet] || 'matching'} dishes available.
            </p>

            <p className="mt-2 text-sm text-stone-500">
              Change your filters or choose All to see more dishes.
            </p>
          </div>
        )}

        {/* FILTERED MENU ITEMS */}
        {!loading && !error && visibleMenu.length > 0 && (
          <div className="space-y-4">
            <p className="text-sm font-semibold text-stone-600">
              Showing {visibleMenu.length} matching dishes
            </p>

            {visibleMenu.map((dish) => (
              <article
                key={dish.id}
                className="rounded-2xl border border-stone-200 p-5"
              >
                <div className="flex flex-col justify-between gap-4 sm:flex-row">
                  <div className="flex-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <h3 className="text-lg font-bold">
                        {dish.name}
                      </h3>

                      <span
                        className={`rounded-full px-2 py-1 text-xs font-bold ${
                          dish.is_veg
                            ? 'bg-green-100 text-green-700'
                            : 'bg-red-100 text-red-700'
                        }`}
                      >
                        {dish.is_veg ? 'Vegetarian' : 'Non-Vegetarian'}
                      </span>

                      {dish.is_jain_friendly && (
                        <span className="rounded-full bg-orange-100 px-2 py-1 text-xs font-bold text-orange-700">
                          Jain Friendly
                        </span>
                      )}
                    </div>

                    <p className="mt-2 text-sm text-stone-500">
                      {dish.description || 'Deliciously prepared dish.'}
                    </p>

                    <p className="mt-2 text-xs text-stone-500">
                      Category: {dish.category || 'Other'}
                      {' · '}
                      Spice: {dish.spice_level || 'Not specified'}
                    </p>

                    {dish.allergens?.length > 0 && (
                      <p className="mt-2 text-xs text-red-600">
                        Allergens: {dish.allergens.join(', ')}
                      </p>
                    )}

                    {dish.ingredients?.length > 0 && (
                      <p className="mt-2 text-xs text-stone-500">
                        Ingredients: {dish.ingredients.join(', ')}
                      </p>
                    )}
                  </div>

                  {/* PRICE AND QUANTITY */}
                  <div className="flex flex-row items-center justify-between gap-4 sm:flex-col sm:items-end">
                    <span className="text-lg font-black text-orange-600">
                      ₹{dish.price}
                    </span>

                    <span className="text-xs font-semibold text-green-700">
                      Available
                    </span>

                    <div className="flex items-center gap-2">
                      <label
                        htmlFor={`quantity-${dish.id}`}
                        className="text-sm text-stone-600"
                      >
                        Qty:
                      </label>

                      <input
                        id={`quantity-${dish.id}`}
                        type="number"
                        min="1"
                        max="20"
                        value={quantities[dish.id] || 1}
                        onChange={(event) =>
                          updateQuantity(dish.id, event.target.value)
                        }
                        className="w-16 rounded-lg border p-2 text-center"
                      />
                    </div>

                    <button
                      disabled={addingDish === dish.id}
                      onClick={() => handleAddToCart(dish)}
                      className="rounded-xl bg-orange-600 px-4 py-2 text-sm font-bold text-white hover:bg-orange-700 disabled:cursor-not-allowed disabled:bg-stone-400"
                    >
                      {addingDish === dish.id
                        ? 'Adding...'
                        : 'Add to Cart'}
                    </button>
                  </div>
                </div>
              </article>
            ))}
          </div>
        )}

        {/* CLOSE BUTTON */}
        <button
          onClick={onClose}
          className="mt-6 w-full rounded-xl bg-stone-900 py-3 font-bold text-white hover:bg-stone-800"
        >
          Close Menu
        </button>
      </div>
    </div>
  )
}

export default RestaurantMenuModal
