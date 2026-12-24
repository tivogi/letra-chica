import '@fontsource-variable/jost/wght.css'
import '@fontsource/courier-prime/latin-400.css'
import '@fontsource/courier-prime/latin-700.css'
import './styles.css'
import { type Book, cardOf, type Contract, DAY_NAMES, type DayName, lawOn } from './book.ts'
import { copy, longDate, marks, shortMonth, tally } from './copy.ts'
import { formPoints, items, start } from './form.ts'
import { hearing } from './hearing.ts'
import { foot, more, placeMarks } from './more.ts'
import { type Case, type Language, type Mark, type Point, type Values, type Verdict, verdict } from './rules.ts'
import { contractSheet, formSheet } from './sheet.ts'
import { sign, stamp } from './stamp.ts'
import { place, Thread } from './thread.ts'

const OWN = 'yours'
const $ = <E extends HTMLElement = HTMLElement>(id: string) => document.getElementById(id) as E
const all = <E extends Element = HTMLElement>(from: ParentNode, what: string) => [...from.querySelectorAll<E>(what)]

const asked = new URLSearchParams(location.search)
const calm = matchMedia('(prefers-reduced-motion: reduce)')
const wide = matchMedia('(min-width: 1000px)')
const quiet = () => calm.matches || asked.has('still')

const spanish = (navigator.languages ?? [navigator.language]).some((x) => x.startsWith('es'))
let l: Language = asked.get('l') === 'es' || (asked.get('l') !== 'en' && spanish) ? 'es' : 'en'
let book: Book
let contract = ''
let picked = ''
let day = ''
let business = false
const own: Values = start()
/** What is stamped now, by clause. */
let stamped = new Map<string, Verdict | null>()
const thread = new Thread(document.querySelector('#thread')!)

const theirs = (): Contract | undefined => book.contracts.find((c) => c.id === contract)
const ids = () => theirs()?.clauses.map((c) => c.id) ?? items.map((i) => i.id)
const row = (id: string) => $('sheet').querySelector<HTMLElement>(`[data-id="${id}"]`)!
const early = () => day < book.laws[0]!.from

function judgeAll(): Map<string, Verdict | null> {
  const c = theirs()
  if (c) {
    const at: Case = { day, business: c.business, years: c.months / 12 }
    return new Map(c.clauses.map((k) => [k.id, verdict(book, k.points, at)]))
  }
  if (early()) return new Map()
  const months = own['term.months']
  const at: Case = { day, business, years: typeof months === 'number' && months > 0 ? months / 12 : 2 }
  return new Map(items.map((i) => {
    const empty = Object.keys(i.fields).some((name) => own[`${i.id}.${name}`] === '')
    const points: Point[] = empty ? [] : formPoints(i, own)
    return [i.id, points.length ? verdict(book, points, at) : null]
  }))
}

// --- drawing ---------------------------------------------------------------------------------------

function drawAll() {
  const t = copy[l]
  document.documentElement.lang = l
  document.title = `El juicio: ${t.title}`
  for (const e of all(document, '[data-t]')) e.textContent = t[e.dataset.t as 'title' | 'intro']
  for (const b of all<HTMLButtonElement>(document, '[data-l]')) b.setAttribute('aria-pressed', String(b.dataset.l === l))
  drawTabs()
  drawDates()
  $('more').innerHTML = more(book, l)
  placeMarks($('more'))
  $('foot').innerHTML = foot(book, l)
  drawSheet()
}

function drawTabs() {
  const tabs = $('tabs')
  tabs.setAttribute('aria-label', copy[l].contracts)
  if (!tabs.childElementCount)
    for (const id of [...book.contracts.map((c) => c.id), OWN]) {
      const b = document.createElement('button')
      b.type = 'button'
      b.dataset.contract = id
      tabs.append(b)
    }
  for (const b of all(tabs, 'button')) {
    b.textContent = book.contracts.find((c) => c.id === b.dataset.contract)?.title[l] ?? copy[l].yours
    b.setAttribute('aria-pressed', String(b.dataset.contract === contract))
  }
}

function drawDates() {
  const dates = $('dates')
  if (!dates.childElementCount) {
    dates.innerHTML = `<legend></legend>${DAY_NAMES.map((d) => `<button type="button" data-day="${d}"><span class="when"><span class="month"></span> <span class="year"></span></span><span class="named"></span><span class="fate"></span></button>`).join('')}`
  }
  dates.querySelector('legend')!.innerHTML = `${copy[l].dates} <span>${copy[l].dates_help}</span>`
  for (const b of all(dates, 'button')) {
    const date = book.days[b.dataset.day as DayName]
    const law = lawOn(book, date)!
    b.querySelector('.month')!.textContent = shortMonth(date, l)
    b.querySelector('.year')!.textContent = date.slice(0, 4)
    b.querySelector('.named')!.textContent = b.dataset.day === 'E' ? `${law[l]}, ${copy[l].today}` : law[l]
  }
}

function drawSheet() {
  const c = theirs()
  $('case').append($('law'), document.querySelector('#thread')!) // out of the clause before it is redrawn
  $('law').append($('dates'), $('hearing'))
  $('sheet').innerHTML = c ? contractSheet(c, day, l) : formSheet(own, business, day, book.checked, l)
  stamped = new Map()
  if (!ids().includes(picked)) picked = c ? c.clauses[0]!.id : items[0]!.id
  arrange()
  update()
}

/** Side by side when there is room. On a phone, the date goes first and the law opens under its clause. */
function arrange() {
  const [law, dates, talk] = [$('law'), $('dates'), $('hearing')]
  if (wide.matches) {
    $('case').insertBefore($('tabs'), $('sheet'))
    law.append(dates, talk)
  } else {
    $('case').prepend(dates)
    row(picked).append(talk)
  }
}

function update(how: { sew?: boolean } = {}) {
  const t = copy[l]
  const before = stamped
  stamped = judgeAll()
  if (!theirs()) $('early').hidden = !early()
  for (const [n, id] of ids().entries()) {
    const li = row(id)
    const v = stamped.get(id) ?? null
    const here = id === picked
    li.classList.toggle('open', here)
    li.querySelector('.pick')!.setAttribute('aria-current', String(here))
    li.querySelector('.said')!.textContent = v ? `${marks[l][v.mark]}. ${t.clause}.` : ''
    const print = `${v?.mark ?? ''} ${l}`
    if (li.dataset.print !== print) {
      li.dataset.print = print
      li.querySelector('.mini')!.innerHTML = v ? stamp(v.mark, l, n) : ''
      if (before.size && v && !here && !quiet())
        li.querySelector('.mini svg')!.animate([{ opacity: 0, transform: 'scale(1.5)' }, { opacity: 1, transform: 'none' }], { duration: 150, delay: 40 * n, easing: 'ease-in', fill: 'backwards' })
    }
    li.querySelector('.big')!.innerHTML = here && v ? stamp(v.mark, l, n) : ''
    for (const b of all(li, '.words')) b.classList.toggle('sewn', here && b === wordsOf(li, v))
  }
  drawTally()
  drawFates()
  for (const [id, language] of [['signed', 'es'], ['signed-en', 'en']] as const) if ($(id)) $(id).textContent = longDate(day, language)

  const v = stamped.get(picked)
  const place = ids().indexOf(picked)
  $('hearing').innerHTML = v
    ? hearing({ book, l, day, card: cardOf(book, day), contract, clause: theirs()?.clauses[place] ?? null, verdict: v, hasNext: place < ids().length - 1 })
    : `<p class="quiet">${early() ? t.before : t.nothing}</p>`
  if (!wide.matches && $('hearing').parentElement !== row(picked)) row(picked).append($('hearing'))
  const news = v ? `${marks[l][v.mark]}. ${v.judged[0].why[l]}` : early() ? t.before : t.nothing
  if (before.size) $('status').textContent = news // not when the page opens: it would be read twice
  remember()
  stick()
  sew(how.sew ?? true)
}

function drawTally() {
  const count = new Map<Mark, number>()
  for (const v of stamped.values()) if (v) count.set(v.mark, (count.get(v.mark) ?? 0) + 1)
  $('tally').innerHTML = (['void', 'part', 'disputed', 'stands'] as Mark[])
    .filter((m) => count.has(m))
    .map((m) => `<span>${sign(m)}${count.get(m)} ${tally[l][m][count.get(m) === 1 ? 0 : 1]}</span>`)
    .join(' ')
}

/** Under each date, what would become of the clause that is open. */
function drawFates() {
  const now = early() ? null : cardOf(book, day)
  const real = day
  for (const b of all($('dates'), 'button')) {
    const name = b.dataset.day as DayName
    b.setAttribute('aria-pressed', String(name === now))
    day = name === now ? real : book.days[name]
    const v = judgeAll().get(picked)
    b.querySelector('.fate')!.innerHTML = v ? `${sign(v.mark)}<span>${marks[l][v.mark]}</span>` : ''
  }
  day = real
}

/** The words that decide: a phrase of the contract, or the blanks of the form. */
function wordsOf(li: HTMLElement, v: Verdict | null): HTMLElement | null {
  if (!v) return null
  const c = theirs()
  if (!c) return li.querySelector<HTMLElement>('.text')
  const points = c.clauses.find((k) => k.id === li.dataset.id)!.points
  return li.querySelector<HTMLElement>(`[data-point="${points.indexOf(v.judged[0].point)}"]`) ?? li.querySelector('.words')
}

function sewnPlaces() {
  const li = row(picked)
  const v = stamped.get(picked) ?? null
  const words = wordsOf(li, v)
  const cited = document.getElementById('cited')
  const slip = document.getElementById('slip')
  if (!words) return { from: null, to: null }
  const from = theirs() ? place(words, $('sheet')) : { lines: all(words, 'select, input').map((e) => e.getBoundingClientRect()), paper: $('sheet').getBoundingClientRect() }
  return { from, to: cited && slip ? place(cited, slip) : null }
}
let laid = ''
/** Draws the thread where the words are now. `only`: if they moved, because drawing stops the needle. */
function lay(only = false) {
  const { from, to } = sewnPlaces()
  const at = document.querySelector('#thread')!.getBoundingClientRect()
  const ends = [from?.paper, ...(from?.lines ?? []), to?.paper, ...(to?.lines ?? [])].flatMap((r) => (r ? [r.x - at.x, r.right - at.x, r.bottom - at.y] : []))
  const where = [at.width, ...ends].map(Math.round).join()
  if (only && where === laid) return
  laid = where
  thread.draw(from, to, wide.matches)
}

function sew(moving: boolean) {
  lay()
  document.body.dataset.sewing = moving && !quiet() ? 'yes' : 'no'
  if (!moving || quiet()) return
  const mine = picked
  thread.sew(row(picked).querySelector('.big svg'), $('sheet')).then(() => {
    if (mine === picked) document.body.dataset.sewing = 'no'
  })
}

/** The law stays in view beside a long contract, even when it is taller than the window. */
function stick() {
  const law = $('law')
  law.style.top = wide.matches ? `${Math.min(16, innerHeight - law.offsetHeight - 16)}px` : ''
}

function remember() {
  const query = new URLSearchParams({ l, c: contract, k: picked })
  const name = cardOf(book, day)
  if (book.days[name] === day) query.set('d', name)
  if (asked.has('still')) query.set('still', '')
  history.replaceState(null, '', `?${query}`.replace('still=', 'still'))
}

// --- what people do ----------------------------------------------------------------------------------

function pickClause(id: string, focus = false) {
  if (id === picked) return
  const li = row(id)
  const was = li.getBoundingClientRect().top
  picked = id
  update()
  // On a phone the law of the previous clause closes above: what was pressed must not move.
  if (!wide.matches) scrollBy({ top: li.getBoundingClientRect().top - was, behavior: 'instant' })
  if (focus) {
    li.querySelector<HTMLElement>('.pick')!.focus({ preventScroll: true })
    li.scrollIntoView({ block: wide.matches ? 'nearest' : 'start', behavior: quiet() ? 'instant' : 'smooth' })
  }
}

function listen() {
  document.addEventListener('click', (e) => {
    const on = (what: string) => (e.target as Element).closest<HTMLElement>(what)
    const [tab, date, language, act, pick] = [on('[data-contract]'), on('[data-day]'), on('[data-l]'), on('[data-do]'), on('.pick, .form .mini')]
    if (tab && tab.dataset.contract !== contract) {
      contract = tab.dataset.contract!
      picked = ''
      drawTabs()
      drawSheet()
    } else if (date) {
      day = book.days[date.dataset.day as DayName]
      const typed = $<HTMLInputElement>('signed-on')
      if (typed) typed.value = day
      update()
    } else if (language && language.dataset.l !== l) {
      l = language.dataset.l as Language
      drawAll()
    } else if (act?.dataset.do === 'next') {
      pickClause(ids()[ids().indexOf(picked) + 1]!, true)
    } else if (act?.dataset.do === 'again') {
      sew(true)
    } else if (pick) {
      pickClause(pick.closest<HTMLElement>('.clause')!.dataset.id!)
    }
  })
  const sheet = $('sheet')
  sheet.addEventListener('focusin', (e) => {
    const field = (e.target as HTMLElement).closest<HTMLElement>('[data-blank]')
    if (field && wide.matches) pickClause(field.closest<HTMLElement>('.clause')!.dataset.id!)
  })
  sheet.addEventListener('input', (e) => {
    const field = e.target as HTMLInputElement
    if (field.id === 'signed-on') {
      if (!field.value) return
      day = field.value
    } else if (field.id === 'who') business = field.value === 'business'
    else if (field.dataset.blank) {
      const value = field.type === 'number' ? field.valueAsNumber : field.value
      own[field.dataset.blank] = typeof value === 'number' && !(value >= 0) ? '' : value
      const id = field.closest<HTMLElement>('.clause')!.dataset.id!
      if (id !== picked) return pickClause(id)
    } else return
    update()
  })
  let waiting = 0
  const again = () => {
    waiting ||= requestAnimationFrame(() => {
      waiting = 0
      stick()
      lay(true)
    })
  }
  new ResizeObserver(again).observe($('case'))
  addEventListener('resize', again)
  addEventListener('scroll', () => wide.matches && again(), { passive: true })
  wide.addEventListener('change', () => {
    arrange()
    again()
  })
}

// --- beginning ---------------------------------------------------------------------------------------

async function open() {
  $('trouble').hidden = true
  try {
    const reply = await fetch('./book.json')
    if (!reply.ok) throw new Error(String(reply.status))
    book = await reply.json()
  } catch {
    document.body.dataset.state = 'broken'
    for (const e of all(document, '[data-t]')) e.textContent = copy[l][e.dataset.t as 'title' | 'intro']
    $('trouble').hidden = false
    $('trouble').innerHTML = `${copy[l].broken} <button type="button">${copy[l].retry}</button>`
    $('trouble').querySelector('button')!.onclick = open
    return
  }
  const [c, k, d] = ['c', 'k', 'd'].map((x) => asked.get(x))
  contract = c === OWN || book.contracts.some((x) => x.id === c) ? c! : book.contracts[0]!.id
  picked = k ?? ''
  day = book.days[(d ?? '') as DayName] ?? book.days.E
  await document.fonts.ready
  document.body.dataset.state = 'ready'
  drawAll()
  listen()
  if (k && ids().indexOf(picked) > 0) row(picked).scrollIntoView({ block: wide.matches ? 'center' : 'start' })
}
open()
