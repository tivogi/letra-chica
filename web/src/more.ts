/** Under the case: how it decides, what it does not do and how often it is right. */
import { article, type Book, type Exam, passageOn, pointsOf, type Printed, printedOn, sewn } from './book.ts'
import { copy, dayBefore, fill, longDate, marks, number, systems } from './copy.ts'
import { judge, type Language, verdict } from './rules.ts'
import { sign, stamp } from './stamp.ts'

const REPO: string | undefined = import.meta.env.VITE_REPO

export function more(book: Book, l: Language): string {
  const t = copy[l]
  const rules = Object.values(book.kinds).reduce((n, k) => n + k.rules.length, 0)
  const shown = example(book, l)
  const all: Printed[] = ['void', 'part', 'disputed', 'stands']
  const at = { day: book.checked, years: 2, business: false, adhesion: false }
  if (book.contracts.some((c) => c.clauses.some((k) => pointsOf(k.points).some((p) => printedOn(judge(book, p, at)) === 'unchecked')))) all.push('unchecked')
  return `<section class="legend"><h2>${t.legend}</h2><ul>${all.map((m, i) => `<li>${stamp(m, l, i)}<p><b class="unseen">${marks[l][m]}. </b>${t.means[m]}</p></li>`).join('')}</ul></section>
  ${exam(book.exam, l)}
  <section class="how"><h2>${t.how}</h2><ol>${t.how_steps.map(([head, body], i) => `<li><h3>${head}</h3><p>${fill(body!, { rules })}</p>${shown[i]}</li>`).join('')}</ol></section>
  <section class="limits"><h2>${t.limits}</h2><ul>${t.limits_list.map((x) => `<li>${x}</li>`).join('')}</ul></section>`
}

/** The same three steps with one clause: the deposit of the contract that looks normal, in June 2021. */
function example(book: Book, l: Language): [string, string, string] {
  const t = copy[l].example
  const day = book.days.B
  const clause = book.contracts[0]!.clauses.find((c) => c.points[0]!.kind === 'deposit')!
  const [point] = clause.points as [(typeof clause.points)[0]]
  const v = verdict(book, [point], { day, years: 1, business: false, adhesion: false })!
  const { rule, units } = v.judged[0]
  const law = passageOn(book, units[0]!, day)!
  const words = sewn(law, v.judged[0], l)
  const until = fill(t.until, { from: longDate(rule.from, l), to: longDate(dayBefore(rule.to!), l) })
  const line = [[t.kind, book.kinds[point.kind]!.title[l]], [t.from, until], [t.when, t.over], [t.then, `${sign(v.mark)} ${marks[l][v.mark]}`], [t.by, article(law.unit, l)]]
  return [
    `<p class="typed" lang="es">${clause.text.replace(point.words!, `<b class="seam">${point.words}</b>`)}</p><p class="hand">${book.kinds[point.kind]!.title[l]}: ${t.asks}.</p>`,
    `<dl class="line">${line.map(([k, x]) => `<div><dt>${k}</dt><dd>${x}</dd></div>`).join('')}</dl>`,
    `<p class="cited"><span class="gap">[…]</span> <b class="seam">${words}</b> <span class="gap">[…]</span></p>`,
  ]
}

export function foot(book: Book, l: Language): string {
  const t = copy[l]
  const infoleg = '<a href="https://www.infoleg.gob.ar" target="_blank" rel="noreferrer">InfoLEG</a>'
  const code = REPO ? `${fill(t.code, { repo: `<a href="${REPO}">${t.repo}</a>` })} ` : ''
  return `<p>${t.made}</p><p>${fill(t.sources, { infoleg, date: longDate(book.checked, l) })} ${code}</p>`
}

function exam(e: Exam, l: Language): string {
  const t = copy[l]
  const pct = (x: number) => `${number(x * 100, l, 1)} %`.replace(' %', l === 'es' ? ' %' : '%')
  const rows = Object.entries(e.systems).sort(([, a], [, b]) => b.right - a.right)
  const of100 = (name: string) => number(100 * e.systems[name]!.right, l)
  const names = systems[l]
  return `<section class="exam slip" id="exam"><h2 tabindex="-1">${t.exam}</h2>
  <p class="lead">${fill(t.exam_lead, { clauses: e.clauses, questions: e.questions, right: e.right })}</p>
  <p>${fill(t.exam_key, { same: e.examiners.same, of: e.examiners.questions, from: number(100 * e.interval[0], l), to: number(100 * e.interval[1], l) })}</p>
  <figure><figcaption>${fill(t.exam_axis, { questions: e.first.questions })}</figcaption>
    <div class="plot" aria-hidden="true">${rows.map(([name, s]) => `<div class="row${name === 'project' ? ' own' : ''}"><span class="who">${names[name]}</span><span class="track"><i class="range" data-from="${s.interval[0]}" data-to="${s.interval[1]}"></i><i class="dot" data-from="${s.right}"></i></span><span class="value">${pct(s.right)}</span></div>`).join('')}
    <div class="axis"><span></span><span class="track">${[0, 25, 50, 75, 100].map((n) => `<i data-from="${n / 100}">${n}</i>`).join('')}</span><span></span></div></div>
    <details><summary>${t.exam_table}</summary><div class="scroll" tabindex="0" role="region" aria-label="${t.exam_table}"><table><thead><tr>${t.exam_columns.map((c) => `<th scope="col">${c}</th>`).join('')}</tr></thead><tbody>${rows.map(([name, s]) => `<tr><th scope="row">${names[name]}</th><td>${pct(s.right)}</td><td>${pct(s.interval[0])} – ${pct(s.interval[1])}</td><td>${pct(s.void_missed)}</td><td>${pct(s.lawful_struck)}</td><td>${number(s.tokens, l)}</td></tr>`).join('')}</tbody></table></div></details>
  </figure>
  <div class="said">
  <p>${fill(t.exam_first, { first: e.first.right, questions: e.first.questions })}</p>
  <p>${fill(t.exam_debate, { debate: of100('debate'), once: of100('searched'), false: number((100 * e.quotes.false) / e.quotes.written, l) })}</p>
  <p>${fill(t.exam_rivals, { dated: of100('commonest-dated') })}</p></div></section>`
}

/** The policy of the page forbids styles in the markup, so the marks are put in place here. */
export function placeMarks(root: HTMLElement) {
  for (const mark of root.querySelectorAll<HTMLElement>('[data-from]')) {
    const from = Number(mark.dataset.from)
    mark.style.left = `${from * 100}%`
    if (mark.dataset.to) mark.style.width = `${(Number(mark.dataset.to) - from) * 100}%`
  }
}
