/** What a model or a person wrote is text, never tags. */
export const clean = (text: string) =>
  text.replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]!)

/** Something was left out here. */
export const GAP = '<span class="gap">[…]</span>'

/** What goes before and after some words, up to a few lines, with a mark where it was cut. */
export function around(text: string, words: string, room = 110): [string, string] {
  const at = text.indexOf(words)
  if (at < 0) return [`${GAP} `, ` ${GAP}`]
  const [before, after] = [text.slice(0, at), text.slice(at + words.length)]
  const head = before.length > room ? `${GAP} ${before.slice(before.indexOf(' ', before.length - room) + 1)}` : before
  const tail = after.length > room ? `${after.slice(0, after.lastIndexOf(' ', room))} ${GAP}` : after
  return [head, tail]
}
