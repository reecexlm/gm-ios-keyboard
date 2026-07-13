"""
soql.py — the Salesforce SOQL adapter.

SOQL *looks* like SQL but is a different language, which is exactly why the
Adapter pattern pays off. Rather than littering the framework with
`if backend == "salesforce"`, all the divergence is quarantined in this class:

    identifiers :  bare, unquoted  ->  SELECT Name FROM Account
    strings     :  backslash-escaped  ->  'O\'Brien'   (NOT ''  like SQL)
    tables      :  the object API name, unquoted

If Salesforce changes something tomorrow, this file is the only thing that
moves. That containment is the whole promise of Adapter + Strategy.
"""

from __future__ import annotations

from ..ir import Query
from .base import QueryAdapter
from .registry import register


@register
class SoqlAdapter(QueryAdapter):
    name = "salesforce"

    def quote_identifier(self, name: str) -> str:
        # SOQL identifiers are not quoted; relationships use dot-notation
        # (e.g. Owner.Email), which passes through unchanged.
        return name

    def quote_table(self, name: str) -> str:
        return name

    def _escape_str(self, s: str) -> str:
        # SOQL escapes with a backslash, unlike SQL's doubled-quote convention.
        return s.replace("\\", "\\\\").replace("'", "\\'")

    def format_value(self, value) -> str:
        if value is None:
            return "null"
        if isinstance(value, bool):
            return "true" if value else "false"
        if isinstance(value, (int, float)):
            return str(value)
        return f"'{self._escape_str(str(value))}'"

    def render_contains(self, lhs: str, value) -> str:
        # SOQL's LIKE is already case-insensitive.
        return f"{lhs} LIKE '%{self._escape_str(str(value))}%'"

    def _paging_clause(self, query: Query) -> str:
        parts = []
        if query.limit is not None:
            parts.append(f"LIMIT {query.limit}")
        if query.offset is not None:
            parts.append(f"OFFSET {query.offset}")
        return " ".join(parts)
