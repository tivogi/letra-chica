/** The contract: a typed one, or the printed form with blanks. */
import type { Clause, Contract } from './book.ts'
import { copy, fill, longDate } from './copy.ts'
import { type Field, type Item, items } from './form.ts'
import type { Language, Values } from './rules.ts'
import { rosette } from './stamp.ts'

const top = (l: Language, name: string, deed: string, lang: Language, english = '') => `${rosette()}
  <p class="kind">${name}</p>
  <h2 class="deed" id="deed" lang="${lang}">${deed}</h2>${english}
  <p class="tally" id="tally" aria-label="${copy[l].counts}"></p>`

/** `stretched`: the whole clause can be pressed. In the form it cannot, because it has blanks. */
const clause = (id: string, head: string, lang: Language, body: string, stretched: boolean) => `<li class="clause${stretched ? ' whole' : ''}" data-id="${id}">
  <div class="top"><h3><button type="button" class="pick" lang="${lang}">${head}</button></h3><span class="mini"></span><span class="unseen said"></span></div>
  ${body}
  <div class="big"></div></li>`

export function contractSheet(c: Contract, day: string, l: Language): string {
  const names = { landlord: c.landlord, tenant: c.tenant, date: `<span id="signed">${longDate(day, 'es')}</span>` }
  const english = l === 'en' ? `<p class="english">${fill(copy.en.deed, { ...names, date: `<span id="signed-en">${longDate(day, 'en')}</span>` })}</p>` : ''
  return `${top(l, copy[l].fictional, fill(copy.es.deed, names), 'es', english)}
  <ol class="clauses">${c.clauses.map((k) => clause(k.id, k.head, 'es', `<p class="text" lang="es">${withMark(k)}</p>${l === 'en' ? `<p class="english">${k.en}</p>` : ''}`, true)).join('')}</ol>`
}

/** Every phrase that does something can be sewn; the one that decides is chosen later. */
function withMark(k: Clause): string {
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

export function formSheet(own: Values, business: boolean, day: string, last: string, l: Language): string {
  const t = copy[l]
  const who = `<select id="who" aria-label="${t.who_lets}"><option value="person"${business ? '' : ' selected'}>${t.person}</option><option value="business"${business ? ' selected' : ''}>${t.business}</option></select>`
  const date = `<input type="date" id="signed-on" aria-label="${t.signed}" value="${day}" min="2015-08-01" max="${last}">`
  return `${top(l, t.form_help, fill(t.form, { who, date }), l)}
  <p class="early" id="early" role="alert" hidden>${t.before}</p>
  <ol class="clauses form">${items.map((i) => clause(i.id, `${i.head[l]}.`, l, `<p class="text">${blanks(i, own, l)}</p>`, false)).join('')}</ol>`
}

/** A blank and the full stop after it stay on the same line. */
const blanks = (item: Item, own: Values, l: Language) =>
  item.says[l].replace(/\{(\w+)\}([.,]?)/g, (_, name: string, stop: string) => `<span class="keep">${blank(`${item.id}.${name}`, item.fields[name]!, own, l)}${stop}</span>`)

function blank(name: string, f: Field, own: Values, l: Language): string {
  const label = `data-blank="${name}" aria-label="${f.label[l]}"`
  if (f.options) return `<select ${label}>${f.options.map((o) => `<option value="${o.value}"${own[name] === o.value ? ' selected' : ''}>${o[l]}</option>`).join('')}</select>`
  return `<input type="number" inputmode="decimal" ${label} min="${f.min}" max="${f.max}" step="${f.step}" value="${own[name]}">`
}
