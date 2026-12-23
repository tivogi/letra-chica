# Design

**Idea: the case file comes alive.** The world is an Argentine court file: greenish stamped paper, a manila cover, rubber stamps and the thread that sews the pages. No gavels, scales or marble.

## What people should feel

That something serious is being decided, and that every decision can be followed with a finger back to the law.

## Signature

A red thread leaves the clause and is sewn, stitch by stitch, to the exact words of the article. Then the stamp falls. If there is no quote, there is no thread, and without a thread there is no stamp.

## Tokens

`design/tokens.css` holds them. Contrast was measured on the page.

| Name | Value | Meaning |
|---|---|---|
| Stamped paper | `#D5E6DF` | The contract |
| Ink | `#17362E` | Text |
| Cover | `#D9B45B` | The room, and the highlighter |
| Slip | `#F3F7F4` | The law |
| Red | `#A81F38` | Thread and "void" |
| Violet | `#4B2E83` | "Valid" and keyboard focus |

**Type.** Courier Prime for the contract only, because it is a typed document. Bricolage Grotesque for everything else.

## Layout

The contract on the left, the hearing on the right: prosecution, defence, the law, the ruling. On narrow screens they stack, and the thread runs along the right margin so that it never crosses text.

Two tabs, "Until December 2023" and "Today", change the law under the same clause. That comparison is the hook: watch a void clause become valid.

## Motion

| What moves | Why | How |
|---|---|---|
| The thread | Shows where the ruling comes from | `anime.js`, drawn along its length, 720 ms, ease in and out |
| The stamp | The decision is final | `anime.js`, 190 ms fall and a small bounce, after the thread arrives |
| The law slip | The date changed | Only the text that changed |

`anime.js` 5.1.0, MIT, 18.7 KB compressed. **Reduced motion:** thread and stamp appear in place.

## Stamps

Void, arguable and valid have different **shapes**, not only colours, so they can be told apart in grey or at a glance.

## States

Waiting for a contract, reading, arguing, quote rejected (the argument is crossed out and says why), ruling, no ruling, limit reached, provider unavailable, recorded trial.

## References

| Reference | What we took | What we left |
|---|---|---|
| Argentine court files | Folio numbers, margin line, sewn pages | Seals of real institutions |
| Security printing on official paper | Fine curves that say "document" | Anything that looks like a real stamp duty |
| Library due-date slips | A date stamped on paper is instantly read | Nostalgia |
| Evidence boards | A thread is the clearest way to say "this comes from there" | Pins, photos, drama |

## Do not

Chat bubbles, robot avatars, typing dots, columns of cards, or percentages of confidence.

Open `design/key-screen.html` to see it move. `?w=now` shows today's law, `?c=0` to `?c=2` choose a clause, `?l=en` switches language, `?still` skips the movement.
