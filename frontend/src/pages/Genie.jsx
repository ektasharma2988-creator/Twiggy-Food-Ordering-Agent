
import { useEffect, useRef, useState } from 'react'
import { apiRequest } from '../api'
import Doodle from '../components/Doodle'

function Genie({
  city,
  addressId,
  setAddressId,
  messages,
  message,
  setMessage,
  onSend,
  loading,
  error,
}) {
  const [listening, setListening] = useState(false)
  const [voiceError, setVoiceError] = useState('')
  const [voiceStatus, setVoiceStatus] = useState('')
  const recorderRef = useRef(null)
  const streamRef = useRef(null)
  const chunksRef = useRef([])
  const [addresses, setAddresses] = useState([])

  useEffect(() => {
    apiRequest('/api/addresses')
      .then((list) => setAddresses(list.filter((item) => item.latitude !== null)))
      .catch(() => {})
  }, [])

  async function uploadRecording(blob) {
    if (!blob.size) {
      setVoiceError('No audio was captured. Check the microphone and try again.')
      return
    }

    setVoiceStatus('Transcribing recorded speech...')
    const formData = new FormData()
    formData.append('audio', blob, 'genie-voice.webm')

    const token = localStorage.getItem('twiggy_token')
    try {
      const apiBase =
        import.meta.env.VITE_API_BASE_URL || 'http://localhost:8012'
      const response = await fetch(`${apiBase}/genie/stt`, {
        method: 'POST',
        headers: token ? { Authorization: `Bearer ${token}` } : {},
        body: formData,
      })
      const data = await response.json().catch(() => ({}))

      if (!response.ok) {
        throw new Error(data.detail || 'Speech-to-text failed.')
      }

      const transcript = (data.transcript || '').trim()
      if (!transcript) {
        setVoiceError('No speech was recognized. Speak for 2–3 seconds and try again.')
        return
      }
      setMessage(transcript)
      setVoiceStatus('Speech converted to text.')
    } catch (requestError) {
      setVoiceError(requestError.message || 'Unable to transcribe recorded speech.')
    }
  }

  async function toggleListening() {
    setVoiceError('')
    setVoiceStatus('')

    if (listening && recorderRef.current) {
      recorderRef.current.stop()
      return
    }

    if (!navigator.mediaDevices?.getUserMedia || !window.MediaRecorder) {
      setVoiceError('Audio recording is not supported in this browser.')
      return
    }

    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
      streamRef.current = stream
      chunksRef.current = []
      const mimeType = MediaRecorder.isTypeSupported('audio/webm;codecs=opus')
        ? 'audio/webm;codecs=opus'
        : 'audio/webm'
      const recorder = new MediaRecorder(stream, { mimeType })
      recorderRef.current = recorder

      recorder.ondataavailable = (event) => {
        if (event.data?.size) chunksRef.current.push(event.data)
      }
      recorder.onstop = async () => {
        setListening(false)
        streamRef.current?.getTracks().forEach((track) => track.stop())
        streamRef.current = null
        const blob = new Blob(chunksRef.current, { type: mimeType })
        chunksRef.current = []
        await uploadRecording(blob)
      }

      recorder.start()
      setListening(true)
      setVoiceStatus('Recording... speak now, then press Stop.')
    } catch (microphoneError) {
      setListening(false)
      setVoiceError(
        microphoneError.name === 'NotAllowedError'
          ? 'Microphone permission was denied. Allow it in browser site settings.'
          : `Unable to access microphone: ${microphoneError.message || microphoneError.name}`
      )
    }
  }

  return (
    <div className="mx-auto max-w-4xl py-10">
      <section className="card overflow-hidden rounded-3xl bg-white">

        <div className="border-b-2 border-[#2b1b3d] bg-[#ffb100] px-6 py-8 text-center">
          <Doodle name="noodles" accent="#fff" className="mx-auto w-24" />

          <h1 className="mt-4 text-3xl font-black">
            Meet Genie AI
          </h1>

          <p className="mt-3 font-bold">
            Your personal food ordering assistant
          </p>

          <p className="mt-2 text-sm">
            Tell me your cravings, food preferences or budget!
          </p>
        </div>

        <div className="flex min-h-[400px] max-h-[60vh] flex-col gap-4 overflow-y-auto bg-orange-50 p-5">
          {messages.map((item, index) => (
            <div
              key={index}
              className={`max-w-[85%] whitespace-pre-wrap rounded-2xl px-5 py-4 text-sm ${
                item.role === 'user'
                  ? 'self-end bg-orange-600 text-white'
                  : 'self-start border border-orange-100 bg-white text-stone-800'
              }`}
            >
              {item.text}
            </div>
          ))}

          {loading && (
            <div className="self-start rounded-2xl bg-white px-5 py-4 text-sm text-stone-500">
              Genie is thinking...
            </div>
          )}

          {error && (
            <p className="rounded-xl bg-red-100 p-4 text-sm text-red-700">
              {error}
            </p>
          )}
        </div>

        {addresses.length > 0 && (
          <label className="flex items-center gap-2 border-t border-stone-200 bg-white px-5 pt-3 text-sm font-semibold">
            Deliver to
            <select value={addressId} onChange={(event) => setAddressId(event.target.value)} className="min-w-0 flex-1 rounded-lg border p-2">
              <option value="">My saved location</option>
              {addresses.map((item) => (
                <option key={item.id} value={item.id}>{item.label}, {item.city}</option>
              ))}
            </select>
          </label>
        )}

        <form
          onSubmit={onSend}
          className="flex gap-3 border-t border-stone-200 bg-white p-5"
        >
          <input
            type="text"
            value={message}
            onChange={(event) => setMessage(event.target.value)}
            placeholder="e.g. Suggest vegetarian food under ₹300"
            className="min-w-0 flex-1 rounded-xl border border-stone-300 px-4 py-4 outline-none focus:border-orange-500"
          />

          <button
            type="button"
            onClick={toggleListening}
            className={`rounded-xl px-4 py-4 font-bold text-white ${listening ? 'bg-red-600' : 'bg-stone-700'}`}
            aria-label={listening ? 'Stop voice input' : 'Start voice input'}
          >
            {listening ? 'Stop' : '🎤'}
          </button>

          <button
            type="submit"
            disabled={loading || !message.trim()}
            className="rounded-xl bg-orange-600 px-6 py-4 font-bold text-white hover:bg-orange-700 disabled:cursor-not-allowed disabled:opacity-50"
          >
            Send
          </button>
        </form>

      </section>

      {voiceError && (
        <p className="mt-3 text-center text-sm text-red-600">{voiceError}</p>
      )}
      {voiceStatus && !voiceError && (
        <p className="mt-3 text-center text-sm text-stone-500">{voiceStatus}</p>
      )}

      <p className="mt-5 text-center text-sm text-stone-500">
        Genie searches around {addresses.find((a) => String(a.id) === addressId)?.city || city} unless you name another city.
      </p>
    </div>
  )
}

export default Genie
