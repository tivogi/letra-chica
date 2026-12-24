"""Nothing here is a model. The same reading on the same day always gives the same ruling."""

from dataclasses import dataclass, field
from datetime import date

from juicio.law import on
from juicio.rules.table import Rule, days, kinds

RANK = {"stands": 0, "disputed": 1, "void": 2}
DEFAULT_TERM = 2.0  # years, when nobody says how long the contract lasts
CONSUMER = ("24.240/37.b", "24.240/2.1")
CONSUMER_WHY = {
    "es": "El locador es una empresa: la ley 24.240 borra las cláusulas donde quien alquila "
    "renuncia a un derecho.",
    "en": "The landlord is a business: Law 24,240 strikes out clauses where the tenant gives up "
    "a right.",
}
CONSUMER_ACT = {
    "es": "Reclamá en Defensa del Consumidor: es gratis.",
    "en": "Complain to the consumer protection office: it is free.",
}


# A form that one side wrote, or took from someone else, and the other could only sign (article 984).
ADHESION = ("988.b", "984.1")
ADHESION_WHY = {
    "es": "Entre particulares esta cláusula vale. Pero si no pudiste discutir el texto, el Código da por "
    "no escritas las renuncias a tus derechos. Que haya sido así lo decide un juez.",
    "en": "Between private people this clause holds. But if you could not discuss the text, the Code "
    "takes waivers of your rights as not written. Whether it was so is for a judge.",
}
ADHESION_ACT = {
    "es": "Guardá los mensajes que muestren que te dieron el texto ya escrito.",
    "en": "Keep the messages that show you were handed the text already written.",
}


@dataclass(frozen=True)
class Point:
    """One thing that a clause does, and the words where it does it."""

    kind: str
    evidence: str = ""
    values: dict[str, object] = field(default_factory=dict)


@dataclass(frozen=True)
class Ruling:
    verdict: str
    units: tuple[str, ...]
    why: dict[str, str]
    act: dict[str, str]
    point: Point
    rule: Rule | None = None
    part: bool = False  # only a piece of the clause falls


@dataclass(frozen=True)
class Verdict:
    """The clause is as good as its worst part."""

    verdict: str
    units: tuple[str, ...]
    rulings: tuple[Ruling, ...]

    @property
    def part(self) -> bool:
        """Everything that falls in the clause falls only in part."""
        void = [r for r in self.rulings if r.verdict == "void"]
        return bool(void) and all(r.part for r in void)


def judge(
    points: list[Point],
    day: date,
    *,
    term_years: float | None = None,
    business: bool = False,
    adhesion: bool = False,
) -> Verdict:
    if day < days()["code"]:
        raise ValueError("this book of laws begins on 1 August 2015")
    case = {"term_years": term_years or DEFAULT_TERM}
    rulings = [
        _rule_on(point, day, case, business, adhesion) for point in points or [Point("other")]
    ]
    worst = max(rulings, key=lambda r: RANK[r.verdict]).verdict
    units = dict.fromkeys(u for r in rulings if r.verdict == worst for u in r.units)
    return Verdict(worst, tuple(units), tuple(rulings))


def _rule_on(point: Point, day: date, case: dict, business: bool, adhesion: bool) -> Ruling:
    values = case | point.values
    for rule in kinds()[point.kind].rules:
        if not rule.rules_on(day) or (rule.condition and not rule.condition(values)):
            continue
        if business and rule.gives_up and rule.ruling != "void":
            units = (CONSUMER[0], *rule.units)
            return Ruling("void", units, CONSUMER_WHY, CONSUMER_ACT, point, rule)
        if adhesion and rule.gives_up and rule.ruling == "stands":
            units = (*ADHESION, *rule.units)
            return Ruling("disputed", units, ADHESION_WHY, ADHESION_ACT, point, rule)
        cap = rule.cap(values) if rule.cap else None
        why = {k: v.replace("{cap}", _months(cap, k)) for k, v in rule.why.items()}
        part = bool(rule.part and rule.part(values))
        return Ruling(rule.ruling, rule.units, why, rule.act, point, rule, part)
    raise LookupError(f"no rule about {point.kind} on {day}")


def _months(count: float | None, language: str) -> str:
    if count is None:
        return ""
    number = f"{round(count, 1):g}".replace(".", "," if language == "es" else ".")
    word = ("mes", "meses") if language == "es" else ("month", "months")
    return f"{number} {word[number != '1']}"


def text_of(unit: str, day: date) -> str | None:
    """The words of the law that a ruling prints, as they were that day."""
    from juicio.corpus.units import units

    number = unit.rpartition(".")[0]
    version = on(number, day)
    return next((u.whole for u in units(number, version.text) if u.id == unit), None)
