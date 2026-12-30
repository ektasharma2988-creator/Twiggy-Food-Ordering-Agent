import { lazy, Suspense, useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { apiRequest } from '../api'

const OrderMap = lazy(() => import('../components/OrderMap'))
const POLL_MS = 5000

const time = (value) =>
  new Date(value).toLocaleTimeString('en-IN', { hour: '2-digit', minute: '2-digit' })

export default function Track() {
  const { id } = useParams()
  const [order, setOrder] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    let cancelled = false
    let timer
    async function poll() {
      let done = false
      try {
        const result = await apiRequest(`/api/orders/${id}/tracking`)
        if (cancelled) return
        setOrder(result)
        setError('')
        done = ['DELIVERED', 'CANCELLED'].includes(result.status)
      } catch (err) {
        if (cancelled) return
        setError(err.message || 'Unable to track this order.')
      }
      if (!done) timer = window.setTimeout(poll, POLL_MS)
    }
    poll()
    return () => {
      cancelled = true
      window.clearTimeout(timer)
    }
  }, [id])

  async function cancel() {
    try {
      await apiRequest(`/api/orders/${id}/cancel`, {
        method: 'POST',
        body: JSON.stringify({ reason: 'Customer cancelled from tracking page' }),
      })
      setOrder((current) => ({ ...current, status: 'CANCELLED' }))
    } catch (err) {
      setError(err.message)
    }
  }

  const current = order?.steps.find((step) => step.status === order.status)
  const reached = order ? order.steps.indexOf(current) : -1

  return (
    <div className="mx-auto max-w-3xl py-10">
      <h1 className="text-3xl font-black">Track your order</h1>
      {error && <p className="mt-4 rounded-xl bg-red-50 p-4 text-red-700">{error}</p>}
      {!order && !error && <p className="mt-4 rounded-xl bg-white p-6">Loading order...</p>}

      {order && (
        <>
          <section className="card mt-6 rounded-2xl bg-white p-6">
            <p className="break-all text-sm text-stone-500">Order ID: {order.confirmation_id}</p>
            <p className="mt-2 text-2xl font-black text-orange-600" role="status">{current?.label}</p>
            {order.estimated_delivery_at && (
              <p className="mt-1 font-semibold">Estimated delivery around {time(order.estimated_delivery_at)}</p>
            )}
            <ol className="mt-5 space-y-3">
              {order.steps.map((step, index) => (
                <li key={step.status} className={`flex items-center gap-3 ${index <= reached ? 'font-bold' : 'text-stone-400'}`}>
                  <span className={`h-4 w-4 shrink-0 rounded-full border-2 ${index <= reached ? 'border-orange-600 bg-orange-600' : 'border-stone-300'}`} />
                  <span className="flex-1">{step.label}</span>
                  {step.at && <time className="text-sm text-stone-500">{time(step.at)}</time>}
                </li>
              ))}
            </ol>
            {['PLACED', 'ACCEPTED', 'PREPARING'].includes(order.status) && (
              <button type="button" onClick={cancel} className="mt-5 rounded-xl border border-red-300 px-4 py-2 font-bold text-red-700">
                Cancel order
              </button>
            )}
          </section>

          {order.partner && (
            <section className="card mt-6 rounded-2xl bg-white p-6">
              <h2 className="text-xl font-black">Delivery partner</h2>
              <p className="mt-2 font-bold">{order.partner.name}</p>
              <a href={`tel:${order.partner.phone}`} className="text-orange-700 underline">{order.partner.phone}</a>
            </section>
          )}

          <section className="card mt-6 rounded-2xl bg-white p-6">
            <Suspense fallback={<p>Loading map...</p>}>
              <OrderMap restaurants={order.restaurants} destination={order.destination} />
            </Suspense>
            <p className="mt-2 text-xs text-stone-500">
              Live delivery partner location is not available. The status above updates when the restaurant changes it.
              {order.restaurants.some((r) => r.demo) && ' The restaurant shown is a made-up demo.'}
            </p>
          </section>
        </>
      )}

      <Link to="/restaurants" className="mt-6 inline-block font-bold text-orange-700 underline">Back to restaurants</Link>
    </div>
  )
}
