import { useCallback, useEffect, useState } from 'react'
import { apiRequest } from '../api'

const STORE = 'twiggy_staff_key'

function OrderCard({ order, onAdvance }) {
  const [name, setName] = useState('')
  const [phone, setPhone] = useState('')
  const assigning = order.next_status === 'PARTNER_ASSIGNED'
  const address = order.delivery_address || {}

  function submit(event) {
    event.preventDefault()
    onAdvance(order, assigning ? { partner_name: name, partner_phone: phone } : {})
  }

  return (
    <li className="card rounded-2xl bg-white p-5">
      <p className="font-black">{order.restaurants.join(', ')}</p>
      <p className="break-all text-xs text-stone-500">{order.confirmation_id}</p>
      <p className="mt-2 text-sm">{order.items.map((item) => `${item.quantity}× ${item.name}`).join(', ')}</p>
      <p className="text-sm">
        {address.recipient_name}, {address.phone}<br />
        {address.address_line1}, {address.address_line2}, {address.city} {address.postal_code}
      </p>
      <p className="mt-2 font-bold text-orange-700">{order.status.replaceAll('_', ' ')}</p>
      <form onSubmit={submit} className="mt-3 flex flex-wrap gap-2">
        {assigning && (
          <>
            <input required aria-label="Partner name" placeholder="Partner name" value={name} onChange={(e) => setName(e.target.value)} className="rounded-lg border p-2" />
            <input required aria-label="Partner mobile" placeholder="10-digit mobile" pattern="[6-9][0-9]{9}" value={phone} onChange={(e) => setPhone(e.target.value)} className="rounded-lg border p-2" />
          </>
        )}
        <button className="rounded-lg bg-orange-600 px-4 py-2 font-bold text-white">Mark as {order.next_label}</button>
      </form>
    </li>
  )
}

export default function Staff() {
  const [key, setKey] = useState(() => sessionStorage.getItem(STORE) || '')
  const [entry, setEntry] = useState('')
  const [orders, setOrders] = useState([])
  const [error, setError] = useState('')

  const load = useCallback(async () => {
    try {
      const result = await apiRequest('/api/staff/orders', { headers: { 'X-Staff-Key': key } })
      setOrders(result.orders)
      setError('')
    } catch (err) {
      setError(err.message)
    }
  }, [key])

  useEffect(() => {
    if (!key) return undefined
    const first = window.setTimeout(load, 0)
    const timer = window.setInterval(load, 10000)
    return () => {
      window.clearTimeout(first)
      window.clearInterval(timer)
    }
  }, [key, load])

  async function advance(order, extra) {
    try {
      await apiRequest(`/api/staff/orders/${order.confirmation_id}/status`, {
        method: 'POST',
        headers: { 'X-Staff-Key': key },
        body: JSON.stringify({ status: order.next_status, ...extra }),
      })
      await load()
    } catch (err) {
      setError(err.message)
    }
  }

  function signIn(event) {
    event.preventDefault()
    sessionStorage.setItem(STORE, entry)
    setKey(entry)
    setEntry('')
  }

  function signOut() {
    sessionStorage.removeItem(STORE)
    setKey('')
    setOrders([])
    setError('')
  }

  return (
    <div className="mx-auto max-w-3xl py-10">
      <h1 className="text-3xl font-black">Restaurant staff</h1>
      {error && <p className="mt-4 rounded-xl bg-red-50 p-4 text-red-700">{error}</p>}
      {!key ? (
        <form onSubmit={signIn} className="card mt-6 flex flex-wrap gap-3 rounded-2xl bg-white p-6">
          <input type="password" required aria-label="Staff key" placeholder="Staff key" value={entry} onChange={(e) => setEntry(e.target.value)} className="flex-1 rounded-lg border p-3" />
          <button className="rounded-lg bg-orange-600 px-5 py-3 font-bold text-white">Sign in</button>
        </form>
      ) : (
        <>
          <button type="button" onClick={signOut} className="mt-4 font-bold text-orange-700 underline">Sign out</button>
          {orders.length === 0 && !error && <p className="mt-4 rounded-xl bg-white p-6">No active orders.</p>}
          <ul className="mt-4 space-y-4">
            {orders.map((order) => (
              <OrderCard key={`${order.confirmation_id}-${order.status}`} order={order} onAdvance={advance} />
            ))}
          </ul>
        </>
      )}
    </div>
  )
}
