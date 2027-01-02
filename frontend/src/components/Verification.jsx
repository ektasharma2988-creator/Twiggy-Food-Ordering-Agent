import { useEffect, useState } from 'react'
import { apiRequest } from '../api'

// Verify the account's email, or a mobile number, with a one-time code.
function Verification() {
  const [status, setStatus] = useState(null)
  const [channel, setChannel] = useState('')
  const [phone, setPhone] = useState('')
  const [code, setCode] = useState('')
  const [sent, setSent] = useState(false)
  const [note, setNote] = useState('')
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    apiRequest('/api/auth/verification').then(setStatus).catch(() => {})
  }, [])

  if (!status) return null
  const chosen = channel || status.channels[0] || ''

  async function run(action) {
    setBusy(true)
    setNote('')
    try {
      await action()
    } catch (error) {
      setNote(error.message)
    } finally {
      setBusy(false)
    }
  }

  const send = (event) => {
    event.preventDefault()
    run(async () => {
      const body = { channel: chosen, ...(chosen === 'phone' && phone ? { phone } : {}) }
      const result = await apiRequest('/api/auth/verification/send', { method: 'POST', body: JSON.stringify(body) })
      setSent(true)
      setNote(result.message)
    })
  }

  const confirm = (event) => {
    event.preventDefault()
    run(async () => {
      setStatus(await apiRequest('/api/auth/verification/confirm', { method: 'POST', body: JSON.stringify({ code }) }))
      setSent(false)
      setCode('')
      setNote('Verified.')
    })
  }

  return (
    <div className="rounded-xl bg-orange-50 p-5">
      <p className="text-sm font-semibold text-stone-500">Verification</p>
      <p className="mt-1">Email: <b>{status.email_verified ? 'verified' : 'not verified'}</b></p>
      <p>Phone: <b>{status.phone_verified ? `${status.phone} verified` : 'not verified'}</b></p>
      {status.required && <p className="mt-2 text-sm font-bold text-red-700">Verify one of these before ordering.</p>}

      {status.channels.length === 0 ? (
        <p className="mt-2 text-sm text-stone-500">Verification codes are not available yet.</p>
      ) : (
        <>
          <form onSubmit={send} className="mt-3 space-y-2">
            <div className="flex gap-4 text-sm">
              {status.channels.map((item) => (
                <label key={item} className="flex items-center gap-1">
                  <input type="radio" name="channel" checked={chosen === item} onChange={() => { setChannel(item); setSent(false) }} />
                  {item === 'email' ? 'Email code' : 'Phone OTP'}
                </label>
              ))}
            </div>
            {chosen === 'phone' && (
              <input
                value={phone}
                onChange={(event) => setPhone(event.target.value.replace(/\D/g, '').slice(0, 10))}
                placeholder={status.phone || '10-digit mobile number'}
                aria-label="Mobile number"
                inputMode="numeric"
                className="w-full rounded-lg border p-2"
              />
            )}
            <button disabled={busy} className="rounded-full bg-orange-600 px-4 py-2 font-bold text-white disabled:opacity-50">Send code</button>
          </form>
          {sent && (
            <form onSubmit={confirm} className="mt-3 flex gap-2">
              <input
                value={code}
                onChange={(event) => setCode(event.target.value.replace(/\D/g, '').slice(0, 6))}
                placeholder="6-digit code"
                aria-label="Verification code"
                inputMode="numeric"
                autoComplete="one-time-code"
                className="min-w-0 flex-1 rounded-lg border p-2"
              />
              <button disabled={busy || code.length !== 6} className="rounded-full bg-green-700 px-4 py-2 font-bold text-white disabled:opacity-50">Verify</button>
            </form>
          )}
        </>
      )}
      {note && <p className="mt-2 text-sm" role="status">{note}</p>}
    </div>
  )
}

export default Verification
