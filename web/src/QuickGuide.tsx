import './guide.css'

type Step = 1 | 2 | 3 | 4

// Line drawings share one 56 × 40 grid and stroke; .accent marks the single coloured detail in each.
const steps = [
  { label: 'Press Play', drawing: <>
    <circle cx="23" cy="14" r="12" />
    <path className="accent solid" d="M19.5 8.5v11l9-5.5z" />
    <path className="mask" transform="translate(29 16) rotate(-18)"
      d="M-2.5 14V2.5a2.5 2.5 0 0 1 5 0V13v-2.5a2.2 2.2 0 0 1 4.4 0V14v-1.5a2.2 2.2 0 0 1 4.4 0V18q0 6-5 6H2q-3 0-5-3l-4-5.5q-1.2-2.3.6-3 1.5-.6 3.9 1.5z" />
  </> },
  { label: 'Change a note', drawing: <>
    <path className="fine" d="M12 12h40M12 18h40M12 24h40M12 30h40M12 36h40" />
    <ellipse className="mask dashed" cx="22" cy="30" rx="5" ry="3.8" transform="rotate(-20 22 30)" />
    <ellipse className="ink" cx="41" cy="18" rx="5" ry="3.8" transform="rotate(-20 41 18)" />
    <path d="M36.2 19.5v18" />
    <path className="accent" d="M22 22V7m-4.5 4.5L22 7l4.5 4.5" />
  </> },
  { label: 'Replay edit', drawing: <>
    <rect x="21.5" y="10" width="13" height="20" rx="1.5" />
    <circle cx="28" cy="23" r="3.5" />
    <circle className="ink" cx="28" cy="15" r=".8" />
    <path className="accent" d="M37 5.5A17 17 0 1 1 28 3M23.5-.5L28 3l-4 4" />
  </> },
  { label: 'Hear original', drawing: <>
    <rect x="19" y="10" width="13" height="23" rx="1.5" />
    <circle cx="25.5" cy="25" r="3.7" /><circle className="ink" cx="25.5" cy="15.5" r=".8" />
    <rect className="dashed" x="39" y="10" width="13" height="23" rx="1.5" /><circle className="dashed" cx="45.5" cy="25" r="3.7" />
    <path className="accent" d="M15 17.5q-3 4 0 8M11 14.5q-5 7 0 14" />
  </> },
]

export function QuickGuide({ step }: { step: Step }) {
  return <details className="guide" open>
    <summary>Quick start</summary>
    <ol>
      {steps.map(({ label, drawing }, i) =>
        <li key={label} aria-current={step === i + 1 ? 'step' : undefined}>
          <span className="number" aria-hidden="true">{i + 1}</span>
          <svg viewBox="0 0 56 40" aria-hidden="true">{drawing}</svg>
          <span className="label">{label}</span>
        </li>)}
    </ol>
  </details>
}
