/** The picture for shared links and the ones in the README, from the built page: node e2e/pictures.ts */
import { fileURLToPath } from 'node:url'
import { open } from './open.ts'

const at = (path: string) => fileURLToPath(new URL(path, import.meta.url))
const { home, browser, close } = await open(5295)
const take = async (query: string, width: number, height: number, deviceScaleFactor = 1) => {
  const page = await browser.newPage({ viewport: { width, height }, deviceScaleFactor })
  await page.goto(`${home}?${query}&still`)
  await page.waitForSelector('[data-state=ready]')
  await page.waitForTimeout(300)
  return page
}
const share = await take('l=en&c=usual&d=B&k=u3', 1440, 756, 1200 / 1440)
await share.evaluate(() => scrollTo(0, 0))
await share.screenshot({ path: at('../public/share.png') })
await (await take('l=en&c=usual&d=B&guide', 1440, 900)).screenshot({ path: at('../../docs/img/page.png') })
await (await take('l=es&c=usual&d=B', 390, 844, 2)).screenshot({ path: at('../../docs/img/phone.png') })
await (await take('l=en&c=agency&k=a3&d=B&hear', 1440, 900)).screenshot({ path: at('../../docs/img/sides.png') })
const exam = await take('l=en&c=usual&d=B', 1280, 900)
await exam.evaluate(() => {
  document.querySelector<HTMLElement>('.exam details')!.hidden = true
  document.querySelector<HTMLElement>('.exam figure')!.style.padding = '24px'
})
await exam.locator('.exam figure').screenshot({ path: at('../../docs/img/exam.png') })
await close()
process.exit()
