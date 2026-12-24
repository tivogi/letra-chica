/** The picture for shared links and the ones in the README, from the built page: node e2e/pictures.ts */
import { fileURLToPath } from 'node:url'
import { chromium } from 'playwright-core'
import { preview } from 'vite'

const PORT = 5295
const at = (path: string) => fileURLToPath(new URL(path, import.meta.url))
const server = await preview({ root: at('..'), preview: { port: PORT, strictPort: true } })
const browser = await chromium.launch({ executablePath: process.env.CHROMIUM, args: ['--disable-gpu'] })
const open = async (query: string, width: number, height: number, deviceScaleFactor = 1) => {
  const page = await browser.newPage({ viewport: { width, height }, deviceScaleFactor })
  await page.goto(`http://localhost:${PORT}/?${query}&still`)
  await page.waitForSelector('[data-state=ready]')
  await page.waitForTimeout(300)
  return page
}
const [share, page, phone, exam] = await Promise.all([open('l=en&c=usual&d=B', 1440, 756, 1200 / 1440), open('l=en&c=agency&k=a3&d=B', 1440, 900), open('l=es&c=usual&d=B', 390, 844, 2), open('l=en&c=usual&d=B', 1280, 900)])
await share.screenshot({ path: at('../public/share.png') })
await page.screenshot({ path: at('../../docs/img/page.png') })
await phone.screenshot({ path: at('../../docs/img/phone.png') })
await exam.evaluate(() => {
  document.querySelector<HTMLElement>('.exam details')!.hidden = true
  document.querySelector<HTMLElement>('.exam figure')!.style.padding = '24px'
})
await exam.locator('.exam figure').screenshot({ path: at('../../docs/img/exam.png') })
await browser.close()
await server.close()
process.exit()
