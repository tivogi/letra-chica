/**
 * The built page in a real browser: the law of each date, the thread, the form, the keyboard, both
 * languages, every size, what happens when the data is missing, and the promise that nothing is sent.
 * `npm run e2e`, after `npm run build`. CHROMIUM can point to the browser. No graphics card needed.
 */
import { strict as assert } from 'node:assert'
import { readFileSync } from 'node:fs'
import { createServer, type ServerResponse } from 'node:http'
import { createRequire } from 'node:module'
import type { Browser, BrowserContextOptions, Page } from 'playwright-core'
import { verdict } from '../src/rules.ts'
import { recording } from '../src/steps.ts'
import { book, faked, longWinded, unknown } from './fake.ts'
import { open as start } from './open.ts'

const { home: HOME, browser, close } = await start(5209)
const axe = readFileSync(createRequire(import.meta.url).resolve('axe-core/axe.min.js'), 'utf8')
const PHONE = { viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true }

interface Visit {
  page: Page
  asked: string[]
  errors: string[]
}
async function visit(browser: Browser, query = '?l=es&still', options: BrowserContextOptions = {}, before?: (p: Page) => Promise<unknown>): Promise<Visit> {
  const context = await browser.newContext({ viewport: { width: 1280, height: 800 }, ...options })
  context.setDefaultTimeout(8000)
  const page = await context.newPage()
  const asked: string[] = []
  const errors: string[] = []
  context.on('request', (r) => {
    if (r.method() !== 'GET' || !r.url().startsWith(HOME)) asked.push(`${r.method()} ${r.url()}`)
  })
  page.on('pageerror', (e) => errors.push(String(e)))
  page.on('console', (m) => ['error', 'warning'].includes(m.type()) && errors.push(m.text()))
  if (!query.includes('guide')) await context.addInitScript(() => localStorage.setItem('letra-chica-seen', '1')) // the first visit has its own check
  await before?.(page)
  await page.goto(HOME + query)
  await page.waitForSelector('body:not([data-state=loading])')
  await page.evaluate(() => document.fonts.ready)
  return { page, asked, errors }
}
const text = (page: Page, what: string) => page.locator(what).first().innerText()
const mark = (page: Page) => page.locator('.open .big text').allTextContents().then((w) => w.join(' '))
const open = (page: Page) => page.locator('.clause.open').getAttribute('data-id')
const settle = (page: Page) => page.waitForFunction(() => document.body.dataset.sewing === 'no')
const twice = (page: Page) => page.evaluate(() => new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done))))

/** How far the ends of the thread are from the words they belong to. */
const loose = (page: Page) =>
  page.evaluate(() => {
    const words = document.querySelector('.open .words.sewn') ?? [...document.querySelectorAll('.open .text select, .open .text input')].at(-1)!
    const cited = document.querySelector('#cited')
    const paths = [...document.querySelectorAll('#thread .stitch')].map((e) => e.getBoundingClientRect())
    const far = (e: Element) => Math.min(...[...e.getClientRects()].flatMap((r) => paths.map((p) => Math.abs(p.top - r.bottom) + Math.max(0, r.left - p.left, p.right - r.right))))
    return { contract: far(words), law: cited ? far(cited) : null, stitches: paths.length }
  })

const checks: Record<string, (browser: Browser) => Promise<string>> = {
  async 'the same clause falls or stands with its date'(browser) {
    const { page, errors, asked } = await visit(browser, '?l=es&c=usual&d=A')
    const seen: string[] = []
    for (const d of ['A', 'B', 'C', 'D', 'E']) {
      await page.click(`[data-day=${d}]`)
      await settle(page)
      seen.push(await mark(page))
      assert.equal(await page.locator('[data-day][aria-pressed=true]').getAttribute('data-day'), d)
      const { contract, law } = await loose(page)
      assert.ok(contract < 6 && law! < 6, `the thread is ${contract} and ${law} px away on ${d}`)
    }
    assert.deepEqual(seen, ['NO VALE', 'NO VALE', 'NO VALE', 'PERMITIDA', 'PERMITIDA'])
    assert.deepEqual([errors, asked], [[], []])
    return seen.join(', ')
  },

  async 'every clause of every contract prints its own law'(browser) {
    let shown = 0
    await Promise.all(
      book.contracts.map(async (c) => {
        const { page, errors } = await visit(browser, `?l=en&still&c=${c.id}&d=A`)
        for (const d of Object.keys(book.days))
          for (const k of c.clauses) {
            await page.click(`[data-day=${d}]`)
            await page.click(`[data-id=${k.id}] .pick`)
            const day = book.days[d as 'A']
            const quote = await text(page, '#slip blockquote .exact')
            const found = book.passages.find((p) => p.from <= day && (!p.to || day < p.to) && p.text.es.startsWith(quote.trim()))
            assert.ok(found, `${c.id}/${k.id} on ${d}: ${quote}`)
            assert.ok(found.text.en.includes(await text(page, '#cited')))
            assert.ok(k.text.includes(await text(page, '.open .words.sewn')))
            shown++
          }
        assert.deepEqual(errors, [])
      }),
    )
    return `${shown} rulings`
  },

  async 'the animation ends in the same picture as without it'(browser) {
    const [a, b] = await Promise.all([visit(browser, '?l=es&c=agency&k=a3&d=B'), visit(browser, '?l=es&c=agency&k=a3&d=B&still')])
    await settle(a.page)
    await a.page.waitForTimeout(500)
    const [moved, still] = await Promise.all([a, b].map((v) => v.page.locator('#thread').innerHTML()))
    assert.equal(moved, still)
    assert.equal(await a.page.evaluate(() => document.getAnimations().filter((x) => x.playState === 'running').length), 0)
    return 'equal'
  },

  async 'from the keyboard, and the focus is never lost'(browser) {
    const { page } = await visit(browser, '?l=es&still&c=agency')
    await page.locator('[data-id=a1] .pick').focus()
    await page.keyboard.press('Tab')
    assert.equal(await page.evaluate(() => (document.activeElement as HTMLElement).dataset.do), 'hear')
    await page.keyboard.press('Tab')
    await page.keyboard.press('Enter')
    assert.equal(await open(page), 'a2')
    assert.equal(await page.evaluate(() => document.activeElement?.closest('li')?.getAttribute('data-id')), 'a2')
    await page.locator('[data-do=next]').focus()
    await page.keyboard.press('Enter')
    assert.equal(await open(page), 'a3')
    assert.equal(await page.evaluate(() => document.activeElement?.closest('li')?.getAttribute('data-id')), 'a3')
    await page.locator('[data-day=C]').focus()
    await page.keyboard.press('Enter')
    assert.equal(await page.evaluate(() => (document.activeElement as HTMLElement).dataset.day), 'C')
    assert.match(await page.locator('#status').textContent().then(String), /^No vale en parte\. /)
    for (const c of ['owner', 'yours', 'agency']) {
      await page.locator(`.tabs [data-contract=${c}]`).focus()
      await page.keyboard.press('Enter')
      assert.equal(await page.evaluate(() => (document.activeElement as HTMLElement).dataset.contract), c)
    }
    await page.click('[data-id=a9] .pick')
    await page.locator('[data-do=next]').press('Enter')
    assert.equal(await open(page), 'a1', 'after the last one comes the first')
    await page.locator('[data-l=en]').focus()
    await page.keyboard.press('Enter')
    assert.equal(await page.evaluate(() => (document.activeElement as HTMLElement).dataset.l), 'en')
    assert.equal(await page.evaluate(() => document.documentElement.lang), 'en')
    return 'clauses, dates and language'
  },

  async 'your own contract is judged while you type'(browser) {
    const { page, asked, errors } = await visit(browser, '?l=es&still')
    await page.click('.mine')
    assert.equal(await page.locator('.sheet .stamp').count(), 0, 'nothing is stamped before anything is said')
    assert.match(await text(page, '#tally'), /^0 de \d+ respondidas/)
    await page.fill('[data-blank="deposit.months"]', '3')
    assert.equal(await open(page), 'deposit')
    assert.match(await text(page, '#hearing'), /Completá lo que falta/)
    await page.selectOption('[data-blank="deposit.back"]', 'not_said')
    assert.equal(await mark(page), 'PERMITIDA')
    assert.match(await text(page, '#tally'), /^1 de \d+ respondidas/)
    await page.fill('#signed-on', '2021-08-15')
    assert.equal(await mark(page), 'NO VALE EN PARTE')
    assert.match(await text(page, '[data-day=B]'), /^ago 2021/, 'the card has the date that was typed')
    await page.fill('#signed-on', '2018-03-01')
    assert.match(await text(page, '#hearing'), /depende de cuánto dura/)
    await page.fill('[data-blank="deposit.months"]', '')
    assert.match(await text(page, '#hearing'), /Completá lo que falta/)
    for (const [name, n] of [['deposit.months', '999999999'], ['term.months', '0'], ['rise.every', '-3']] as const) {
      await page.fill(`[data-blank="${name}"]`, n)
      assert.match(await text(page, '#hearing'), /poné un número entre/, `${name} ${n}`)
      assert.equal(await page.getAttribute(`[data-blank="${name}"]`, 'aria-invalid'), 'true')
      assert.equal(await mark(page), '')
    }
    await page.selectOption('[data-blank="demand.what"]', 'lock')
    assert.equal(await mark(page), 'NO VALE')
    for (const [typed, said] of [['2014-01-01', /1 de agosto de 2015/], ['2031-01-01', /Elegí una fecha anterior/], ['', /Falta la fecha/]] as const) {
      await page.fill('#signed-on', typed)
      assert.match(await text(page, '#early'), said)
      assert.equal(await page.locator('.sheet .stamp').count(), 0)
      assert.ok(await page.locator('[data-do=next]').isVisible(), 'and there is a way to go on')
    }
    await page.click('[data-day=C]')
    assert.equal(await page.inputValue('#signed-on'), book.days.C)
    assert.ok(await page.locator('#early').isHidden())
    await page.click('[data-l=en]')
    assert.equal(await page.inputValue('[data-blank="demand.what"]'), 'lock', 'what was typed stays')
    assert.ok(!page.url().includes('lock'), 'and does not go to the address')
    await page.reload()
    await page.waitForSelector('[data-state=ready]')
    assert.equal(await page.inputValue('[data-blank="demand.what"]'), 'lock', 'nor is it lost when the page is loaded again')
    const other = await visit(browser, '?l=es&still&c=yours')
    assert.equal(await other.page.inputValue('[data-blank="demand.what"]'), '', 'but another window starts empty')
    assert.deepEqual([asked, errors], [[], []])
    return 'typed, judged, not sent'
  },

  async 'every choice of the form gets an answer on every date'(browser) {
    const { page, errors } = await visit(browser, '?l=es&still&c=yours')
    const fields = await page.locator('select[data-blank]').evaluateAll((all) => all.map((e) => [(e as HTMLElement).dataset.blank!, [...(e as HTMLSelectElement).options].map((o) => o.value)] as const))
    let n = 0
    for (const d of ['B', 'E']) {
      await page.click(`[data-day=${d}]`)
      for (const [name, options] of fields)
        for (const o of options) {
          await page.selectOption(`[data-blank="${name}"]`, o)
          assert.ok((await text(page, '#hearing')).length > 20, `${name}=${o}`)
          n++
        }
    }
    assert.deepEqual(errors, [])
    return `${n} choices`
  },

  async 'the address opens the same page'(browser) {
    const { page } = await visit(browser, '?l=es&still')
    await page.click('[data-contract=owner]')
    await page.click('[data-id=o5] .pick')
    await page.click('[data-day=C]')
    const said = await text(page, '#hearing')
    const again = await visit(browser, page.url().slice(HOME.length))
    assert.equal(await text(again.page, '#hearing'), said)
    assert.ok(await again.page.locator('[data-id=o5]').evaluate((e) => e.getBoundingClientRect().top < innerHeight && e.getBoundingClientRect().bottom > 0))
    const wrong = await visit(browser, '?l=es&still&c=nothing&k=zz&d=Q')
    assert.equal(await open(wrong.page), book.contracts[0]!.clauses[0]!.id)
    assert.deepEqual(wrong.errors, [])
    return 'also when it is wrong'
  },

  async 'the words of a contract can be selected, and pressing them opens the clause'(browser) {
    const { page } = await visit(browser, '?l=es&still&c=agency')
    await page.locator('[data-id=a2]').scrollIntoViewIfNeeded()
    const box = (await page.locator('[data-id=a2] .text').boundingBox())!
    await page.mouse.move(box.x + 5, box.y + 14)
    await page.mouse.down()
    await page.mouse.move(box.x + 220, box.y + 14, { steps: 4 })
    await page.mouse.up()
    assert.ok((await page.evaluate(() => String(getSelection()))).length > 8)
    assert.equal(await open(page), 'a1', 'selecting is not pressing')
    await page.mouse.click(box.x + 60, box.y + 14)
    await page.mouse.click(box.x + 60, box.y + 14)
    assert.equal(await open(page), 'a2')
    return 'both'
  },

  async 'on a phone the date stays in view all the way down'(browser) {
    const { page } = await visit(browser, '?l=es&still&c=agency&k=a8', PHONE)
    const strip = await page.locator('#dates').boundingBox()
    assert.ok(Math.abs(strip!.y) < 1 && strip!.height < 70, JSON.stringify(strip))
    const clause = await page.locator('[data-id=a8] .pick').boundingBox()
    assert.ok(clause!.y >= strip!.height - 1, 'and it does not cover the clause')
    await page.locator('[data-day=E]').tap()
    assert.equal(await page.getAttribute('[data-day=E]', 'aria-pressed'), 'true')
    return `${strip!.height} px`
  },

  async 'with letters twice as big nothing is cut'(browser) {
    for (const width of [390, 1440]) for (const c of ['agency', 'yours']) {
      const { page } = await visit(browser, `?l=es&still&d=B&c=${c}`, { viewport: { width, height: 900 } }, async (p) => {
        await (await p.context().newCDPSession(p)).send('Page.setFontSizes', { fontSizes: { standard: 32, fixed: 26 } })
      })
      assert.equal(await page.evaluate(() => getComputedStyle(document.documentElement).fontSize), '32px')
      const bad = await page.evaluate(() => {
        const out = document.documentElement.scrollWidth > innerWidth ? ['scrolls sideways'] : []
        for (const e of document.querySelectorAll<HTMLElement>('button, h1, h2, h3, .kind, .text, .deed, .ruling, .slip'))
          if (e.getClientRects().length && !e.classList.contains('unseen') && (e.scrollWidth > e.clientWidth + 2 || e.getBoundingClientRect().right > innerWidth + 1)) out.push(`${e.className || e.tagName} ${e.textContent?.slice(0, 30)}`)
        return out
      })
      assert.deepEqual(bad, [], `${width} ${c}`)
    }
    return 'two sizes'
  },

  async 'on a phone the law opens under its clause and nothing jumps'(browser) {
    const { page } = await visit(browser, '?l=es&still&c=agency&d=B', PHONE)
    const top = (id: string) => page.locator(`[data-id=${id}]`).evaluate((e) => e.getBoundingClientRect().top)
    await page.locator('[data-id=a4]').scrollIntoViewIfNeeded()
    const before = await top('a4')
    const words = (await page.locator('[data-id=a4] .text').boundingBox())!
    await page.touchscreen.tap(words.x + 60, words.y + 40)
    assert.ok(Math.abs((await top('a4')) - before) < 2, 'the clause that was pressed stays in place')
    assert.ok(await page.locator('[data-id=a4] #slip').count())
    await twice(page)
    const { contract, law } = await loose(page)
    assert.ok(contract < 6 && law! < 6)
    await page.locator('[data-do=next]').tap()
    assert.equal(await open(page), 'a5')
    await page.setViewportSize({ width: 1280, height: 800 })
    await page.waitForFunction(() => document.querySelector('#law #hearing'))
    await twice(page)
    assert.ok((await loose(page)).law! < 6, 'and turning it to a wide one sews it again')
    return 'stays in place'
  },

  async 'fits every screen in both languages'(browser) {
    const sizes = [[320, 640], [360, 740], [390, 844], [844, 390], [768, 1024], [999, 700], [1000, 700], [1024, 768], [1240, 800], [1300, 800], [1440, 900], [1920, 1080]] as const
    await Promise.all(sizes.map(async ([width, height]) => {
      for (const l of ['es', 'en']) for (const c of ['usual', 'agency', 'yours']) {
        const { page } = await visit(browser, `?l=${l}&still&d=B&c=${c}`, { viewport: { width, height } })
        const bad = await page.evaluate(() => {
          const out: string[] = []
          if (document.documentElement.scrollWidth > innerWidth) out.push('scrolls sideways')
          const shown = [...document.querySelectorAll<HTMLElement>('button, select, input, summary, .fate, .named, .when, .stamp, h1, h2, h3, .kind')].filter((e) => {
            const s = getComputedStyle(e)
            return s.visibility === 'visible' && e.getClientRects().length > 0 && !e.classList.contains('unseen') && s.position !== 'absolute'
          })
          const boxes = shown.map((e) => [e, e.getBoundingClientRect()] as const)
          for (const [e, b] of boxes) {
            const name = `${e.className || e.tagName} ${e.textContent?.slice(0, 30)}`
            if (b.left < -0.5 || b.right > innerWidth + 0.5) out.push(`${name} is outside`)
            if (e.scrollWidth > e.clientWidth + 1 && e.clientWidth && !/SELECT|INPUT/.test(e.tagName)) out.push(`${name} is cut: ${e.scrollWidth} in ${e.clientWidth}`)
            if (e.matches('button, summary') && b.height < 43.5) out.push(`${name} is small: ${b.height}`)
          }
          const leaves = boxes.filter(([e]) => e.matches('button, select, input, .stamp, h1, .kind') && !e.closest('.whole .top'))
          for (const [i, [e, a]] of leaves.entries()) for (const [f, b] of leaves.slice(i + 1))
            if (!e.contains(f) && !f.contains(e) && Math.min(a.right, b.right) - Math.max(a.left, b.left) > 1 && Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top) > 1 && !e.closest('#law, .open') === !f.closest('#law, .open'))
              out.push(`${e.textContent} touches ${f.textContent}`)
          return out
        })
        assert.deepEqual(bad, [], `${width}x${height} ${l} ${c}`)
        await page.context().close()
      }
    }))
    return `${sizes.length} sizes`
  },

  async 'accessible: the contracts, the form, the phone and everything that opens'(browser) {
    const views: [string, BrowserContextOptions][] = [['?l=es&still&c=agency&d=B', {}], ['?l=en&still&c=owner&d=C&k=o5', {}], ['?l=es&still&c=yours', {}], ['?l=en&still&c=usual', PHONE], ['?l=es&still&c=agency&k=a3&d=B&hear', {}], ['?l=en&still&c=owner&k=o5&d=C&hear', PHONE], ['?l=es&still&guide', {}]]
    await Promise.all(views.map(async ([query, options]) => {
      const { page } = await visit(browser, query, options)
      for (const s of await page.locator(query.includes('hear') ? '.scene summary' : 'summary').all()) await s.click()
      await page.evaluate(axe)
      const found = await page.evaluate(() => (window as unknown as { axe: { run(): Promise<{ violations: { id: string; nodes: { html: string; failureSummary: string }[] }[] }> } }).axe.run())
      assert.deepEqual(found.violations.map((v) => `${v.id}: ${v.nodes[0]!.html} ${v.nodes[0]!.failureSummary}`), [], query)
    }))
    return `${views.length} views`
  },

  async 'a quote that is not in the law is struck out, and what a model wrote is only text'(browser) {
    const { page, errors } = await visit(browser, '?l=es&still&c=usual&d=B', {}, faked)
    await page.click('[data-do=hear]')
    const [first, second] = [page.locator('.tenant .try').nth(0), page.locator('.tenant .try').nth(1)]
    assert.match(await first.innerText(), /una frase inventada para probar.*no está en la ley/s)
    assert.ok(await first.locator('q.struck').count())
    assert.match(await second.innerText(), /<b>texto<\/b> de prueba.*palabra por palabra/s)
    assert.equal(await page.locator('.scene .argument b, .scene .argument i, .scene dd u').count(), 0)
    assert.match(await text(page, '.landlord'), /demasiado corta.*No encontró una cita/s)
    assert.match(await text(page, '.judge'), /Depende.*<u>pide<\/u> 2 meses.*deja 1 mes.*<i>opinión<\/i> de prueba según la \(artículo 1196\).*Tardó 3 s/s)
    assert.equal(await page.locator('.scene mark').count(), 1, 'only what stands is sewn')
    assert.deepEqual(errors, [])
    return 'struck out'
  },

  async 'both sides are heard step by step, in 12 to 20 seconds'(browser) {
    const { page, errors, asked } = await visit(browser, '?l=es&c=agency&k=a3&d=B')
    await settle(page)
    const from = Date.now()
    await page.click('[data-do=hear]')
    const seen: string[] = []
    await page.exposeFunction('told', (words: string) => seen.push(words))
    await page.evaluate(() => new MutationObserver(() => (window as unknown as { told(x: string): void }).told(document.querySelector('.now')!.textContent!)).observe(document.querySelector('.now')!, { childList: true }))
    assert.equal(await page.locator('.judge').evaluate((e) => getComputedStyle(e).visibility), 'hidden', 'the opinion waits for its turn')
    assert.equal(await page.locator('.ruled').evaluate((e) => getComputedStyle(e).visibility), 'hidden')
    await page.waitForSelector('.scene[data-state=done]', { timeout: 30_000 })
    const took = (Date.now() - from) / 1000
    assert.ok(took > 11 && took < 22, `${took} s`)
    const order = ['Habla por la inquilina', 'Se busca su cita', 'Habla por la inmobiliaria', 'Opina el juez', 'Decide la regla', 'Listo'].map((x) => seen.findIndex((s) => s.startsWith(x)))
    assert.deepEqual(order, [...order].sort((a, b) => a - b), seen.join(' | '))
    assert.ok(!order.slice(1).includes(-1), seen.join(' | '))
    assert.equal(await page.locator('.scene .yet').count(), 0, 'and all of it stays to be read')
    assert.match(await text(page, '.ruled'), /regla escrita.*artículo 1196.*un debate como este acertó \d+ de cada 100/s)
    const loosest = await page.evaluate(() => Math.max(...[...document.querySelectorAll('.scene mark')].map((m) => {
      const lines = [...m.getClientRects()]
      return Math.min(...[...document.querySelectorAll('.scene .stitch')].map((p) => p.getBoundingClientRect()).flatMap((p) => lines.map((r) => Math.abs(p.top - r.bottom))))
    })))
    assert.ok(loosest < 6, `a thread is ${loosest} px away from its words`)
    await page.click('[data-scene=exam]')
    assert.equal(await page.locator('.scene').evaluate((e) => (e as HTMLDialogElement).open), false)
    await page.waitForFunction(() => Math.abs(document.querySelector('#exam')!.getBoundingClientRect().top) < 60)
    assert.deepEqual([errors, asked], [[], []])
    return `${took.toFixed(1)} s`
  },

  async 'a hearing can be paused, skipped, heard again and left'(browser) {
    const { page, errors } = await visit(browser, '?l=en&c=owner&k=o5&d=C')
    await settle(page)
    await page.locator('[data-do=hear]').focus()
    await page.keyboard.press('Enter')
    await page.waitForTimeout(2600)
    await page.click('[data-scene=play]')
    const frozen = () => page.evaluate(() => [document.querySelector('.now')!.textContent, document.querySelectorAll('.seam .sewn').length, document.querySelector('.scene')!.getAnimations({ subtree: true }).map((a) => [a.playState, a.currentTime])])
    await page.waitForTimeout(100) // a browser needs a frame to stop
    const was = await frozen()
    await page.waitForTimeout(1500)
    assert.deepEqual(await frozen(), was, 'nothing moves while it is paused')
    assert.equal(await text(page, '[data-scene=play]'), 'Go on')
    await page.click('[data-scene=play]')
    await page.waitForFunction((n) => document.querySelectorAll('.seam .sewn').length > n, was[1] as number)
    await page.locator('[data-scene=skip]').focus()
    await page.keyboard.press('Enter')
    await page.waitForSelector('.scene[data-state=done]', { timeout: 1500 })
    assert.equal(await page.evaluate(() => (document.activeElement as HTMLElement).dataset.scene), 'play', 'the focus is not lost with the button')
    assert.equal(await page.locator('.scene .yet').count(), 0)
    assert.ok(await page.locator('.ruled .stamp').isVisible())
    await page.keyboard.press('Enter')
    await page.waitForSelector('.scene[data-state=playing]')
    await page.keyboard.press('Escape')
    await page.waitForFunction(() => !document.querySelector<HTMLDialogElement>('.scene')!.open)
    assert.equal(await page.evaluate(() => (document.activeElement as HTMLElement).dataset.do), 'hear', 'back where it was')
    await page.waitForTimeout(400)
    assert.deepEqual(errors, [])
    return 'all four'
  },

  async 'your own contract goes the same road without voices'(browser) {
    const { page, errors } = await visit(browser, '?l=es&still&c=yours')
    await page.fill('[data-blank="deposit.months"]', '2.5')
    await page.selectOption('[data-blank="deposit.back"]', 'not_said')
    await page.fill('#signed-on', '2021-08-15')
    await page.click('[data-do=hear]')
    const said = await text(page, '.papers')
    assert.match(said, /Dejo 2,5 meses de alquiler como depósito/)
    assert.match(said, /Regla sobre .*artículo 1196/s)
    assert.match(said, /15 de agosto de 2021/)
    assert.equal(await page.locator('.scene .tenant, .scene .judge').count(), 0)
    assert.ok(await page.locator('.ruled .stamp').isVisible())
    assert.ok(!/IA/.test(await text(page, '.scene')), 'and it does not speak of models')
    assert.deepEqual(errors, [])
    return 'what you wrote, the rule, the law, the stamp'
  },

  async 'the first visit is led once, in three beats'(browser) {
    const { page } = await visit(browser, '?l=es&guide')
    const beats = () => page.locator('.beat').allInnerTexts()
    assert.deepEqual((await beats()).map((x) => x.replace(/\s+/g, ' ')).map((x) => x.slice(0, 12)), ['1 Esto dice ', '3 Por eso ll', '2 Esto decía'])
    await settle(page)
    await page.waitForTimeout(500)
    assert.equal(await page.evaluate(() => document.getAnimations().filter((x) => x.playState === 'running').length), 0)
    const { contract, law } = await loose(page)
    assert.ok(contract < 6 && law! < 6)
    await page.click('[data-day=D]')
    assert.deepEqual(await beats(), [], 'whoever does something knows how it goes')
    const kept = await page.evaluate(() => Object.entries(localStorage))
    assert.deepEqual(kept, [['letra-chica-seen', '1']], 'and that is all that stays')
    const { page: phone } = await visit(browser, '?l=en&guide&still', PHONE)
    const down = await phone.locator('.beat').evaluateAll((all) => all.map((e) => [e.textContent!.trim()[0], e.getBoundingClientRect().top] as const))
    assert.deepEqual([...down].sort((a, b) => a[1] - b[1]).map((x) => x[0]), ['1', '2', '3'], 'numbered as they are read')
    return 'three beats'
  },

  async 'live: the same view, fed by a program of this computer'(browser) {
    let hold: ServerResponse | null = null
    const calls: string[] = []
    const program = createServer((q, r) => {
      calls.push(q.url!)
      r.writeHead(200, { 'Content-Type': 'text/event-stream', 'Access-Control-Allow-Origin': '*' })
      r.flushHeaders()
      hold = r
    })
    await new Promise<void>((done) => program.listen(0, () => done()))
    const at = `http://localhost:${(program.address() as { port: number }).port}`
    const tell = (name: string, data: unknown) => hold!.write(`event: ${name}\ndata: ${JSON.stringify(data)}\n\n`)
    // The published page may not talk to it (see the end). Here the policy is off and the page asks this program.
    const allowed = async (p: Page) => {
      await p.route(HOME + 'assets/*.js', async (r) => {
        const got = await r.fetch()
        await r.fulfill({ response: got, body: (await got.text()).replaceAll('http://localhost:8765', at) })
      })
    }
    const { page, errors } = await visit(browser, '?l=es&c=agency&k=a3&d=B&live', { bypassCSP: true }, allowed)
    await page.click('[data-do=hear]')
    assert.match(await text(page, '.kindof'), /en vivo/)
    await page.waitForFunction(() => /pensando: 1 s/.test(document.querySelector('.now')!.textContent!))
    assert.deepEqual(calls, ['/hear?contract=agency&clause=a3&day=2021-06-01'])
    tell('reader', { topics: [{ es: 'Depósito de garantía', en: 'Deposit' }], words: [] })
    await page.waitForSelector('.read .hand:not(.yet)')
    tell('argument', { side: 'tenant', unit: '1196.b', quote: 'palabras que no están en ninguna ley', argument: '<img src=x> primera prueba', seconds: 12.6 })
    await page.waitForSelector('.tenant .try .argument')
    assert.match(await text(page, '.tenant .try'), /<img src=x> primera prueba.*Tardó 13 s/s)
    tell('check', { side: 'tenant', reason: 'not_literal' })
    await page.waitForSelector('.tenant q.struck')
    const quote = book.passages.find((p) => p.unit === '1196.b' && p.from <= book.days.B && p.to! > book.days.B)!.sewn.es
    tell('argument', { side: 'tenant', unit: '1196.b', quote, argument: 'Segunda prueba.', seconds: 9 })
    tell('check', { side: 'tenant', reason: 'ok' })
    tell('argument', { side: 'landlord', unit: '1196.b', quote, argument: 'Otra voz.', seconds: 9 })
    tell('check', { side: 'landlord', reason: 'ok' })
    tell('judge', { verdict: 'stands', unit: '1196.b', reason: 'Porque sí.', seconds: 8 })
    tell('ruling', { verdict: 'void', part: true, units: ['1196.b'], why: { es: 'x', en: 'x' } })
    await page.waitForSelector('.scene[data-state=done]', { timeout: 30_000 })
    assert.equal(await page.locator('.scene mark').count(), 1, 'both sides are sewn to the same words')
    assert.match(await text(page, '.ruled'), /dijo otra cosa/)
    await page.waitForTimeout(300)
    assert.equal(calls.length, 1, 'and it does not ask twice')
    // The program is not there: it says so, and the recording is one press away.
    await page.click('[data-scene=play]')
    await page.waitForFunction(() => /pensando/.test(document.querySelector('.now')!.textContent!))
    while (calls.length < 2) await page.waitForTimeout(50)
    tell('error', { why: 'ollama' })
    await page.waitForSelector('.lost')
    await page.click('[data-scene=recording]')
    assert.match(await text(page, '.kindof'), /grabadas/)
    assert.deepEqual(errors, [])
    const published = await visit(browser, '?l=es&still&c=agency&k=a3&d=B&live')
    await published.page.click('[data-do=hear]')
    await published.page.waitForSelector('.lost')
    assert.ok(published.errors.some((e) => /Content Security Policy/.test(e)), 'the published page may not talk to it')
    program.closeAllConnections()
    program.close()
    return 'step by step'
  },

  async 'the exam is told with its own numbers, the bad ones too'(browser) {
    const { page } = await visit(browser)
    const { right, first, questions, systems } = book.exam
    assert.match(await text(page, '.exam .lead'), new RegExp(`${right} de ${questions}`))
    assert.match(await text(page, '.exam .said'), new RegExp(`acertó ${first.right} de ${first.questions}`))
    assert.match(await text(page, '.exam .said'), new RegExp(`Acertó ${Math.round(100 * systems.debate!.right)} de cada 100`))
    assert.equal(await page.locator('.exam .row').count(), Object.keys(systems).length)
    return `${right} of ${questions}`
  },

  async 'every recording says what was recorded, of the date on screen'(browser) {
    let tries = 0
    await Promise.all(book.contracts.map(async (c) => {
      const { page, errors } = await visit(browser, `?l=es&still&c=${c.id}&d=A`)
      for (const d of ['A', 'B', 'E'] as const) for (const k of c.clauses) {
        await page.click(`[data-day=${d}]`)
        await page.click(`[data-id=${k.id}] .pick`)
        await page.click('[data-do=hear]')
        const said = (await text(page, '.papers')).replace(/\s+/g, ' ')
        const recorded = k.said[d].arguments
        const v = verdict(book, k.points, { day: book.days[d], business: c.business, adhesion: c.adhesion, years: c.months / 12 })!
        assert.equal(await page.locator('.seam .sewn').count(), recording(book, k, d, v)!.length)
        for (const a of recorded.filter((a) => a.reason === 'ok')) assert.ok(said.includes(a.argument.replace(/\s+/g, ' ')) || /\[/.test(a.argument), a.argument)
        assert.equal(await page.locator('.struck').count(), recorded.filter((a) => a.reason !== 'ok').length)
        assert.equal(await page.locator('.stood').count(), recorded.filter((a) => a.reason === 'ok').length)
        const agreed = k.said[d].model === v.judged[0].ruling
        assert.match(said, agreed ? /dijo lo mismo/ : /dijo otra cosa/)
        tries += recorded.length
        await page.click('[data-scene=close]')
      }
      assert.deepEqual(errors, [])
    }))
    return `${tries} tries`
  },

  async 'an older contract is told about the law of evictions that came later'(browser) {
    const { page } = await visit(browser, '?l=es&still&c=owner&k=o7&d=D')
    assert.match(await text(page, '.later'), /15 de diciembre de 2026.*27\.831/)
    await page.click('[data-day=E]')
    assert.equal(await page.locator('.later').count(), 0, 'not when it was signed after it')
    await page.click('[data-day=D]')
    await page.click('[data-id=o4] .pick')
    assert.equal(await page.locator('.later').count(), 0, 'nor in a clause that it does not touch')
    return 'only where it matters'
  },

  async 'what no rule looks at is not checked, never allowed'(browser) {
    const { page, errors } = await visit(browser, '?l=es&still&c=agency&d=B', {}, unknown)
    for (const id of ['a1', 'a2', 'a3']) {
      await page.click(`[data-id=${id}] .pick`)
      assert.equal(await mark(page), 'SIN REVISAR', id)
      assert.match(await text(page, '.means'), /^Sin revisar\..*Puede valer o no/)
      assert.deepEqual(await page.locator('[data-day] .fate').allInnerTexts().then((all) => [...new Set(all.map((x) => x.trim()))]), ['Sin revisar'])
      assert.equal(await page.locator('#thread path').count(), 0, 'and nothing is sewn to a law')
    }
    assert.match(await text(page, '.also'), /Servicios: permitida/, 'a part that has a rule keeps its answer')
    assert.match(await text(page, '#tally'), /3 sin revisar/)
    assert.equal(await page.locator('.legend .stamp.unchecked').count(), 1)
    await page.click('[data-do=hear]')
    assert.match(await text(page, '.papers'), /No hay una regla escrita/)
    assert.equal(await page.locator('.scene .stamp.unchecked').count(), 1)
    assert.ok(!/Permitida/.test(await text(page, '.scene')))
    assert.deepEqual(errors, [])
    return 'three ways of not knowing'
  },

  async 'long reasons fit, in the column and in the two sides'(browser) {
    let seen = 0
    for (const [width, height] of [[390, 844], [768, 1024], [1440, 900]] as const) for (const l of ['es', 'en']) {
      const { page } = await visit(browser, `?l=${l}&still&c=agency&d=B`, { viewport: { width, height } }, longWinded)
      for (const id of ['a1', 'a3', 'a5', 'a7']) {
        await page.click(`[data-id=${id}] .pick`)
        await page.click('[data-do=hear]')
        const bad = await page.evaluate(() => {
          const out = document.documentElement.scrollWidth > innerWidth ? ['scrolls sideways'] : []
          const stage = document.querySelector('.stage')!
          if (stage.scrollWidth > stage.clientWidth) out.push('the papers scroll sideways')
          for (const e of document.querySelectorAll<HTMLElement>('.ruling > *, .slip, .also li, .papers > section, .papers p, .papers h3, .scene button')) {
            const b = e.getBoundingClientRect()
            if (b.width && !e.closest('.unseen, .read h3') && (e.scrollWidth > e.clientWidth + 1 && getComputedStyle(e).display !== 'inline' || b.right > innerWidth + 0.5)) out.push(`${e.className || e.tagName} ${e.textContent!.slice(0, 40)}`)
          }
          const large = document.querySelector('.ruling h3')!
          if (large.lastChild!.textContent!.length > 180) out.push('the whole reason is in large letters')
          return out
        })
        assert.deepEqual(bad, [], `${width} ${l} ${id}`)
        assert.match(await text(page, '.ruling .goes'), /consum/)
        await page.keyboard.press('Escape')
        seen++
      }
      await page.context().close()
    }
    return `${seen} times`
  },

  async 'the two sides fit every screen, with letters twice as big too'(browser) {
    const sizes = [[320, 640, 16], [390, 844, 16], [844, 390, 16], [768, 1024, 16], [1000, 700, 16], [1440, 900, 16], [390, 844, 32], [1440, 900, 32]] as const
    for (const [width, height, letters] of sizes) for (const l of ['es', 'en']) for (const query of ['c=agency&k=a5&d=A', 'c=owner&k=o5&d=C']) {
      const { page } = await visit(browser, `?l=${l}&still&${query}&hear`, { viewport: { width, height } }, async (p) => {
        if (letters > 16) await (await p.context().newCDPSession(p)).send('Page.setFontSizes', { fontSizes: { standard: letters, fixed: 26 } })
      })
      await twice(page)
      const bad = await page.evaluate(() => {
        const [scene, stage] = [document.querySelector('.scene')!.getBoundingClientRect(), document.querySelector('.stage')!]
        const out: string[] = []
        if (scene.left < 0 || scene.right > innerWidth + 0.5 || scene.bottom > innerHeight + 0.5) out.push('it is bigger than the screen')
        if (stage.scrollWidth > stage.clientWidth) out.push('the papers scroll sideways')
        if (stage.clientHeight < 90) out.push(`only ${stage.clientHeight} px for the papers`)
        for (const e of document.querySelectorAll<HTMLElement>('.scene button, .scene summary')) if (e.getClientRects().length && e.getBoundingClientRect().height < 43.5) out.push(`${e.textContent} is small`)
        for (const e of document.querySelectorAll<HTMLElement>('.papers > section, .papers p, .papers h3, .papers dd, .scene button')) if (e.getClientRects().length && getComputedStyle(e).display !== 'inline' && !e.matches('.read h3, .unseen') && e.scrollWidth > e.clientWidth + 1) out.push(`${e.className || e.tagName} is cut: ${e.textContent!.slice(0, 40)}`)
        return out
      })
      assert.deepEqual(bad, [], `${width}x${height} ${letters}px ${l} ${query}`)
      await page.context().close()
    }
    return `${sizes.length} sizes`
  },

  async 'less movement: everything is in its place at once'(browser) {
    const { page } = await visit(browser, '?l=es&c=agency', { reducedMotion: 'reduce' })
    await page.click('[data-day=B]')
    assert.equal(await page.evaluate(() => document.getAnimations().length), 0)
    assert.equal(await page.evaluate(() => document.body.dataset.sewing), 'no')
    await page.click('[data-do=hear]')
    assert.equal(await page.getAttribute('.scene', 'data-state'), 'done', 'both sides are there whole')
    assert.equal(await page.evaluate(() => document.getAnimations().length), 0)
    return 'still'
  },

  async 'without the book of laws it says so, and tries again'(browser) {
    let broken = true
    const { page } = await visit(browser, '?l=es&still', {}, (p) => p.route('**/book.json', (r) => (broken ? r.abort() : r.continue())))
    assert.match(await text(page, '#trouble'), /No se pudo cargar/)
    assert.match(await text(page, 'h1'), /contrato/)
    broken = false
    await page.click('#trouble button')
    await page.waitForSelector('[data-state=ready]')
    assert.ok(await page.locator('.open .big .stamp').isVisible())
    assert.ok(await page.locator('#trouble').isHidden())
    return 'recovers'
  },
}

const only = process.argv[2]
const all = Object.entries(checks).filter(([name]) => !only || name.includes(only))
let failed = 0
// Three at a time: they do not share anything.
const run = async () => {
  for (let next = all.shift(); next; next = all.shift()) {
    const [name, check] = next
    const from = performance.now()
    try {
      const said = await check(browser)
      console.log(`ok   ${name}: ${said} (${((performance.now() - from) / 1000).toFixed(1)} s)`)
    } catch (error) {
      failed++
      console.log(`FAIL ${name}\n     ${String(error).split('\n').slice(0, 24).join('\n     ')}`)
    }
  }
}
await Promise.all([run(), run(), run()])
await close()
process.exit(failed ? 1 : 0)
