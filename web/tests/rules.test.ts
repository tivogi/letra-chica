import { readFileSync } from 'node:fs'
import { describe, expect, it } from 'vitest'
import { type Book, cardOf, DAY_NAMES, passageOn, sewn } from '../src/book.ts'
import { formPoints, items, start } from '../src/form.ts'
import { type Case, judge, type Ruling, type Values, verdict, work } from '../src/rules.ts'

const read = (name: string) => JSON.parse(readFileSync(new URL(name, import.meta.url), 'utf8'))
const book = read('../public/book.json') as Book
type Row = [string, string, boolean, number, Values, Ruling, number, boolean, boolean, string]

describe('the page answers what the exam measured', () => {
  it('gives the ruling of the Python table in every case', () => {
    const rows = read('rulings.json') as Row[]
    expect(rows.length).toBeGreaterThan(2000)
    for (const [kind, day, business, years, values, ruling, rule, part, consumer, cap] of rows) {
      const got = judge(book, { kind, values }, { day, business, years })
      const said = [got.ruling, book.kinds[kind]!.rules.indexOf(got.rule), got.part, got.why === book.consumer.why]
      expect(said, JSON.stringify([kind, day, business, years, values])).toEqual([ruling, rule, part, consumer])
      if (cap) expect(got.why.es).toBe(cap)
    }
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
      const at: Case = { day: book.days[d], business: c.business, years: c.months / 12 }
      const v = verdict(book, clause.points, at)!
      expect(`${clause.head} ${clause.text}`).toContain(v.judged[0].point.words)
      const passage = passageOn(book, v.judged[0].units[0]!, at.day)!
      for (const l of ['es', 'en'] as const) expect(passage.text[l]).toContain(sewn(passage, v.judged[0], l))
    }
  })
})

describe('your own contract', () => {
  const days = ['2016-01-04', '2020-07-01', '2023-10-18', '2023-12-29', '2025-06-01', '2026-12-24']

  it('has an answer with law for every choice and date', () => {
    for (const item of items) for (const [name, field] of Object.entries(item.fields)) {
      const options = field.options ? field.options.map((o) => o.value) : [field.min!, field.max!]
      for (const value of options) for (const day of days) for (const business of [true, false]) {
        const values = { ...start(), [`${item.id}.${name}`]: value }
        const points = formPoints(item, values)
        const v = points.length ? verdict(book, points, { day, business, years: 2 }) : null
        for (const j of v?.judged ?? []) for (const unit of j.units) expect(passageOn(book, unit, day), `${unit} on ${day}`).toBeTruthy()
      }
    }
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
