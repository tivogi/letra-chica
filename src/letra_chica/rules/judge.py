"""Nothing here is a model. The same reading on the same day always gives the same ruling."""

from dataclasses import dataclass, field
from datetime import date

from letra_chica.law import on
from letra_chica.rules.table import Rule, days, kinds

RANK = {"stands": 0, "disputed": 1, "void": 2}

# Somebody who lets homes as a trade, with a company or without one (Law 24.240, article 2).
# These words go after the ones of the rule: the reader has to know what is owed instead.
CONSUMER = ("24.240/37.b", "24.240/2.1")
CONSUMER_WHY = {
    "es": "Acá alquila alguien que se dedica a eso: la ley 24.240 da por no puestas las cláusulas donde "
    "renunciás a un derecho. El locador puede discutir que tu contrato sea de consumo.",
    "en": "Here the landlord lets homes as a trade: Law 24,240 takes clauses where you give up a right "
    "as not agreed. The landlord may argue that yours is not a consumer contract.",
}
CONSUMER_JUDGE = {
    "es": "Acá alquila alguien que se dedica a eso: con la ley 24.240 podés sostener que la cláusula "
    "no vale porque recorta tus derechos. Lo decide un juez.",
    "en": "Here the landlord lets homes as a trade: with Law 24,240 you can argue that the clause does "
    "not count because it cuts your rights. It is for a judge.",
}
CONSUMER_ACT = {
    "es": "Reclamar en Defensa del Consumidor es gratis, pero no frena un juicio ni sus plazos.",
    "en": "Complaining to the consumer protection office is free, but it stops no lawsuit or deadline.",
}


# A form that one side wrote, or took from someone else, and the other could only sign (article 984).
ADHESION = ("988.b", "984.1")
ADHESION_WHY = {
    "es": "Pero si no pudiste discutir el texto, el Código da por no escritas las renuncias a tus "
    "derechos. Que haya sido así lo decide un juez.",
    "en": "But if you could not discuss the text, the Code takes waivers of your rights as not "
    "written. Whether it was so is for a judge.",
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
    by: str = "rule"  # what decides: the table, or a law that goes before it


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
    temporary: bool = False,
    business: bool = False,
    adhesion: bool = False,
) -> Verdict:
    if day < days()["code"]:
        raise ValueError("this book of laws begins on 1 August 2015")
    # Whether it is a temporary let belongs to the whole contract: the clause about the length says it.
    temporary = temporary or any(p.values.get("temporary") for p in points)
    case = {"term_years": term_years or legal_term(day), "temporary": temporary}
    rulings = [
        _rule_on(point, day, case, business, adhesion) for point in points or [Point("other")]
    ]
    worst = max(rulings, key=lambda r: RANK[r.verdict]).verdict
    units = dict.fromkeys(u for r in rulings if r.verdict == worst for u in r.units)
    return Verdict(worst, tuple(units), tuple(rulings))


def legal_term(day: date) -> float:
    """What a contract lasts when it does not say it (article 1198)."""
    return 3.0 if days()["27.551"] <= day < days()["70/2023"] else 2.0


def _rule_on(point: Point, day: date, case: dict, business: bool, adhesion: bool) -> Ruling:
    values = case | point.values
    for rule in kinds()[point.kind].rules:
        if not rule.rules_on(day) or (rule.condition and not rule.condition(values)):
            continue
        if business and rule.gives_up and rule.ruling != "void":
            falls = rule.gives_up is True
            units = (rule.struck_by or CONSUMER[0], *rule.units, CONSUMER[1])
            why = _after(rule.why, CONSUMER_WHY if falls else CONSUMER_JUDGE)
            verdict = "void" if falls else "disputed"
            act = _after(rule.act, CONSUMER_ACT)
            return Ruling(verdict, units, why, act, point, rule, by="consumer")
        if adhesion and rule.gives_up and rule.ruling != "void":
            units = (*ADHESION, *rule.units)
            why, act = _after(rule.why, ADHESION_WHY), _after(rule.act, ADHESION_ACT)
            return Ruling("disputed", units, why, act, point, rule, by="adhesion")
        cap = rule.cap(values) if rule.cap else None
        why = {k: v.replace("{cap}", _months(cap, k)) for k, v in rule.why.items()}
        part = bool(rule.part and rule.part(values))
        return Ruling(rule.ruling, rule.units, why, rule.act, point, rule, part)
    raise LookupError(f"no rule about {point.kind} on {day}")


def _after(own: dict[str, str], more: dict[str, str]) -> dict[str, str]:
    return {k: f"{own[k]} {text}" if k in own else text for k, text in more.items()}


def _months(count: float | None, language: str) -> str:
    if count is None:
        return ""
    number = f"{round(count, 1):g}".replace(".", "," if language == "es" else ".")
    word = ("mes", "meses") if language == "es" else ("month", "months")
    return f"{number} {word[number != '1']}"


def text_of(unit: str, day: date) -> str | None:
    """The words of the law that a ruling prints, as they were that day."""
    from letra_chica.corpus.units import units

    number = unit.rpartition(".")[0]
    version = on(number, day)
    return next((u.whole for u in units(number, version.text) if u.id == unit), None)
