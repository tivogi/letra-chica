/**
 * The red thread. It is sewn under the words of the clause, goes behind the paper, crosses to the
 * law and is sewn again under the words that decide. Only then does the stamp fall.
 */
const PASS = 15 // from one stitch to the next
const LONG = 9.5
const STITCH = 13 // ms each
const SEAM = 260 // ms at most for the stitches of one end
const CROSS = 460
const FALL = 170

interface Place {
  /** One box for each line of the sewn words. */
  lines: DOMRect[]
  /** The paper they are printed on, and where its text begins and ends. */
  paper: DOMRect
  text: [number, number]
}
const NS = 'http://www.w3.org/2000/svg'
const make = (name: string, attributes: Record<string, string | number>) => {
  const e = document.createElementNS(NS, name)
  for (const [k, v] of Object.entries(attributes)) e.setAttribute(k, String(v))
  return e
}

/** Lines of a phrase, without the empty boxes that browsers add. */
export function place(words: Element, paper: Element): Place {
  const lines: DOMRect[] = []
  for (const r of words.getClientRects()) {
    if (r.width < 2) continue
    const last = lines.at(-1)
    if (last && Math.abs(last.bottom - r.bottom) < 4) lines[lines.length - 1] = new DOMRect(last.x, last.y, r.right - last.x, last.height)
    else lines.push(r)
  }
  return { lines, ...edges(paper) }
}

export function edges(paper: Element): Pick<Place, 'paper' | 'text'> {
  const box = paper.getBoundingClientRect()
  const { paddingLeft, paddingRight } = getComputedStyle(paper)
  return { paper: box, text: [box.left + Number.parseFloat(paddingLeft), box.right - Number.parseFloat(paddingRight)] }
}

function stitches(lines: DOMRect[], dx: number, dy: number): SVGElement[] {
  const out: SVGElement[] = []
  for (const r of lines) {
    const y = r.bottom - dy + 1.5
    const count = Math.max(1, Math.floor((r.width + PASS - LONG) / PASS))
    const from = r.left - dx + (r.width - (count * PASS - (PASS - LONG))) / 2
    for (let i = 0; i < count; i++) {
      // A hand is not a machine: each stitch tilts a little.
      const tilt = (((i * 7 + out.length * 3) % 5) - 2) * 0.35
      const x = from + i * PASS
      out.push(make('path', { class: 'stitch', d: `M${x.toFixed(1)} ${(y + tilt).toFixed(1)}l${LONG} ${(-tilt * 1.6).toFixed(1)}` }))
    }
  }
  return out
}

export class Thread {
  private readonly svg: SVGSVGElement
  private first: SVGElement[] = []
  private second: SVGElement[] = []
  private loose: SVGElement[] = []
  /** The first time it is worth watching. After that, it is in the way. */
  private pace = 1
  private moving: Animation[] = []

  constructor(svg: SVGSVGElement) {
    this.svg = svg
  }

  clear() {
    this.svg.replaceChildren()
    this.first = this.second = this.loose = []
  }

  /** `wide`: the two papers are side by side. If not, one is above the other and the thread goes by the margin. */
  draw(from: Place | null, to: Place | null, wide: boolean) {
    this.clear()
    const box = this.svg.getBoundingClientRect()
    if (from) this.first = stitches(from.lines, box.x, box.y)
    if (from?.lines.length && to?.lines.length) {
      const [a, b] = [from.lines.at(-1)!, to.lines[0]!]
      const [y1, y2] = [a.bottom - box.y + 1.5, b.bottom - box.y + 1.5]
      // It leaves each paper by the side that looks at the other one.
      const back = wide && to.paper.right <= from.paper.left
      const edge1 = (back ? from.paper.left : from.paper.right) - box.x
      const edge2 = (wide && !back ? to.paper.left : to.paper.right) - box.x
      // Behind the paper it only shows through in the margins: under the text it would strike it out.
      const x1 = (back ? Math.min(a.left, from.text[0]) : Math.max(a.right, from.text[1])) - box.x
      const x2 = (wide && !back ? Math.min(b.left, to.text[0]) : Math.max(b.right, to.text[1])) - box.x
      let across: string
      if (wide) {
        const gap = edge2 - edge1
        const slack = Math.min(70, 24 + Math.abs(y2 - y1) * 0.16, Math.abs(gap))
        across = `M${edge1} ${y1}C${edge1 + gap * 0.62} ${y1 + slack * 0.35},${edge2 - gap * 0.66} ${y2 + slack},${edge2} ${y2}`
      } else {
        const margin = box.width - 5
        const r = Math.max(-26, Math.min(26, (y2 - y1) / 3)) // the other paper can be above
        across = `M${edge1} ${y1}Q${margin} ${y1},${margin} ${y1 + r}L${margin} ${y2 - r}Q${margin} ${y2},${edge2} ${y2}`
      }
      const behind = [`M${x1} ${y1}H${edge1}`, `M${edge2} ${y2}H${x2}`].map((d) => make('path', { class: 'behind', d, pathLength: 1 }))
      const over = ['shade', 'yarn', 'twist'].map((name) => make('path', { class: name, d: across, ...(name !== 'twist' && { pathLength: 1 }) }))
      over[0]!.setAttribute('transform', 'translate(1 4)')
      this.loose = [behind[0]!, ...over, behind[1]!]
      this.second = stitches(to.lines, box.x, box.y)
    }
    this.svg.append(...this.loose, ...this.first, ...this.second)
  }

  stop() {
    for (const a of this.moving) a.cancel()
    this.moving = []
  }

  /**
   * `done` comes when the stamp has fallen and the paper is still again. `lead`: slowly, for somebody
   * who sees it for the first time, with time to read before the thread leaves and before the stamp.
   */
  sew(stamp: Element | null, paper: Element | null, lead?: { before: number; between: number }): { law: number; stamp: number; done: Promise<unknown> } {
    this.stop()
    const go = (e: Element, frames: Keyframe[], delay: number, duration: number, easing = 'linear') => {
      const a = e.animate(frames, { delay, duration, easing, fill: 'backwards' })
      this.moving.push(a)
      return a
    }
    if (lead) this.pace = 1.7
    let t = 100 * this.pace + (lead?.before ?? 0)
    const sewn = (all: SVGElement[]) => {
      const step = Math.min(STITCH, SEAM / all.length) * this.pace
      for (const s of all) go(s, [{ opacity: 0 }, { opacity: 1 }], (t += step), 40)
    }
    sewn(this.first)
    if (this.loose.length) {
      const draw = [{ strokeDashoffset: 1 }, { strokeDashoffset: 0 }]
      const [out, shade, yarn, twist, back] = this.loose as [SVGElement, SVGElement, SVGElement, SVGElement, SVGElement]
      const cross = CROSS * this.pace
      go(out, draw, t, 90)
      for (const e of [shade, yarn]) go(e, draw, t + 80, cross, 'cubic-bezier(.6,.05,.3,1)')
      go(twist, [{ opacity: 0 }, { opacity: 0, offset: 0.9 }, { opacity: 1 }], t + 80, cross)
      go(back, draw, t + 60 + cross, 90)
      t += cross + 100
      sewn(this.second)
    }
    this.pace = 0.6
    const law = t
    t += lead?.between ?? 0
    if (stamp && paper) this.press(stamp, paper, t + 60, go)
    return { law, stamp: t + 60, done: Promise.all(this.moving.map((a) => a.finished)).catch(() => undefined) }
  }

  /** The stamp falls and the paper feels it. */
  private press(stamp: Element, paper: Element, t: number, go: (e: Element, frames: Keyframe[], delay: number, duration: number, easing?: string) => Animation) {
    const letters = stamp.querySelector('.letters') ?? stamp
    go(stamp, [{ opacity: 0, transform: 'scale(1.75)' }, { opacity: 1, offset: 0.35 }, { opacity: 1, transform: 'none' }], t, FALL, 'cubic-bezier(.5,0,.9,.5)')
    go(letters, [{ opacity: 0.55 }, { opacity: 1 }], t + FALL, 220)
    go(paper, [{ transform: 'translateY(0)' }, { transform: 'translateY(3px)' }, { transform: 'translateY(0)' }], t + FALL, 160, 'ease-out')
  }
}
