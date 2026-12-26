import { readFileSync } from 'node:fs'
import { describe, expect, it } from 'vitest'
import { type Book, cardOf, DAY_NAMES, passageOn, sewn } from '../src/book.ts'
import { answer, formPoints, type Item, items, type Side, start, trouble } from '../src/form.ts'
import { type Case, judge, type Ruling, type Values, verdict, work } from '../src/rules.ts'

const read = (name: string) => JSON.parse(readFileSync(new URL(name, import.meta.url), 'utf8'))
const book = read('../public/book.json') as Book
type Row = [string, string, 'person' | 'business' | 'form', number | null, boolean, Values, Ruling, number, boolean, 'rule' | 'consumer' | 'adhesion', string[], string]

describe('the page answers what the exam measured', () => {
  it('gives the ruling of the Python table in every case', () => {
    const rows = read('rulings.json') as Row[]
    expect(rows.length).toBeGreaterThan(2000)
    for (const [kind, day, landlord, years, temporary, values, ruling, rule, part, by, units, reason] of rows) {
      const got = judge(book, { kind, values }, { day, business: landlord === 'business', adhesion: landlord === 'form', years, temporary })
      const said = [got.ruling, book.kinds[kind]!.rules.indexOf(got.rule), got.part, got.by, got.units]
      expect(said, JSON.stringify([kind, day, landlord, years, temporary, values])).toEqual([ruling, rule, part, by, units])
      if (reason) expect(got.why.es).toBe(reason)
    }
    const tried = new Set(rows.map((row) => `${row[0]} ${row[7]}`))
    for (const [kind, { rules }] of Object.entries(book.kinds)) for (const n of rules.keys()) expect(tried, `${kind}, rule ${n + 1}`).toContain(`${kind} ${n}`)
  })

  it('does not take silence for an answer', () => {
    expect(work(['>', ['the', 'months'], 1], {})).toBe(false)
    expect(work(['<', ['the', 'months'], 1], {})).toBe(false)
    expect(() => work(['~', 1, 2], {})).toThrow()
  })
})

describe('the thread always has two ends', () => {
  it('in every clause and date of the contracts', () => {
    for (const c of book.contracts) for (const d of DAY_NAMES) for (const clause of c.clauses) {
      const at: Case = { day: book.days[d], business: c.business, adhesion: c.adhesion, years: c.months / 12 }
      const v = verdict(book, clause.points, at)!
      expect(`${clause.head} ${clause.text}`).toContain(v.judged[0].point.words)
      const passage = passageOn(book, v.judged[0].units[0]!, at.day)!
      for (const l of ['es', 'en'] as const) expect(passage.text[l]).toContain(sewn(passage, v.judged[0], l))
    }
  })
})

describe('the example under the case', () => {
  it('is the rule that the words describe', () => {
    const clause = book.contracts[0]!.clauses.find((c) => c.points[0]!.kind === 'deposit')!
    const { mark, judged } = verdict(book, clause.points, { day: book.days.B, business: false, adhesion: false, years: 1 })!
    expect([clause.points.length, clause.points[0]!.values, mark]).toEqual([1, { months: 2 }, 'part'])
    expect(judged[0].rule.when).toEqual(['>', ['the', 'months'], 1])
    expect(judged[0].rule.to).toBeTruthy()
  })
})

/** The form with an answer in every blank. */
const filled = (): Values => Object.fromEntries(items.flatMap((i: Item) => Object.entries(i.fields).map(([name, f]) => [`${i.id}.${name}`, f.options?.[0]!.value ?? f.min!])))

describe('your own contract', () => {
  const days = ['2016-01-04', '2020-07-01', '2023-10-18', '2023-12-29', '2025-06-01', '2026-12-24']

  it('has an answer with law for every choice and date', () => {
    for (const item of items) for (const [name, field] of Object.entries(item.fields)) {
      const options = field.options ? field.options.map((o) => o.value) : [field.min!, field.max!]
      for (const value of options) for (const day of days) for (const business of [true, false]) for (const adhesion of [true, false]) {
        const values = { ...filled(), [`${item.id}.${name}`]: value }
        expect(trouble(item, values)).toBe(null)
        const points = formPoints(item, values)
        const v = points.length ? verdict(book, points, { day, business, adhesion, years: 2 }) : null
        for (const j of v?.judged ?? []) for (const unit of j.units) expect(passageOn(book, unit, day), `${unit} on ${day}`).toBeTruthy()
      }
    }
  })

  it('starts empty, and an empty blank or a number that cannot be has no answer', () => {
    for (const item of items) {
      expect(trouble(item, start()), item.id).toBe('empty')
      for (const [name, field] of Object.entries(item.fields)) if (!field.options)
        for (const n of [field.min! - 1, -4, field.max! + 1, 999_999_999]) expect(trouble(item, { ...filled(), [`${item.id}.${name}`]: n })).toBe(field)
    }
  })

  it('asks for what is still missing only when the answer changes with it', () => {
    const of = (id: string) => items.find((i) => i.id === id)!
    const nobody: Side = { business: null, adhesion: null }
    const on = (id: string, day: string, typed: Values, side = nobody) => {
      const said = answer(book, of(id), { ...start(), ...typed }, side, day)
      return said && typeof said === 'object' ? said.mark : said
    }
    // Until 2020 the cap of the deposit was one month for each year.
    expect(on('deposit', '2018-03-01', { 'deposit.months': 3, 'deposit.back': 'not_said' })).toBe('years')
    expect(on('deposit', '2018-03-01', { 'deposit.months': 3, 'deposit.back': 'not_said', 'term.months': 24 })).toBe('part')
    expect(on('deposit', '2018-03-01', { 'deposit.months': 3, 'deposit.back': 'not_said', 'term.months': 36 })).toBe('stands')
    expect(on('deposit', '2021-06-01', { 'deposit.months': 3, 'deposit.back': 'not_said' })).toBe('part')
    // Moving out without a judge is void for everybody.
    expect(on('demand', '2024-08-01', { 'demand.what': 'lock' })).toBe('void')
    // Giving up a right depends on who the landlord is, and then on who wrote the text.
    expect(on('waiver', '2024-08-01', { 'waiver.what': 'damages' })).toBe('business')
    expect(on('waiver', '2024-08-01', { 'waiver.what': 'nothing' })).toBe(null)
    // Leaving a short let had its own price until the decree.
    const three = { 'leave.cost': 'half', 'term.months': 6 }
    expect(on('leave', '2021-06-01', three)).toBe('use')
    expect(on('leave', '2021-06-01', { ...three, 'term.use': 'furnished' })).toBe('stands')
    expect(on('leave', '2021-06-01', { ...three, 'term.use': 'home' })).toBe('part')
  })

  it('has words in both languages, with the same blanks', () => {
    for (const item of items) {
      const blanks = (s: string) => [...s.matchAll(/\{(\w+)\}/g)].map((m) => m[1]!).sort()
      expect(blanks(item.says.es)).toEqual(Object.keys(item.fields).sort())
      expect(blanks(item.says.en)).toEqual(Object.keys(item.fields).sort())
    }
  })

  it('knows which law ruled on any day', () => {
    expect(days.map((d) => cardOf(book, d))).toEqual(['A', 'B', 'C', 'D', 'D', 'E'])
  })
})
