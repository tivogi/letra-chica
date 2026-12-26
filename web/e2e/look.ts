/** Pictures for the eye (FAKE=1: with the made-up recording of the tests): node e2e/look.ts <folder> <width>x<height>:<query>[:<ms>][:full|x,y,w,h] … */
import { faked } from './fake.ts'
import { open } from './open.ts'

const [folder, ...wanted] = process.argv.slice(2)
const { home, browser, close } = await open(5194)
for (const [i, w] of wanted.entries()) {
  const [size, query, ...how] = w.split(':') as [string, string, ...string[]]
  const [width, height] = size.split('x').map(Number) as [number, number]
  const wait = Number(how.find((x) => /^\d+$/.test(x)) ?? (query?.includes('still') ? 300 : 2200))
  const box = how.find((x) => x.includes(','))?.split(',').map(Number) as [number, number, number, number] | undefined
  const page = await browser.newPage({ viewport: { width, height }, deviceScaleFactor: box ? 2 : 1, isMobile: width < 500, hasTouch: width < 500 })
  page.on('console', (m) => ['error', 'warning'].includes(m.type()) && console.log(w, m.text().slice(0, 300)))
  page.on('pageerror', (e) => console.log(w, String(e)))
  if (process.env.FAKE) await faked(page)
  await page.goto(`${home}?${query}`)
  await page.waitForSelector('[data-state=ready]', { timeout: 30_000 })
  await page.waitForTimeout(wait)
  await page.screenshot({ path: `${folder}/${i}.png`, fullPage: how.includes('full'), ...(box && { clip: { x: box[0], y: box[1], width: box[2], height: box[3] } }) })
  await page.close()
}
await close()
process.exit()
