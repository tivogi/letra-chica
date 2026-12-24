/** The ruling. The same table and the same steps as `src/juicio/rules/judge.py`: see tests/rulings.json. */
export type Language = 'es' | 'en'
export type Both = Record<Language, string>
export type Ruling = 'void' | 'disputed' | 'stands'
export type Value = number | string | boolean
export type Values = Record<string, Value>
export type Condition = number | string | [string, ...Condition[]]

export interface Rule {
  from: string
  to: string | null
  ruling: Ruling
  units: string[]
  why: Both
  act: Partial<Both>
  when?: Condition
  cap?: Condition
  part?: Condition
  gives_up?: true
  sewn?: { unit: string; from: string; to: string | null; es: string; en: string }[]
}
interface Before {
  units: string[]
  why: Both
  act: Both
}
export interface Rules {
  kinds: Record<string, { title: Both; rules: Rule[] }>
  /** Two laws that go before the table when a clause gives up a right. */
  consumer: Before
  adhesion: Before
}
export interface Point {
  kind: string
  words?: string
  values: Values
}
export interface Case {
  day: string
  years: number
  business: boolean
  /** The tenant could only sign a text that was already written. */
  adhesion: boolean
}
export interface Judged {
  point: Point
  rule: Rule
  ruling: Ruling
  part: boolean
  units: string[]
  why: Both
  act: Partial<Both>
}

type Worked = Value | Value[] | null
const COMPARE: Record<string, (a: never, b: never) => boolean> = {
  '>': (a, b) => a > b,
  '>=': (a, b) => a >= b,
  '<': (a, b) => a < b,
  '<=': (a, b) => a <= b,
  '==': (a, b) => a === b,
  '!=': (a, b) => a !== b,
  in: (a, b) => (b as Value[]).includes(a),
}

const SUM: Record<string, (a: number, b: number) => number> = { '+': (a, b) => a + b, '-': (a, b) => a - b, '*': (a, b) => a * b, '/': (a, b) => a / b }

/** A comparison with something that the clause does not say is never true. */
export function work(node: Condition, values: Values): Worked {
  if (!Array.isArray(node)) return node
  const [sign, ...parts] = node
  switch (sign) {
    case 'the':
      return values[parts[0] as string] ?? null
    case 'and':
      return parts.every((p) => truth(work(p, values)))
    case 'or':
      return parts.some((p) => truth(work(p, values)))
    case 'not':
      return !truth(work(parts[0]!, values))
    case 'list':
      return parts.map((p) => work(p, values) as Value)
    case 'max':
    case 'min': {
      const known = parts.map((p) => work(p, values)).filter((v): v is number => v !== null)
      return known.length ? Math[sign](...known) : null
    }
  }
  const [compare, sum] = [COMPARE[sign], SUM[sign]]
  if (!compare && !sum) throw new Error(`nobody knows the sign ${sign}`)
  const [a, b] = parts.map((p) => work(p, values))
  if (!compare) return typeof a === 'number' && typeof b === 'number' ? sum!(a, b) : null
  return a !== null && b !== null && compare(a as never, b as never)
}
const truth = (v: Worked) => Boolean(v)

export function judge(book: Rules, point: Point, at: Case): Judged {
  const values: Values = { term_years: at.years, ...point.values }
  for (const rule of book.kinds[point.kind]!.rules) {
    if (at.day < rule.from || (rule.to !== null && at.day >= rule.to)) continue
    if (rule.when !== undefined && !truth(work(rule.when, values))) continue
    if (at.business && rule.gives_up && rule.ruling !== 'void') {
      const { units, why, act } = book.consumer
      return { point, rule, ruling: 'void', part: false, units: [...units, ...rule.units], why, act }
    }
    if (at.adhesion && rule.gives_up && rule.ruling === 'stands') {
      const { units, why, act } = book.adhesion
      return { point, rule, ruling: 'disputed', part: false, units: [...units, ...rule.units], why, act }
    }
    const cap = rule.cap === undefined ? null : (work(rule.cap, values) as number | null)
    const why = { es: rule.why.es.replace('{cap}', months(cap, 'es')), en: rule.why.en.replace('{cap}', months(cap, 'en')) }
    return { point, rule, ruling: rule.ruling, part: rule.part !== undefined && truth(work(rule.part, values)), units: rule.units, why, act: rule.act }
  }
  throw new Error(`no rule about ${point.kind} on ${at.day}`)
}

function months(n: number | null, l: Language): string {
  if (n === null) return ''
  const one = l === 'es' ? 'mes' : 'month'
  const many = l === 'es' ? 'meses' : 'months'
  const short = String(Math.round(n * 10) / 10)
  return `${short.replace('.', l === 'es' ? ',' : '.')} ${short === '1' ? one : many}`
}

/** What is stamped: the clause is as good as its worst part. */
export type Mark = 'void' | 'part' | 'disputed' | 'stands'
const RANK: Ruling[] = ['stands', 'disputed', 'void']
export interface Verdict {
  mark: Mark
  /** The one that decides goes first. */
  judged: [Judged, ...Judged[]]
}
export function verdict(book: Rules, points: Point[], at: Case): Verdict | null {
  const all = points.map((p) => judge(book, p, at))
  const worst = Math.max(...all.map((j) => RANK.indexOf(j.ruling)))
  const first = all.find((j) => RANK.indexOf(j.ruling) === worst)
  if (!first) return null
  const falls = all.filter((j) => j.ruling === 'void')
  const mark = first.ruling !== 'void' ? first.ruling : falls.every((j) => j.part) ? 'part' : 'void'
  return { mark, judged: [first, ...all.filter((j) => j !== first)] }
}
