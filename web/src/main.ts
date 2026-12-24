import '@fontsource-variable/jost/wght.css'
import '@fontsource/courier-prime/latin-400.css'
import '@fontsource/courier-prime/latin-700.css'
import './styles.css'
import { type Book, cardOf, type Contract, DAY_NAMES, type DayName, lawOn } from './book.ts'
import { copy, fill, longDate, marks, shortMonth, tabs as short, tally } from './copy.ts'
import { answer, items, type Side, start, trouble } from './form.ts'
import { hearing, quiet } from './hearing.ts'
import { foot, more, placeMarks } from './more.ts'
import { type Case, type Language, type Mark, type Values, type Verdict, verdict } from './rules.ts'
import { contractSheet, formSheet } from './sheet.ts'
import { sign, stamp } from './stamp.ts'
import { edges, place, Thread } from './thread.ts'

const OWN = 'yours'
const $ = <E extends HTMLElement = HTMLElement>(id: string) => document.getElementById(id) as E
const all = <E extends Element = HTMLElement>(from: ParentNode, what: string) => [...from.querySelectorAll<E>(what)]

const asked = new URLSearchParams(location.search)
const calm = matchMedia('(prefers-reduced-motion: reduce)')
const wide = matchMedia('(min-width: 62.5em)')
const still = () => calm.matches || asked.has('still')

const spanish = (navigator.languages ?? [navigator.language]).some((x) => x.startsWith('es'))
let l: Language = asked.get('l') === 'es' || (asked.get('l') !== 'en' && spanish) ? 'es' : 'en'
let book: Book
let contract = ''
let picked = ''
let day = ''
/** Whether the person chose the date. If not, each contract opens on the date that shows it best. */
let dated = false
const own: Values = start()
const side: Side = { business: null, adhesion: null }
/** What is stamped now on each clause; or the words that say why nothing is. */
type Answer = Verdict | string
let stamped = new Map<string, Answer>()
const stampOf = (id: string) => {
  const a = stamped.get(id)
  return typeof a === 'object' ? a : null
}
const thread = new Thread(document.querySelector('#thread')!)
const moves = Object.assign(document.createElement('div'), { className: 'moves' })

const theirs = (): Contract | undefined => book.contracts.find((c) => c.id === contract)
const ids = () => theirs()?.clauses.map((c) => c.id) ?? items.map((i) => i.id)
const row = (id: string) => $('sheet').querySelector<HTMLElement>(`[data-id="${id}"]`)!

/** What is wrong with the date that was typed. */
function undated(): string {
  const t = copy[l]
  if (!day) return t.no_date
  return day < book.laws[0]!.from ? t.before : day > book.checked ? fill(t.after, { date: longDate(book.checked, l) }) : ''
}

function judgeAll(on = day): Map<string, Answer> {
  const c = theirs()
  if (c) {
    const at: Case = { day: on, business: c.business, adhesion: c.adhesion, years: c.months / 12 }
    return new Map(c.clauses.map((k) => [k.id, verdict(book, k.points, at)!]))
  }
  const t = copy[l]
  const wrong = on === day ? undated() : ''
  return new Map(items.map((i): [string, Answer] => {
    if (wrong) return [i.id, wrong]
    const bad = trouble(i, own)
    if (bad) return [i.id, bad === 'empty' ? t.empty : fill(t.range, { label: bad.label[l], min: bad.min!, max: bad.max! })]
    const said = answer(book, i, own, side, on)
    return [i.id, said === null ? t.nothing : typeof said === 'string' ? t.missing[said] : said]
  }))
}

// --- what was typed stays in this tab, and goes when it is closed -----------------------------------

const KEPT = 'el-juicio'
function keep() {
  try {
    sessionStorage.setItem(KEPT, JSON.stringify({ own, side, day: dated ? day : '' }))
  } catch {} // a browser can forbid it: then it only lasts until the page is reloaded
}
function recall(): string {
  try {
    const was = JSON.parse(sessionStorage.getItem(KEPT) ?? '{}')
    for (const i of items) for (const [name, f] of Object.entries(i.fields)) {
      const value = was.own?.[`${i.id}.${name}`]
      if (f.options ? f.options.some((o) => o.value === value) : typeof value === 'number') own[`${i.id}.${name}`] = value
    }
    for (const name of ['business', 'adhesion'] as const) if (typeof was.side?.[name] === 'boolean') side[name] = was.side[name]
    return /^\d{4}-\d\d-\d\d$/.test(was.day) ? was.day : ''
  } catch {
    return ''
  }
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
    const id = b.dataset.contract!
    b.innerHTML = `<span class="long">${book.contracts.find((c) => c.id === id)?.title[l] ?? copy[l].yours}</span><span class="short">${short[l][id]}</span>`
    b.setAttribute('aria-pressed', String(id === contract))
  }
}

function drawDates() {
  const dates = $('dates')
  if (!dates.childElementCount) {
    dates.innerHTML = DAY_NAMES.map((d) => `<button type="button" data-day="${d}"><span class="when"><span class="month"></span> <span class="year"></span></span><span class="named"></span><span class="fate"></span></button>`).join('')
    $('ask').innerHTML = '<b></b> <span></span>'
  }
  $('ask').querySelector('b')!.textContent = copy[l].dates
  for (const b of all(dates, 'button')) {
    const law = lawOn(book, book.days[b.dataset.day as DayName])!
    b.querySelector('.named')!.textContent = b.dataset.day === 'E' ? `${law[l]}, ${copy[l].today}` : law[l]
  }
}

function drawSheet() {
  const c = theirs()
  if ($('hearing').parentElement !== $('law')) $('law').append($('hearing')) // out of the clause before it is redrawn
  if (!dated || (c && undated())) [day, dated] = [book.days[c ? 'B' : 'E'], false]
  $('sheet').innerHTML = c ? contractSheet(c, day, l) : formSheet(own, side, day, book.checked, l)
  stamped = new Map()
  if (!ids().includes(picked)) picked = c ? c.clauses[0]!.id : items[0]!.id
  arrange()
  update()
}

/** Only what is out of place is moved: moving something takes the focus away from it. */
function put(what: Element, into: Element, before: Element | null = null) {
  if (what.parentElement !== into) into.insertBefore(what, before)
}

/** Side by side when there is room. On a phone, the date goes first and the law opens under its clause. */
function arrange() {
  const [law, ask, dates, talk] = [$('law'), $('ask'), $('dates'), $('hearing')]
  if (wide.matches) {
    put(ask, law, law.firstElementChild)
    put(dates, law, ask.nextElementSibling)
    put(talk, law)
  } else {
    put(ask, $('case'), $('tabs'))
    put(dates, $('case'), $('tabs'))
    put(talk, row(picked))
  }
}

/** Where the thread was last sewn. If a change leaves it there, there is nothing to see again. */
let knot = ''

function update() {
  const t = copy[l]
  const before = stamped
  stamped = judgeAll()
  for (const [n, id] of ids().entries()) {
    const li = row(id)
    const v = stampOf(id)
    const here = id === picked
    li.classList.toggle('open', here)
    li.classList.toggle('stitched', here && Boolean(v))
    li.querySelector('.pick')!.setAttribute('aria-current', String(here))
    li.querySelector('.said')!.textContent = v ? `${marks[l][v.mark]}. ${t.clause}.` : ''
    const print = `${v?.mark ?? ''} ${l}`
    if (li.dataset.print !== print) {
      li.dataset.print = print
      li.querySelector('.mini')!.innerHTML = v ? stamp(v.mark, l, n) : ''
      if (before.size && v && !here && !still())
        li.querySelector('.mini svg')!.animate([{ opacity: 0, transform: 'scale(1.5)' }, { opacity: 1, transform: 'none' }], { duration: 150, delay: 40 * n, easing: 'ease-in', fill: 'backwards' })
    }
    li.querySelector('.big')!.innerHTML = here && v ? stamp(v.mark, l, n) : ''
    for (const b of all(li, '.words')) b.classList.toggle('sewn', here && b === wordsOf(li, v))
  }
  drawTally()
  drawFates()
  if (!theirs()) drawTrouble()
  for (const [id, language] of [['signed', 'es'], ['signed-en', 'en']] as const) if ($(id)) $(id).textContent = longDate(day, language)

  const said = stamped.get(picked)!
  const v = stampOf(picked)
  const place = ids().indexOf(picked)
  if (!wide.matches) put($('hearing'), row(picked))
  $('hearing').innerHTML = typeof said === 'string' ? quiet(said, l) : hearing({ book, l, day, card: cardOf(book, day), contract, clause: theirs()?.clauses[place] ?? null, verdict: said })
  const buttons = `<button type="button" class="next" data-do="next">${place < ids().length - 1 ? t.next : t.first}</button>${document.getElementById('cited') && !calm.matches ? `<button type="button" class="again" data-do="again">${t.again}</button>` : ''}`
  if (moves.dataset.now !== buttons) moves.innerHTML = moves.dataset.now = buttons
  put(moves, wide.matches ? row(picked).querySelector('.end')! : $('hearing'), wide.matches ? row(picked).querySelector('.big') : null)
  if (before.size) $('status').textContent = v ? `${marks[l][v.mark]}. ${v.judged[0].why[l]}` : String(said) // not when the page opens: it would be read twice
  remember()
  showCited()
  const now = JSON.stringify([contract, picked, l, v && [v.mark, v.judged[0].why.es, document.getElementById('cited')?.textContent]])
  sew(now !== knot)
  knot = now
}

function drawTally() {
  const count = new Map<Mark, number>()
  for (const v of stamped.values()) if (typeof v === 'object') count.set(v.mark, (count.get(v.mark) ?? 0) + 1)
  const done = theirs() ? '' : `<span>${fill(copy[l].answered, { done: items.filter((i) => !trouble(i, own)).length, all: items.length })}</span> `
  $('tally').innerHTML = done + (['void', 'part', 'disputed', 'stands'] as Mark[])
    .filter((m) => count.has(m))
    .map((m) => `<span>${sign(m)}${count.get(m)} ${tally[l][m][count.get(m) === 1 ? 0 : 1]}</span>`)
    .join(' ')
}

/** Under each date, what would become of the clause that is open. */
function drawFates() {
  const now = undated() ? null : cardOf(book, day)
  const fates = new Set<Mark | undefined>()
  for (const b of all($('dates'), 'button')) {
    const name = b.dataset.day as DayName
    const date = name === now ? day : book.days[name]
    b.setAttribute('aria-pressed', String(name === now))
    b.querySelector('.month')!.textContent = shortMonth(date, l)
    b.querySelector('.year')!.textContent = date.slice(0, 4)
    const v = judgeAll(date).get(picked)
    const mark = typeof v === 'object' ? v.mark : undefined
    fates.add(mark)
    b.querySelector('.fate')!.innerHTML = mark ? `${sign(mark)}<span>${marks[l][mark]}</span>` : ''
  }
  $('ask').querySelector('span')!.textContent = fates.size === 1 && !fates.has(undefined) ? copy[l].dates_same : copy[l].dates_help
}

/** The blanks that have something that cannot be. */
function drawTrouble() {
  const wrong = undated()
  $('early').textContent = wrong
  $('early').hidden = !wrong
  $('signed-on').setAttribute('aria-invalid', String(Boolean(wrong)))
  for (const i of items) for (const field of all<HTMLInputElement>(row(i.id), 'input')) {
    const bad = trouble(i, own)
    field.setAttribute('aria-invalid', String(typeof bad === 'object' && bad !== null))
  }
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
  const words = wordsOf(li, stampOf(picked))
  const cited = document.getElementById('cited')
  const slip = document.getElementById('slip')
  if (!words) return { from: null, to: null }
  const from = theirs() ? place(words, $('sheet')) : { lines: all(words, 'select, input').map((e) => e.getBoundingClientRect()), ...edges($('sheet')) }
  const to = cited && slip ? place(cited, slip) : null
  const view = $('hearing').getBoundingClientRect()
  const seen = (y: number) => !wide.matches || (y > view.top && y < view.bottom)
  if (to) to.lines = to.lines.filter((r) => seen(r.bottom))
  return { from, to }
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
  document.body.dataset.sewing = moving && !still() ? 'yes' : 'no'
  if (!moving || still()) return
  const mine = picked
  thread.sew(row(picked).querySelector('.big svg'), $('sheet')).then(() => {
    if (mine !== picked) return
    document.body.dataset.sewing = 'no'
    lay(true) // if something moved while the paper shook
  })
}

/** A long law scrolls inside its column, under the dates. It opens where the thread ends. */
function showCited() {
  const [view, cited] = [$('hearing'), document.getElementById('cited')]
  view.scrollTop = 0
  if (!wide.matches || !cited) return
  const below = cited.getClientRects()[0]!.bottom + 60 - view.getBoundingClientRect().bottom
  if (below > 0) view.scrollTop = below
}

function remember() {
  const query = new URLSearchParams({ l, c: contract, k: picked })
  const name = cardOf(book, day)
  if (dated && book.days[name] === day) query.set('d', name)
  if (asked.has('still')) query.set('still', '')
  history.replaceState(null, '', `?${query}`.replace('still=', 'still'))
  keep()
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
    li.scrollIntoView({ block: wide.matches ? 'center' : 'start', behavior: still() ? 'instant' : 'smooth' })
  }
}

function listen() {
  document.addEventListener('click', (e) => {
    const on = (what: string) => (e.target as Element).closest<HTMLElement>(what)
    const [tab, date, language, act, pick] = [on('[data-contract]'), on('[data-day]'), on('[data-l]'), on('[data-do]'), on('.pick, .form .mini, .whole')]
    if (tab && tab.dataset.contract !== contract) {
      contract = tab.dataset.contract!
      picked = ''
      drawTabs()
      drawSheet()
    } else if (date) {
      ;[day, dated] = [book.days[date.dataset.day as DayName], true]
      const typed = $<HTMLInputElement>('signed-on')
      if (typed) typed.value = day
      update()
    } else if (language && language.dataset.l !== l) {
      l = language.dataset.l as Language
      drawAll()
    } else if (act?.dataset.do === 'next') {
      pickClause(ids()[(ids().indexOf(picked) + 1) % ids().length]!, true)
    } else if (act?.dataset.do === 'again') {
      sew(true)
    } else if (pick && !getSelection()?.toString()) {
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
      ;[day, dated] = [field.value, true]
    } else if (field.id === 'business' || field.id === 'adhesion') side[field.id] = field.value ? field.value === 'yes' : null
    else if (field.dataset.blank) {
      const value = field.type === 'number' ? field.valueAsNumber : field.value
      own[field.dataset.blank] = Number.isNaN(value) ? '' : value
      const id = field.closest<HTMLElement>('.clause')!.dataset.id!
      if (id !== picked) return pickClause(id)
    } else return
    update()
  })
  let waiting = 0
  const again = () => {
    waiting ||= requestAnimationFrame(() => {
      waiting = 0
      lay(true)
    })
  }
  new ResizeObserver(again).observe($('case'))
  addEventListener('resize', again)
  addEventListener('scroll', () => wide.matches && again(), { passive: true, capture: true }) // also inside the column of the law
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
  const typed = recall()
  day = book.days[(d ?? '') as DayName] ?? (contract === OWN ? typed : '')
  dated = Boolean(day)
  await document.fonts.ready
  document.body.dataset.state = 'ready'
  drawAll()
  listen()
  if (k && ids().indexOf(picked) > 0) row(picked).scrollIntoView({ block: wide.matches ? 'center' : 'start' })
}
open()
