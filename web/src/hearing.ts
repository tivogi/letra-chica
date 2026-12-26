/** The law of that day, why the clause got its stamp, and the way to hear both sides. */
import { act as actName, article, type Book, type Clause, type DayName, type Passage, passageOn, printed, printedOn, sewn } from './book.ts'
import { copy, dayBefore, fill, longDate, marks } from './copy.ts'
import { GAP } from './html.ts'
import type { Judged, Language, Verdict } from './rules.ts'
import { sign } from './stamp.ts'
import { opening } from './steps.ts'

export interface Shown {
  book: Book
  l: Language
  day: string
  card: DayName
  clause: Clause | null
  verdict: Verdict
}

export function hearing(s: Shown): string {
  const t = copy[s.l]
  const [first, ...rest] = s.verdict.judged
  const [main, ...others] = first.units.map((u) => passageOn(s.book, u, s.day)!)
  const act = first.act[s.l]
  const mark = printed(s.verdict)
  // What decides goes in large letters. A reason that goes on, in the size of the rest.
  const [why, goes] = opening(first.why[s.l], 130)
  return `<h2 class="unseen">${t.hearing}</h2>
  <div class="ruling">
    <h3><span class="unseen">${t.decision}: ${marks[s.l][mark]}. </span>${why}</h3>
    ${goes ? `<p class="goes">${goes}</p>` : ''}
    <p class="means">${sign(mark)}<span><b>${marks[s.l][mark]}.</b> ${t.means[mark]}</span></p>
    ${act ? `<p class="act"><b>${t.act}.</b> ${act}</p>` : ''}
  </div>
  ${main ? lawCard(main, first, s, others) : `<div class="slip none"><p>${mark === 'unchecked' ? t.no_rule : t.no_text}</p></div>`}
  ${rest.length ? `<div class="also"><h3>${t.also}</h3><ul>${rest.map((j) => `<li>${sign(printedOn(j))}<p><b>${s.book.kinds[j.point.kind]!.title[s.l]}: ${marks[s.l][printedOn(j)].toLowerCase()}.</b> ${j.why.es === first.why.es ? t.same : j.why[s.l]}</p></li>`).join('')}</ul></div>` : ''}
  ${later(s)}
  <p class="note advice">${t.advice}</p>`
}

/** The law about evictions and keys looks at the day of the lawsuit, not at the day of signing. */
function later(s: Shown): string {
  const start = s.book.laws.find((law) => law.name === '27.831')?.from
  const touched = start && s.day < start && s.verdict.judged.some((j) => s.book.kinds[j.point.kind]!.rules.some((r) => r.from === start))
  return touched ? `<p class="note later">${fill(copy[s.l].later, { date: longDate(start, s.l) })}</p>` : ''
}

/** When there is nothing to judge: a blank is empty, or what it says is not limited by any law. */
export const quiet = (words: string, l: Language) => `<h2 class="unseen">${copy[l].hearing}</h2><div class="slip none"><p>${words}</p></div>`

function lawCard(p: Passage, judged: Judged, s: Shown, others: Passage[]): string {
  const t = copy[s.l]
  const dates = p.to ? fill(t.between, { from: longDate(p.from, s.l), to: longDate(dayBefore(p.to), s.l) }) : fill(t.since, { from: longDate(p.from, s.l) })
  const words = { es: sewn(p, judged, 'es'), en: sewn(p, judged, 'en') }
  // The thread ends in the language being read. The Spanish text is always there, because it decides.
  const [es, more] = cut(p.text.es, words.es)
  const [en, moreEn] = cut(p.text.en, words.en)
  // The text is whole, but it can be one sentence of a longer article.
  const [before, after] = [/\.([2-9]|\d\d)$/.test(p.unit) ? `${GAP} ` : '', /[;,]$/.test(more || es) ? ` ${GAP}` : '']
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
