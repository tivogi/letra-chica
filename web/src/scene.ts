/**
 * The two sides are heard. It takes a stream of steps and plays it on paper: who reads, who speaks,
 * whose quote is in the law, what an AI judge thinks, and the written rule that decides.
 * Every movement is an animation inside the dialog, so a pause stops all of them at once.
 */
import { article, type Book, type Clause, type Contract, type DayName, passageOn, printed, sewn } from './book.ts'
import { capital, copy, dayBefore, fill, longDate, low, marks, number, speaks } from './copy.ts'
import { around, clean } from './html.ts'
import type { Language, Verdict } from './rules.ts'
import { bell, sign, stamp } from './stamp.ts'
import { hold, holds, live, opening, recording, type SideName, type Step, walk } from './steps.ts'
import { place, Thread } from './thread.ts'

export interface Setting {
  book: Book
  l: Language
  day: string
  card: DayName
  /** Null: the contract that the visitor typed. */
  contract: Contract | null
  clause: Clause | null
  head: string
  /** The words of the clause, as they are printed on the sheet. */
  text: string
  verdict: Verdict
  /** The models of this computer speak now, instead of the recording. */
  live: boolean
  /** Everything in its place at once. */
  still: boolean
  toExam(): void
}
interface Drawn {
  /** What has to be on screen while this step lasts. */
  at: Element[]
  go(ms: number): void
}
interface Sewing {
  thread: Thread
  from: Element
  to: Element | null
}

const wide = matchMedia('(min-width: 62.5em)')
const quotes = /^[\s“”"«»]+|[\s“”"«»]+$/g
const tidy = (text: string) => text.replace(/\s+/g, ' ').replace(quotes, '')
/** Models cite with the codes they were given: "[1196.b]". */
const readable = (text: string, l: Language) =>
  clean(text).replace(/\[((?:CPCCN\/|\d\d\.\d{3}\/)?\d+(?: bis| ter)?\.(?:[a-z]|\d{1,2}))\]/g, (_, unit: string) => `(${low(article(unit, l))})`)

export class Scene {
  private readonly dialog: HTMLDialogElement
  private s!: Setting
  private over = new AbortController()
  private sewings: Sewing[] = []
  private rushing = false
  private paused = false
  private resume = () => {}
  /** The page follows the voices until the visitor scrolls. */
  private following = true
  private clock = 0
  private readonly watch = new ResizeObserver(() => this.lay())

  constructor(dialog: HTMLDialogElement) {
    this.dialog = dialog
    dialog.addEventListener('close', () => {
      this.stop()
      dialog.replaceChildren()
    })
    dialog.addEventListener('click', (e) => {
      const act = (e.target as Element).closest<HTMLElement>('[data-scene]')?.dataset.scene
      if (e.target === dialog || act === 'close') dialog.close()
      else if (act === 'play') this.toggle()
      else if (act === 'skip') this.rush()
      else if (act === 'recording') this.play(false)
      else if (act === 'exam') {
        dialog.close()
        this.s.toExam()
      }
    })
    for (const how of ['wheel', 'touchmove'] as const) dialog.addEventListener(how, () => (this.following = false), { passive: true })
    dialog.addEventListener('keydown', (e) => {
      if (/^(Arrow|Page|Home|End)/.test(e.key)) this.following = false
    })
  }

  open(s: Setting) {
    this.s = s
    if (!this.dialog.open) this.dialog.showModal()
    this.play(s.live)
    this.find(s.still ? '[data-scene=close]' : '[data-scene=play]').focus({ preventScroll: true })
  }

  // --- time ------------------------------------------------------------------------------------------

  private stop() {
    this.over.abort()
    clearInterval(this.clock)
    this.resume()
    for (const a of this.dialog.getAnimations({ subtree: true })) a.cancel()
    this.sewings = []
  }

  private async play(isLive: boolean) {
    this.stop()
    const over = (this.over = new AbortController())
    const { book, clause, card, verdict, l, day, contract, still } = this.s
    this.rushing = still
    this.paused = false
    this.following = true
    const recorded = isLive ? null : recording(book, clause, card, verdict)
    const steps = isLive ? null : (recorded ?? walk(book, verdict))
    this.dialog.dataset.state = 'playing'
    this.dialog.innerHTML = this.frame(isLive ? 'live' : recorded ? 'recorded' : 'walk')
    this.find('.stage').scrollTop = 0
    this.watch.disconnect()
    this.watch.observe(this.find('.papers'))
    this.label()
    const t = copy[l].scene
    if (steps) {
      // All of it is laid out first, so that nothing jumps while somebody reads.
      const times = holds(steps, l)
      const drawn = steps.map((s, i) => this.draw(s, steps[i + 1]))
      for (const ms of times) this.stitch(ms)
      for (const [i, s] of steps.entries()) {
        await this.show(s, drawn[i]!, times[i]!, i)
        if (over.signal.aborted) return
      }
    } else {
      let n = 0
      this.think()
      for await (const s of live({ contract: contract!.id, clause: clause!.id, day }, over.signal)) {
        clearInterval(this.clock)
        if (this.paused) await new Promise<void>((done) => (this.resume = done))
        if (over.signal.aborted) return
        if (s.step === 'error') {
          this.find('.papers').insertAdjacentHTML('beforebegin', `<p class="lost" role="alert">${t.broken} ${clause?.said[card] ? `<button type="button" data-scene="recording">${t.recording}</button>` : ''}</p>`)
          break
        }
        const ms = hold(s, l)
        const drawn = this.draw(s)
        this.stitch(ms)
        await this.show(s, drawn, ms, n++)
        if (over.signal.aborted) return
        if (s.step !== 'ruling') this.think()
      }
      if (over.signal.aborted) return
    }
    this.dialog.dataset.state = 'done'
    this.say(t.now.done)
    this.label()
  }

  private async show(s: Step, drawn: Drawn, ms: number, i: number) {
    const t = copy[this.s.l].scene
    if (s.step !== 'error') this.say('side' in s ? fill(t.now[s.step], { side: this.speaker(s.side) }) : t.now[s.step])
    drawn.go(ms)
    for (const e of drawn.at) e.classList.remove('yet')
    if (!this.s.still) this.follow(drawn.at)
    const seam = this.dialog.querySelectorAll('.seam i b')[i]!
    seam.parentElement!.classList.add('sewn')
    // The stitch of this step is also its clock.
    if (!this.rushing) await this.move(seam, [{ transform: 'scaleX(0)' }, { transform: 'none' }], { duration: ms }).finished.catch(() => undefined)
  }

  /** Between two answers of a live model: how long it has been thinking. */
  private think() {
    const from = performance.now()
    const tell = () => !this.paused && this.say(fill(copy[this.s.l].scene.now.waiting, { seconds: Math.round((performance.now() - from) / 1000) }))
    clearInterval(this.clock)
    tell()
    this.clock = window.setInterval(tell, 1000)
  }

  private move(e: Element, frames: Keyframe[], how: KeyframeAnimationOptions) {
    return e.animate(frames, { fill: 'backwards', ...how })
  }

  private toggle() {
    if (this.dialog.dataset.state === 'done') {
      this.play(this.dialog.dataset.how === 'live')
      return
    }
    this.paused = !this.paused
    for (const a of this.dialog.getAnimations({ subtree: true })) {
      if (this.paused) a.pause()
      else a.play()
    }
    if (this.paused) this.say(copy[this.s.l].scene.now.paused)
    else this.resume()
    this.label()
  }

  /** To the end at once. */
  private rush() {
    this.rushing = true
    this.paused = false
    this.following = true
    this.find('[data-scene=play]').focus()
    for (const a of this.dialog.getAnimations({ subtree: true })) a.finish()
  }

  // --- words around it ---------------------------------------------------------------------------------

  private find<E extends HTMLElement = HTMLElement>(what: string) {
    return this.dialog.querySelector<E>(what)!
  }

  private speaker(side: SideName) {
    return speaks(this.s.l, this.s.contract?.id ?? '', side)
  }

  private say(words: string) {
    const now = this.find('.now')
    if (now.textContent !== words) now.textContent = words
  }

  private label() {
    const t = copy[this.s.l].scene
    const done = this.dialog.dataset.state === 'done'
    this.find('[data-scene=play]').textContent = done ? (this.dialog.dataset.how === 'walk' ? t.walk_again : t.again) : this.paused ? t.go : t.pause
    this.find('[data-scene=play]').hidden = done && this.s.still
    this.find('[data-scene=skip]').hidden = done || this.dialog.dataset.how === 'live'
  }

  private stitch(ms: number) {
    const i = document.createElement('i')
    i.style.flexGrow = String(Math.max(1, ms))
    i.append(document.createElement('b'))
    this.find('.seam').append(i)
  }

  private follow(at: Element[]) {
    if (!this.following || !at.length) return
    const stage = this.find('.stage')
    const view = stage.getBoundingClientRect()
    const boxes = at.map((e) => e.getBoundingClientRect())
    const [top, bottom] = [Math.min(...boxes.map((b) => b.top)), Math.max(...boxes.map((b) => b.bottom))]
    if (top >= view.top + 8 && bottom <= view.bottom - 8) return
    const spare = Math.max(16, (view.height - (bottom - top)) / 2)
    stage.scrollTo({ top: stage.scrollTop + top - view.top - spare, behavior: this.rushing ? 'instant' : 'smooth' })
  }

  // --- papers ------------------------------------------------------------------------------------------

  private frame(how: 'recorded' | 'live' | 'walk'): string {
    this.dialog.dataset.how = how
    const { l, day, head, text, clause, contract } = this.s
    const t = copy[l].scene
    const voice = (side: SideName) =>
      `<section class="voice ${side}"><h3>${bell()}${capital(this.speaker(side))}</h3><p class="name">${contract![side]}</p><div class="tries"></div></section>`
    const law = `<section class="book"><h3>${fill(t.law, { date: longDate(day, l) })}</h3>${how === 'walk' ? '' : `<p class="note looks">${t.looks}</p>`}<div class="found"></div></section>`
    return `<header><div><h2 id="scene-name">${how === 'walk' ? t.walk : t.name}</h2>${how === 'walk' ? '' : `<p class="kindof">${t[how]}</p>`}</div>
      <button type="button" data-scene="close">${t.close}</button></header>
    <div class="stage" tabindex="0" role="region" aria-labelledby="scene-name"><div class="papers ${how === 'walk' ? 'walk' : 'talk'}">
      <section class="read"><h3>${clause ? t.clause : t.typed}</h3><p class="text"${clause ? ' lang="es"' : ''}><b>${head}</b> <span class="whole-text">${text}</span></p>${clause && l === 'en' ? `<p class="english">${clause.en}</p>` : ''}</section>
      ${how === 'walk' ? `<section class="voice rule"></section>${law}` : `${voice('tenant')}${law}${voice('landlord')}<section class="judge yet"></section>`}
      <section class="ruled yet"></section>
    </div></div>
    <footer><div class="seam" aria-hidden="true"></div><p class="now" role="status"></p>
      <button type="button" class="skip" data-scene="skip">${t.skip}</button><button type="button" class="play" data-scene="play"></button></footer>`
  }

  private add(into: string, html: string): HTMLElement {
    this.find(into).insertAdjacentHTML('beforeend', html)
    return this.find(into).lastElementChild as HTMLElement
  }

  /** `next`: in a recording it is known whether the quote will stand. */
  private draw(s: Step, next?: Step): Drawn {
    const { l, book, verdict, contract } = this.s
    const t = copy[l].scene
    switch (s.step) {
      case 'reader': {
        const note = this.add('.read', `<p class="hand yet">${t.about} <b>${s.topics.map((x) => clean(x[l])).join('. ')}</b></p>`)
        const first = this.find(`.read .words[data-point="${this.s.clause?.points.indexOf(verdict.judged[0].point as never) ?? ''}"]`) ?? this.find('.read .words') ?? this.find('.whole-text')
        return { at: [note], go: () => {
          first.classList.add('sewn')
          this.sew(first, null)
        } }
      }
      case 'argument': {
        const falls = next?.step === 'check' && next.reason !== 'ok'
        const english = l === 'en' && s.english
        const words = falls ? '' : `<p class="argument"${english || l === 'es' ? '' : ' lang="es"'}>${readable(english || s.argument, l)}</p>`
        const one = this.add(`.${s.side} .tries`, `<div class="try yet" data-unit="${clean(s.unit)}">${words}<p class="quote">${fill(t.cites, { article: low(clean(article(s.unit, l))) })} <q lang="es">${clean(tidy(s.quote))}</q></p>
          ${s.seconds || (l === 'en' && !s.english) ? `<p class="note">${[s.seconds && fill(t.took, { seconds: number(s.seconds, l) }), l === 'en' && !s.english && t.said_in_spanish].filter(Boolean).join(' ')}</p>` : ''}</div>`)
        return { at: [one], go: (ms) => {
          this.ring(s.side)
          this.speak(one.querySelector('.argument') ?? one.querySelector('.quote')!, ms)
        } }
      }
      case 'check':
        return this.check(s.side, s.reason)
      case 'judge': {
        // Somebody whose quotes all fell has nothing to rest on.
        const silent = (['tenant', 'landlord'] as const).filter((x) => !this.dialog.querySelector(`.${x} .try.stood`)).map((x) => this.add(`.${x} .tries`, `<p class="silent yet">${t.silent}</p>`))
        const reason = s.reason?.[l] || s.reason?.es || ''
        const [start, rest] = opening(reason)
        const lang = l === 'en' && !s.reason?.en ? ' lang="es"' : ''
        const notes = s.notes?.[l] ?? s.notes?.es
        const inSpanish = l === 'en' && !s.notes?.en ? ' lang="es"' : ''
        const paper = this.find('.judge')
        paper.innerHTML = `<h3>${t.judge}</h3><p class="would">${t.judge_would} <b>${sign(s.verdict)}${marks[l][s.verdict]}</b></p>
          ${notes ? `<dl class="weighs">${notes.map((x, i) => `<div><dt>${t.notes[i]}</dt><dd${inSpanish}>${readable(x, l)}</dd></div>`).join('')}</dl>` : ''}
          ${start ? `<p class="argument"${lang}>${readable(start, l)}</p>` : ''}${rest ? `<details><summary>${t.more}</summary><p${lang}>${readable(rest, l)}</p></details>` : ''}
          ${s.seconds ? `<p class="note">${fill(t.took, { seconds: number(s.seconds, l) })}</p>` : ''}`
        paper.dataset.verdict = s.verdict
        return { at: [paper, ...silent], go: (ms) => start && this.speak(paper.querySelector('.argument')!, ms) }
      }
      case 'rule': {
        const [first] = verdict.judged
        const paper = this.find('.rule')
        paper.innerHTML = `<h3>${printed(verdict) === 'unchecked' ? t.no_rule : t.rule}</h3><div class="yet"><p class="argument">${first.why[l]}</p><p class="quote">${this.source()}</p></div>`
        const words = paper.lastElementChild!
        return { at: [words], go: (ms) => this.speak(words.querySelector('.argument')!, ms) }
      }
      case 'law': {
        const [first] = verdict.judged
        const passage = first.units[0] ? passageOn(book, first.units[0], this.s.day) : undefined
        if (!passage) return { at: [], go: () => {} }
        const found = this.excerpt(passage.unit, sewn(passage, first, 'es'), sewn(passage, first, 'en'))
        return { at: [found], go: () => this.sew(this.find('.rule .by') ?? this.find('.rule .argument'), found.querySelector('mark')) }
      }
      case 'ruling': {
        const paper = this.find('.ruled')
        const talked = this.find('.papers').classList.contains('talk')
        const mark = printed(verdict)
        const said = this.dialog.querySelector<HTMLElement>('.judge')?.dataset.verdict
        const { exam } = book
        const of100 = (name: string) => number(100 * exam.systems[name]!.right, l)
        const story = talked
          ? `<p class="story">${said ? `<b>${said === verdict.judged[0].ruling ? t.same : t.other}</b> ` : ''}${fill(t.why, { questions: exam.first.questions, debate: of100('debate'), project: of100('project') })} <button type="button" data-scene="exam">${t.exam}</button></p>`
          : `<p class="story">${copy[l].means[mark]}</p>`
        paper.innerHTML = `<div class="stamped">${stamp(mark, l, (contract?.clauses.indexOf(this.s.clause!) ?? 0) + 1)}<p class="unseen">${marks[l][mark]}.</p></div>
          <div class="reasons">${talked ? `<h3>${t.rule}</h3><p class="argument">${verdict.judged[0].why[l]}</p><p class="quote">${this.source()}</p>` : ''}${story}</div>`
        return { at: [paper], go: () => this.press(paper) }
      }
      case 'error':
        return { at: [], go: () => {} }
    }
  }

  /** The rule that decides, its dates and its article. */
  private source(): string {
    const { l, book, verdict } = this.s
    const t = copy[l].scene
    const { rule, units, point } = verdict.judged[0]
    if (printed(verdict) === 'unchecked') return ''
    const words = { topic: low(book.kinds[point.kind]!.title[l]), from: longDate(rule.from, l), to: rule.to ? longDate(dayBefore(rule.to), l) : '' }
    return `${fill(rule.to ? t.rule_until : t.rule_from, words)}${units[0] ? ` <span class="by">${fill(t.by, { article: low(article(units[0], l)) })}</span>` : ''}`
  }

  /** Words of an article with a little of what is around them. Two sides can cite the same ones. */
  private excerpt(unit: string, quote: string, inEnglish?: string): HTMLElement {
    const { l, book, day } = this.s
    for (const e of this.dialog.querySelectorAll<HTMLElement>('.found article')) if (e.dataset.unit === unit && e.querySelector('mark')!.textContent === quote) return e
    const passage = passageOn(book, unit, day)
    const [before, after] = around(passage?.text.es ?? '', quote)
    let english = ''
    if (l === 'en' && passage) {
      const words = inEnglish ?? passage.sewn.en
      const [a, b] = around(passage.text.en, words)
      english = `<p class="translation">${a}${words}${b}</p><p class="note">${copy.en.unofficial}</p>`
    }
    return this.add('.found', `<article class="yet" data-unit="${clean(unit)}"><h4>${clean(article(unit, l))}${passage ? `. ${passage.title[l]}` : ''}</h4>${english}<blockquote lang="es">${before}<mark>${clean(quote)}</mark>${after}</blockquote></article>`)
  }

  private check(side: SideName, reason: string): Drawn {
    const { l, book, day } = this.s
    const t = copy[l].scene.checks
    const one = [...this.dialog.querySelectorAll<HTMLElement>(`.${side} .try`)].at(-1)
    if (!one) return { at: [], go: () => {} }
    const quote = one.querySelector('q')!
    const ok = reason === 'ok'
    // Words that stop in the middle of one are in the law, and they still do not count.
    const cut = reason === 'not_literal' && passageOn(book, one.dataset.unit!, day)?.text.es.includes(quote.textContent!)
    const words = t[cut ? 'cut' : Object.hasOwn(t, reason) ? (reason as keyof typeof t) : 'other']
    one.insertAdjacentHTML('beforeend', `<p class="checked yet">${words}</p>`)
    const told = one.lastElementChild!
    if (ok) one.classList.add('stood')
    const found = ok ? this.excerpt(one.dataset.unit!, quote.textContent!) : null
    return { at: found ? [quote, told, found] : [quote, told], go: () => {
      if (found) return this.sew(quote, found.querySelector('mark'))
      one.querySelector('.argument')?.remove() // live: it was said before it was checked
      quote.classList.add('struck')
      if (!this.rushing) this.move(quote, [{ backgroundSize: '0% 2px' }, { backgroundSize: '100% 2px' }], { duration: 620, delay: 380, easing: 'ease-in-out' })
      if (!this.rushing) this.move(told, [{ opacity: 0 }, { opacity: 1 }], { duration: 160, delay: 950 })
    } }
  }

  // --- movement ----------------------------------------------------------------------------------------

  private sew(from: Element, to: Element | null) {
    const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg')
    svg.classList.add('thread')
    svg.setAttribute('aria-hidden', 'true')
    this.find('.papers').append(svg)
    const thread = new Thread(svg)
    const one = { thread, from, to }
    to?.closest('.yet')?.classList.remove('yet')
    this.sewings.push(one)
    this.stretch(one)
    if (!this.rushing) thread.sew(null, null)
  }

  private stretch({ thread, from, to }: Sewing) {
    const paper = (e: Element) => e.closest('section')!
    thread.draw(place(from, paper(from)), to && place(to, paper(to)), wide.matches)
  }

  /** Draws every thread where the words are now. */
  private lay() {
    if (this.dialog.open) for (const one of this.sewings) this.stretch(one)
  }

  /** The words come in as fast as they are heard. */
  private speak(e: Element, ms: number) {
    if (this.rushing) return
    const words = (e.textContent ?? '').split(/(?<=\s)/)
    if (!e.childElementCount) e.replaceChildren(...words.map((w) => Object.assign(document.createElement('span'), { textContent: w })))
    const each = Math.min(48, (ms * 0.6) / words.length)
    for (const [i, w] of [...e.children].entries()) this.move(w, [{ opacity: 0 }, { opacity: 1 }], { duration: 140, delay: i * each })
  }

  private ring(side: SideName) {
    if (this.rushing) return
    const swing = [0, 16, -13, 9, -6, 3, 0].map((turn) => ({ transform: `rotate(${turn}deg)` }))
    this.move(this.find(`.${side} .bell`), swing, { duration: 1100, easing: 'ease-in-out' })
  }

  private press(paper: HTMLElement) {
    if (this.rushing) return
    const one = paper.querySelector('.stamp')!
    this.move(one, [{ opacity: 0, transform: 'scale(1.75)' }, { opacity: 1, offset: 0.35 }, { opacity: 1, transform: 'none' }], { duration: 170, delay: 350, easing: 'cubic-bezier(.5,0,.9,.5)' })
    this.move(paper, [{ transform: 'none' }, { transform: 'translateY(3px)' }, { transform: 'none' }], { duration: 160, delay: 520 })
    const story = paper.querySelector('.story')!
    this.move(story, [{ opacity: 0 }, { opacity: 1 }], { duration: 240, delay: 1000 })
  }
}
