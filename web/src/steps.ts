/** A hearing is a stream of steps: from a recording, from the form or, on its author's computer, live. */
import type { Argument, Book, Clause, DayName, Notes } from './book.ts'
import type { Both, Language, Ruling, Verdict } from './rules.ts'

export type SideName = Argument['side']
export interface Said {
  side: SideName
  unit: string
  quote: string
  argument: string
  english?: string
  seconds?: number
}
export interface Opinion {
  verdict: Ruling
  reason?: Partial<Both>
  notes?: Notes
  seconds?: number
}
export type Step =
  | { step: 'reader'; topics: Both[]; words: string[] }
  | ({ step: 'argument' } & Said)
  | { step: 'check'; side: SideName; reason: string }
  | ({ step: 'judge' } & Opinion)
  | { step: 'rule' }
  | { step: 'law' }
  | { step: 'ruling' }
  | { step: 'error'; message: string }

const topicsOf = (book: Book, v: Verdict): Step => ({
  step: 'reader',
  topics: v.judged.map((j) => book.kinds[j.point.kind]!.title).filter((t, i, all) => all.indexOf(t) === i),
  words: v.judged.flatMap((j) => j.point.words ?? []),
})

/** What was recorded about a clause on one of the five dates. Null: nobody recorded it. */
export function recording(book: Book, clause: Clause | null, card: DayName, v: Verdict): Step[] | null {
  const said = clause?.said[card]
  if (!said?.arguments.length) return null
  const { arguments: tries, model, judge } = said
  const talk = tries.flatMap(({ reason, ...a }): Step[] => [{ step: 'argument', ...a }, { step: 'check', side: a.side, reason }])
  return [topicsOf(book, v), ...talk, { step: 'judge', verdict: model, ...judge }, { step: 'ruling' }]
}

/** The same road without voices: the clause, the rule, the article if it has one, and the stamp. */
export const walk = (book: Book, v: Verdict): Step[] => [topicsOf(book, v), { step: 'rule' }, ...(v.judged[0].units.length ? [{ step: 'law' } as const] : []), { step: 'ruling' }]

// --- how long each step stays ------------------------------------------------------------------------

const NEEDS: Record<Step['step'], number> = { reader: 1700, argument: 800, check: 1500, judge: 900, rule: 2200, law: 1800, ruling: 2300, error: 0 }
const EACH = 10 // ms for each letter that is worth reading before going on

/** Milliseconds for one step, by what there is to read in it. */
export function hold(s: Step, l: Language): number {
  const words = s.step === 'argument' ? (l === 'en' && s.english) || s.argument : s.step === 'judge' ? opening(s.reason?.[l] ?? s.reason?.es ?? '')[0] + (s.notes?.[l] ?? s.notes?.es ?? []).join('') : ''
  return NEEDS[s.step] + EACH * words.length
}

/** The time of every step of a recording. All of it is between 12 and 20 seconds; without voices, about 8. */
export function holds(steps: Step[], l: Language): number[] {
  const each = steps.map((s) => hold(s, l))
  const sum = each.reduce((a, b) => a + b, 0)
  const all = steps.some((s) => s.step === 'argument') ? Math.min(20_000, Math.max(12_000, sum)) : sum
  return each.map((ms) => Math.round((ms * all) / sum))
}

/** The first sentences, up to about three lines, and the rest. */
export function opening(text: string, room = 200): [string, string] {
  if (text.length <= room * 1.35) return [text, '']
  const ends = [...text.matchAll(/[.;!?]\s+(?=[A-ZÁÉÍÓÚÑ¿¡«"])/g)].map((m) => m.index + 1)
  const at = ends.findLast((i) => i <= room * 1.35) ?? ends[0]
  return at ? [text.slice(0, at), text.slice(at).trim()] : [text, '']
}

// --- live --------------------------------------------------------------------------------------------

const LONGEST = 2000 // letters: nothing that comes from the network can fill the page
const EVENTS = ['reader', 'argument', 'check', 'judge', 'ruling', 'error'] as const
const RULINGS: unknown[] = ['void', 'disputed', 'stands'] satisfies Ruling[]

/** What a program sent, as a step. Null: it is not one. */
export function asStep(name: (typeof EVENTS)[number], data: unknown): Step | null {
  if (typeof data !== 'object' || data === null) return null
  const d = data as Record<string, unknown>
  const text = (x: unknown) => (typeof x === 'string' ? x.slice(0, LONGEST) : '')
  const list = (x: unknown) => (Array.isArray(x) ? x.slice(0, 12) : [])
  const both = (x: unknown): Both => {
    const { es, en } = (typeof x === 'object' && x !== null ? x : { es: x, en: x }) as Record<string, unknown>
    return { es: text(es) || text(en), en: text(en) || text(es) }
  }
  const seconds = typeof d.seconds === 'number' && d.seconds >= 0 && d.seconds < 1e5 ? { seconds: d.seconds } : {}
  const side = d.side === 'tenant' || d.side === 'landlord' ? d.side : null
  switch (name) {
    case 'reader':
      return { step: name, topics: list(d.topics).map(both).filter((t) => t.es), words: list(d.words).map(text).filter(Boolean) }
    case 'argument': {
      const english = text(d.english)
      return side && { step: name, side, unit: text(d.unit).slice(0, 60), quote: text(d.quote), argument: text(d.argument), ...(english && { english }), ...seconds }
    }
    case 'check':
      return side && { step: name, side, reason: text(d.reason) }
    case 'judge': {
      if (!RULINGS.includes(d.verdict)) return null
      const reason = typeof d.reason === 'string' ? { es: text(d.reason) } : both(d.reason)
      const [asks, sets] = list(d.notes).map(text)
      return { step: name, verdict: d.verdict as Ruling, reason, ...(asks && sets && { notes: { es: [asks, sets] } }), ...seconds }
    }
    case 'ruling':
      return { step: name }
    case 'error':
      return { step: name, message: text(d.message) || text(d.why) }
  }
}

/** Where the models answer. The page of that same program can also be open there. */
const here = () => (location.port === '8765' ? location.origin : 'http://localhost:8765')
/** Only with `?live`, and only on the computer where they run. */
export const canBeLive = () => new URLSearchParams(location.search).has('live') && ['localhost', '127.0.0.1'].includes(location.hostname)

export async function* live(at: { contract: string; clause: string; day: string }, over: AbortSignal): AsyncGenerator<Step> {
  const source = new EventSource(`${here()}/hear?${new URLSearchParams(at)}`)
  const queue: Step[] = []
  let wake = () => {}
  const push = (s: Step) => {
    // A browser asks again when the line drops, and that would start another hearing.
    if (s.step === 'ruling' || s.step === 'error') source.close()
    queue.push(s)
    wake()
  }
  for (const name of EVENTS)
    source.addEventListener(name, (e) => {
      let data: unknown = {} // an error of the connection comes without data
      try {
        data = JSON.parse((e as MessageEvent<string>).data ?? '{}')
      } catch {}
      const s = asStep(name, data)
      if (s) push(s)
    })
  over.addEventListener('abort', () => wake())
  try {
    while (!over.aborted) {
      const s = queue.shift()
      if (!s) {
        await new Promise<void>((done) => (wake = done))
        continue
      }
      yield s
      if (s.step === 'ruling' || s.step === 'error') return
    }
  } finally {
    source.close()
  }
}
