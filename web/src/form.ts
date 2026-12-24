/** A printed form with blanks, the kind that is sold in a stationer's. Nothing typed here leaves the page. */
import type { Both, Point, Value, Values } from './rules.ts'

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
  start: Value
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
const pick = (es: string, en: string, start: string, options: Option[]): Field => ({ label: { es, en }, start, options })
const count = (es: string, en: string, start: number, min: number, max: number, step = 1): Field => ({ label: { es, en }, start, min, max, step })

export const items: Item[] = [
  {
    id: 'term',
    head: { es: 'Plazo', en: 'Length' },
    says: { es: 'Dura {months} meses y es para {use}.', en: 'It lasts {months} months and is for {use}.' },
    fields: {
      months: count('Meses que dura', 'Months it lasts', 24, 1, 360),
      use: pick('Para qué es', 'What it is for', 'home', [
        { value: 'home', es: 'vivir ahí', en: 'living there' },
        { value: 'short', es: 'pasar una temporada', en: 'a short stay' },
      ]),
    },
    points: (own) => one('term', { months: own.months!, temporary: own.use === 'short' }),
  },
  {
    id: 'price',
    head: { es: 'Precio', en: 'Price' },
    says: { es: 'El alquiler está en {currency}.', en: 'The rent is in {currency}.' },
    fields: {
      currency: pick('Moneda del alquiler', 'Currency of the rent', 'pesos', [
        { value: 'pesos', es: 'pesos', en: 'pesos' },
        { value: 'either', es: 'dólares, o pesos si quiero', en: 'dollars, or pesos if I want', does: one('currency', { only_that_currency: false }) },
        { value: 'dollars', es: 'dólares y nada más', en: 'dollars and nothing else', does: one('currency', { only_that_currency: true }) },
      ]),
    },
  },
  {
    id: 'often',
    head: { es: 'Pago', en: 'Payment' },
    says: { es: 'Se paga por adelantado {often}.', en: 'It is paid in advance {often}.' },
    fields: {
      often: pick('Cada cuánto se paga', 'How often it is paid', 'month', [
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
      every: count('Cada cuántos meses aumenta', 'Months between increases', 3, 1, 36),
      how: pick('Según qué aumenta', 'What it rises by', 'other_index', [
        { value: 'other_index', es: 'la inflación (IPC)', en: 'inflation (IPC)' },
        { value: 'icl', es: 'el ICL del Banco Central', en: 'the ICL of the Central Bank' },
        { value: 'casa_propia', es: 'el índice Casa Propia', en: 'the Casa Propia index' },
        { value: 'dollar', es: 'el dólar', en: 'the dollar' },
        { value: 'fixed_steps', es: 'montos ya escritos', en: 'sums already written down' },
        { value: 'landlord_decides', es: 'lo que decida el dueño', en: 'whatever the owner decides' },
      ]),
    },
    points: (own, all) => (all['price.currency'] === 'pesos' ? one('adjustment', { every_months: own.every!, how: own.how! }) : []),
  },
  {
    id: 'deposit',
    head: { es: 'Depósito', en: 'Deposit' },
    says: { es: 'Dejo {months} meses de alquiler como depósito. Me lo devuelven {back}.', en: 'I leave {months} months of rent as a deposit. It is returned {back}.' },
    fields: {
      months: count('Meses de depósito', 'Months of deposit', 1, 0, 24, 0.5),
      back: pick('Cómo se devuelve', 'How it is returned', 'not_said', [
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
      extra: pick('Qué más piden', 'What else they ask for', 'nothing', [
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
      what: pick('Qué expensas pago', 'Which service charges I pay', 'usual', [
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
      who: pick('Quién paga el impuesto', 'Who pays the tax', 'owner', [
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
      who: pick('Quién paga los arreglos grandes', 'Who pays for big repairs', 'owner', [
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
      whom: pick('Qué prohíbe', 'What it bans', 'nobody', [
        { value: 'nobody', es: 'nada sobre quién vive ahí', en: 'nothing about who lives there' },
        { value: 'children', es: 'vivir con chicos', en: 'living with children', does: one('excludes_people', { children_or_dependants: true }) },
        { value: 'pets', es: 'tener mascotas', en: 'keeping pets', does: one('excludes_people', { children_or_dependants: false }) },
      ]),
    },
  },
  {
    id: 'leave',
    head: { es: 'Irse antes', en: 'Leaving early' },
    says: { es: 'Si me voy antes de tiempo, {cost}.', en: 'If I leave early, {cost}.' },
    fields: {
      cost: pick('Qué pasa si me voy antes', 'What happens if I leave early', 'tenth', [
        { value: 'tenth', es: 'pago el 10% de lo que falta', en: 'I pay 10% of what is left', does: one('early_exit', { fee_percent: 10 }) },
        { value: 'quarter', es: 'pago el 25% de lo que falta', en: 'I pay 25% of what is left', does: one('early_exit', { fee_percent: 25 }) },
        { value: 'half', es: 'pago un mes y medio', en: 'I pay a month and a half', does: one('early_exit', { fee_months: 1.5 }) },
        { value: 'three', es: 'pago tres meses', en: 'I pay three months', does: one('early_exit', { fee_months: 3 }) },
        { value: 'never', es: 'debo todos los meses que faltan', en: 'I owe every month that is left', does: [...one('early_exit', { forbidden: true }), ...one('acceleration')] },
      ]),
    },
  },
  {
    id: 'late',
    head: { es: 'Pagar tarde', en: 'Paying late' },
    says: { es: 'Por cada día de atraso me cobran {percent} % del alquiler.', en: 'For each day I am late they charge {percent} % of the rent.' },
    fields: { percent: count('Porcentaje por día', 'Per cent for each day', 0.2, 0, 20, 0.1) },
    points: (own) => (own.percent === 0 ? [] : one('penalty', { percent_per_day: own.percent! })),
  },
  {
    id: 'unpaid',
    head: { es: 'No pagar', en: 'Not paying' },
    says: { es: 'Pueden terminar el contrato si debo {months} meses.', en: 'They may end the contract if I owe {months} months.' },
    fields: { months: count('Meses sin pagar', 'Unpaid months', 2, 1, 12) },
    points: (own) => one('arrears', { unpaid_months: own.months! }),
  },
  {
    id: 'demand',
    head: { es: 'Desalojo', en: 'Eviction' },
    says: { es: 'Antes de pedir un desalojo por falta de pago, {what}.', en: 'Before asking for an eviction over unpaid rent, {what}.' },
    fields: {
      what: pick('Qué tienen que hacer antes', 'What they must do first', 'ten', [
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
      who: pick('Qué pasa con el garante', 'What happens to the guarantor', 'again', [
        { value: 'again', es: 'el garante firma de nuevo', en: 'the guarantor signs again', does: one('guarantor_extension', { renewals_too: false }) },
        { value: 'goes_on', es: 'el garante sigue sin firmar', en: 'the guarantor goes on unsigned', does: one('guarantor_extension', { renewals_too: true }) },
        { value: 'none', es: 'no hay garante', en: 'there is no guarantor' },
      ]),
    },
  },
]

/** Every blank as it comes printed: "deposit.months" → 1. */
export const start = (): Values =>
  Object.fromEntries(items.flatMap((i) => Object.entries(i.fields).map(([name, f]) => [`${i.id}.${name}`, f.start])))

export function formPoints(item: Item, all: Values): Point[] {
  const own = Object.fromEntries(Object.keys(item.fields).map((name) => [name, all[`${item.id}.${name}`]!]))
  if (item.points) return item.points(own, all)
  return Object.entries(item.fields).flatMap(([name, f]) => f.options?.find((o) => o.value === own[name])?.does ?? [])
}
