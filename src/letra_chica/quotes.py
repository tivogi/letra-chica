"""A quote counts only if it is in the law, letter by letter, on the day of the case."""

import re
from dataclasses import dataclass
from datetime import date
from enum import StrEnum

from letra_chica.corpus.history import Version

SPACE = re.compile(r"\s+")
SHORTEST = 4  # words


class Reason(StrEnum):
    OK = "ok"
    NO_ARTICLE = "no_article"
    NOT_IN_FORCE = "not_in_force"
    DISPUTED = "disputed"
    REPEALED = "repealed"
    NOT_LITERAL = "not_literal"
    OTHER_DATE = "other_date"
    OTHER_ARTICLE = "other_article"
    TOO_SHORT = "too_short"


@dataclass(frozen=True)
class Check:
    ok: bool
    reason: Reason
    start: int = -1
    end: int = -1
    hint: str = ""


def tidy(text: str) -> str:
    """Spaces and line breaks. Nothing else: one changed word can reverse a rule."""
    return SPACE.sub(" ", text).strip()


def verify_quote(history: dict[str, list[Version]], article: str, quote: str, day: date) -> Check:
    article = article.replace(".", "").strip().lower()
    chain = history.get(article)
    if not chain:
        return Check(False, Reason.NO_ARTICLE)
    quote = tidy(quote).strip('“”"«»').strip()
    if len(quote.split()) < SHORTEST:
        return Check(False, Reason.TOO_SHORT)
    now = next((v for v in chain if v.rules_on(day)), None)
    if now is None:
        return Check(False, Reason.NOT_IN_FORCE)
    at = whole_words(quote, now.text) if now.state != "repealed" else -1
    if at >= 0:
        # The words are there, but it is argued whether they still ruled on that day.
        reason = Reason.DISPUTED if now.state == "disputed" else Reason.OK
        return Check(True, reason, at, at + len(quote), now.note)
    # It failed. Saying why lets the agent correct itself and shows the visitor what was wrong.
    for other in chain:
        if other is not now and whole_words(quote, other.text) >= 0:
            return Check(
                False, Reason.OTHER_DATE, hint=f"{other.valid_from}/{other.valid_to or ''}"
            )
    if now.state == "repealed":
        return Check(False, Reason.REPEALED, hint=now.act)
    for number, others in history.items():
        rule = next((v for v in others if v.rules_on(day)), None)
        if number != article and rule and whole_words(quote, rule.text) >= 0:
            return Check(False, Reason.OTHER_ARTICLE, hint=number)
    return Check(False, Reason.NOT_LITERAL)


def whole_words(quote: str, text: str) -> int:
    """Where the quote starts, unless it begins or ends in the middle of a word."""
    at = text.find(quote)
    while at >= 0:
        end = at + len(quote)
        if not (at and text[at - 1].isalnum() and quote[0].isalnum()) and not (
            end < len(text) and text[end].isalnum() and quote[-1].isalnum()
        ):
            return at
        at = text.find(quote, at + 1)
    return -1
