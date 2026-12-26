import { readFileSync } from 'node:fs'
import type { Page } from 'playwright-core'
import type { Argument, Book, Clause } from '../src/book.ts'

export const book = JSON.parse(readFileSync(new URL('../public/book.json', import.meta.url), 'utf8')) as Book

/** NOT REAL. Words that no model said, to try what the page does with the worst ones. */
export const HOSTILE: Argument[] = [
  { side: 'tenant', unit: '1198.1', quote: 'una frase inventada para probar', argument: 'x', english: 'x', reason: 'not_literal' },
  { side: 'tenant', unit: '1198.1', quote: 'el plazo mínimo legal', argument: '<b>texto</b> de prueba', english: '<b>test</b> text', reason: 'ok' },
  { side: 'landlord', unit: '24.240/37.b', quote: 'no', argument: 'x', english: 'x', reason: 'too_short' },
]

const change = (p: Page, clauses: (k: Clause, i: number, contract: string) => Clause, kinds: Book['kinds'] = book.kinds) =>
  p.route('**/book.json', (r) => r.fulfill({ json: { ...book, kinds, contracts: book.contracts.map((c) => ({ ...c, clauses: c.clauses.map((k, i) => clauses(k, i, c.id)) })) } }))

/** The first three clauses of the agency, as the reader leaves them when it does not know them, or only a part of them. */
export const unknown = (p: Page) =>
  change(p, (k, i, contract) => (i > 2 || contract !== 'agency' ? k : { ...k, points: [[], [{ kind: 'other', words: k.text, values: {} }], [{ kind: 'utilities', words: k.text, values: {} }, { kind: 'other', words: k.text, values: {} }]][i]!, said: {} as Clause['said'] }))

/** Every reason with a second one after it, as long as the ones that the consumer law adds. */
const MORE = { es: 'Acá alquila alguien que se dedica a eso: la ley de consumo da por no puestas las cláusulas donde renunciás a un derecho. El locador puede discutir que tu contrato sea de consumo, y entonces lo decide un juez que mire el caso.', en: 'Here the landlord lets homes as a trade: the consumer law takes clauses where you give up a right as not agreed. The landlord may argue that yours is not a consumer contract, and then it is for a judge who looks at the case.' }
export const longWinded = (p: Page) =>
  change(p, (k) => k, Object.fromEntries(Object.entries(book.kinds).map(([name, kind]) => [name, { ...kind, rules: kind.rules.map((r) => ({ ...r, why: { es: `${r.why.es} ${MORE.es}`, en: `${r.why.en} ${MORE.en}` } })) }])))

/** Opens the page with those words in every debate. */
export const faked = (p: Page) => {
  const said = Object.fromEntries(Object.keys(book.days).map((d) => [d, { model: 'disputed', arguments: HOSTILE, judge: { reason: { es: '<i>opinión</i> de prueba según la [1196.b]', en: '<i>test</i> opinion' }, notes: { es: ['<u>pide</u> 2 meses', 'deja 1 mes'] }, seconds: 3.4 } }]))
  return change(p, (k) => ({ ...k, said: said as Clause['said'] }))
}
