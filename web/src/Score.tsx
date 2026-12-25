import { useEffect, useState } from 'react'
import { nameOf, original, pair, type Phrase } from './model.ts'

type Props = { notes: Phrase; selected: number; beat: number; select: (index: number) => void }

function y(step: number, lower: boolean) {
  // A high D folds back into the bass register, exactly as in the generated map.
  return lower ? 68 + (step === 7 ? 0 : step) * 3.6 : 41 - step * 3.1
}

export function Score({ notes, selected, beat, select }: Props) {
  const [compact, setCompact] = useState(() => matchMedia('(max-width: 760px)').matches)
  useEffect(() => {
    const mq = matchMedia('(max-width: 760px)')
    const change = () => setCompact(mq.matches)
    mq.addEventListener('change', change)
    return () => mq.removeEventListener('change', change)
  }, [])
  const start = compact && (beat < 0 ? selected : beat) >= 8 ? 8 : 0
  const view = notes.slice(start, start + (compact ? 8 : 16))
  return <>
    {compact && <div className="halves flex justify-between items-center">
      <span>Bars {start ? '3–4' : '1–2'} of 4</span>
      <button onClick={() => select((start ? 0 : 8) + selected % 8)}>
        Show bars {start ? '1–2' : '3–4'}
      </button>
    </div>}
    <div className="chart" role="group" aria-label="Select a note to edit">
      <span className="track top-[3%]">Melody</span>
      <span className="track top-[51%]">Bass</span>
      <svg className="absolute inset-0 h-full w-full" viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">
        {[false, true].map(lower => <polyline key={String(lower)}
          points={view.map((step, i) => [(i + .5) * 100 / view.length, y(step, lower)].join(',')).join(' ')}
          className={lower ? 'bass' : undefined} vectorEffect="non-scaling-stroke" />)}
      </svg>
      {view.map((value, i) => {
        const index = i + start
        const { melody, bass } = pair(value)
        const edited = value !== original[index]
        return <button type="button" key={index} data-index={index}
          className={'column' + (beat === index ? ' sounding' : '')}
          aria-label={`Note ${index + 1}, ${nameOf(melody)} and bass ${nameOf(bass)}`}
          aria-description={edited ? 'Edited' : undefined}
          aria-pressed={selected === index} onClick={() => select(index)}>
          <span style={{ top: y(value, false) + '%' }}>{nameOf(melody)}</span>
          <span style={{ top: y(value, true) + '%' }}>{nameOf(bass)}</span>
          {edited && <i title="Edited note" />}
        </button>
      })}
    </div>
  </>
}
