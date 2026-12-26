# Design

**Idea: the papers of a rental come alive.** The world is an Argentine office file: greenish stamped paper, a manila cover with tabs, rubber stamps and the thread that sews the pages. No gavels, scales or marble.

**Name.** "Letra chica" is what people call the part of a contract that nobody reads. The page is about understanding what you sign, not about taking anybody to court, and no word of it says otherwise. In the name, the second word is written small and the thread marks it.

## What people should feel

First, "that is my contract". Then the surprise of changing the date and watching the stamps change with it. And then, hearing the two sides, "I would have believed that one".

## The first five seconds

The title says what it is, the first clause already has its stamp, and three short numbered lines walk through it once: what the contract says, what the law said that day, the stamp. They come at the pace of the thread and go away for good with the first press. On a phone they are numbered as they are read, because there the stamp comes before the law.

The stamps use the words that a person would use: "No vale", "No vale en parte", "Depende", "Permitida". The page always says next to them what they mean, and that "allowed" only means that no law of that day forbids it.

## Signature

A red thread is sewn under the words of the clause, goes behind the paper, crosses to the law and is sewn again under the words that decide. Only then does the stamp fall. If there is no text behind a ruling, there is no thread. Behind the paper it only shows through in the margins, because under the letters it would strike them out.

## Tokens

`design/tokens.css` holds them. Contrast is checked on the page by the browser tests.

| Name | Value | Meaning |
|---|---|---|
| Stamped paper | `#D5E6DF` | The contract |
| Ink | `#17362E` | Text, and "it depends" |
| Cover | `#D9B45B` | The table where the file is open |
| Folder | `#BE9336` | The tabs that are behind |
| Slip | `#F3F7F4` | The law |
| Red | `#A81F38` | The thread and "not valid" |
| Violet | `#4B2E83` | "Allowed", as the ink of an office stamp, the three beats of the first visit, and keyboard focus |

**Type.** Courier Prime for the contract only, because it is a typed document. Jost for everything else: it comes from the geometric letters of the twenties and thirties, the ones on old printed forms.

## Layout

The contract on the left and the law on the right, like an open file. Tabs do the choosing: the ones on the left change the contract, the ones on the right change the law. Each date also carries the fate of the clause that is open, so the story can be read before pressing anything.

The law comes before the explanation, because the explanation follows from it. Dates and law stay in view while a long contract scrolls, and a long article scrolls under the dates.

It opens on June 2021 and on the contract that looks normal, because that is where the surprise is: clauses that are not valid in a text that nobody would stop to read.

On a phone the dates go first and stay at the top as a thin strip, and the law opens right under its clause, as if the file were unfolded there. The thread goes down the right margin and never crosses a text. What was pressed does not move.

**Yours** is the same paper as a printed form with blanks, the kind that is bought in a stationer's. It starts empty: a form that comes filled in answers for somebody else. It has the only dark button of the cover, and a tab of lighter paper.

Under the case, one clause goes through the three steps on the same stamped paper: its words, the row of the table that decides, the words of the law.

## Both sides

In Argentina, to hear both sides is "escuchar las dos campanas", to hear both bells. That is the name of the button and of the view that it opens.

The contract stays on top. The tenant's side writes on a school notebook. The owner's side sends a letter with a heading. The law of that day lies between them, and every quote has to reach it: if the words are there, the thread sews them to the article; if not, they are struck out where they were said. The AI judge writes in pencil, inside a dashed line, straight on the table: what the clause asks for, what the law sets, and its opinion. What counts is on the paper of the contract, with a stamp.

| Seconds, more or less | What happens |
|---|---|
| 0 to 2 | The clause is read: the words that matter are sewn and its topic is noted |
| 2 to 6 | The bell of one side swings and its words come in |
| 6 to 7.5 | Its quote is looked up: sewn, or struck out and tried again |
| 7.5 to 13 | The same for the other side |
| 13 to 16 | The AI judge gives its opinion |
| 16 to 18 | The written rule decides, the stamp falls, and it is said whether the AI judge agreed |

The time of each step depends on what there is to read, and all of it stays between 12 and 20 seconds. A seam at the bottom has one stitch for each step, and a line of text says who is speaking, so it can be followed without sound. It can be paused or skipped. Everything stays on screen to be read calmly. The page follows the voices until the visitor scrolls.

That the voices are sometimes wrong is not in a warning. It is the end of the story: what the AI judge said, what the rule says, and what each of them got in the exam.

The view takes a stream of steps (`web/src/steps.ts`). It comes from a recording or, with `?live` on the computer where the models run, from the network. In "yours" there are no voices: what was written, the rule, the article, the stamp.

## Motion

Web Animations API, no library. Inside the dialog every wait is also an animation, so one pause stops all of it.

| What moves | Why | How |
|---|---|---|
| Stitches | They mark the words | One every 13 ms, never more than 260 ms for each end |
| The loose thread | Shows where the ruling comes from | 460 ms, slow at both ends. After the first time, everything takes 60 % |
| The stamp | The decision is final | A fall of 170 ms, a push of 3 px on the paper |
| The other stamps | The date changed for all of them | 150 ms each, one after the other |
| A bell | Who is speaking | One swing of 1.1 s |
| The words of a voice | They are read as they are heard | One every 48 ms at most |
| A line in red | The law does not have that sentence | 620 ms, from the first word to the last |

**Reduced motion:** everything is in its place at once, also the two sides.

## Stamps

Five shapes, so that they can be told apart in grey: a double rectangle for "not valid", a filled half for "not valid in part", an angular frame for "it depends", an oval for "allowed", a broken line for "not checked". The same shapes are the small signs of the dates and the count. The ink is weaker on one side, a different one each time, because nobody presses evenly.

"Allowed" and not "valid": the page knows that no rule forbids the clause, which is less than saying that it is right. In the code they keep their old names: `void`, `part`, `disputed`, `stands`.

"Not checked" is for a clause that no rule of the page looks at, also when it is only a part of a clause and nothing else in it falls. It has the broken line of the pencil, because nobody can answer for it, and no thread. It is explained at the foot of the page only when a contract has one.

## States

Reading the book of laws, no connection with a way to try again, a clause that needs no stamp, a date that is missing, before the Code or in the future, a blank that is empty or impossible, an answer that depends on another blank, a quote struck out, a quote cut in the middle of a word, a text whose force is argued, a passage that goes on, a side that found no quote that exists, a clause that nobody recorded, a model that is thinking, a program that does not answer.

## References

| Reference | What we took | What we left |
|---|---|---|
| Argentine court files | Manila covers, the margin line, sewn pages | Seals of real institutions |
| Security printing on official paper | A rosette of fine curves that says "document" | Anything that looks like a real stamp duty |
| Printed rental forms | Blanks inside sentences | Their tiny letters |
| Library due-date slips | A stamp on paper is read at once | Nostalgia |

## Do not

Chat bubbles, robot avatars, typing dots, columns of cards, or percentages of confidence.

`design/key-screen.html` is the first sketch, kept to compare. It moved with `anime.js` and used Bricolage Grotesque; the page uses neither. In the page, `?l=en`, `?c=agency`, `?k=a3` and `?d=B` choose the language, the contract, the clause and the date, and `?still` skips the movement. `?hear` opens the two sides, and `?guide` shows the three beats again.
