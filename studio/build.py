"""Build one offline document. No runtime service, source recordings or telemetry."""
import base64
import html
import json
from pathlib import Path
import sys

from flavour.fixture import BPM, musical_notes
from flavour.transforms.invert_bass import invert_bass
from flavour.drums import build_drum_notes

here = Path(__file__).resolve().parent
groove = here.parent / "groove"


def build():
    result = invert_bass(musical_notes(), dict(mode="dorian", key="D", tonic_pc=2, tempo_bpm=BPM))
    pairs = [(n.midi, b.midi) for n, b in zip(musical_notes(), result["bass_notes"])]
    assert len(pairs) >= 16
    kit = [[round(n.start * 172 / 60, 4), n.midi, n.velocity] for n in build_drum_notes(4)]
    # Embed the original editor in its own scope. Keep user edits while switching views.
    editor = (groove / "index.html").read_text()
    editor = editor.replace('<link rel="stylesheet" href="style.css">',
        '<style>' + (groove / 'style.css').read_text() + (here / 'editor.css').read_text() + '</style>')
    for script in ['engine.js', 'app.js']:
        editor = editor.replace(f'<script defer src="{script}"></script>', '')
        editor = editor.replace('</body>', '<script>\n' + (groove / script).read_text() + '\n</script></body>')
    editor = editor.replace('<button id="sample">↓ &nbsp;Demo WAV</button>', '').replace('<h2>Rebuild a groove</h2>', '<h2>Rebuild a groove</h2><button id="sample">Demo WAV</button>')
    editor = editor.replace('</body>', '<script>window.stopLoop=stop;document.getElementById("help").addEventListener("click",()=>window.frameElement?.scrollIntoView())</script></body>')
    doc = (here / 'template.html').read_text()
    font = base64.b64encode((here / 'quattrocento.woff2').read_bytes()).decode()
    css = (here / 'style.css').read_text().replace('FONT_BYTES', font)
    js = (here / 'studio.js').read_text()
    data = json.dumps(dict(pairs=pairs[:16], kit=kit, bpm=BPM), separators=(',', ':'))
    doc = doc.replace('STUDIO_CSS', css).replace('EDITOR_HTML', html.escape(editor, quote=True))
    doc = doc.replace('STUDIO_DATA', data).replace('STUDIO_JS', js)
    doc = doc.replace('GROOVE_JS', (groove / 'engine.js').read_text())
    return doc.replace('FONT_LICENSE', (here / 'OFL.txt').read_text())


if __name__ == '__main__':
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else here.parent / 'runs' / 'Phrase-studio.html'
    out.parent.mkdir(exist_ok=True, parents=True)
    out.write_text(build())
    print(out)
