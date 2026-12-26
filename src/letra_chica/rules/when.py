"""The small language of the conditions: `months > max(1, term_years) and not temporary`.

Only names, numbers, comparisons, `and`, `or`, `not`, arithmetic, `max` and `min`. A comparison
with something the clause does not say is never true.
"""

import ast
import operator
from collections.abc import Callable
from dataclasses import dataclass

COMPARE = {
    ast.Gt: operator.gt, ast.GtE: operator.ge, ast.Lt: operator.lt, ast.LtE: operator.le,
    ast.Eq: operator.eq, ast.NotEq: operator.ne, ast.In: lambda a, b: a in b,
}  # fmt: skip
ARITHMETIC = {
    ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv,
}  # fmt: skip
SUMS = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*", ast.Div: "/"}
CALLS = {"max": max, "min": min}
SIGNS = {
    ast.Gt: ">", ast.GtE: ">=", ast.Lt: "<", ast.LtE: "<=", ast.Eq: "==", ast.NotEq: "!=", ast.In: "in",
}  # fmt: skip

type Values = dict[str, object]


class BadCondition(ValueError):
    pass


@dataclass(frozen=True)
class Condition:
    text: str
    run: Callable[[Values], object]

    def __call__(self, values: Values) -> object:
        return self.run(values)


def parse(text: str, names: set[str]) -> Condition:
    return Condition(text, _build(ast.parse(text, mode="eval").body, names))


def _build(node: ast.AST, names: set[str]) -> Callable[[Values], object]:
    match node:
        case ast.Constant(value=value) if isinstance(value, (int, float, str)):
            return lambda _: value
        case ast.Name(id=name):
            if name not in names:
                raise BadCondition(f"nobody reads {name!r}")
            return lambda values: values.get(name)
        case ast.Tuple(elts=items):
            parts = [_build(i, names) for i in items]
            return lambda values: tuple(p(values) for p in parts)
        case ast.BoolOp(op=op, values=items):
            parts = [_build(i, names) for i in items]
            join = all if isinstance(op, ast.And) else any
            return lambda values: join(bool(p(values)) for p in parts)
        case ast.UnaryOp(op=ast.Not(), operand=item):
            part = _build(item, names)
            return lambda values: not part(values)
        case ast.Compare(left=left, ops=[op], comparators=[right]):
            a, b, compare = _build(left, names), _build(right, names), COMPARE[type(op)]

            def answer(values):
                x, y = a(values), b(values)
                return x is not None and y is not None and compare(x, y)

            return answer
        case ast.BinOp(left=left, op=op, right=right):
            a, b, do = _build(left, names), _build(right, names), ARITHMETIC[type(op)]

            def total(values):
                x, y = a(values), b(values)
                return None if x is None or y is None else do(x, y)

            return total
        case ast.Call(func=ast.Name(id=name), args=items) if name in CALLS:
            parts, call = [_build(i, names) for i in items], CALLS[name]

            def picked(values):
                known = [v for p in parts if (v := p(values)) is not None]
                return call(known) if known else None

            return picked
    raise BadCondition(f"not allowed in a condition: {ast.dump(node)[:80]}")


def tree(text: str) -> object:
    """The same condition as nested lists, so that the page can work it out without this code."""
    return _tree(ast.parse(text, mode="eval").body)


def _tree(node: ast.AST) -> object:
    match node:
        case ast.Constant(value=value):
            return value
        case ast.Name(id=name):
            return ["the", name]
        case ast.Tuple(elts=items):
            return ["list", *map(_tree, items)]
        case ast.BoolOp(op=op, values=items):
            return ["and" if isinstance(op, ast.And) else "or", *map(_tree, items)]
        case ast.UnaryOp(op=ast.Not(), operand=item):
            return ["not", _tree(item)]
        case ast.Compare(left=left, ops=[op], comparators=[right]):
            return [SIGNS[type(op)], _tree(left), _tree(right)]
        case ast.BinOp(left=left, op=op, right=right):
            return [SUMS[type(op)], _tree(left), _tree(right)]
        case ast.Call(func=ast.Name(id=name), args=items) if name in CALLS:
            return [name, *map(_tree, items)]
    raise BadCondition(f"the page cannot work this out: {ast.dump(node)[:80]}")
