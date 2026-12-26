import { readFileSync } from 'node:fs'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { type Book, type Clause, DAY_NAMES, pointsOf, printed, settled } from '../src/book.ts'
import { around } from '../src/html.ts'
import { verdict } from '../src/rules.ts'
import { asStep, holds, live, opening, recording, type Step, walk } from '../src/steps.ts'

const book = JSON.parse(readFileSync(new URL('../public/book.json', import.meta.url), 'utf8')) as Book
const everyHearing = () =>
  book.contracts.flatMap((c) => c.clauses.flatMap((clause) => DAY_NAMES.map((d) => {
    const v = verdict(book, clause.points, { day: book.days[d], business: c.business, adhesion: c.adhesion, years: c.months / 12 })!
    return { name: `${c.id}/${clause.id} ${d}`, clause, d, v, steps: recording(book, clause, d, v)! }
  })))

describe('a recording', () => {
  it('has the same order as a live hearing: read, each voice with its check, the opinion, the rule', () => {
    for (const { name, steps } of everyHearing()) {
      const names = steps.map((s) => s.step).join(' ')
      expect(names, name).toMatch(/^reader( argument check){2,4} judge ruling$/)
      for (const [i, s] of steps.entries()) if (s.step === 'argument') expect(steps[i + 1]).toMatchObject({ step: 'check', side: s.side })
    }
  })

  it('lasts between 12 and 20 seconds in both languages', () => {
    for (const { name, steps } of everyHearing()) for (const l of ['es', 'en'] as const) {
      const all = holds(steps, l)
      const sum = all.reduce((a, b) => a + b, 0) / 1000
      expect(sum, name).toBeGreaterThan(11.9)
      expect(sum, name).toBeLessThan(20.1)
      expect(Math.min(...all), name).toBeGreaterThan(300)
    }
  })

  it('takes the reason and the seconds when they are there, and does without them', () => {
    const { clause, v } = everyHearing()[0]!
    const { judge: _, ...plain } = clause.said.A
    const bare: Clause = { ...clause, said: { ...clause.said, A: plain } }
    expect(recording(book, bare, 'A', v)!.at(-2)).toEqual({ step: 'judge', verdict: plain.model })
    const full: Clause = { ...clause, said: { ...clause.said, A: { ...plain, judge: { reason: { es: 'Sí.', en: 'Yes.' }, seconds: 9 }, arguments: plain.arguments.map((a) => ({ ...a, seconds: 14.2 })) } } }
    const steps = recording(book, full, 'A', v)!
    expect(steps.at(-2)).toEqual({ step: 'judge', verdict: plain.model, reason: { es: 'Sí.', en: 'Yes.' }, seconds: 9 })
    expect(steps[1]).toMatchObject({ seconds: 14.2 })
  })

  it('is not made up when there is none', () => {
    const { clause, v } = everyHearing()[0]!
    expect(recording(book, null, 'A', v)).toBe(null)
    expect(recording(book, { ...clause, said: {} as Clause['said'] }, 'A', v)).toBe(null)
    expect(walk(book, v).map((s) => s.step)).toEqual(['reader', 'rule', 'law', 'ruling'])
  })

  it('never says that the law does not have some words that it has', () => {
    for (const { name, clause, d } of everyHearing()) for (const a of clause.said[d].arguments) {
      const law = book.passages.find((p) => p.unit === a.unit && p.from <= book.days[d] && (!p.to || book.days[d] < p.to))
      if (a.reason === 'not_literal' && law) expect(law.text.es.includes(a.quote), `${name}: ${a.quote}`).toBe(false)
    }
  })
})

describe('what no rule looks at', () => {
  const at = { day: book.days.B, business: false, adhesion: false, years: 2 }
  const other = { kind: 'other', values: {} }
  const fine = { kind: 'utilities', values: {} }
  const falls = { kind: 'self_help', values: { takes_it_back: true } }
  const on = (...points: { kind: string; values: object }[]) => settled(verdict(book, pointsOf(points as Clause['points']), at)!)

  it('is not checked, also when only a part of the clause was not', () => {
    for (const points of [[], [other], [fine, other], [other, fine]]) {
      const v = on(...points)
      expect(printed(v)).toBe('unchecked')
      expect(v.judged[0].point.kind).toBe('other')
      expect(v.judged.length).toBe(Math.max(1, points.length))
      expect(walk(book, v).map((s) => s.step)).toEqual(['reader', 'rule', 'ruling'])
    }
  })
  it('does not hide what does fall, nor touch what is allowed', () => {
    expect(printed(on(other, falls))).toBe('void')
    expect(printed(on(fine))).toBe('stands')
  })
})

describe('a long text', () => {
  it('opens with whole sentences and keeps the rest', () => {
    const text = 'Una oración que dice algo de la cláusula. '.repeat(20).trim()
    const [start, rest] = opening(text)
    expect(start.length).toBeLessThan(271)
    expect(start.endsWith('.')).toBe(true)
    expect(`${start} ${rest}`).toBe(text)
    expect(opening('Corta.')).toEqual(['Corta.', ''])
    expect(opening('sin puntos '.repeat(60))[1]).toBe('')
  })
  it('shows what is around a quote, and says where it was cut', () => {
    expect(around('uno dos tres', 'dos')).toEqual(['uno ', ' tres'])
    const [before, after] = around(`${'antes '.repeat(60)}ACÁ${' después'.repeat(60)}`, 'ACÁ')
    expect(before).toMatch(/^<span class="gap">\[…\]<\/span> antes/)
    expect(after).toMatch(/después <span class="gap">\[…\]<\/span>$/)
    expect(around('otra cosa', 'no está')).toEqual(['<span class="gap">[…]</span> ', ' <span class="gap">[…]</span>'])
  })
})

describe('what comes from the network', () => {
  it('is taken only when it is a step', () => {
    expect(asStep('argument', { side: 'tenant', unit: '1196.b', quote: 'q', argument: 'a', seconds: 14.2, extra: 1 })).toEqual({ step: 'argument', side: 'tenant', unit: '1196.b', quote: 'q', argument: 'a', seconds: 14.2 })
    expect(asStep('reader', { topics: [{ es: 'Depósito', en: 'Deposit' }, 3], words: ['x', null] })).toEqual({ step: 'reader', topics: [{ es: 'Depósito', en: 'Deposit' }], words: ['x'] })
    expect(asStep('judge', { verdict: 'void', unit: '1196.b', reason: 'Porque sí.', seconds: -3 })).toEqual({ step: 'judge', verdict: 'void', reason: { es: 'Porque sí.' } })
    expect(asStep('judge', { verdict: 'void', reason: '', notes: ['pide 3 meses', 'deja 1'] })).toMatchObject({ notes: { es: ['pide 3 meses', 'deja 1'] } })
    expect(asStep('judge', { verdict: 'void', reason: '', notes: ['', 7] })).not.toHaveProperty('notes')
    expect(asStep('error', { why: 'ollama' })).toEqual({ step: 'error', message: 'ollama' })
    for (const bad of [null, 'text', 7, { side: 'robot' }]) expect(asStep('argument', bad)).toBe(null)
    expect(asStep('judge', { verdict: 'guilty' })).toBe(null)
    const long = asStep('argument', { side: 'landlord', argument: 'x'.repeat(1e5) }) as Extract<Step, { step: 'argument' }>
    expect(long.argument.length).toBe(2000)
  })
})

/** An EventSource that says what the test tells it. */
class Line extends EventTarget {
  static last: Line
  closed = false
  readonly url: string
  constructor(url: string) {
    super()
    this.url = url
    Line.last = this
  }
  close() {
    this.closed = true
  }
  tell(name: string, data?: unknown) {
    this.dispatchEvent(data === undefined ? new Event(name) : new MessageEvent(name, { data: JSON.stringify(data) }))
  }
}
describe('a live hearing', () => {
  afterEach(() => vi.unstubAllGlobals())
  const start = () => {
    vi.stubGlobal('EventSource', Line)
    vi.stubGlobal('location', { port: '5302', origin: 'http://localhost:5302' })
    const over = new AbortController()
    return { over, steps: live({ contract: 'agency', clause: 'a3', day: '2021-06-01' }, over.signal) }
  }

  it('gives each step as it comes and hangs up after the ruling', async () => {
    const { steps } = start()
    const first = steps.next()
    expect(Line.last.url).toBe('http://localhost:8765/hear?contract=agency&clause=a3&day=2021-06-01')
    Line.last.tell('reader', { topics: [], words: [] })
    Line.last.tell('argument', { nonsense: true })
    Line.last.tell('check', { side: 'tenant', reason: 'ok' })
    Line.last.tell('ruling', { verdict: 'void' })
    expect(Line.last.closed).toBe(true)
    expect([(await first).value, (await steps.next()).value, (await steps.next()).value].map((s) => (s as Step).step)).toEqual(['reader', 'check', 'ruling'])
    expect((await steps.next()).done).toBe(true)
  })

  it('does not call again when the line drops', async () => {
    const { steps } = start()
    const first = steps.next()
    Line.last.tell('error')
    expect((await first).value).toEqual({ step: 'error', message: '' })
    expect(Line.last.closed).toBe(true)
  })

  it('hangs up when the dialog is closed', async () => {
    const { steps, over } = start()
    const first = steps.next()
    over.abort()
    expect((await first).done).toBe(true)
    expect(Line.last.closed).toBe(true)
  })
})
