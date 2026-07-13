"""
base.py — the abstract adapter that every backend extends.

Three patterns meet in this one class:

  * ADAPTER   — the framework speaks one language (the `Query` IR). Each real
                database speaks its own (MySQL dialect, SOQL, ...). An adapter
                *adapts* our IR to a specific target language. Callers depend
                only on `QueryAdapter`, never on a concrete backend.

  * STRATEGY  — the adapters are interchangeable. Pick one at runtime and the
                rest of the system is unchanged. "Which backend?" becomes a
                pluggable strategy rather than a pile of if/else.

  * TEMPLATE  — `translate()` defines the *fixed skeleton* of a SELECT
    METHOD     statement (SELECT … FROM … WHERE … ORDER BY … LIMIT …). The
               invariant order lives here, once. Subclasses only fill in the
               *varying* steps (how to quote an identifier, how to escape a
               string, how paging is spelled). This is the difference between
               "every adapter re-implements a whole SQL builder" and "every
               adapter overrides four small hooks".

The class also implements the VISITOR interface (`render_comparison`,
`render_logical`) from ir.py, so a `Condition` tree can render itself against
whichever dialect is active.
"""

from __future__ import annotations

from abc import abstractmethod

from ..ir import Comparison, Dialect, LogicalGroup, LogicalOp, Operator, Query


class QueryAdapter(Dialect):
    """Base adapter. Implements the SELECT *skeleton*; subclasses fill hooks."""

    # A human/registry-facing name, set by concrete subclasses.
    name: str = "base"

    # ---- TEMPLATE METHOD ---------------------------------------------------
    # This method is intentionally NOT abstract and should generally not be
    # overridden. It encodes the one true clause order; subclasses customise
    # behaviour only through the hooks it calls.
    def translate(self, query: Query) -> str:
        clauses = [self._select_clause(query), self._from_clause(query)]

        if query.where is not None:
            # VISITOR dispatch: the condition tree renders itself against
            # `self` (this dialect). Nested groups recurse automatically.
            clauses.append("WHERE " + query.where.accept(self))

        if query.order_by is not None:
            direction = "DESC" if query.descending else "ASC"
            clauses.append(f"ORDER BY {self.quote_identifier(query.order_by)} {direction}")

        paging = self._paging_clause(query)
        if paging:
            clauses.append(paging)

        return "\n".join(clauses)

    # ---- Fixed steps that rarely vary -------------------------------------
    def _select_clause(self, query: Query) -> str:
        cols = ", ".join(self.quote_identifier(c) for c in query.fields) or "*"
        return f"SELECT {cols}"

    def _from_clause(self, query: Query) -> str:
        return f"FROM {self.quote_table(query.entity)}"

    # ---- VISITOR implementation over the Condition composite --------------
    def render_logical(self, node: LogicalGroup) -> str:
        joiner = " AND " if node.op == LogicalOp.AND else " OR "
        rendered = joiner.join(child.accept(self) for child in node.conditions)
        return f"({rendered})"

    def render_comparison(self, node: Comparison) -> str:
        lhs = self.quote_identifier(node.field)
        if node.op == Operator.IN:
            items = ", ".join(self.format_value(v) for v in node.value)
            return f"{lhs} IN ({items})"
        if node.op == Operator.CONTAINS:
            return self.render_contains(lhs, node.value)
        sql_op = {
            Operator.EQ: "=",
            Operator.NEQ: "!=",
            Operator.GT: ">",
            Operator.GTE: ">=",
            Operator.LT: "<",
            Operator.LTE: "<=",
        }[node.op]
        return f"{lhs} {sql_op} {self.format_value(node.value)}"

    # ---- HOOKS: the steps that actually differ per backend ----------------
    # These are the *primitive operations* of the Template Method. Concrete
    # adapters override them; that is the whole surface area of a new backend.

    @abstractmethod
    def quote_identifier(self, name: str) -> str:
        """Quote a column name (`` `x` `` vs "x" vs bare x)."""

    def quote_table(self, name: str) -> str:
        """How the entity/table is referenced. Defaults to identifier quoting."""
        return self.quote_identifier(name)

    @abstractmethod
    def format_value(self, value) -> str:
        """Render a literal (string escaping differs sharply across backends)."""

    @abstractmethod
    def render_contains(self, lhs: str, value) -> str:
        """Case-insensitive substring match — spelled differently everywhere."""

    @abstractmethod
    def _paging_clause(self, query: Query) -> str:
        """LIMIT/OFFSET syntax. Returns '' when no paging is requested."""
