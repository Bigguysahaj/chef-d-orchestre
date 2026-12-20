import { expect, test, type Page } from '@playwright/test'
import { readFile } from 'node:fs/promises'
import { resolve } from 'node:path'
import { pathToFileURL } from 'node:url'

function button(page: Page, name: string) {
  return page.getByRole('button',{name,exact:true})
}

async function save(page: Page, name:string) {
  const [dl] = await Promise.all([page.waitForEvent('download'),button(page,name).click()])
  return readFile(await dl.path())
}

test('sample hum, original/rebuild, correct timing, split, merge and restore', async ({page},info) => {
  const errors:string[] = []
  page.on('pageerror',e=>errors.push(e.message))
  await page.goto('/')
  await button(page,'Hum or import').click()
  await page.screenshot({path:info.outputPath('pick.png'),fullPage:true})
  await button(page,'Try sample hum').click()
  await expect(page.locator('.roll button')).toHaveCount(5)
  await page.screenshot({path:info.outputPath('hum.png'),fullPage:true})
  await button(page,'Source').click()
  await expect(page.locator('.roll-caption')).toContainText('Source · 0.2')
  await button(page,'Rebuild').click()
  await expect(page.locator('.ringing')).toHaveText('A3')
  await button(page,'Stop').click()
  const original = await save(page,'Save WAV')
  await button(page,'+ Raise').click()
  await page.getByLabel('Start (ms)').fill('201')
  await page.getByLabel('Start (ms)').press('Enter')
  await button(page,'Split').click()
  await expect(page.locator('.roll button')).toHaveCount(6)
  await button(page,'Previous note').click()
  await button(page,'Merge next').click()
  await expect(page.locator('.roll button')).toHaveCount(5)
  await button(page,'Delete').click()
  await button(page,'Add note').click()
  await button(page,'Undo').click()
  await button(page,'Undo').click()
  await button(page,'First pass').click()
  await expect(page.locator('.roll-caption')).toContainText('First pass')
  await button(page,'Rebuild').click()
  await expect(page.locator('.ringing')).toHaveText('A♯3')
  const edit = await save(page,'Save WAV')
  expect(original.equals(edit)).toBe(false)
  expect(edit.length).toBe(4*48000*2+44)
  expect(edit.subarray(44,44+201*96).some(Boolean)).toBe(false)
  const midi = await save(page,'Save MIDI')
  expect(midi.toString('ascii',0,4)).toBe('MThd')
  const json = await save(page,'Save JSON')
  const data = JSON.parse(json.toString())
  expect(data.notes[0]).toMatchObject({midi:58,start:201})
  expect(data.first[0]).toMatchObject({midi:57,start:185})
  const source = await save(page,'Save source WAV')
  const file = {name:'hum.wav',mimeType:'audio/wav',buffer:source}
  const restore = () => page.getByLabel('Load melody JSON').setInputFiles({name:'a.json',mimeType:'application/json',buffer:json})
  await button(page,'New audio').click()
  await page.getByLabel('Import audio').setInputFiles(file)
  await expect(page.locator('.roll button')).toHaveCount(5)
  await restore()
  await expect(page.locator('.lab > [role=status]')).toContainText('Loaded corrections')
  expect((await save(page,'Save WAV')).equals(edit)).toBeTruthy()
  await button(page,'New audio').click()
  await page.getByLabel('Import audio').setInputFiles({...file,buffer:Buffer.from('bad')})
  await expect(page.locator('.lab > [role=status]')).toContainText('Cannot decode')
  source.fill(0,44)
  await page.getByLabel('Import audio').setInputFiles(file)
  await expect(page.locator('.empty')).toContainText('No clear melody')
  await restore()
  await expect(page.locator('.lab > [role=status]')).toContainText('different recording')
  await button(page,'Melody studio').click()
  await expect(button(page,'Play')).toBeVisible()
  expect(errors).toEqual([])
})

test('secure localhost recorder handles denied permission and synthetic microphone stream', async ({page}) => {
  await page.goto('/')
  await button(page,'Hum or import').click()
  await page.evaluate(() => {
    navigator.mediaDevices.getUserMedia = async () => { throw new DOMException('denied','NotAllowedError') }
  })
  await button(page,'Record hum').click()
  await expect(page.getByText(/Microphone unavailable/)).toBeVisible()
  await page.evaluate(() => {
    navigator.mediaDevices.getUserMedia = async () => {
      const ctx = new AudioContext()
      await ctx.resume()
      const dest = ctx.createMediaStreamDestination()
      const tone = ctx.createOscillator()
      tone.frequency.value = 220
      tone.connect(dest)
      tone.start()
      Object.assign(window,{testTrack:dest.stream.getTracks()[0]})
      return dest.stream
    }
  })
  await button(page,'Record hum').click()
  await expect(button(page,'Stop recording')).toBeEnabled()
  await page.waitForFunction(() => (window as any).testTrack.readyState === 'live')
  // Record enough frames to exceed the minimum clip duration.
  await page.waitForTimeout(900)
  await button(page,'Stop recording').click()
  await expect(page.locator('.roll button').first()).toHaveText('A3')
  expect(await page.evaluate(() => (window as any).testTrack.readyState)).toBe('ended')
})

test('offline example needs no microphone and sends no audio', async ({page}) => {
  const requests:string[] = []
  page.on('request', r => { if (/^https?:/.test(r.url())) requests.push(r.url()) })
  await page.context().setOffline(true)
  await page.goto(pathToFileURL(resolve('dist/index.html')).href)
  await button(page,'Hum or import').click()
  await button(page,'Try sample hum').click()
  await button(page,'Rebuild').click()
  await expect(page.locator('.ringing')).toHaveText('A3')
  expect(requests).toEqual([])
})
