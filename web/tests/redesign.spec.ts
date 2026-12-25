import { test, expect, type Page } from '@playwright/test'

const button = (page: Page, name: string) => page.getByRole('button', { name, exact: true })
const column = (page: Page, note: number) => page.getByRole('button', { name: new RegExp(`^Note ${note},`) })
const pitch = (page: Page) => page.locator('.selected h2')

async function playThenStop(page: Page, start: string, stop = 'Stop') {
  await button(page, start).click()
  await expect(page.locator('.sounding')).toHaveCount(1)
  await button(page, stop).click()
}

test('quick start follows the first edit', async ({ page }) => {
  await page.goto('/')
  const guide = page.locator('details.guide')
  const step = guide.locator('[aria-current="step"]')
  await expect(guide.getByRole('listitem'))
    .toContainText(['Press Play', 'Change a note', 'Replay edit', 'Hear original'])
  await expect(guide.getByRole('button')).toHaveCount(0)

  await expect(step).toContainText('Press Play')
  await playThenStop(page, 'Play')
  await expect(step).toContainText('Change a note')
  await button(page, '+ Raise').click()
  await expect(step).toContainText('Replay edit')
  await button(page, 'Hear pair').click()
  await expect(step).toContainText('Replay edit')
  await playThenStop(page, 'Replay edit')
  await expect(step).toContainText('Hear original')
  await playThenStop(page, 'Hear original', 'Stop original')

  await button(page, '+ Raise').click()
  await expect(step).toContainText('Replay edit')
  await button(page, 'Reset').click()
  await expect(step).toContainText('Press Play')

  await guide.getByText('Quick start', { exact: true }).click()
  await expect(guide.getByRole('list')).toBeHidden()
  await guide.getByText('Quick start', { exact: true }).click()
  await expect(guide.getByRole('list')).toBeVisible()
})

for (const width of [320, 360, 390, 768, 1366]) {
  test(`fits ${width}px with full-size buttons`, async ({ page }, info) => {
    test.skip(info.project.name === 'phone' ? width > 768 : width < 768, 'Checked in the other project')
    await page.setViewportSize({ width, height: 800 })
    await page.goto('/')
    await button(page, '+ Raise').click()
    await expect(button(page, 'Hear original')).toBeVisible()
    await page.evaluate(() => document.fonts.ready)
    // Compare with the requested width: a phone's innerWidth grows when content overflows.
    expect.soft(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(width)
    const problems = await page.locator('button:visible:not(.column)').evaluateAll((all, width) => all.flatMap(b => {
      const { left, right, height } = b.getBoundingClientRect()
      const name = b.textContent!.trim()
      return [
        ...height < 43.9 ? [`${name}: ${height}px tall`] : [],
        ...left < 0 || right > width + .5 ? [`${name}: outside the screen`] : [],
      ]
    }), width)
    expect(problems).toEqual([])
  })
}

test('phone playback bar stays reachable and covers nothing', async ({ page }, info) => {
  test.skip(info.project.name !== 'phone', 'Phone layout only')
  // Short enough that the page must scroll well past the intro.
  await page.setViewportSize({ width: 360, height: 560 })
  await page.goto('/')
  const bar = page.locator('.transport')
  const toBottom = () => page.evaluate(() => window.scrollTo(0, document.documentElement.scrollHeight))
  const gapAboveBar = (selector: string) => page.locator(selector).evaluate(item =>
    document.querySelector('.transport')!.getBoundingClientRect().top - item.getBoundingClientRect().bottom)

  await toBottom()
  await expect(button(page, 'Play')).toBeInViewport({ ratio: 1 })
  await button(page, '+ Raise').click()
  await toBottom()
  await expect(button(page, 'Replay edit')).toBeInViewport({ ratio: 1 })
  await expect(button(page, 'Hear original')).toBeInViewport({ ratio: 1 })
  await expect(button(page, 'Save WAV')).toBeInViewport({ ratio: 1 })
  expect(await gapAboveBar('.bottom')).toBeGreaterThanOrEqual(0)

  await button(page, 'Save WAV').click()
  await expect(page.locator('.studio p[role="status"]')).toContainText('Prepared')
  await toBottom()
  expect(await gapAboveBar('.studio p[role="status"]')).toBeGreaterThanOrEqual(0)

  await button(page, 'Drum editor').click()
  await expect(bar).toBeHidden()
  await button(page, 'Melody studio').click()
  await expect(bar).toBeVisible()
})

test('arrow keys edit and move from a focused column', async ({ page }) => {
  await page.goto('/')
  await column(page, 2).focus()
  const scroll = await page.evaluate(() => scrollY)
  await page.keyboard.press('ArrowUp')
  await expect(pitch(page)).toHaveText('G4 becomes A1')
  await expect(column(page, 2)).toBeFocused()
  await page.keyboard.press('ArrowDown')
  await expect(pitch(page)).toHaveText('F4 becomes B1')
  expect(await page.evaluate(() => scrollY)).toBe(scroll)

  await page.keyboard.press('ArrowRight')
  await expect(column(page, 3)).toHaveAttribute('aria-pressed', 'true')
  await expect(column(page, 3)).toBeFocused()

  // Note 9 is on the phone's second page, so its column does not exist yet.
  await column(page, 8).click()
  await column(page, 8).focus()
  await page.keyboard.press('ArrowRight')
  await expect(column(page, 9)).toHaveAttribute('aria-pressed', 'true')
  await expect(column(page, 9)).toBeFocused()
})

test('arrow keys respect the range and the playing original', async ({ page }) => {
  await page.goto('/')
  await column(page, 2).focus()
  for (let i = 0; i < 9; i++) await page.keyboard.press('ArrowUp')
  await expect(button(page, '+ Raise')).toBeDisabled()
  await expect(pitch(page)).toHaveText(/^D5 /)
  await button(page, 'Hear original').click()
  await expect(button(page, 'Stop original')).toBeVisible()
  await column(page, 2).focus()
  await page.keyboard.press('ArrowDown')
  await expect(button(page, 'Stop original')).toBeVisible()
  await button(page, 'Stop original').click()
  await expect(pitch(page)).toHaveText(/^D5 /)
})
