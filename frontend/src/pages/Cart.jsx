import { lazy, Suspense, useEffect, useState } from 'react'
import { apiRequest } from '../api'
import Doodle from '../components/Doodle'
import LocationPicker from '../components/LocationPicker'

const emptyAddress = {
  label: 'Home',
  recipient_name: '',
  phone: '',
  address_line1: '',
  address_line2: '',
  building: '',
  landmark: '',
  city: '',
  state: '',
  postal_code: '',
  delivery_instructions: '',
  is_default: false,
  latitude: null,
  longitude: null,
}

const PinPicker = lazy(() => import('../components/PinPicker'))

export default function Cart() {
  const [cart, setCart] = useState({ items: [], count: 0, subtotal: 0, total: 0 })
  const [addresses, setAddresses] = useState([])
  const [selectedAddress, setSelectedAddress] = useState('')
  const [address, setAddress] = useState(emptyAddress)
  const [showAddressForm, setShowAddressForm] = useState(false)
  const [loading, setLoading] = useState(true)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')
  const [preview, setPreview] = useState(null)
  const [placedOrder, setPlacedOrder] = useState(null)
  const [fieldErrors, setFieldErrors] = useState({})
  const [highValueConfirmed, setHighValueConfirmed] = useState(false)

  const [locationNote, setLocationNote] = useState('')

  const [editingId, setEditingId] = useState(null)
  const [savedPlace, setSavedPlace] = useState(null)
  const [delivery, setDelivery] = useState({ key: '', data: null })

  useEffect(() => {
    apiRequest('/api/me/location')
      .then((result) => setSavedPlace(result.location))
      .catch(() => {})
  }, [])

  // Can the cart's restaurants deliver to the selected address?
  const deliveryKey = selectedAddress && cart.items.length
    ? `${selectedAddress}:${cart.count}:${addresses.map((a) => `${a.id},${a.latitude},${a.longitude},${a.postal_code}`).join(';')}`
    : ''

  useEffect(() => {
    if (!deliveryKey) return undefined
    let cancelled = false
    apiRequest(`/api/delivery/availability?address_id=${selectedAddress}`)
      .then((data) => !cancelled && setDelivery({ key: deliveryKey, data }))
      .catch(() => !cancelled && setDelivery({ key: deliveryKey, data: null }))
    return () => {
      cancelled = true
    }
  }, [deliveryKey, selectedAddress])

  function editAddress(item) {
    setAddress(Object.fromEntries(Object.keys(emptyAddress).map((key) => [key, item[key] ?? emptyAddress[key]])))
    setEditingId(item.id)
    setFieldErrors({})
    setLocationNote('')
    setShowAddressForm(true)
  }

  function fillFromPlace(found) {
    setAddress((previous) => ({
      ...previous,
      latitude: found.latitude,
      longitude: found.longitude,
      address_line2: found.locality || previous.address_line2,
      city: found.city || previous.city,
      state: found.state || previous.state,
      postal_code: found.postal_code || previous.postal_code,
    }))
    setLocationNote('Check the details and the pin, then add your house or flat number.')
  }

  async function makeDefault(addressId) {
    setError('')
    try {
      await apiRequest(`/api/addresses/${addressId}/default`, { method: 'POST' })
      setAddresses(await apiRequest('/api/addresses'))
    } catch (err) {
      setError(err.message || 'Unable to set the default address.')
    }
  }

  async function refresh() {
    setLoading(true)
    setError('')
    try {
      const [cartData, addressData] = await Promise.all([
        apiRequest('/api/cart'),
        apiRequest('/api/addresses'),
      ])
      setCart(cartData)
      setAddresses(addressData)
      if (!selectedAddress) {
        const defaultAddress = addressData.find((item) => item.is_default) || addressData[0]
        if (defaultAddress) setSelectedAddress(String(defaultAddress.id))
      }
      window.dispatchEvent(new CustomEvent('twiggy:cart-updated'))
    } catch (err) {
      setError(err.message || 'Unable to load your cart.')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { refresh() }, [])

  async function updateQuantity(dishId, quantity) {
    if (quantity < 1 || busy) return
    setBusy(true)
    setError('')
    try {
      await apiRequest(`/api/cart/items/${dishId}/quantity/${quantity}`, { method: 'PUT' })
      await refresh()
    } catch (err) {
      setError(err.message || 'Unable to update quantity.')
    } finally {
      setBusy(false)
    }
  }

  async function removeItem(dishId) {
    if (busy) return
    setBusy(true)
    setError('')
    try {
      await apiRequest(`/api/cart/items/${dishId}`, { method: 'DELETE' })
      await refresh()
    } catch (err) {
      setError(err.message || 'Unable to remove item.')
    } finally {
      setBusy(false)
    }
  }

  async function saveAddress(event) {
    event.preventDefault()
    const errors = {}
    if (!address.recipient_name.trim()) errors.recipient_name = 'Full name is required.'
    if (!/^[6-9]\d{9}$/.test(address.phone.replace(/\D/g, ''))) errors.phone = 'Please enter a valid 10-digit mobile number.'
    if (!address.address_line1.trim()) errors.address_line1 = 'House/Flat number is required.'
    if (!address.address_line2.trim()) errors.address_line2 = 'Street and area are required.'
    if (!address.city.trim()) errors.city = 'City is required.'
    if (!address.state.trim()) errors.state = 'State is required.'
    if (!/^\d{6}$/.test(address.postal_code)) errors.postal_code = 'Please enter a valid 6-digit PIN code.'
    setFieldErrors(errors)
    if (Object.keys(errors).length) {
      setError('Invalid delivery address. Please check your details.')
      return
    }
    setBusy(true)
    setError('')
    try {
      const created = await apiRequest(editingId ? `/api/addresses/${editingId}` : '/api/addresses', {
        method: editingId ? 'PUT' : 'POST',
        body: JSON.stringify(address),
      })
      setAddresses((previous) => [created, ...previous.filter((item) => item.id !== created.id)])
      setEditingId(null)
      setPreview(null)
      setSelectedAddress(String(created.id))
      setAddress(emptyAddress)
      setFieldErrors({})
      setShowAddressForm(false)
      setMessage('Address saved.')
    } catch (err) {
      setError(err.message || 'Unable to save address.')
    } finally {
      setBusy(false)
    }
  }

  async function deleteAddress(addressId) {
    if (busy) return
    setBusy(true)
    try {
      await apiRequest(`/api/addresses/${addressId}`, { method: 'DELETE' })
      await refresh()
      setSelectedAddress('')
    } catch (err) {
      setError(err.message || 'Unable to delete address.')
    } finally {
      setBusy(false)
    }
  }

  async function previewOrder() {
    if (!selectedAddress) {
      setError('Please select a delivery address.')
      return
    }
    setBusy(true)
    setError('')
    setMessage('')
    const timeout = new Promise((_, reject) =>
      window.setTimeout(() => reject(new Error('Preview timed out. Please try again.')), 15000)
    )
    try {
      const previewData = await Promise.race([
        apiRequest('/api/orders/preview', {
          method: 'POST',
          body: JSON.stringify({ address_id: Number(selectedAddress) }),
        }),
        timeout,
      ])
      setPreview(previewData)
      setMessage(previewData.message || 'Order preview ready.')
    } catch (err) {
      setPreview(null)
      setError(err.message || 'Unable to preview order.')
    } finally {
      setBusy(false)
    }
  }

  async function placeOrder() {
    if (!preview?.confirmation_id) {
      setError('Please preview the order before placing it.')
      return
    }
    if (preview.requires_additional_confirmation && !highValueConfirmed) {
      setError('Please confirm the higher-value order before placing it.')
      return
    }
    if (busy) return
    setBusy(true)
    setError('')
    try {
      const placed = await apiRequest('/api/orders/place', {
        method: 'POST',
        body: JSON.stringify({
          confirmation_id: preview.confirmation_id,
          confirmed_high_value: preview.requires_additional_confirmation
            ? highValueConfirmed
            : false,
        }),
      })
      setPlacedOrder(placed)
      setPreview(null)
      await refresh()
    } catch (err) {
      setError(err.message || 'Unable to place order.')
    } finally {
      setBusy(false)
    }
  }

  async function cancelPlacedOrder() {
    if (!placedOrder?.confirmation_id || busy) return
    setBusy(true)
    setError('')
    try {
      await apiRequest(`/api/orders/${placedOrder.confirmation_id}/cancel`, {
        method: 'POST',
        body: JSON.stringify({ reason: 'Customer cancelled from order confirmation' }),
      })
      setPlacedOrder((previous) => ({ ...previous, status: 'CANCELLED' }))
      setMessage('Order cancelled successfully.')
    } catch (err) {
      setError(err.message || 'Unable to cancel order.')
    } finally {
      setBusy(false)
    }
  }

  function setAddressField(field, value) {
    setAddress((previous) => ({ ...previous, [field]: value }))
  }

  return (
    <div className="py-10">
      <h1 className="text-3xl font-black">Your Cart</h1>
      {loading && <p className="mt-6 rounded-xl bg-white p-6">Loading cart...</p>}
      {error && <p className="mt-5 rounded-xl bg-red-50 p-4 text-red-700">{error}</p>}
      {message && <p className="mt-5 rounded-xl bg-green-50 p-4 text-green-700">{message}</p>}

      {!loading && cart.items.length === 0 && (
        <div className="mt-6 rounded-2xl bg-white p-10 text-center text-stone-600"><Doodle name="biryani" className="mx-auto mb-3 w-24" />Your cart is empty. Add a dish from any restaurant menu.</div>
      )}

      {!loading && cart.items.length > 0 && (
        <div className="mt-6 grid gap-6 lg:grid-cols-[1fr_380px]">
          <div className="space-y-4">
            {cart.items.map((item) => (
              <article key={item.dish_id} className="card flex gap-4 rounded-2xl bg-white p-4">
                {item.image_url && <img src={item.image_url} alt="" className="h-24 w-24 rounded-xl object-cover" />}
                <div className="flex-1">
                  <h2 className="font-bold">{item.name}</h2>
                  <p className="text-sm text-stone-500">{item.restaurant_name}</p>
                  <p className="mt-1 font-semibold">₹{item.price} each</p>
                  <div className="mt-3 flex items-center gap-3">
                    <button disabled={busy || item.quantity <= 1} onClick={() => updateQuantity(item.dish_id, item.quantity - 1)} className="h-8 w-8 rounded-lg border disabled:opacity-40">-</button>
                    <span className="font-bold">{item.quantity}</span>
                    <button disabled={busy} onClick={() => updateQuantity(item.dish_id, item.quantity + 1)} className="h-8 w-8 rounded-lg border">+</button>
                    <button disabled={busy} onClick={() => removeItem(item.dish_id)} className="ml-3 text-sm font-semibold text-red-600">Remove</button>
                  </div>
                </div>
                <div className="font-black text-orange-600">₹{item.subtotal}</div>
              </article>
            ))}
          </div>

          <aside className="card h-fit rounded-2xl bg-white p-5">
            <h2 className="text-xl font-black">Checkout</h2>
            <div className="mt-4 space-y-2 text-sm">
              <div className="flex justify-between"><span>Items</span><b>{cart.count}</b></div>
              <div className="flex justify-between"><span>Subtotal</span><b>₹{cart.subtotal}</b></div>
              <div className="flex justify-between border-t pt-3 text-lg"><span>Food total</span><b>₹{cart.total}</b></div>
              <p className="text-xs text-stone-500">Delivery fee and 5% GST are added in the preview.</p>
            </div>

            <h3 className="mt-6 font-bold">Delivery address</h3>
            <div className="mt-2 space-y-2">
              {addresses.map((item) => (
                <label key={item.id} className="flex gap-2 rounded-xl border p-3 text-sm">
                  <input type="radio" checked={selectedAddress === String(item.id)} onChange={() => setSelectedAddress(String(item.id))} />
                  <span className="flex-1">
                    <b>{item.label}</b> · {item.recipient_name}<br />
                    {[item.address_line1, item.building, item.city].filter(Boolean).join(', ')} {item.postal_code}
                    <br />
                    {item.is_default
                      ? <span className="text-xs text-stone-500">Default</span>
                      : <button type="button" onClick={() => makeDefault(item.id)} className="text-xs font-bold text-orange-700 underline">Set as default</button>}
                  </span>
                  <button type="button" onClick={() => editAddress(item)} className="font-bold text-orange-700">Edit</button>
                  <button type="button" aria-label="Delete address" onClick={() => deleteAddress(item.id)} className="text-red-600">×</button>
                </label>
              ))}
            </div>
            <button
              onClick={() => {
                setShowAddressForm((value) => !value || editingId !== null)
                setEditingId(null)
                setAddress(emptyAddress)
              }}
              className="mt-3 text-sm font-bold text-orange-600"
            >
              + Add address
            </button>

            {deliveryKey && delivery.key === deliveryKey && delivery.data && (
              <ul className="mt-3 space-y-1 text-sm" role="status">
                {delivery.data.restaurants.map((item) => (
                  <li key={item.restaurant} className={item.available ? 'text-green-700' : 'text-red-700'}>
                    <b>{item.restaurant}:</b> {item.available
                      ? `delivers in about ${item.eta_minutes} min${item.distance_km !== null ? ` (${item.distance_km} km)` : ''}`
                      : item.detail}
                  </li>
                ))}
              </ul>
            )}

            {showAddressForm && (
              <form onSubmit={saveAddress} className="mt-4 space-y-2">
                <LocationPicker onChoose={fillFromPlace} />
                {locationNote && <p className="text-xs text-stone-600" role="status">{locationNote}</p>}
                <select aria-label="Address type" value={address.label} onChange={(event) => setAddressField('label', event.target.value)} className="w-full rounded-lg border border-stone-300 p-2 text-sm">
                  {['Home', 'Work', 'Other'].map((label) => <option key={label}>{label}</option>)}
                </select>
                {[
                  ['recipient_name', 'Full name'], ['phone', 'Phone'],
                  ['address_line1', 'House / flat'], ['building', 'Building (optional)'], ['address_line2', 'Street / locality'], ['landmark', 'Landmark'],
                  ['city', 'City'], ['state', 'State'], ['postal_code', 'PIN code'],
                ].map(([field, label]) => (
                  <div key={field}>
                    <input
                      required={!['landmark', 'building'].includes(field)}
                      value={address[field]}
                      onChange={(event) => {
                        const value = field === 'phone'
                          ? event.target.value.replace(/\D/g, '').slice(0, 10)
                          : field === 'postal_code'
                            ? event.target.value.replace(/\D/g, '').slice(0, 6)
                            : event.target.value
                        setAddressField(field, value)
                      }}
                      placeholder={label}
                      inputMode={['phone', 'postal_code'].includes(field) ? 'numeric' : 'text'}
                      pattern={field === 'phone' ? '[6-9][0-9]{9}' : field === 'postal_code' ? '[0-9]{6}' : undefined}
                      maxLength={field === 'phone' ? 10 : field === 'postal_code' ? 6 : undefined}
                      className={`w-full rounded-lg border p-2 text-sm ${fieldErrors[field] ? 'border-red-600 bg-red-50' : 'border-stone-300'}`}
                    />
                    {fieldErrors[field] && (
                      <p className="mt-1 text-xs font-semibold text-red-600">⚠ {fieldErrors[field]}</p>
                    )}
                  </div>
                ))}
                <textarea
                  value={address.delivery_instructions}
                  onChange={(event) => setAddressField('delivery_instructions', event.target.value)}
                  placeholder="Delivery instructions (optional)"
                  aria-label="Delivery instructions"
                  maxLength={500}
                  className="w-full rounded-lg border border-stone-300 p-2 text-sm"
                />
                <label className="flex items-center gap-2 text-sm">
                  <input type="checkbox" checked={address.is_default} onChange={(event) => setAddressField('is_default', event.target.checked)} />
                  Make this my default address
                </label>
                <p className="text-xs font-semibold text-stone-600">Tap the map to set the delivery point.</p>
                <Suspense fallback={<p className="text-sm">Loading map...</p>}>
                  <PinPicker
                    pin={address.latitude !== null ? address : null}
                    fallback={savedPlace}
                    onChange={(pin) => setAddress((previous) => ({ ...previous, ...pin }))}
                  />
                </Suspense>
                <button disabled={busy} className="w-full rounded-lg bg-orange-600 py-2 font-bold text-white">{editingId ? 'Update address' : 'Save address'}</button>
              </form>
            )}

            <button disabled={busy} onClick={previewOrder} className="mt-5 w-full rounded-xl bg-orange-600 py-3 font-bold text-white disabled:bg-stone-400">
              {busy ? 'Processing...' : 'Preview Order'}
            </button>

            {preview && (
              <div className="mt-5 rounded-xl border border-orange-200 bg-orange-50 p-4">
                <h3 className="font-bold">Order Preview</h3>
                {(preview.items || []).map((item) => (
                  <div key={item.dish_id} className="mt-2 flex justify-between text-sm">
                    <span>{item.quantity}× {item.dish_name}</span>
                    <b>₹{item.price * item.quantity}</b>
                  </div>
                ))}
                <div className="mt-3 space-y-1 border-t pt-3 text-sm">
                  <div className="flex justify-between"><span>Subtotal</span><b>₹{preview.subtotal ?? preview.total}</b></div>
                  <div className="flex justify-between"><span>Delivery charge</span><b>₹{preview.delivery_charge ?? 0}</b></div>
                  <div className="flex justify-between"><span>GST</span><b>₹{preview.taxes_or_fees ?? 0}</b></div>
                  <div className="flex justify-between text-lg"><span>Payable</span><b>₹{preview.payable_total ?? preview.total}</b></div>
                </div>
                {preview.requires_additional_confirmation && (
                  <label className="mt-4 flex items-start gap-2 rounded-lg border border-amber-300 bg-amber-50 p-3 text-sm">
                    <input
                      type="checkbox"
                      checked={highValueConfirmed}
                      onChange={(event) => setHighValueConfirmed(event.target.checked)}
                      className="mt-1"
                    />
                    <span>{preview.additional_confirmation_message}</span>
                  </label>
                )}
                <button disabled={busy} onClick={placeOrder} className="mt-4 w-full rounded-xl bg-green-700 py-3 font-bold text-white disabled:bg-stone-400">
                  {busy ? 'Placing...' : 'Place Order'}
                </button>
                <button
                  type="button"
                  disabled={busy}
                  onClick={() => {
                    setPreview(null)
                    setHighValueConfirmed(false)
                    setMessage('Order preview cancelled. Review or change your cart/address and preview again.')
                  }}
                  className="mt-2 w-full rounded-xl border border-red-300 py-3 font-bold text-red-700"
                >
                  Cancel Preview
                </button>
              </div>
            )}
          </aside>
        </div>
      )}

      {placedOrder && (
        <div className="fixed inset-0 z-[120] flex items-center justify-center bg-black/60 p-4">
          <div className="w-full max-w-lg rounded-3xl bg-white p-8 text-center shadow-2xl">
            <div className="text-5xl">🎉</div>
            <h2 className="mt-4 text-2xl font-black text-green-700">Congratulations! Your order has been placed!</h2>
            <p className="mt-3 text-sm text-stone-600">Confirmation: <b>{placedOrder.confirmation_id}</b></p>
            <p className="mt-2 text-lg font-bold">₹{placedOrder.total}</p>
            <p className="mt-2 text-sm">Status: <b>{placedOrder.status}</b></p>
            {(placedOrder.items || []).length > 0 && (
              <div className="mt-4 text-left text-sm">
                {(placedOrder.items || []).map((item) => (
                  <div key={`${item.dish_name}-${item.quantity}`} className="flex justify-between">
                    <span>{item.quantity}× {item.dish_name}</span>
                    <b>₹{item.price * item.quantity}</b>
                  </div>
                ))}
              </div>
            )}
            {placedOrder.delivery_address && (
              <p className="mt-4 text-sm text-stone-600">
                Deliver to: {placedOrder.delivery_address.address_line1}, {placedOrder.delivery_address.address_line2}, {placedOrder.delivery_address.city} {placedOrder.delivery_address.postal_code}
              </p>
            )}
            <div className="mt-6 flex flex-wrap justify-center gap-3">
              <a href="/account" className="rounded-xl border px-4 py-2 font-bold">View My Orders</a>
              <a href={`/track/${placedOrder.confirmation_id}`} className="rounded-xl border px-4 py-2 font-bold">Track Order</a>
              <a href="/restaurants" className="rounded-xl bg-orange-600 px-4 py-2 font-bold text-white">Continue Shopping</a>
              {placedOrder.status !== 'CANCELLED' && (
                <button
                  type="button"
                  disabled={busy}
                  onClick={cancelPlacedOrder}
                  className="rounded-xl border border-red-300 px-4 py-2 font-bold text-red-700"
                >
                  Cancel Entire Order
                </button>
              )}
            </div>
            {placedOrder.status === 'CANCELLED' && (
              <p className="mt-4 font-bold text-red-700">This order has been cancelled.</p>
            )}
          </div>
        </div>
      )}
    </div>
  )
}
