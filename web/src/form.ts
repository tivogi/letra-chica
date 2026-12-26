/** A printed form with blanks, the kind that is sold in a stationer's. Nothing typed here leaves the page. */
import { type Both, type Case, type Point, type Rules, type Value, type Values, type Verdict, verdict } from './rules.ts'

export interface Option {
  value: string
  es: string
  en: string
  /** What the clause does if this is chosen. Nothing: the clause does not need a ruling. */
  does?: Point[]
}
export interface Field {
  label: Both
  options?: Option[]
  min?: number
  max?: number
  step?: number
}
export interface Item {
  id: string
  head: Both
  says: Both
  fields: Record<string, Field>
  /** Only when the blanks alone do not say it. */
  points?: (own: Values, all: Values) => Point[]
}

const one = (kind: string, values: Values = {}): Point[] => [{ kind, values }]
const pick = (es: string, en: string, options: Option[]): Field => ({ label: { es, en }, options })
const count = (es: string, en: string, min: number, max: number, step = 1): Field => ({ label: { es, en }, min, max, step })

const SHORT = new Set<Value>(['furnished', 'short'])

export const items: Item[] = [
  {
    id: 'term',
    head: { es: 'Plazo', en: 'Length' },
    says: { es: 'Dura {months} meses y es para {use}.', en: 'It lasts {months} months and is for {use}.' },
    fields: {
      months: count('Meses que dura', 'Months it lasts', 1, 360),
      use: pick('Para qué es', 'What it is for', [
        { value: 'home', es: 'vivir ahí', en: 'living there' },
        { value: 'stay', es: 'seguir viviendo donde ya vivo', en: 'staying where I already live' },
        { value: 'furnished', es: 'una temporada, con muebles', en: 'a short stay, furnished' },
        { value: 'short', es: 'una temporada, sin muebles', en: 'a short stay, unfurnished' },
      ]),
    },
    points: (own) => one('term', { months: own.months!, temporary: SHORT.has(own.use!), in_possession: own.use === 'stay', furnished: own.use === 'furnished' }),
  },
  {
    id: 'price',
    head: { es: 'Precio', en: 'Price' },
    says: { es: 'El alquiler está en {currency}.', en: 'The rent is in {currency}.' },
    fields: {
      currency: pick('Moneda del alquiler', 'Currency of the rent', [
        { value: 'pesos', es: 'pesos', en: 'pesos' },
        { value: 'either', es: 'dólares, pero se paga en pesos', en: 'dollars, but it is paid in pesos', does: one('currency', { only_that_currency: false, pays_in_pesos: true }) },
        { value: 'dollars', es: 'dólares y nada más', en: 'dollars and nothing else', does: one('currency', { only_that_currency: true }) },
      ]),
    },
  },
  {
    id: 'often',
    head: { es: 'Pago', en: 'Payment' },
    says: { es: 'Se paga por adelantado {often}.', en: 'It is paid in advance {often}.' },
    fields: {
      often: pick('Cada cuánto se paga', 'How often it is paid', [
        { value: 'month', es: 'todos los meses', en: 'every month', does: one('advance_rent', { months: 1 }) },
        { value: 'two', es: 'cada dos meses', en: 'every two months', does: one('advance_rent', { months: 2 }) },
        { value: 'three', es: 'cada tres meses', en: 'every three months', does: one('advance_rent', { months: 3 }) },
        { value: 'half', es: 'cada quince días', en: 'every fifteen days', does: one('advance_rent', { months: 0.5 }) },
      ]),
    },
  },
  {
    id: 'rise',
    head: { es: 'Aumentos', en: 'Increases' },
    says: { es: 'Si el alquiler es en pesos, aumenta cada {every} meses según {how}.', en: 'If the rent is in pesos, it rises every {every} months by {how}.' },
    fields: {
      every: count('Cada cuántos meses aumenta', 'Months between increases', 1, 36),
      how: pick('Según qué aumenta', 'What it rises by', [
        { value: 'other_index', es: 'la inflación (IPC)', en: 'inflation (IPC)' },
        { value: 'icl', es: 'el ICL del Banco Central', en: 'the ICL of the Central Bank' },
        { value: 'casa_propia', es: 'el índice Casa Propia', en: 'the Casa Propia index' },
        { value: 'dollar', es: 'el dólar', en: 'the dollar' },
        { value: 'fixed_steps', es: 'montos ya escritos', en: 'sums already written down' },
        { value: 'landlord_decides', es: 'lo que decida el dueño', en: 'whatever the owner decides' },
      ]),
    },
    points: (own, all) => (['pesos', ''].includes(String(all['price.currency'])) ? one('adjustment', { every_months: own.every!, how: own.how! }) : []),
  },
  {
    id: 'deposit',
    head: { es: 'Depósito', en: 'Deposit' },
    says: { es: 'Dejo {months} meses de alquiler como depósito. Me lo devuelven {back}.', en: 'I leave {months} months of rent as a deposit. It is returned {back}.' },
    fields: {
      months: count('Meses de depósito', 'Months of deposit', 0, 24, 0.5),
      back: pick('Cómo se devuelve', 'How it is returned', [
        { value: 'updated', es: 'al último alquiler', en: 'at the last rent' },
        { value: 'same_pesos', es: 'en los mismos pesos', en: 'in the same pesos' },
        { value: 'not_said', es: 'y no dice cómo', en: 'and it does not say how' },
      ]),
    },
    points: (own) => one('deposit', { months: own.months!, gives_back: own.back! }),
  },
  {
    id: 'extra',
    head: { es: 'Al entrar', en: 'Moving in' },
    says: { es: 'Además me piden {extra}.', en: 'They also ask me for {extra}.' },
    fields: {
      extra: pick('Qué más piden', 'What else they ask for', [
        { value: 'nothing', es: 'nada más', en: 'nothing else' },
        { value: 'notes', es: 'firmar pagarés', en: 'signed promissory notes', does: one('promissory_note') },
        { value: 'key', es: 'un pago único para entrar', en: 'a one-off payment to move in', does: one('key_money') },
        { value: 'single', es: 'solo garantía propietaria', en: 'only a property as guarantee', does: one('guarantee', { only_one_type: true }) },
      ]),
    },
  },
  {
    id: 'charges',
    head: { es: 'Expensas', en: 'Service charges' },
    says: { es: 'Pago {what}.', en: 'I pay {what}.' },
    fields: {
      what: pick('Qué expensas pago', 'Which service charges I pay', [
        { value: 'usual', es: 'las expensas comunes', en: 'the ordinary charges', does: one('expenses', { extraordinary: false }) },
        { value: 'all', es: 'todas, con extraordinarias', en: 'all, extraordinary ones too', does: one('expenses', { extraordinary: true }) },
        { value: 'none', es: 'solo el alquiler', en: 'only the rent' },
      ]),
    },
  },
  {
    id: 'tax',
    head: { es: 'Impuestos', en: 'Property tax' },
    says: { es: 'El impuesto de la propiedad lo paga {who}.', en: 'The property tax is paid by {who}.' },
    fields: {
      who: pick('Quién paga el impuesto', 'Who pays the tax', [
        { value: 'owner', es: 'el dueño', en: 'the owner' },
        { value: 'me', es: 'el inquilino', en: 'the tenant', does: one('taxes') },
      ]),
    },
  },
  {
    id: 'repairs',
    head: { es: 'Arreglos', en: 'Repairs' },
    says: { es: 'Los arreglos grandes los paga {who}.', en: 'Big repairs are paid by {who}.' },
    fields: {
      who: pick('Quién paga los arreglos grandes', 'Who pays for big repairs', [
        { value: 'owner', es: 'el dueño', en: 'the owner', does: one('repairs', { tenant_pays_everything: false }) },
        { value: 'me', es: 'el inquilino', en: 'the tenant', does: one('repairs', { tenant_pays_everything: true }) },
      ]),
    },
  },
  {
    id: 'people',
    head: { es: 'Convivencia', en: 'Who may live there' },
    says: { es: 'El contrato prohíbe {whom}.', en: 'The contract bans {whom}.' },
    fields: {
      whom: pick('Qué prohíbe', 'What it bans', [
        { value: 'nobody', es: 'nada sobre quién vive ahí', en: 'nothing about who lives there' },
        { value: 'children', es: 'vivir con chicos', en: 'living with children', does: one('excludes_people', { children_or_dependants: true }) },
        { value: 'some', es: 'que vivan extranjeros', en: 'foreigners from living there', does: one('excludes_people', { discriminates: true }) },
        { value: 'pets', es: 'tener mascotas', en: 'keeping pets', does: one('excludes_people', { children_or_dependants: false }) },
      ]),
    },
  },
  {
    id: 'leave',
    head: { es: 'Irse antes', en: 'Leaving early' },
    says: { es: 'Si me voy antes de tiempo, {cost}.', en: 'If I leave early, {cost}.' },
    fields: {
      cost: pick('Qué pasa si me voy antes', 'What happens if I leave early', [
        { value: 'tenth', es: 'pago el 10% de lo que falta', en: 'I pay 10% of what is left', does: one('early_exit', { fee_percent: 10 }) },
        { value: 'quarter', es: 'pago el 25% de lo que falta', en: 'I pay 25% of what is left', does: one('early_exit', { fee_percent: 25 }) },
        { value: 'legal', es: 'pago 1,5 meses, o 1 tras un año', en: 'I pay 1.5 months, or 1 after a year', does: one('early_exit', { fee_months: 1.5, same_fee_always: false }) },
        { value: 'half', es: 'pago 1,5 meses, siempre', en: 'I always pay 1.5 months', does: one('early_exit', { fee_months: 1.5, same_fee_always: true }) },
        { value: 'three', es: 'pago tres meses', en: 'I pay three months', does: one('early_exit', { fee_months: 3, same_fee_always: true }) },
        { value: 'never', es: 'debo todos los meses que faltan', en: 'I owe every month that is left', does: [...one('early_exit', { forbidden: true }), ...one('acceleration')] },
      ]),
    },
  },
  {
    id: 'exit',
    head: { es: 'Que lo corten', en: 'Being asked to leave' },
    says: { es: 'Aunque yo cumpla, el dueño puede terminarlo antes {when}.', en: 'Even if I keep my side, the owner may end it early {when}.' },
    fields: {
      when: pick('Cuándo puede terminarlo el dueño', 'When the owner may end it', [
        { value: 'never', es: 'en ningún caso', en: 'in no case' },
        { value: 'sale', es: 'si vende', en: 'if they sell', does: one('landlord_exit', { because_of_sale: true }) },
        { value: 'whenever', es: 'cuando quiera', en: 'whenever they want', does: one('landlord_exit', { because_of_sale: false }) },
      ]),
    },
  },
  {
    id: 'late',
    head: { es: 'Pagar tarde', en: 'Paying late' },
    says: { es: 'Por cada día de atraso me cobran {percent} % del alquiler.', en: 'For each day I am late they charge {percent} % of the rent.' },
    fields: { percent: count('Porcentaje por día', 'Per cent for each day', 0, 20, 0.1) },
    points: (own) => (own.percent === 0 ? [] : one('penalty', { percent_per_day: own.percent! })),
  },
  {
    id: 'unpaid',
    head: { es: 'No pagar', en: 'Not paying' },
    says: { es: 'Pueden terminar el contrato si debo {months} meses.', en: 'They may end the contract if I owe {months} months.' },
    fields: { months: count('Meses sin pagar', 'Unpaid months', 1, 12) },
    points: (own) => one('arrears', { unpaid_months: own.months! }),
  },
  {
    id: 'demand',
    head: { es: 'Desalojo', en: 'Eviction' },
    says: { es: 'Antes de pedir un desalojo por falta de pago, {what}.', en: 'Before asking for an eviction over unpaid rent, {what}.' },
    fields: {
      what: pick('Qué tienen que hacer antes', 'What they must do first', [
        { value: 'ten', es: 'reclaman y dan diez días', en: 'they ask and give ten days', does: one('payment_demand', { no_demand: false, days: 10 }) },
        { value: 'five', es: 'reclaman y dan cinco días', en: 'they ask and give five days', does: one('payment_demand', { no_demand: false, days: 5 }) },
        { value: 'none', es: 'no tienen que avisarme', en: 'they do not have to tell me', does: one('payment_demand', { no_demand: true }) },
        { value: 'lock', es: 'pueden cambiar la cerradura', en: 'they may change the lock', does: one('self_help', { takes_it_back: true }) },
      ]),
    },
  },
  {
    id: 'surety',
    head: { es: 'Garante', en: 'Guarantor' },
    says: { es: 'Si el contrato se renueva, {who}.', en: 'If the contract is renewed, {who}.' },
    fields: {
      who: pick('Qué pasa con el garante', 'What happens to the guarantor', [
        { value: 'again', es: 'el garante firma de nuevo', en: 'the guarantor signs again', does: one('guarantor_extension', { renewals_too: false }) },
        { value: 'goes_on', es: 'el garante sigue sin firmar', en: 'the guarantor goes on unsigned', does: one('guarantor_extension', { renewals_too: true }) },
        { value: 'none', es: 'no hay garante', en: 'there is no guarantor' },
      ]),
    },
  },
  {
    id: 'waiver',
    head: { es: 'Renuncias', en: 'Waivers' },
    says: { es: 'Renuncio a {what}.', en: 'I give up {what}.' },
    fields: {
      what: pick('A qué renuncio', 'What I give up', [
        { value: 'nothing', es: 'nada', en: 'nothing' },
        { value: 'damages', es: 'reclamar daños', en: 'claiming for damages', does: one('gives_up_claims', { damages: true }) },
        { value: 'defence', es: 'defenderme ante un juez', en: 'defending myself before a judge', does: one('gives_up_claims', { defences: true }) },
        { value: 'all', es: 'todos mis derechos', en: 'all my rights', does: one('gives_up_claims', { every_right: true }) },
      ]),
    },
  },
]

/** Every blank as it comes printed: "deposit.months" → nothing. */
export const start = (): Values => Object.fromEntries(items.flatMap((i) => Object.keys(i.fields).map((name) => [`${i.id}.${name}`, ''])))

/** What is wrong with the blanks of an item: one is empty, or has a number that cannot be. */
export function trouble(item: Item, all: Values): 'empty' | Field | null {
  const filled = Object.entries(item.fields).map(([name, f]) => [f, all[`${item.id}.${name}`] ?? ''] as const)
  const wrong = filled.find(([f, value]) => typeof value === 'number' && !(value >= f.min! && value <= f.max!))
  return wrong ? wrong[0] : filled.some(([, value]) => value === '') ? 'empty' : null
}

export function formPoints(item: Item, all: Values): Point[] {
  const own = Object.fromEntries(Object.keys(item.fields).map((name) => [name, all[`${item.id}.${name}`]!]))
  if (item.points) return item.points(own, all)
  return Object.entries(item.fields).flatMap(([name, f]) => f.options?.find((o) => o.value === own[name])?.does ?? [])
}

/** What the top of the form says. Null: that blank is still empty. */
export interface Side {
  business: boolean | null
  adhesion: boolean | null
}
export type Missing = 'use' | 'years' | 'business' | 'adhesion'

/**
 * The ruling about an item. If it needs a blank of another place that is still empty, the name of
 * that blank: but only when the answer changes with it. Null: it does nothing that a law limits.
 */
export function answer(book: Rules, item: Item, all: Values, side: Side, day: string): Verdict | Missing | null {
  const points = formPoints(item, all)
  if (!points.length) return null
  const length = trouble(items[0]!, { ...all, 'term.use': 'home' }) ? null : Number(all['term.months']) / 12
  const use = all['term.use'] || null
  const known = { temporary: use === null ? null : SHORT.has(use), years: length, business: side.business, adhesion: side.adhesion }
  const could = { temporary: [false, true], years: [0.5, 1, 2, 3, 5, 10], business: [false, true], adhesion: [false, true] }
  const cases: Required<Case>[] = (known.temporary === null ? could.temporary : [known.temporary]).flatMap((temporary) =>
    (known.years === null ? could.years : [known.years]).flatMap((years) =>
      (known.business === null ? could.business : [known.business]).flatMap((business) =>
        (known.adhesion === null ? could.adhesion : [known.adhesion]).map((adhesion) => ({ day, temporary, years, business, adhesion })))))
  const said = cases.map((at) => verdict(book, points, at)!)
  const names = said.map((v) => `${v.mark} ${v.judged.map((j) => j.why.es).join()}`)
  if (names.every((n) => n === names[0])) return said[0]!
  const blanks = { business: 'business', adhesion: 'adhesion', years: 'years', temporary: 'use' } as const
  const order = Object.keys(blanks) as (keyof typeof blanks)[]
  const matters = (name: keyof typeof blanks) => cases.some((a, i) => cases.some((b, j) => names[i] !== names[j] && order.every((o) => o === name || a[o] === b[o])))
  return blanks[order.find(matters)!]
}
