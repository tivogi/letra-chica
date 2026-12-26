"""The ruling: what the written rules say about a reading of a clause, on a given day."""

from letra_chica.rules.judge import Point, Ruling, Verdict, judge
from letra_chica.rules.table import Kind, Rule, kinds

__all__ = ["Kind", "Point", "Rule", "Ruling", "Verdict", "judge", "kinds"]
