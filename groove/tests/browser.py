"""Run against the served editor. Playwright and mido are test dependencies only."""
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import wave

import mido
from playwright.sync_api import sync_playwright

URL = os.getenv("GROOVE_URL", "http://127.0.0.1:8714/")
NOTES = {"kick": 36, "snare": 38, "hat": 42}


def run(page, folder):
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.set_default_timeout(4000)
    page.goto(URL)
    click = page.click

    def number(control, value):
        page.fill(control, str(value))
        page.press(control, "Tab")

    def download(control):
        with page.expect_download() as result:
            click(control)
        path = folder / result.value.suggested_filename
        result.value.save_as(path)
        return path

    def save():
        return json.loads(download("#save").read_text())

    def check_midi(data):
        midi = mido.MidiFile(download("#midi"))
        time = 0
        actual = []
        marker = None
        for msg in midi:
            time += msg.time
            if msg.type == "marker":
                marker = time
            if msg.type == "note_on" and msg.velocity:
                assert msg.channel == 9
                actual.append((msg.note, msg.velocity, time))
        assert abs(marker - data["firstBeat"]) <= .002
        expected = [(NOTES[e["voice"]], e["velocity"], e["time"]) for e in data["events"]]
        assert len(expected) == len(actual)
        worst = 0
        for a, b in zip(sorted(actual), sorted(expected)):
            assert a[:2] == b[:2]
            worst = max(worst, abs(a[2] - b[2]))
        print(f"MIDI: {len(actual)} events. Max error {worst * 1000:.4f} ms")
        assert worst <= .002

    assert page.locator(".hit").count() == 27
    click("#play")
    page.wait_for_function('parseFloat(document.querySelector("#clock").value) > .1')
    click("#b")
    assert page.get_attribute("#b", "aria-pressed") == "true"
    assert page.evaluate("source.buffer.getChannelData(0).some(x => x !== 0)")
    click("#a")
    click("#play")
    assert "Play" in page.inner_text("#play")
    click("#wave")
    assert page.evaluate("Math.abs(position - 2)") < .02

    # Space plays after a mouse click, but still presses a button reached with Tab.
    page.locator(".hit").first.click()
    page.keyboard.press("Space")
    assert page.evaluate("!!source"), "Space after clicking a hit should play"
    click("#play")
    click("#remove")
    page.keyboard.press("Space")
    assert page.locator(".hit").count() == 26, "Space after Delete should not delete again"
    click("#play")
    click("#undo")
    click("#vel")
    while page.evaluate("document.activeElement.id") != "remove":
        page.keyboard.press("Tab")
    page.keyboard.press("Space")
    assert page.locator(".hit").count() == 26, "Space on a tabbed Delete should press it"
    click("#undo")
    assert not page.evaluate("!!source")

    number("#bpm", 97.5)
    number("#first", 58)
    data = save()
    assert data["bpm"] == 97.5 and data["firstBeat"] == .058
    assert any(x["time"] == .511 for x in data["events"])
    check_midi(data)
    click("#help")
    demo = download("#sample")
    click("dialog form button")
    page.set_input_files("#audio", demo)
    page.wait_for_selector(".pending .hit")
    print("Demo WAV candidates", page.locator(".hit").count())
    click("#midi")
    assert "pending" in page.inner_text("#status")
    page.keyboard.press("k")
    assert page.locator(".kick .hit").count() == 1
    assert page.input_value("#voice") == "pending"
    click("#detect")
    click("#undo")
    page.set_input_files("#json", folder / "groove.json")
    page.wait_for_selector(".hat .hit")
    assert save() == data

    wav = folder / "silent.wav"
    with wave.open(str(wav), "wb") as f:
        f.setparams((1, 2, 44100, 0, "NONE", ""))
        f.writeframes(bytes(44100 * 4))
    page.set_input_files("#audio", wav)
    page.wait_for_selector("#name:text('silent.wav')")
    assert page.locator(".hit").count() == 0
    click(".lane.kick")
    page.select_option("#voice", "snare")
    number("#time", 387)
    number("#vel", 63)
    click("#split")
    click("#prev")
    click("#merge")
    assert page.locator(".hit").count() == 1
    click("#undo")
    click("#remove")
    assert page.locator(".hit").count() == 1
    box = page.locator(".hit").bounding_box()
    page.mouse.move(box["x"] + 7, box["y"] + 13)
    page.mouse.down()
    page.mouse.move(box["x"] + 77, box["y"] + 62, steps=6)
    page.mouse.up()
    result = save()
    assert len(result["events"]) == 1
    event = result["events"][0]
    assert event["voice"] == "hat" and event["time"] > .45 and event["velocity"] == 63
    click("#split")
    check_midi(save())
    page.set_input_files("#json", {"name": "bad.json", "mimeType":"application/json", "buffer": b"{}"})
    page.wait_for_selector("#status.error")
    assert page.locator(".hit").count() == 2
    for control, value, time, velocity in [("#time", 500, .5, 97), ("#vel", 33, .511, 33)]:
        click("#demo")
        click('.hit[title="snare · 511 ms"]')
        page.fill(control, str(value))
        click('.hit[title="snare · 2511 ms"]')
        assert page.input_value("#time") == "2511"
        first = next(e for e in save()["events"] if e["voice"] == "snare")
        assert (first["time"], first["velocity"]) == (time, velocity), (control, first)
    click("#demo")
    for control, value, time, velocity in [("#time", 500, .5, 97), ("#vel", 33, .5, 33)]:
        hit = page.locator(".snare .hit").first
        hit.click()
        page.fill(control, str(value))
        hit.click()
        events = save()["events"]
        first = next(e for e in events if e["voice"] == "snare")
        assert (first["time"], first["velocity"]) == (time, velocity), (control, first)
        assert len(events) == 27
        assert page.input_value("#time") == "500"
    click("#undo")
    click("#undo")
    assert page.is_disabled("#undo")
    touch = page.context.browser.new_page(viewport={"width":390,"height":844}, has_touch=True)
    touch.on("pageerror", lambda error: errors.append(str(error)))
    touch.goto(URL)
    hit = touch.locator(".snare .hit").first
    hit.tap()
    touch.fill("#time", "700")
    hit.tap()
    assert touch.input_value("#time") == "700"
    assert touch.locator('.hit[title="snare · 700 ms"]').get_attribute("aria-pressed") == "true"
    assert touch.locator(".hit").count() == 27
    touch.locator(".lane.kick").tap(position={"x":5,"y":5})
    assert touch.locator(".hit").count() == 28
    touch.close()
    click("#demo")
    page.set_viewport_size({"width":390,"height":844})
    assert page.evaluate("document.body.scrollWidth <= innerWidth")

    phone = page.context.browser.new_page(viewport={"width":390,"height":844}, has_touch=True)
    phone.set_default_timeout(4000)
    phone.goto(URL)
    phone.locator(".hat .hit").last.tap()
    assert phone.inner_text("#index") == "27/27"
    hidden = 0
    for _ in range(26):
        phone.tap("#prev")
        labels = phone.locator("#side").bounding_box()
        hit = phone.locator('.hit[aria-pressed="true"]').bounding_box()
        hidden += hit["x"] < labels["x"] + labels["width"]
    assert hidden == 0, f"Labels cover the selected hit after {hidden} of 26 taps"
    phone.close()
    assert not errors, errors
    print("Browser flow passed")


if __name__ == "__main__":
    with sync_playwright() as playwright, TemporaryDirectory() as tmp:
        browser = playwright.chromium.launch(executable_path=os.getenv("CHROMIUM"))
        run(browser.new_page(), Path(tmp))
        browser.close()
