"""Exercise the offline artifact, including imported WAV and independently decoded exports."""
import os
from pathlib import Path
import tempfile
import wave

from playwright.sync_api import sync_playwright
from mido import MidiFile

out = Path(__file__).resolve().parents[1] / "runs"


def run(page, width, folder):
    errors = []
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    page.set_default_timeout(5000)
    page.goto((out / "Phrase-studio.html").as_uri())
    page.evaluate("document.fonts.ready")
    assert page.evaluate("document.fonts.check('24px Quattrocento')")
    def capture(stage):
        assert page.evaluate("document.body.scrollWidth <= innerWidth")
        page.screenshot(path=out / f"qa-{width}-{stage}.png", full_page=True)
    def save(control):
        with page.expect_download() as dl:
            control.click()
        path = folder / dl.value.suggested_filename
        dl.value.save_as(path)
        return path
    def pick(text):
        page.get_by_text(text, exact=True).click()
    capture("guide")
    pick("Turn a melody into bass")
    capture("choice")
    pick("Back")
    page.locator("#home").press("Enter")
    assert page.inner_text("#pair") == "F4 becomes B1"
    page.keyboard.press("Space")
    page.wait_for_function("player && player.loop && ctx.state==='running' && beatPosition()>0.01")
    page.keyboard.press("Space")
    assert page.inner_text("#play") == "Play"
    pick("Start over")
    pick("Turn a melody into bass")
    pick("The melody")
    assert page.input_value("#tempo") == "100"
    page.locator("#play").click()
    pick("Bass")
    assert page.input_value("#tempo") == "172"
    pick("Full beat")
    capture("music")
    raw = save(page.locator("#export")).read_bytes()
    page.locator("#up").press("Enter")
    assert page.inner_text("#pair") == "G4 becomes A1"
    assert save(page.locator("#export")).read_bytes() != raw
    page.fill("#tempo","144")
    page.press("#tempo","Tab")
    with wave.open(str(save(page.locator("#export")))) as audio:
        assert audio.getframerate() == 48000 and audio.getnframes() == 320000
        assert any(audio.readframes(48000))
    pick("Hear pair")
    page.wait_for_function("player && !player.loop")
    pick("Reset")
    assert page.input_value("#tempo") == "172"
    pick("How it works")
    page.keyboard.press("Escape")
    pick("Start over")
    pick("Rebuild a groove")
    pick("Try Pocket Shuffle")
    editor = page.frame_locator("iframe")
    assert editor.locator(".hit").count() == 27
    capture("drums")
    editor.locator("#play").click()
    editor.locator("#b").click()
    editor.locator("#play").click()
    editor.locator("#split").click()
    midi = MidiFile(save(editor.locator("#midi")))
    assert len([e for e in midi if e.type=="note_on" and e.velocity]) == 28
    editor.locator("#help").click()
    demo = save(editor.locator("#sample"))
    editor.locator("dialog form button").click()
    pick("Phrase studio")
    page.locator("#toDrums").click()
    assert editor.locator(".hit").count() == 28
    pick("Start over")
    pick("Rebuild a groove")
    with page.expect_file_chooser() as fc:
        pick("Open a drum WAV")
    fc.value.set_files(demo)
    editor.locator(".pending .hit").first.wait_for()
    assert editor.locator(".pending .hit").count() == 17
    editor.locator("#voice").select_option("kick")
    assert editor.locator(".kick .hit").count() == 1
    assert not errors, errors
    print(f"OK at {width}px: guide, keyboard, audio, pitch, WAV, MIDI and local import")


if __name__ == "__main__":
    with sync_playwright() as p, tempfile.TemporaryDirectory() as tmp:
        browser = p.chromium.launch(executable_path=os.getenv("CHROMIUM"))
        for w in (390, 1366):
            context = browser.new_context(viewport=dict(width=w, height=844), has_touch=w==390,
                is_mobile=w==390, reduced_motion="reduce" if w==390 else "no-preference")
            run(context.new_page(), w, Path(tmp))
            context.close()
        browser.close()
