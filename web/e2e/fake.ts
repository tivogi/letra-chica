import { readFileSync } from 'node:fs'
import type { Page } from 'playwright-core'
import type { Book } from '../src/book.ts'

export const book = JSON.parse(readFileSync(new URL('../public/book.json', import.meta.url), 'utf8')) as Book

/**
 * NOT REAL. Numbers and words made up for these tests, so that the parts of the page that need a
 * recording can be tried without one. Nothing here is written to the page's own data.
 */
const FAKE: Pick<Book, 'exam' | 'recorded' | 'contracts'> = {
  recorded: true,
  exam: {
    clauses: 60,
    questions: 300,
    examiners: { questions: 300, same: 290, kappa: 0.9 },
    quotes: { written: 200, false: 30 },
    systems: Object.fromEntries(
      ['project', 'given-14b', 'given', 'searched-14b', 'several', 'searched', 'debate', 'alone', 'commonest-dated', 'commonest'].map((name, i) => [
        name,
        { right: 0.9 - i * 0.07, interval: [0.85 - i * 0.07, 0.94 - i * 0.07], void_missed: 0.05, lawful_struck: 0.04, tokens: 1234 * i },
      ]),
    ),
  },
  contracts: book.contracts.map((c) => ({
    ...c,
    clauses: c.clauses.map((k) => ({
      ...k,
      said: Object.fromEntries(
        Object.keys(book.days).map((d) => [
          d,
          {
            model: 'disputed',
            arguments: [
              { side: 'tenant', unit: '1198.1', quote: 'una frase inventada para probar', argument: 'x', english: 'x', reason: 'not_literal' },
              { side: 'tenant', unit: '1198.1', quote: 'el plazo mínimo legal', argument: '<b>texto</b> de prueba', english: '<b>test</b> text', reason: 'ok' },
              { side: 'landlord', unit: '24.240/37.b', quote: 'no', argument: 'x', english: 'x', reason: 'too_short' },
            ],
          },
        ]),
      ) as never,
    })),
  })),
}
/** Opens the page with the made-up recording. */
export const faked = (p: Page) => p.route('**/book.json', (r) => r.fulfill({ json: { ...book, ...FAKE } }))
