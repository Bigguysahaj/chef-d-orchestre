import { MelodyLab } from './MelodyLab'
import notices from '../NOTICE.txt?raw'
import license from '../../studio/OFL.txt?raw'
import { StrictMode, useEffect, useRef, useState } from 'react'
import { createRoot } from 'react-dom/client'
import { defaultTempos, layers, moveNote, nameOf, original, pair, pitches, type Layer, type Phrase } from './model.ts'
import { preview, render, wav } from './audio.ts'
import { Transport } from './transport.ts'
import { Score } from './Score'
import { Drums } from './Drums'
import { QuickGuide } from './QuickGuide'
import './style.css'
import './lab.css'

type Take = 'edit' | 'original' | 'pair'

function Studio() {
  const [notes, setNotes] = useState<Phrase>(original)
  const [selected, setSelected] = useState(1)
  const [layer, setLayer] = useState<Layer>('Melody')
  const [tempos, setTempos] = useState(defaultTempos)
  const [loop, setLoop] = useState(false)
  const [playing, setPlaying] = useState<Take | null>(null)
  const [beat, setBeat] = useState(-1)
  const [played, setPlayed] = useState(false)
  const [replayed, setReplayed] = useState(false)
  const [message, setMessage] = useState('')
  const [lab, setLab] = useState(false)
  const [drums, setDrums] = useState(false)
  const [loaded, setLoaded] = useState(false)
  const info = useRef<HTMLDialogElement>(null)
  const refocus = useRef(false)
  const [transport] = useState(() => new Transport())
  const bpm = tempos[layer]
  const edited = notes.some((note, i) => note !== original[i])
  const listening = playing === 'original' ? original : notes
  const current = listening[selected]
  const { melody, bass } = pair(current)

  useEffect(() => () => transport.dispose(), [transport])

  // On a phone the selected column may only exist after the other bars are shown.
  useEffect(() => {
    if (!refocus.current) return
    refocus.current = false
    document.querySelector<HTMLElement>('.column[aria-pressed=true]')?.focus()
  })

  // Listen on the window: focus is on the page body after a click on text or a fresh load.
  useEffect(() => {
    window.addEventListener('keydown', shortcuts)
    return () => window.removeEventListener('keydown', shortcuts)
  })

  function stop() {
    transport.stop()
    setPlaying(null)
    setBeat(-1)
  }

  function play(take: Take, phrase: Phrase = notes, index = selected) {
    stop()
    setMessage('')
    const solo = take === 'pair'
    const pcm = solo ? preview(phrase[index]) : render(take === 'original' ? original : phrase, layer, bpm)
    setPlaying(take)
    if (!solo) setPlayed(true)
    if (take === 'edit' && edited) setReplayed(true)
    transport.play(pcm, solo ? 0 : phrase.length, !solo && loop, setBeat, stop)
      .catch(() => {
        stop()
        setMessage('Playback failed. Allow audio in this browser and press Play again.')
      })
  }

  function change(direction: 1 | -1, index = selected) {
    const next = moveNote(notes, index, direction)
    if (next === notes) return
    setNotes(next)
    setSelected(index)
    setReplayed(false)
    play('pair', next, index)
  }

  function select(index: number) {
    stop()
    setSelected(index)
    setMessage('')
  }

  function switchWorkspace() {
    stop()
    setLoaded(true)
    setDrums(!drums)
    window.scrollTo(0, 0)
  }

  function download() {
    const savingOriginal = playing === 'original'
    const data = wav(render(savingOriginal ? original : notes, layer, bpm))
    const link = document.createElement('a')
    link.href = URL.createObjectURL(new Blob([data], { type: 'audio/wav' }))
    link.download = 'chef-' + layer.toLowerCase().replace(' ', '-') + '-' + bpm +
      (edited && !savingOriginal ? '-edit' : '') + '.wav'
    link.click()
    setMessage('Prepared ' + link.download + ' · ' + (notes.length * 60 / bpm).toFixed(2) + ' seconds')
    setTimeout(() => URL.revokeObjectURL(link.href), 30000)
  }

  function shortcuts(e: KeyboardEvent) {
    if (drums || lab || e.altKey || e.ctrlKey || e.metaKey || e.shiftKey || info.current?.open) return
    if (e.target instanceof HTMLInputElement && e.key !== 'Escape') return
    if (e.key === 'Escape') stop()
    const column = (e.target as HTMLElement).closest<HTMLElement>('.column')
    const index = column ? Number(column.dataset.index) : selected
    const sideways = e.key === 'ArrowLeft' || e.key === 'ArrowRight'
    const upDown = column && (e.key === 'ArrowUp' || e.key === 'ArrowDown')
    if (!sideways && !upDown) return
    e.preventDefault()
    if (e.repeat || (upDown && playing === 'original')) return
    if (sideways) {
      refocus.current = !!column
      select((index + (e.key === 'ArrowRight' ? 1 : 15)) % 16)
    } else change(e.key === 'ArrowUp' ? 1 : -1, index)
  }

  function reset() {
    stop()
    setNotes(original)
    setSelected(1)
    setTempos(defaultTempos)
    setPlayed(false)
    setReplayed(false)
    setLoop(false)
    setMessage('')
  }

  const step = edited ? (replayed ? 4 : 3) : played ? 2 : 1
  const playLabel = playing === 'edit' ? 'Stop' : edited ? 'Replay edit' : played ? 'Replay' : 'Play'
  const guidance = edited ? 'Replay your edit, then hear the original.'
    : played ? 'Raise or lower a note. Hear the bass move too.'
    : 'Press Play. Change one note, then listen again.'

  return <div className="shell mx-auto">
    <header className="flex items-center justify-between gap-2">
      <div className="brand flex items-center gap-2.5"><i aria-hidden="true" />Chef d’Orchestre</div>
      <button className="ghost" onClick={lab ? () => setLab(false) : switchWorkspace}>{drums || lab ? 'Melody studio' : 'Drum editor'}</button>
    </header>
    <main>
      {loaded && <Drums visible={drums} />}
      <MelodyLab visible={lab} />
      <section className="studio" hidden={drums || lab}>
        <div className="intro flex flex-wrap items-center justify-between">
          <div className="title flex items-center">
            <svg className="art" viewBox="0 0 96 68" aria-hidden="true">
              <rect x="1" y="1" width="94" height="58" rx="4" />
              <path d="M10 59v5h12v-5M74 59v5h12v-5" />
              <circle cx="38" cy="30" r="24" /><circle cx="38" cy="30" r="17" />
              <circle className="label" cx="38" cy="30" r="8" /><circle cx="38" cy="30" r="1" />
              <circle cx="80" cy="14" r="6" /><path d="M80 14v24L61 47M76 50h9" />
            </svg>
            <div>
              <h1>From melody to bass</h1>
              <div className="flex flex-wrap items-center gap-x-4">
                <p className="lead">{guidance}</p>
                <button className="lab-open" onClick={() => {stop(); setLab(true); window.scrollTo(0,0)}}>Hum or import</button>
              </div>
            </div>
          </div>
          <div className="transport flex flex-wrap items-center gap-2">
            <button className="primary" onClick={() => playing === 'edit' ? stop() : play('edit')}>
              <i className={playing === 'edit' ? 'stop' : 'triangle'} aria-hidden="true" />{playLabel}
            </button>
            {edited && <button className="ghost compare" onClick={() => playing === 'original' ? stop() : play('original')}>
              {playing === 'original' ? 'Stop original' : 'Hear original'}
            </button>}
            <label className="loop flex items-center gap-2"><input type="checkbox" checked={loop}
              onChange={e => {stop();setLoop(e.target.checked)}} />Loop</label>
          </div>
        </div>

        <QuickGuide step={step} />

        <div className="paper">
          <div className="controls flex flex-wrap justify-between items-center gap-2">
            <div role="group" aria-label="Choose what to hear" className="layers flex">
              {layers.map(value => <button key={value} aria-pressed={layer === value}
                onClick={() => {stop(); setLayer(value); setMessage('')}}>{value}</button>)}
            </div>
            <label className="tempo flex items-center gap-2">Speed
              <input type="range" min="60" max="210" step="1" value={bpm} aria-valuetext={bpm + ' beats per minute'}
                onChange={e => {stop(); setTempos({...tempos, [layer]: +e.target.value});setMessage('')}} />
              <output>{bpm} bpm</output>
            </label>
          </div>

          <Score notes={listening} selected={selected} beat={beat} select={select} />

          <div className="inspector flex flex-wrap items-center justify-between gap-3">
            <div className="selected">
              <p className="eyebrow">{playing === 'original' ? 'Original' : 'Selected'} · Note {selected + 1} of 16</p>
              <h2>{nameOf(melody)} <span>becomes</span> {nameOf(bass)}</h2>
            </div>
            <div className="actions flex gap-2">
              <button disabled={notes[selected] === 0 || playing === 'original'} onClick={() => change(-1)}>− Lower</button>
              <button disabled={notes[selected] === pitches.length - 1 || playing === 'original'} onClick={() => change(1)}>+ Raise</button>
              <button className="pair" disabled={playing === 'original'} onClick={() => play('pair')}>Hear pair</button>
            </div>
          </div>
          <div className="caption flex justify-between items-center gap-2">
            <span aria-live="polite">{playing === 'original' ? 'Playing the original. Your changes are saved in this tab.'
              : playing === 'pair' ? 'Listen to the high note, then its bass note.'
              : edited ? 'Edited notes are marked with a dot.' : 'Choose any column to edit its melody note.'}</span>
            <button onClick={reset}>Reset</button>
          </div>
        </div>
        <div className="bottom flex flex-wrap gap-3 justify-between items-center">
          <button className="underline underline-offset-4" onClick={() => info.current?.showModal()}>How does it work?</button>
          <button className="ghost" onClick={download}>{playing === 'original' ? 'Save original WAV' : 'Save WAV'}</button>
        </div>
        <p role="status" className="text-sm pb-4">{message}</p>
      </section>
    </main>
    <dialog ref={info}>
      <h2>Listen for the change</h2>
      <p>This four-bar melody uses the notes of D Dorian. The bass moves the other way around D. For example, raise F4 to G4 and B1 moves down to A1. A high D5 folds up an octave in the bass to stay in range.</p>
      <p>Choose Melody, Bass or Full beat, then press Play. Speed is remembered separately for each part. Set them to the same speed to compare. Save WAV exports the selected part.</p>
      <p>Left and right select a note. With the chart in focus, up and down raise or lower it. Escape stops playback. Reloading clears edits.</p>
      <p>Drum editor is a separate workspace for short drum WAVs. Your audio stays here. The Python tools on your laptop handle analysis of recordings.</p>
      <details><summary>Font and software licenses</summary><pre className="whitespace-pre-wrap text-xs">{license}{'\n'}{notices}</pre></details>
      <form method="dialog"><button className="primary">Close</button></form>
    </dialog>
  </div>
}

createRoot(document.getElementById('root')!).render(<StrictMode><Studio /></StrictMode>)
