/** The contract: a typed one, or the printed form with blanks. */
import type { Clause, Contract } from './book.ts'
import { copy, fill, longDate } from './copy.ts'
import { type Field, type Item, items, type Side } from './form.ts'
import type { Language, Values } from './rules.ts'
import { rosette } from './stamp.ts'

const top = (l: Language, name: string, deed: string, lang: Language, english = '') => `${rosette()}
  <p class="kind">${name}</p>
  <h2 class="deed" id="deed" lang="${lang}">${deed}</h2>${english}
  <p class="tally" id="tally" aria-label="${copy[l].counts}"></p>`

/** `whole`: pressing anywhere on the clause opens it. In the form it does not, because it has blanks. */
const clause = (id: string, head: string, lang: Language, body: string, whole: boolean) => `<li class="clause${whole ? ' whole' : ''}" data-id="${id}">
  <div class="top"><h3><button type="button" class="pick" lang="${lang}">${head}</button></h3><span class="mini"></span><span class="unseen said"></span></div>
  ${body}
  <div class="end"><div class="big"></div></div></li>`

export function contractSheet(c: Contract, day: string, l: Language): string {
  const names = { landlord: c.landlord, tenant: c.tenant, date: `<span id="signed">${longDate(day, 'es')}</span>` }
  const english = l === 'en' ? `<p class="english">${fill(copy.en.deed, { ...names, date: `<span id="signed-en">${longDate(day, 'en')}</span>` })}</p>` : ''
  return `${top(l, `${copy[l].fictional}. ${c.about[l]}`, fill(copy.es.deed, names), 'es', english)}
  <ol class="clauses">${c.clauses.map((k) => clause(k.id, k.head, 'es', `<p class="text" lang="es">${withMark(k)}</p>${l === 'en' ? `<p class="english">${k.en}</p>` : ''}`, true)).join('')}</ol>`
}

/** Every phrase that does something can be sewn; the one that decides is chosen later. */
export function withMark(k: Clause): string {
  const cuts = k.points
    .map((p, i) => ({ i, at: k.text.indexOf(p.words!), words: p.words! }))
    .filter((c) => c.at >= 0)
    .sort((a, b) => a.at - b.at)
  let out = ''
  let done = 0
  for (const { i, at, words } of cuts) {
    if (at < done) continue
    out += `${k.text.slice(done, at)}<b class="words" data-point="${i}">${words}</b>`
    done = at + words.length
  }
  return out + k.text.slice(done)
}

export function formSheet(own: Values, side: Side, day: string, last: string, l: Language): string {
  const t = copy[l]
  const two = (id: keyof Side, label: string, options: [string, string]) =>
    `<select id="${id}" aria-label="${label}"><option value="">${t.choose}</option>${options.map((o, i) => `<option value="${i ? 'yes' : 'no'}"${side[id] === Boolean(i) ? ' selected' : ''}>${o}</option>`).join('')}</select>`
  const who = two('business', t.who_lets, [t.person, t.business])
  const how = two('adhesion', t.who_wrote, [t.together, t.printed])
  const date = `<input type="date" id="signed-on" aria-label="${t.signed}" aria-describedby="early" value="${day}" min="2015-08-01" max="${last}">`
  return `${top(l, t.form_help, fill(t.form, { who, how, date }), l)}
  <p class="early" id="early" hidden></p>
  <ol class="clauses form">${items.map((i) => clause(i.id, `${i.head[l]}.`, l, `<p class="text">${blanks(i, own, l)}</p>`, false)).join('')}</ol>`
}

/** What a person wrote in an item, as a sentence. */
export const typed = (item: Item, own: Values, l: Language) =>
  item.says[l].replace(/\{(\w+)\}/g, (_, name: string) => {
    const value = own[`${item.id}.${name}`]
    return item.fields[name]!.options?.find((o) => o.value === value)?.[l] ?? String(value).replace('.', l === 'es' ? ',' : '.')
  })

/** A blank and the full stop after it stay on the same line. */
const blanks = (item: Item, own: Values, l: Language) =>
  item.says[l].replace(/\{(\w+)\}([.,]?)/g, (_, name: string, stop: string) => `<span class="keep">${blank(`${item.id}.${name}`, item.fields[name]!, own, l)}${stop}</span>`)

function blank(name: string, f: Field, own: Values, l: Language): string {
  const label = `data-blank="${name}" aria-label="${f.label[l]}"`
  if (f.options) return `<select ${label}><option value=""${own[name] === '' ? ' selected' : ''}>${copy[l].choose}</option>${f.options.map((o) => `<option value="${o.value}"${own[name] === o.value ? ' selected' : ''}>${o[l]}</option>`).join('')}</select>`
  return `<input type="number" inputmode="decimal" ${label} min="${f.min}" max="${f.max}" step="${f.step}" value="${own[name]}">`
}
