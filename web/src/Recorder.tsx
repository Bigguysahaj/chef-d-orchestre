import { useEffect, useRef, useState } from 'react'

type Props = { onAudio: (data: Blob) => void; disabled: boolean; onStart: () => void }

export function Recorder({onAudio, disabled, onStart}: Props) {
  const [state, setState] = useState<'idle'|'waiting'|'active'|'stopping'>('idle')
  const [message, setMessage] = useState('')
  const session = useRef(0)
  const active = useRef<MediaRecorder | null>(null)
  const timer = useRef(0)
  const available = window.isSecureContext && !!navigator.mediaDevices?.getUserMedia && !!window.MediaRecorder

  function release() {
    clearTimeout(timer.current)
    const recorder = active.current
    if (recorder && recorder.state !== 'inactive') recorder.stop()
    recorder?.stream.getTracks().forEach(track => track.stop())
    active.current = null
  }

  function cancel() {
    session.current++
    release()
    setState('idle')
  }

  useEffect(() => {
    const hide = () => { if (document.hidden) cancel() }
    document.addEventListener('visibilitychange', hide)
    return () => {
      document.removeEventListener('visibilitychange', hide)
      session.current++
      release()
    }
  }, [])

  function finish() {
    setState('stopping')
    release()
  }

  async function start() {
    onStart()
    setMessage('')
    setState('waiting')
    const id = ++session.current
    let stream: MediaStream | undefined
    try {
      stream = await navigator.mediaDevices.getUserMedia({audio: {channelCount:1, echoCancellation:false}})
      if (session.current !== id) {
        stream.getTracks().forEach(track => track.stop())
        return
      }
      const recorder = active.current = new MediaRecorder(stream)
      const chunks: Blob[] = []
      recorder.ondataavailable = e => chunks.push(e.data)
      recorder.onerror = () => {
        if (id !== session.current) return
        cancel()
        setMessage('Recording interrupted. Try opening a WAV.')
      }
      recorder.onstop = () => {
        if (id !== session.current) return
        release()
        setState('idle')
        onAudio(new Blob(chunks, {type: recorder.mimeType}))
      }
      recorder.start()
      setState('active')
      timer.current = window.setTimeout(finish, 9000)
    } catch {
      stream?.getTracks().forEach(track => track.stop())
      if (id === session.current) {
        cancel()
        setMessage('Microphone unavailable. Check permission or open a WAV.')
      }
    }
  }

  return <>
    {state === 'idle' ? <button disabled={!available || disabled} onClick={start}>Record hum</button> :
      <button onClick={state === 'active' ? finish : cancel}>
        {state === 'active' ? 'Stop recording' : 'Cancel'}
      </button>}
    <p role="status" className="w-full text-sm">{!available ?
      'Recording requires HTTPS or localhost and microphone support. You can still open a WAV.' :
      state === 'active' ? 'Recording… Stops after 9 seconds. Stay in this tab.' :
      state === 'waiting' ? 'Waiting for microphone permission…' : message}</p>
  </>
}
