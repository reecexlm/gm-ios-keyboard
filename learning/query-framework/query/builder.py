"""
builder.py — a fluent way to construct a `Query`.

Pattern: BUILDER.

A `Query` has many optional parts (fields, filters, ordering, paging). Building
one with a giant constructor call is unreadable:

    Query("Account", ["id","name"], LogicalGroup(AND, [Comparison(...), ...]),
          "name", True, 10, 0)   # which arg was which?

The Builder pattern separates *how* you assemble an object from its final
shape. You call small, well-named methods that read like a sentence, and
`build()` hands back the finished immutable-ish product:

    q = (QueryBuilder("Account")
            .select("id", "name", "arr")
            .where(f("region").eq("US") & f("arr").gt(1000))
            .order_by("arr", descending=True)
            .limit(10))

Every method returns `self`, which is what enables the chaining.
"""

from __future__ import annotations

from .ir import (
    Comparison,
    Condition,
    LogicalGroup,
    LogicalOp,
    Operator,
    Query,
)


class _Field:
    """A tiny helper so filters read like English: `f("arr").gt(1000)`.

    Each method returns a `Comparison` leaf. The `&` / `|` operators (defined
    on `Comparison`/`LogicalGroup` via the mixin below) then let you combine
    them into the Composite tree with natural syntax.
    """

    def __init__(self, name: str):
        self.name = name

    def eq(self, value):        return _leaf(self.name, Operator.EQ, value)
    def neq(self, value):       return _leaf(self.name, Operator.NEQ, value)
    def gt(self, value):        return _leaf(self.name, Operator.GT, value)
    def gte(self, value):       return _leaf(self.name, Operator.GTE, value)
    def lt(self, value):        return _leaf(self.name, Operator.LT, value)
    def lte(self, value):       return _leaf(self.name, Operator.LTE, value)
    def in_(self, values):      return _leaf(self.name, Operator.IN, list(values))
    def contains(self, value):  return _leaf(self.name, Operator.CONTAINS, value)


class _Combinable:
    """Mixin giving conditions `&` and `|` so they compose into a tree.

    `a & b & c` collapses into a single flat AND group (rather than nesting
    AND(AND(a,b),c)) purely for tidier output — the Composite handles either.
    """

    def __and__(self, other: Condition) -> "LogicalGroup":
        return _combine(LogicalOp.AND, self, other)

    def __or__(self, other: Condition) -> "LogicalGroup":
        return _combine(LogicalOp.OR, self, other)


# Wire the mixin onto the IR classes without touching ir.py's core definitions.
class Comparison(Comparison, _Combinable):  # type: ignore[misc]
    pass


class LogicalGroup(LogicalGroup, _Combinable):  # type: ignore[misc]
    pass


def _leaf(name: str, op: Operator, value) -> Comparison:
    return Comparison(name, op, value)


def _combine(op: LogicalOp, left: Condition, right: Condition) -> LogicalGroup:
    parts: list[Condition] = []
    for node in (left, right):
        # Flatten same-operator groups: (a AND b) AND c -> AND(a, b, c)
        if isinstance(node, LogicalGroup) and node.op == op:
            parts.extend(node.conditions)
        else:
            parts.append(node)
    return LogicalGroup(op, parts)


def f(name: str) -> _Field:
    """Entry point for building a filter on a field: `f("region").eq("US")`."""
    return _Field(name)


class QueryBuilder:
    """Fluent builder for `Query`. Each setter returns `self` to allow chaining."""

    def __init__(self, entity: str):
        self._q = Query(entity=entity)

    def select(self, *fields: str) -> "QueryBuilder":
        self._q.fields.extend(fields)
        return self

    def where(self, condition: Condition) -> "QueryBuilder":
        self._q.where = condition
        return self

    def order_by(self, field_name: str, descending: bool = False) -> "QueryBuilder":
        self._q.order_by = field_name
        self._q.descending = descending
        return self

    def limit(self, n: int) -> "QueryBuilder":
        self._q.limit = n
        return self

    def offset(self, n: int) -> "QueryBuilder":
        self._q.offset = n
        return self

    def build(self) -> Query:
        return self._q
