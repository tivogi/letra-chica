/** `book.json`, as contracts/book.schema.json describes it. */
import type { Both, Judged, Language, Mark, Point, Rules, Ruling, Verdict } from './rules.ts'

export type DayName = 'A' | 'B' | 'C' | 'D' | 'E'
export interface Passage {
  unit: string
  from: string
  to: string | null
  argued: boolean
  act: string
  title: Both
  text: Both
  sewn: Both
  url: string
}
export interface Argument {
  side: 'tenant' | 'landlord'
  unit: string
  quote: string
  argument: string
  english: string
  reason: 'ok' | 'not_literal' | 'too_short' | 'cut'
  /** How long the model took. */
  seconds?: number
}
/** What the AI judge wrote down before deciding: what the clause asks for, and what the law sets. */
export type Notes = { es: [string, string]; en?: [string, string] }
export interface Clause {
  id: string
  head: string
  text: string
  en: string
  points: Point[]
  /** `model`: what the AI judge would have put; `judge`: why, and how long it took. */
  said: Record<DayName, { arguments: Argument[]; model: Ruling; judge?: { reason?: Partial<Both>; notes?: Notes; seconds?: number } }>
}
export interface Contract {
  id: string
  title: Both
  about: Both
  landlord: string
  tenant: string
  business: boolean
  adhesion: boolean
  months: number
  clauses: Clause[]
}
export interface Score {
  right: number
  interval: [number, number]
  void_missed: number
  lawful_struck: number
  tokens: number
}
export interface Exam {
  clauses: number
  questions: number
  /** Right answers in the second exam, the one of the version that the page uses. */
  right: number
  interval: [number, number]
  /** The first exam: an earlier version against the others. `systems` and `quotes` are from it. */
  first: { questions: number; right: number }
  examiners: { questions: number; same: number }
  systems: Record<string, Score>
  quotes: { written: number; false: number }
}
export interface Book extends Rules {
  checked: string
  days: Record<DayName, string>
  laws: { name: string; from: string; es: string; en: string; url: string }[]
  passages: Passage[]
  contracts: Contract[]
  exam: Exam
}

/** The topic of what no rule looks at. */
const UNKNOWN = 'other'
/** What is stamped. A clause that no rule looked at is not "allowed": nobody checked it. */
export type Printed = Mark | 'unchecked'
export const printedOn = (j: Judged): Printed => (j.point.kind === UNKNOWN ? 'unchecked' : j.ruling === 'void' && j.part ? 'part' : j.ruling)
export const printed = (v: Verdict): Printed => (v.mark === 'stands' && v.judged[0].point.kind === UNKNOWN ? 'unchecked' : v.mark)
/** A clause without a topic has one: the unknown. */
export const pointsOf = (points: Point[]): Point[] => (points.length ? points : [{ kind: UNKNOWN, values: {} }])
/** If nothing in it falls and a part was not looked at, that part goes first. */
export function settled(v: Verdict): Verdict {
  const unknown = v.mark === 'stands' && v.judged.find((j) => j.point.kind === UNKNOWN)
  return unknown ? { ...v, judged: [unknown, ...v.judged.filter((j) => j !== unknown)] } : v
}

export const DAY_NAMES: DayName[] = ['A', 'B', 'C', 'D', 'E']

export const passageOn = (book: Book, unit: string, day: string) =>
  book.passages.find((p) => p.unit === unit && p.from <= day && (p.to === null || day < p.to))

export const lawOn = (book: Book, day: string) => book.laws.findLast((l) => l.from <= day)

/** The card of the date control where a day falls: the last one whose law had started. */
export function cardOf(book: Book, day: string): DayName {
  const rank = (d: string) => book.laws.findLastIndex((l) => l.from <= d)
  return DAY_NAMES.findLast((n) => rank(book.days[n]) <= rank(day)) ?? 'A'
}

/** The words of the passage where the thread ends for this ruling. */
export function sewn(passage: Passage, judged: Judged, l: Language): string {
  const own = judged.rule.sewn?.find((s) => s.unit === passage.unit && s.from <= passage.from && (s.to === null || passage.from < s.to))
  return own?.[l] ?? passage.sewn[l]
}

/** "Ley 27.551, artículo 2", also in English. */
export const act = (name: string, l: Language) =>
  l === 'es' ? name : name.replaceAll('Ley', 'Law').replace('Decreto', 'Decree').replace('artículo', 'article').replace('texto según', 'text of').replace(/(\d{2})\.(\d{3})/g, '$1,$2')

/** "24.240/37.b" is article 37 of Law 24.240. */
export function article(unit: string, l: Language): string {
  const [name, book] = unit.slice(0, unit.lastIndexOf('.')).split('/').reverse() as [string, string?]
  const of = l === 'es' ? `Artículo ${name}` : `Article ${name}`
  if (!book) return of
  if (book === 'CPCCN') return l === 'es' ? `${of} del Código Procesal` : `${of} of the Procedure Code`
  return l === 'es' ? `${of} de la Ley ${book}` : `${of} of Law ${book.replace('.', ',')}`
}
