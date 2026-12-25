import { useEffect, useRef } from 'react'
import html from '../../groove/index.html?raw'
import style from '../../groove/style.css?raw'
import theme from '../../studio/editor.css?raw'
import look from './drums.css?raw'
import serif from '../../studio/quattrocento.woff2?inline'
import engine from '../../groove/engine.js?raw'
import app from '../../groove/app.js?raw'

const font = `@font-face{font-family:Quattrocento;src:url(${serif}) format("woff2")}`

// Keep the existing, independently tested editor isolated. Only trusted repository
// files become markup. Local WAV/JSON data never enters this document builder.
const documentSource = html
  .replace('<link rel="stylesheet" href="style.css">', () => '<style>' + style + theme + font + look + '</style>')
  .replace(/<script defer src="(engine|app).js"><\/script>/g, '')
  .replace('</body>', () => `<script>${engine}</script><script>${app}</script>
    <script>
      window.pauseEditor = stop
      document.querySelector('dialog h2').after(document.getElementById('sample'))
      document.getElementById('help').addEventListener('click', () => window.frameElement?.scrollIntoView())
    </script></body>`)

export function Drums({ visible }: { visible: boolean }) {
  const ref = useRef<HTMLIFrameElement>(null)
  useEffect(() => {
    const frame = ref.current!
    if (!visible) {
      const editor = frame.contentWindow as (Window & { pauseEditor?: () => void }) | null
      editor?.pauseEditor?.()
      return
    }
    const observer = new ResizeObserver(() => {
      const body = frame.contentDocument?.body
      if (body?.offsetHeight) frame.style.height = body.offsetHeight + 12 + 'px'
    })
    const observe = () => {
      observer.disconnect()
      const body = frame.contentDocument?.body
      if (body) observer.observe(body)
    }
    frame.addEventListener('load', observe)
    observe()
    return () => {
      frame.removeEventListener('load', observe)
      observer.disconnect()
    }
  }, [visible])

  return <section hidden={!visible} className="py-6">
    <h1 className="mb-2">Drum editor</h1>
    <p className="mb-5 text-[var(--soft,#5f5d59)]">Try the demo or open a short drum WAV. Your audio stays in this tab.</p>
    <iframe className="block w-full border-0" ref={ref} title="Drum loop editor" srcDoc={documentSource} />
  </section>
}
