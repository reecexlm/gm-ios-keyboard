"""
ir.py — the Intermediate Representation (IR) for a query.

This is the *heart* of a metadata-driven query framework: a single, database-
agnostic description of "what the caller wants". Nothing in this file knows
anything about MySQL, Postgres, or Salesforce. That ignorance is the entire
point — it is what lets one query be translated to many backends.

Two design patterns live here:

  * COMPOSITE  — a filter is a *tree*. A leaf (`Comparison`) and a branch
                 (`LogicalGroup`) share one interface (`Condition`), so callers
                 can treat "region = 'US'" and "(a AND (b OR c))" uniformly.

  * VISITOR    — every `Condition` has `accept(dialect)`. Instead of the
                 condition knowing how to render itself as MySQL/SOQL/etc.
                 (which would bloat this file and couple it to every backend),
                 it *hands itself* to a visitor (the dialect) via double
                 dispatch. New backend = new visitor, zero edits here.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class Operator(Enum):
    """The comparison operators our little query language understands."""
    EQ = "eq"          # field == value
    NEQ = "neq"        # field != value
    GT = "gt"          # field >  value
    GTE = "gte"        # field >= value
    LT = "lt"          # field <  value
    LTE = "lte"        # field <= value
    IN = "in"          # field IN (v1, v2, ...)
    CONTAINS = "contains"  # case-insensitive substring match (LIKE '%x%')


class LogicalOp(Enum):
    AND = "and"
    OR = "or"


# ---------------------------------------------------------------------------
# COMPOSITE pattern: Condition is the common interface for both leaves and
# branches of the filter tree.
# ---------------------------------------------------------------------------
class Condition(ABC):
    """A node in the filter tree. Could be a single comparison or a group."""

    @abstractmethod
    def accept(self, dialect: "Dialect") -> str:
        """VISITOR hook: double-dispatch to the right `render_*` on the dialect.

        The condition does not render *itself* — it calls back into the
        visitor. That is what keeps dialect-specific SQL out of this file.
        """
        raise NotImplementedError


@dataclass
class Comparison(Condition):
    """A LEAF of the composite: `field <op> value`."""
    field: str
    op: Operator
    value: Any

    def accept(self, dialect: "Dialect") -> str:
        return dialect.render_comparison(self)


@dataclass
class LogicalGroup(Condition):
    """A BRANCH of the composite: several conditions joined by AND / OR.

    Because `conditions` is a list of `Condition`, a group can contain other
    groups — arbitrarily nested boolean logic — for free. That recursion is
    the payoff of the Composite pattern.
    """
    op: LogicalOp
    conditions: list[Condition]

    def accept(self, dialect: "Dialect") -> str:
        return dialect.render_logical(self)


# ---------------------------------------------------------------------------
# The Query object itself: plain data. No behaviour, no backend knowledge.
# ---------------------------------------------------------------------------
@dataclass
class Query:
    """Everything needed to describe a read against one business object."""
    entity: str                      # e.g. "Account"
    fields: list[str] = field(default_factory=list)
    where: Condition | None = None   # the root of the (optional) filter tree
    order_by: str | None = None
    descending: bool = False
    limit: int | None = None
    offset: int | None = None


# ---------------------------------------------------------------------------
# VISITOR interface. The IR only depends on this abstract shape; concrete
# dialects (MySQL/Postgres/SOQL) implement it over in the adapters package.
# Declared here to avoid a circular import and to document the contract that
# `accept` relies on.
# ---------------------------------------------------------------------------
class Dialect(ABC):
    @abstractmethod
    def render_comparison(self, node: Comparison) -> str: ...

    @abstractmethod
    def render_logical(self, node: LogicalGroup) -> str: ...
