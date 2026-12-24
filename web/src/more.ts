/** Under the case: how it decides, what it does not do and how often it is right. */
import type { Book, Exam } from './book.ts'
import { copy, fill, longDate, number, systems } from './copy.ts'
import type { Language } from './rules.ts'

const REPO: string | undefined = import.meta.env.VITE_REPO

export function more(book: Book, l: Language): string {
  const t = copy[l]
  const rules = Object.values(book.kinds).reduce((n, k) => n + k.rules.length, 0)
  const steps = book.recorded ? t.how_steps : [t.by_hand, ...t.how_steps.slice(1)]
  return `${book.exam ? exam(book.exam, l) : ''}
  <section class="how"><h2>${t.how}</h2><ol>${steps.map(([head, body]) => `<li><h3>${head}</h3><p>${fill(body!, { rules })}</p></li>`).join('')}</ol></section>
  <section class="limits"><h2>${t.limits}</h2><ul>${t.limits_list.map((x) => `<li>${x}</li>`).join('')}</ul></section>`
}

export function foot(book: Book, l: Language): string {
  const t = copy[l]
  const infoleg = '<a href="https://www.infoleg.gob.ar" target="_blank" rel="noreferrer">InfoLEG</a>'
  const repo = REPO ? `<a href="${REPO}">${t.repo}</a>` : t.repo
  return `<p>${fill(t.sources, { infoleg, date: longDate(book.checked, l), repo })} ${t.made}</p>`
}

function exam(e: Exam, l: Language): string {
  const t = copy[l]
  const pct = (x: number) => `${number(x * 100, l, 1)} %`.replace(' %', l === 'es' ? ' %' : '%')
  const rows = Object.entries(e.systems).sort(([, a], [, b]) => b.right - a.right)
  const own = e.systems.project!
  const names = systems[l]
  return `<section class="exam slip"><h2>${t.exam}</h2>
  <p class="lead">${fill(t.exam_lead, { clauses: e.clauses, questions: e.questions, right: Math.round(own.right * e.questions) })}</p>
  <figure><figcaption>${t.exam_axis}</figcaption>
    <div class="plot" aria-hidden="true">${rows.map(([name, s]) => `<div class="row${name === 'project' ? ' own' : ''}"><span class="who">${names[name]}</span><span class="track"><i class="range" data-from="${s.interval[0]}" data-to="${s.interval[1]}"></i><i class="dot" data-from="${s.right}"></i></span><span class="value">${pct(s.right)}</span></div>`).join('')}
    <div class="axis"><span></span><span class="track">${[0, 25, 50, 75, 100].map((n) => `<i data-from="${n / 100}">${n}</i>`).join('')}</span><span></span></div></div>
    <details><summary>${t.exam_table}</summary><div class="scroll" tabindex="0" role="region" aria-label="${t.exam_table}"><table><thead><tr>${t.exam_columns.map((c) => `<th scope="col">${c}</th>`).join('')}</tr></thead><tbody>${rows.map(([name, s]) => `<tr><th scope="row">${names[name]}</th><td>${pct(s.right)}</td><td>${pct(s.interval[0])} – ${pct(s.interval[1])}</td><td>${pct(s.void_missed)}</td><td>${pct(s.lawful_struck)}</td><td>${number(s.tokens, l)}</td></tr>`).join('')}</tbody></table></div></details>
  </figure>
  <p>${fill(t.exam_quotes, { false: number((100 * e.quotes.false) / e.quotes.written, l) })}</p>
  <p>${fill(t.exam_key, { same: e.examiners.same, of: e.examiners.questions })}</p></section>`
}

/** The policy of the page forbids styles in the markup, so the marks are put in place here. */
export function placeMarks(root: HTMLElement) {
  for (const mark of root.querySelectorAll<HTMLElement>('[data-from]')) {
    const from = Number(mark.dataset.from)
    mark.style.left = `${from * 100}%`
    if (mark.dataset.to) mark.style.width = `${(Number(mark.dataset.to) - from) * 100}%`
  }
}
