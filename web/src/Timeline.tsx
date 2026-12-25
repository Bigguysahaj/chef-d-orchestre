import { useEffect, useMemo, useRef } from 'react'
import { nameOf } from './model.ts'
import type { Note } from './transcribe.ts'
import type { Clip } from './recording.ts'

type Props = {
  clip: Clip; notes: Note[]; index: number; time: number
  choose: (index: number) => void
}

export function Timeline({clip, notes, index, time, choose}: Props) {
  const viewport = useRef<HTMLDivElement>(null)
  const envelope = useMemo(() => {
    const samples = clip.samples
    const n = Math.ceil(clip.duration/6)
    return Array.from({length:n}, (_, i) => {
      let peak = 0
      for (let j = i*288; j < (i+1)*288 && j < samples.length; j++)
        peak = Math.max(peak, Math.abs(samples[j]))
      const height = Math.max(.5, Math.min(24, peak*42))
      return 'M' + i + ',' + (25-height) + 'v' + (height*2)
    }).join('')
  }, [clip])
  const low = Math.min(...notes.map(n => n.midi))
  const high = Math.max(...notes.map(n => n.midi))
  const focus = time >= 0 ? time : notes[index]?.start ?? 0
  useEffect(() => {
    const el = viewport.current!
    const x = el.scrollWidth * focus / clip.duration
    if (x < el.scrollLeft || x > el.scrollLeft + el.clientWidth - 35)
      el.scrollLeft = Math.max(0, x - el.clientWidth*.2)
  }, [focus, clip])

  const pct = (ms: number) => (ms / clip.duration * 100) + '%'
  return <div className="timeline" ref={viewport}>
    <div className="roll" style={{minWidth: clip.duration*.14}} role="group" aria-label="Choose a melody note">
      <svg className="w-full" height="50" viewBox={'0 0 '+Math.ceil(clip.duration/6)+' 50'}
        preserveAspectRatio="none" aria-label="Source waveform">
        <path stroke="currentColor" strokeWidth=".85" d={envelope}/>
      </svg>
      {Array.from({length:Math.ceil(clip.duration/1000)}, (_,i) =>
        <span key={i} style={{left:pct(i*1000)}}>{i}s</span>)}
      {notes.map((n,i) => <button key={i} onClick={() => choose(i)} aria-pressed={index === i}
        aria-label={'Note ' + (i+1) + ', ' + nameOf(n.midi) + ', ' + n.start + ' ms'}
        className={time >= n.start && time < n.end ? 'ringing' : ''}
        style={{left:pct(n.start), width:pct(n.end-n.start),
          top: high === low ? 115 : 83 + (high-n.midi)*72/(high-low)}}>
        {nameOf(n.midi)}
      </button>)}
      {time >= 0 && <i style={{left:pct(time)}} />}
    </div>
  </div>
}
