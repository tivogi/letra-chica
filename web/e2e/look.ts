/** Pictures for the eye (FAKE=1: with the made-up recording of the tests): node e2e/look.ts <folder> <width>x<height>:<query>[:full|x,y,w,h] … */
import { chromium } from 'playwright-core'
import { preview } from 'vite'
import { faked } from './fake.ts'

const [folder, ...wanted] = process.argv.slice(2)
const server = await preview({ preview: { port: 5194 } })
const browser = await chromium.launch({ executablePath: process.env.CHROMIUM, args: ['--disable-gpu'] })
await Promise.all(
  wanted.map(async (w, i) => {
    const [size, query, how] = w.split(':') as [string, string, string?]
    const [width, height] = size.split('x').map(Number) as [number, number]
    const clip = how && how !== 'full' ? (how.split(',').map(Number) as [number, number, number, number]) : null
    const page = await browser.newPage({ viewport: { width, height }, deviceScaleFactor: clip ? 2 : 1 })
    page.on('console', (m) => ['error', 'warning'].includes(m.type()) && console.log(w, m.text().slice(0, 300)))
    page.on('pageerror', (e) => console.log(w, String(e)))
    if (process.env.FAKE) await faked(page)
    await page.goto(`http://localhost:5194/?${query}`)
    await page.waitForSelector('[data-state=ready]', { timeout: 30_000 })
    await page.waitForTimeout(query?.includes('still') ? 300 : 2200)
    await page.screenshot({ path: `${folder}/${i}.png`, fullPage: how === 'full', ...(clip && { clip: { x: clip[0], y: clip[1], width: clip[2], height: clip[3] } }) })
  }),
)
await browser.close()
await server.close()
