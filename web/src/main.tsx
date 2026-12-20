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
  const [message, setMessage] = useState('')
  const [lab, setLab] = useState(false)
  const [drums, setDrums] = useState(false)
  const [loaded, setLoaded] = useState(false)
  const info = useRef<HTMLDialogElement>(null)
  const [transport] = useState(() => new Transport())
  const bpm = tempos[layer]
  const edited = notes.some((note, i) => note !== original[i])
  const listening = playing === 'original' ? original : notes
  const current = listening[selected]
  const { melody, bass } = pair(current)

  useEffect(() => () => transport.dispose(), [transport])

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
    transport.play(pcm, solo ? 0 : phrase.length, !solo && loop, setBeat, stop)
      .catch(() => {
        stop()
        setMessage('Playback failed. Allow audio in this browser and press Play again.')
      })
  }

  function change(direction: 1 | -1) {
    const next = moveNote(notes, selected, direction)
    setNotes(next)
    play('pair', next)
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

  function shortcuts(e: React.KeyboardEvent) {
    if (drums || lab || e.repeat || e.altKey || e.ctrlKey || e.metaKey || info.current?.open) return
    if (e.target instanceof HTMLInputElement && e.key !== 'Escape') return
    if (e.key === 'Escape') stop()
    if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') {
      e.preventDefault()
      select((selected + (e.key === 'ArrowRight' ? 1 : 15)) % 16)
    }
  }

  const playLabel = playing === 'edit' ? 'Stop' : edited ? 'Replay edit' : played ? 'Replay' : 'Play'
  const guidance = edited ? 'Replay your edit, then hear the original.'
    : played ? 'Raise or lower a note. Hear the bass move too.'
    : 'Press Play. Change one note, then listen again.'

  return <div onKeyDown={shortcuts} className="shell mx-auto">
    <header className="flex items-center justify-between gap-2">
      <div className="brand flex items-center gap-2.5"><i aria-hidden="true" />Chef d’Orchestre</div>
      {lab ? <button className="ghost" onClick={() => setLab(false)}>Melody studio</button> : <button className="ghost" onClick={switchWorkspace}>{drums ? 'Melody studio' : 'Drum editor'}</button>}
    </header>
    <main>
      {loaded && <Drums visible={drums} />}
      <MelodyLab visible={lab} />
      <section hidden={drums || lab}>
        <div className="intro relative">
          <div className="art" aria-hidden="true">
            <div className="lights"><i/><i/><i/></div><div className="speaker"/><div className="cone"/>
          </div>
          <div className="relative">
            <h1>From melody to bass</h1>
            <p className="lead">{guidance}</p>
            <div className="transport flex flex-wrap items-center gap-2">
              <button className="primary" onClick={() => playing === 'edit' ? stop() : play('edit')}>
                <i className={playing === 'edit' ? 'stop' : 'triangle'} aria-hidden="true" />{playLabel}
              </button>
              {edited && <button className="ghost compare" onClick={() => playing === 'original' ? stop() : play('original')}>
                {playing === 'original' ? 'Stop original' : 'Hear original'}
              </button>}
              <button className="ghost lab-open" onClick={() => {stop(); setLab(true); window.scrollTo(0,0)}}>Hum or import</button>
              <label className="loop flex items-center gap-2"><input type="checkbox" checked={loop}
                onChange={e => {stop();setLoop(e.target.checked)}} />Loop</label>
            </div>
          </div>
        </div>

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
            <button onClick={() => {stop(); setNotes(original); setSelected(1); setTempos(defaultTempos); setPlayed(false); setLoop(false); setMessage('')}}>Reset</button>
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
      <p>Left and right select a note. Escape stops playback. Reloading clears edits.</p>
      <p>Drum editor is a separate workspace for short drum WAVs. Your audio stays here. The Python tools on your laptop handle analysis of recordings.</p>
      <details><summary>Font and software licenses</summary><pre className="whitespace-pre-wrap text-xs">{license}{'\n'}{notices}</pre></details>
      <form method="dialog"><button className="primary">Close</button></form>
    </dialog>
  </div>
}

createRoot(document.getElementById('root')!).render(<StrictMode><Studio /></StrictMode>)
