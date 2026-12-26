/** Rubber stamps. Each answer has its own outline, so they can be told apart without colour. */
import type { Printed } from './book.ts'
import { stampWords } from './copy.ts'
import type { Language } from './rules.ts'

const text = (x: number, y: number, size: number, width: number, words: string, extra = '') =>
  `<text x="${x}" y="${y}" font-size="${size}" textLength="${width}" lengthAdjust="spacingAndGlyphs" text-anchor="middle"${extra}>${words}</text>`

const DRAW: Record<Printed, (w: string[]) => string> = {
  void: ([w]) => `<path d="M5 5H235V95H5Z" fill="none" stroke-width="7"/><path d="M14 14H226V86H14Z" fill="none" stroke-width="2"/>${text(120, 68, w!.length > 7 ? 46 : 52, 186, w!)}`,
  part: ([a, b, c, d]) =>
    `<path d="M4 4H236V96H4Z" fill="none" stroke-width="5"/><path d="M4 4H152L122 96H4Z" stroke="none"/>${text(68, 46, 36, a!.length * 24, a!, ' class="out"')}${text(66, 82, 36, b!.length * 22, b!, ' class="out"')}${text(192, 43, 26, 34, c!)}${text(183, 76, 26, 76, d!)}`,
  disputed: ([w]) => `<path d="M26 6H214L235 50L214 94H26L5 50Z" fill="none" stroke-width="5"/>${text(120, 64, 40, 100 + w!.length * 8, w!)}`,
  stands: ([w]) =>
    `<ellipse cx="120" cy="50" rx="116" ry="46" fill="none" stroke-width="5"/><ellipse cx="120" cy="50" rx="106" ry="37" fill="none" stroke-width="1.6"/>${text(120, 63, 37, w!.length * 18.6, w!)}`,
  unchecked: ([w]) => `<path d="M5 12H235V88H5Z" fill="none" stroke-width="4" stroke-dasharray="13 8"/>${text(120, 62, 34, 196, w!)}`,
}

/** Nobody presses a stamp twice in the same way: `turn` changes the tilt and where the ink is weak. */
export function stamp(mark: Printed, l: Language, turn: number): string {
  const tilt = [-4, 2.5, -2, 4, -5.5, 1.5][turn % 6]
  const fade = ['weak-a', 'weak-b', 'weak-c'][turn % 3]
  return `<svg class="stamp ${mark}" viewBox="0 0 240 100" aria-hidden="true" data-tilt="${tilt}"><g transform="rotate(${tilt} 120 50) translate(6 3) scale(.95 .94)" mask="url(#${fade})" fill="currentColor" stroke="currentColor"><g class="letters">${DRAW[mark](stampWords[l][mark])}</g></g></svg>`
}

/** The same outlines, small, beside words. */
export const sign = (mark: Printed) =>
  `<svg class="sign ${mark}" viewBox="0 0 24 16" aria-hidden="true">${
    {
      void: '<path d="M2 2H22V14H2Z" fill="currentColor"/>',
      part: '<path d="M2 2H22V14H2Z" fill="none"/><path d="M2 2H14L10 14H2Z" fill="currentColor"/>',
      disputed: '<path d="M6 2H18L22 8L18 14H6L2 8Z" fill="none"/>',
      stands: '<ellipse cx="12" cy="8" rx="10" ry="6" fill="none"/>',
      unchecked: '<path d="M2 3H22V13H2Z" fill="none" stroke-dasharray="4 2.4"/>',
    }[mark]
  }</svg>`

/** A small hand bell for each side: in Spanish, to hear both sides is to hear both bells. */
export const bell = () =>
  '<svg class="bell" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2.5v3M5 17c1.8-1.5 2-3.7 2-6a5 5 0 0 1 10 0c0 2.3.2 4.5 2 6Z" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/><circle cx="12" cy="20" r="1.9" fill="currentColor"/></svg>'

/** Guilloche: the engraved rosette that stamped paper carries against forgery. */
export function rosette(): string {
  const ring = (n: number, radius: number, swing: number, waves: number, detail: number) =>
    Array.from({ length: n }, (_, k) => {
      let d = ''
      for (let i = 0; i <= 360; i += 2) {
        const a = (i * Math.PI) / 180
        const r = radius + swing * Math.sin(waves * a + (k * 2 * Math.PI) / n) * (1 + 0.28 * Math.cos(detail * a))
        d += `${i ? 'L' : 'M'}${(r * Math.cos(a)).toFixed(1)} ${(r * Math.sin(a)).toFixed(1)}`
      }
      return `<path d="${d}Z"/>`
    }).join('')
  return `<svg class="seal" viewBox="-100 -100 200 200" aria-hidden="true">${ring(14, 74, 20, 12, 6)}${ring(10, 38, 14, 8, 8)}<circle r="97"/><circle r="53"/><circle r="20"/></svg>`
}
