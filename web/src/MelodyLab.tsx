import { useEffect, useRef, useState } from 'react'
import { nameOf } from './model.ts'
import { Transport } from './transport.ts'
import { transcribe, type Note } from './transcribe.ts'
import { decode, midiFile, minimum, project, readNotes, synth, type Clip } from './recording.ts'
import { excerpt } from './excerpt.ts'
import { hum } from './examples.ts'
import { wav } from './audio.ts'
import { Recorder } from './Recorder'
import { Timeline } from './Timeline'

type Take = 'Source' | 'Rebuild' | 'First pass' | 'Note'
type Session = { source: Clip; first: Note[]; notes: Note[] }

function save(name: string, type: string, data: BlobPart) {
  const link = document.createElement('a')
  link.download = name
  link.href = URL.createObjectURL(new Blob([data], {type}))
  link.click()
  setTimeout(() => URL.revokeObjectURL(link.href), 30000)
}

export function MelodyLab({visible}: {visible: boolean}) {
  const [transport] = useState(() => new Transport())
  const [edit, setEdit] = useState<Session>()
  const [picker, setPicker] = useState(true)
  const [busy, setBusy] = useState(false)
  const [history, setHistory] = useState<{notes:Note[]; index:number}[]>([])
  const [index, setIndex] = useState(0)
  const [focus, setFocus] = useState(false)
  const [take, setTake] = useState<Take>()
  const [time, setTime] = useState(-1)
  const [message, setMessage] = useState('')
  const audio = useRef<HTMLInputElement>(null)
  const json = useRef<HTMLInputElement>(null)
  const source = edit?.source
  const notes = edit?.notes ?? []
  const current = notes[index]

  function stop() {
    transport.stop()
    setTake(undefined)
    setTime(-1)
  }

  useEffect(() => () => transport.dispose(), [transport])
  useEffect(() => { if (!visible) stop() }, [visible])

  async function convert(get: () => Clip | Promise<Clip>) {
    stop()
    setBusy(true)
    setMessage('Finding notes in this tab…')
    try {
      await new Promise(resolve => setTimeout(resolve, 30))
      const source = await get()
      const first = transcribe(source.samples)
      setEdit({source, first, notes:first})
      setFocus(false)
      setHistory([])
      setIndex(0)
      setPicker(false)
      setMessage('')
    } catch (e) {
      setMessage(e instanceof Error ? e.message : 'Try a short WAV.')
    } finally { setBusy(false) }
  }

  function play(kind: Take, note = current) {
    stop()
    if (!edit || take === kind && kind !== 'Note') return
    const {source, first} = edit
    const data = kind === 'Source' ? source.samples :
      kind === 'Note' ? synth([{...note, start:0, end:420}], 21600) :
      synth(kind === 'First pass' ? first : notes, source.samples.length)
    setTake(kind)
    const region = focus && current && kind !== 'Note'
    const start = region ? Math.max(0,current.start-200) : 0
    const end = region ? Math.min(source.duration,current.end+200) : source.duration
    const audio = region ? data.slice(48*start,48*end) : data
    transport.play(audio, kind === 'Note' ? 0 : Math.ceil((end-start)/20), false,
      tick => setTime(start+20*tick), stop).catch(() => {
        stop()
        setMessage('Allow sound in this browser and try again.')
      })
  }

  function choose(i: number) {
    setIndex(i)
    play('Note', notes[i])
  }

  function commit(next: Note[], selected = index) {
    if (!edit) return
    stop()
    setHistory([...history.slice(-49), {notes,index}])
    setEdit({...edit, notes:next})
    setIndex(Math.max(0, Math.min(next.length-1, selected)))
    setMessage('')
  }

  function adjust(values: Partial<Note>) {
    const changed = {...current,...values}
    commit(notes.map((n,i) => i === index ? changed : n))
    if (values.midi) play('Note', changed)
  }

  function split() {
    const middle = Math.floor((current.start + current.end)/2)
    commit([...notes.slice(0,index), {...current,end:middle}, {...current,start:middle}, ...notes.slice(index+1)], index+1)
  }

  function add() {
    if (!source) return
    for (let delta=0; delta<=notes.length; delta++) {
      const i = (index+1+delta) % (notes.length+1)
      const start = notes[i-1]?.end ?? 0
      const end = Math.min(notes[i]?.start ?? source.duration, start+350)
      if (end-start < minimum) continue
      const note = {start,end,midi:current?.midi ?? 60}
      commit([...notes.slice(0,i), note, ...notes.slice(i)], i)
      play('Note', note)
      return
    }
    setMessage('No space for another note. Shorten or split a note first.')
  }

  async function restore(file: File) {
    if (!source) return
    setBusy(true)
    try {
      if (file.size > 1024*1024) throw Error('Choose a melody JSON under 1 MB.')
      commit(readNotes(await file.text(), source), 0)
      setMessage('Loaded corrections for this recording.')
    } catch (e) {
      setMessage(e instanceof Error ? e.message : 'Check the JSON file.')
    } finally { setBusy(false) }
  }

  const prevEnd = notes[index-1]?.end ?? 0
  const nextStart = notes[index+1]?.start ?? source?.duration ?? 0
  return <section hidden={!visible} className="lab" onKeyDown={e => {
    if (e.key === 'Escape') stop()
    if (!current || picker || e.target instanceof HTMLInputElement) return
    if (e.key === 'ArrowRight' && index+1 < notes.length) choose(index+1)
    if (e.key === 'ArrowLeft' && index) choose(index-1)
  }}>
    <div className="lab-heading flex flex-wrap items-center justify-between gap-3">
      <h1>{picker ? 'Find the melody' : source?.name}</h1>
      {edit && !busy && <button className="ghost" onClick={() => {stop();setPicker(!picker);setMessage('')}}>
        {picker ? 'Back to notes' : 'New audio'}
      </button>}
    </div>
    {picker && <div className="paper choose">
      <h2>Start with one clear tune</h2>
      <p>Hum a few notes or choose a 10–20 second clip you own or have permission to use. A clear lead works best. Loud backing parts can confuse the first pass.</p>
      {edit && <p>Opening new audio replaces these edits. Save your notes first.</p>}
      <div className="actions flex flex-wrap gap-2">
        <button className="pair" disabled={busy} onClick={() => convert(hum)}>Try sample hum</button>
        <button disabled={busy} onClick={() => convert(excerpt)}>Try 12s track</button>
        <button disabled={busy} onClick={() => audio.current?.click()}>Open audio</button>
        <input hidden ref={audio} type="file" accept="audio/*,.wav" aria-label="Import audio" onChange={e => {
          const file = e.target.files?.[0]
          e.target.value = ''
          if (file) convert(() => decode(file, file.name))
        }}/>
        {visible && !busy && <Recorder disabled={busy} onAudio={blob => convert(() => decode(blob,'My hum'))}
          onStart={() => setMessage('')}/>}
      </div>
      <p>Both examples are synthesized here. Choosing audio starts local analysis. Only one note is estimated at a time.</p>
      <p className="privacy">Your sound stays in this tab. Use WAV or browser-supported audio up to 20 seconds and 12 MB. Recording stops after 9 seconds.</p>
    </div>}
    {!picker && edit && source && <>
      <div className="takes flex flex-wrap gap-2">
        {(['Source','Rebuild','First pass'] as const).map(kind =>
          <button key={kind} className={take === kind || !take && kind === 'Source' ? 'primary' : 'ghost'}
            disabled={kind === 'Rebuild' ? !notes.length : kind === 'First pass' && !edit.first.length}
            aria-pressed={take === kind} onClick={() => play(kind)}>
            {take !== kind && <i className="triangle" aria-hidden="true"/>}{take === kind ? 'Stop' : kind}
          </button>)}
        <label className="region"><input type="checkbox" checked={focus && !!current} disabled={!current}
          onChange={e => {stop();setFocus(e.target.checked)}} />Play selected section only</label>
      </div>
      <div className="paper">
        <div className="roll-caption flex justify-between gap-2">
          <strong>{notes.length} notes · {(source.duration/1000).toFixed(2)} s</strong>
          <span>{take && take !== 'Note' ? take + ' · ' + (Math.max(0,time)/1000).toFixed(2) + ' s' : 'Tap a note to hear it'}</span>
        </div>
        <Timeline clip={source} notes={notes} index={index} time={time} choose={choose}/>
        {current ? <>
          <div className="inspector flex flex-wrap justify-between items-center gap-2">
            <div className="flex gap-2 items-center">
              <button aria-label="Previous note" disabled={!index} onClick={() => choose(index-1)}>‹</button>
              <h2>{nameOf(current.midi)}</h2>
              <button aria-label="Next note" disabled={index+1 === notes.length} onClick={() => choose(index+1)}>›</button>
              <span>{index+1} of {notes.length}</span>
            </div>
            <div className="actions flex gap-2">
              <button disabled={current.midi <= 24} onClick={() => adjust({midi:current.midi-1})}>− Lower</button>
              <button disabled={current.midi >= 96} onClick={() => adjust({midi:current.midi+1})}>+ Raise</button>
              <button className="pair" onClick={() => play('Note')}>Hear note</button>
            </div>
          </div>
          <div className="timing flex flex-wrap gap-3">
            {(['start','end'] as const).map(field => {
              const min = field === 'start' ? prevEnd : current.start+minimum
              const max = field === 'start' ? current.end-minimum : nextStart
              return <label key={field}>{field === 'start' ? 'Start' : 'End'} (ms)
                <input type="number" min={min} max={max} step={1} key={index+'-'+current[field]} defaultValue={current[field]}
                  onKeyDown={e => { if (e.key === 'Enter') e.currentTarget.blur() }}
                  onBlur={e => {
                    const value = e.currentTarget.valueAsNumber
                    if (!e.currentTarget.validity.valid || !Number.isInteger(value)) {
                      e.currentTarget.value = String(current[field])
                      setMessage('Use a whole number between '+min+' and '+max+' ms.')
                    } else if (current[field] !== value) adjust({[field]:value})
                  }}/>
              </label>
            })}
          </div>
        </> : <p className="empty">{edit.first.length ? 'No notes left. Undo or add one.' :
          'No clear melody found. Try a louder hum, check the source or add a note by hand.'}</p>}
        <div className="tools flex flex-wrap gap-2">
          <button onClick={add}>Add note</button>
          <button disabled={!current || current.end-current.start < 2*minimum} onClick={split}>Split</button>
          <button disabled={!notes[index+1]} onClick={() => commit([...notes.slice(0,index),
            {...current,end:notes[index+1].end}, ...notes.slice(index+2)])}>Merge next</button>
          <button disabled={!current} onClick={() => commit(notes.filter((_,i) => i !== index))}>Delete</button>
          <button disabled={!history.length} onClick={() => {
            stop()
            const last = history.at(-1)!
            setEdit({...edit, notes:last.notes})
            setIndex(last.index)
            setHistory(history.slice(0,-1))
            setMessage('')
          }}>Undo</button>
        </div>
        {source.name === 'Amber Steps' && <p className="tip">Listen to the long A4 near 3.75 s. There are two attacks. Try Split, then set the second start to 4500 ms.</p>}
        <details><summary>How to correct and reopen a tune</summary>
          <p>Source plays the recording. Rebuild plays this grid. First pass plays the untouched estimate. Select a note and check Play selected section only to compare a short window with 200 ms on either side. Otherwise each starts at the beginning. Scroll sideways for later notes.</p>
          <p>Change pitch by one half step, or enter start and end times in milliseconds. Add fills the next free gap. Merge next keeps the first pitch and fills the gap. Only one note can sound at a time.</p>
          <p>Save the source WAV and JSON before closing. Open the same source, then load JSON. The JSON contains notes only. WAV and MIDI below play the corrected tune.</p>
        </details>
      </div>
      <div className="exports flex flex-wrap gap-2">
        <button className="ghost" disabled={!notes.length} onClick={() =>
          save('tune.wav','audio/wav',wav(synth(notes,source.samples.length)))}>Save WAV</button>
        <button className="ghost" disabled={!notes.length} onClick={() =>
          save('tune.mid','audio/midi',midiFile(notes,source.duration))}>Save MIDI</button>
        <button className="ghost" onClick={() =>
          save('tune.json','application/json',project(source,edit.first,notes))}>Save JSON</button>
        <button className="ghost" disabled={busy} onClick={() => json.current?.click()}>Load JSON</button>
        <input ref={json} hidden aria-label="Load melody JSON" type="file" accept=".json" onChange={e => {
          const file = e.currentTarget.files?.[0]
          e.currentTarget.value = ''
          if (file) restore(file)
        }}/>
        <button className="ghost" onClick={() =>
          save('source.wav','audio/wav',wav(source.samples,32768))}>Save source WAV</button>
      </div>
    </>}
    <p role="status" className="pb-5">{message}</p>
  </section>
}
