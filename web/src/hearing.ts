/** The decision, the law behind it and what each side said. */
import { act as actName, type Argument, article, type Book, type Clause, type DayName, type Passage, passageOn, sewn } from './book.ts'
import { copy, dayBefore, fill, longDate, marks, sides } from './copy.ts'
import { clean } from './html.ts'
import type { Judged, Language, Mark, Verdict } from './rules.ts'
import { sign } from './stamp.ts'

export interface Shown {
  book: Book
  l: Language
  day: string
  card: DayName
  contract: string
  clause: Clause | null
  verdict: Verdict
}

const markOf = (j: Judged): Mark => (j.ruling === 'void' && j.part ? 'part' : j.ruling)

export function hearing(s: Shown): string {
  const t = copy[s.l]
  const [first, ...rest] = s.verdict.judged
  const [main, ...others] = first.units.map((u) => passageOn(s.book, u, s.day)!)
  const act = first.act[s.l]
  return `<h2 class="unseen">${t.hearing}</h2>
  <div class="ruling">
    <h3><span class="unseen">${t.decision}: ${marks[s.l][s.verdict.mark]}. </span>${first.why[s.l]}</h3>
    ${act ? `<p class="act"><b>${t.act}.</b> ${act}</p>` : ''}
  </div>
  ${main ? lawCard(main, first, s, others) : `<div class="slip none"><p>${t.no_text}</p></div>`}
  ${rest.length ? `<div class="also"><h3>${t.also}</h3><ul>${rest.map((j) => `<li>${sign(markOf(j))}<p><b>${s.book.kinds[j.point.kind]!.title[s.l]}: ${marks[s.l][markOf(j)].toLowerCase()}.</b> ${j.why.es === first.why.es ? t.same : j.why[s.l]}</p></li>`).join('')}</ul></div>` : ''}
  ${debate(s)}
  <p class="note advice">${t.advice}</p>`
}

/** When there is nothing to judge: a blank is empty, or what it says is not limited by any law. */
export const quiet = (words: string, l: Language) => `<h2 class="unseen">${copy[l].hearing}</h2><div class="slip none"><p>${words}</p></div>`

const GAP = '<span class="gap">[…]</span> '

function lawCard(p: Passage, judged: Judged, s: Shown, others: Passage[]): string {
  const t = copy[s.l]
  const dates = p.to ? fill(t.between, { from: longDate(p.from, s.l), to: longDate(dayBefore(p.to), s.l) }) : fill(t.since, { from: longDate(p.from, s.l) })
  const words = { es: sewn(p, judged, 'es'), en: sewn(p, judged, 'en') }
  // The thread ends in the language being read. The Spanish text is always there, because it decides.
  const [es, more] = cut(p.text.es, words.es)
  const [en, moreEn] = cut(p.text.en, words.en)
  // The text is whole, but it can be one sentence of a longer article.
  const [before, after] = [/\.([2-9]|\d\d)$/.test(p.unit) ? GAP : '', /[;,]$/.test(more || es) ? ` ${GAP.trim()}` : '']
  const official = `<blockquote lang="es" cite="${p.url}">${before}<span class="exact">${marked(es, words.es, s.l === 'es')}</span>${more ? '' : after}</blockquote>`
  return `<article class="slip" id="slip">
    <h3>${article(p.unit, s.l)}. ${p.title[s.l]}</h3>
    ${s.l === 'en' ? `<p class="translation">${marked(en, words.en, true)}</p><p class="note">${t.unofficial}</p>` : ''}${official}
    ${more ? `<details class="rest"><summary>${t.goes_on}</summary>${s.l === 'en' ? `<p class="translation">${moreEn}</p>` : ''}<blockquote lang="es">${more}${after}</blockquote></details>` : ''}
    <footer>${actName(p.act, s.l)}. ${dates}${p.argued ? ` <strong>${t.argued}</strong>` : ''} <a href="${p.url}" target="_blank" rel="noreferrer">${t.read}</a></footer>
    ${others.length ? `<details><summary>${t.other_law} ${list(others, p, s.l)}</summary>${others.map((o) => `<h4>${article(o.unit, s.l)}. ${o.title[s.l]}</h4><blockquote lang="es">${o.text.es}</blockquote>${s.l === 'en' ? `<p class="translation">${o.text.en}</p>` : ''}`).join('')}</details>` : ''}
  </article>`
}

/** A long passage is shown from its beginning to the end of the sentence that decides. The rest is one press away. */
function cut(text: string, words: string): [string, string] {
  const needed = Math.max(text.indexOf(words) + words.length, 230)
  const stop = /\.\s+(?=[A-ZÁÉÍÓÚ])/g
  if (text.length < 480) return [text, '']
  for (let m = stop.exec(text); m; m = stop.exec(text)) if (m.index + 1 >= needed) return [text.slice(0, m.index + 1), text.slice(m.index + m[0].length)]
  return [text, '']
}

/** "el artículo 794 y otra parte del artículo 1209" */
function list(others: Passage[], main: Passage, l: Language): string {
  const low = (unit: string) => article(unit, l).replace(/^A/, 'a')
  const names = others.map((o) => {
    const same = article(o.unit, l) === article(main.unit, l)
    return l === 'es' ? `${same ? 'otra parte del' : 'el'} ${low(o.unit)}` : `${same ? 'another part of ' : ''}${low(o.unit)}`
  })
  return new Intl.ListFormat(l === 'es' ? 'es-AR' : 'en-US').format(new Set(names))
}

const marked = (text: string, words: string, here: boolean) => text.replace(words, () => `<b${here ? ' id="cited"' : ''}>${words}</b>`)

function debate(s: Shown): string {
  const said = s.clause?.said[s.card]
  if (!said) return ''
  const t = copy[s.l]
  const side = (name: Argument['side']) => {
    const tries = said.arguments.filter((a) => a.side === name)
    const stands = tries.find((a) => a.reason === 'ok')
    return `<div class="side"><h4>${sides[s.l][s.contract]![name]}</h4>${tries.map((a) => argument(a, s.l)).join('')}${stands ? '' : `<p>${t.silent}</p>`}</div>`
  }
  const model = said.model !== s.verdict.judged[0].ruling ? `<p class="model">${t.model} ${sign(said.model)} ${marks[s.l][said.model].toLowerCase()}.</p>` : ''
  return `<details class="debate"><summary>${t.debate}</summary><p class="note">${t.debate_note}</p>${side('tenant')}${side('landlord')}${model}</details>`
}

function argument(a: Argument, l: Language): string {
  const t = copy[l]
  const words = clean(l === 'en' && a.english ? a.english : a.argument)
  const quote = `<q lang="es">${clean(a.quote)}</q>`
  if (a.reason !== 'ok') return `<p class="rejected"><s>${quote}</s> <strong>${t.rejected[a.reason]}</strong></p>`
  const name = article(a.unit, l)
  return `<p class="argument">${words}</p><p class="quote">${t.cites} ${name.charAt(0).toLowerCase()}${name.slice(1)}: ${quote}</p>`
}
