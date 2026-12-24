import { readFileSync } from 'node:fs'
import type { Page } from 'playwright-core'
import type { Argument, Book } from '../src/book.ts'

export const book = JSON.parse(readFileSync(new URL('../public/book.json', import.meta.url), 'utf8')) as Book

/** NOT REAL. Words that no model said, to try what the page does with the worst ones. */
const HOSTILE: Argument[] = [
  { side: 'tenant', unit: '1198.1', quote: 'una frase inventada para probar', argument: 'x', english: 'x', reason: 'not_literal' },
  { side: 'tenant', unit: '1198.1', quote: 'el plazo mínimo legal', argument: '<b>texto</b> de prueba', english: '<b>test</b> text', reason: 'ok' },
  { side: 'landlord', unit: '24.240/37.b', quote: 'no', argument: 'x', english: 'x', reason: 'too_short' },
]

/** Opens the page with those words in every debate. */
export const faked = (p: Page) => {
  const said = Object.fromEntries(Object.keys(book.days).map((d) => [d, { model: 'disputed', arguments: HOSTILE }]))
  const contracts = book.contracts.map((c) => ({ ...c, clauses: c.clauses.map((k) => ({ ...k, said })) }))
  return p.route('**/book.json', (r) => r.fulfill({ json: { ...book, contracts } }))
}
