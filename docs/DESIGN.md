# Design

**Idea: the case file comes alive.** The world is an Argentine court file: greenish stamped paper, a manila cover with tabs, rubber stamps and the thread that sews the pages. No gavels, scales or marble.

## What people should feel

First, "that is my contract". Then the surprise of changing the date and watching the stamps change with it.

## Signature

A red thread is sewn under the words of the clause, goes behind the paper, crosses to the law and is sewn again under the words that decide. Only then does the stamp fall. If there is no text behind a ruling, there is no thread. Behind the paper it only shows through in the margins, because under the letters it would strike them out.

## Tokens

`design/tokens.css` holds them. Contrast is checked on the page by the browser tests.

| Name | Value | Meaning |
|---|---|---|
| Stamped paper | `#D5E6DF` | The contract |
| Ink | `#17362E` | Text, and "disputed" |
| Cover | `#D9B45B` | The table where the file is open |
| Folder | `#BE9336` | The tabs that are behind |
| Slip | `#F3F7F4` | The law |
| Red | `#A81F38` | The thread and "void" |
| Violet | `#4B2E83` | "No objection", as the ink of an office stamp, and keyboard focus |

**Type.** Courier Prime for the contract only, because it is a typed document. Jost for everything else: it comes from the geometric letters of the twenties and thirties, the ones on old printed forms.

## Layout

The contract on the left and the law on the right, like an open file. Tabs do the choosing: the ones on the left change the contract, the ones on the right change the law. Each date also carries the fate of the clause that is open, so the story can be read before pressing anything.

The law comes before the explanation, because the explanation follows from it. Dates and law stay in view while a long contract scrolls, and a long article scrolls under the dates.

It opens on June 2021 and on the contract that looks normal, because that is where the surprise is: three void clauses in a text that nobody would stop to read.

On a phone the dates go first and stay at the top as a thin strip, and the law opens right under its clause, as if the file were unfolded there. The thread goes down the right margin and never crosses a text. What was pressed does not move.

**Yours** is the same paper as a printed form with blanks, the kind that is bought in a stationer's. It starts empty: a form that comes filled in answers for somebody else.

Under the case, one clause goes through the three steps on the same stamped paper: its words, the row of the table that decides, the words of the law.

## Motion

Web Animations API, no library.

| What moves | Why | How |
|---|---|---|
| Stitches | They mark the words | One every 13 ms, never more than 260 ms for each end |
| The loose thread | Shows where the ruling comes from | 460 ms, slow at both ends. After the first time, everything takes 60 % |
| The stamp | The decision is final | A fall of 170 ms, a push of 3 px on the paper |
| The other stamps | The date changed for all of them | 150 ms each, one after the other |

**Reduced motion:** everything is in its place at once. "Sew it again" repeats the movement for whoever wants to see it twice.

## Stamps

Four shapes, so that they can be told apart in grey: a double rectangle for void, a filled half for void in part, an angular frame for disputed, an oval for no objection. The same shapes are the small signs of the dates and the count. The ink is weaker on one side, a different one each time, because nobody presses evenly.

"No objection" and not "valid": the page knows that no rule forbids the clause, which is less than saying that it is right.

## States

Reading the book of laws, no connection with a way to try again, a clause that needs no stamp, a date that is missing, before the Code or in the future, a blank that is empty or impossible, an answer that depends on another blank, a quote struck out, a text whose force is argued, a passage that goes on, a trial that was not recorded, an exam that was not sat.

## References

| Reference | What we took | What we left |
|---|---|---|
| Argentine court files | Manila covers, the margin line, sewn pages | Seals of real institutions |
| Security printing on official paper | A rosette of fine curves that says "document" | Anything that looks like a real stamp duty |
| Printed rental forms | Blanks inside sentences | Their tiny letters |
| Library due-date slips | A stamp on paper is read at once | Nostalgia |

## Do not

Chat bubbles, robot avatars, typing dots, columns of cards, or percentages of confidence.

`design/key-screen.html` is the first sketch, kept to compare. It moved with `anime.js` and used Bricolage Grotesque; the page uses neither. In the page, `?l=en`, `?c=agency`, `?k=a3` and `?d=B` choose the language, the contract, the clause and the date, and `?still` skips the movement.
