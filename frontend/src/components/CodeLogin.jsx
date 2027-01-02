import { useEffect, useState } from 'react'
import { apiRequest, saveSession } from '../api'

// Log in with a one-time code sent to a verified email or phone.
function CodeLogin({ onSuccess }) {
  const [channels, setChannels] = useState([])
  const [open, setOpen] = useState(false)
  const [identifier, setIdentifier] = useState('')
  const [code, setCode] = useState('')
  const [sent, setSent] = useState(false)
  const [note, setNote] = useState('')
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    apiRequest('/api/auth/code-channels').then((result) => setChannels(result.channels)).catch(() => {})
  }, [])

  if (!channels.length) return null

  async function submit(event) {
    event.preventDefault()
    setBusy(true)
    setNote('')
    try {
      if (!sent) {
        const result = await apiRequest('/api/auth/code/send', { method: 'POST', body: JSON.stringify({ identifier }) })
        setSent(true)
        setNote(result.message)
        return
      }
      const result = await apiRequest('/api/auth/code/login', { method: 'POST', body: JSON.stringify({ identifier, code }) })
      saveSession(result)
      await onSuccess(result.user)
    } catch (error) {
      setNote(error.message)
    } finally {
      setBusy(false)
    }
  }

  const label = channels.map((item) => (item === 'email' ? 'email' : 'phone')).join(' or ')

  return (
    <div className="mt-5 border-t pt-4">
      <button type="button" onClick={() => setOpen((value) => !value)} className="text-sm font-bold text-orange-700 underline">
        Log in with a code instead
      </button>
      {open && (
        <form onSubmit={submit} className="mt-3 space-y-2">
          <input
            required
            value={identifier}
            onChange={(event) => { setIdentifier(event.target.value.trim()); setSent(false) }}
            placeholder={`Verified ${label}`}
            aria-label={`Verified ${label}`}
            className="w-full rounded-xl border p-3"
          />
          {sent && (
            <input
              required
              value={code}
              onChange={(event) => setCode(event.target.value.replace(/\D/g, '').slice(0, 6))}
              placeholder="6-digit code"
              aria-label="Login code"
              inputMode="numeric"
              autoComplete="one-time-code"
              className="w-full rounded-xl border p-3"
            />
          )}
          <button disabled={busy} className="w-full rounded-xl border-2 border-[#2b1b3d] py-3 font-bold disabled:opacity-50">
            {sent ? 'Log in' : 'Send code'}
          </button>
          {note && <p className="text-sm" role="status">{note}</p>}
        </form>
      )}
    </div>
  )
}

export default CodeLogin
