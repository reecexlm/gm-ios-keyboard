"""
sql.py — the SQL-family adapters: MySQL and Postgres.

MySQL and Postgres share ~90% of their SQL, so a private `_SqlAdapter` captures
the common behaviour (SQL-standard string escaping, LIMIT/OFFSET paging) and
the two concrete adapters override only what genuinely differs:

    identifier quoting :  `col`      (MySQL)   vs   "col"   (Postgres)
    case-insensitive   :  LIKE       (MySQL)   vs   ILIKE   (Postgres)

This is Template Method layered on Template Method: `base.QueryAdapter` fixed
the *clause order*; `_SqlAdapter` fixes the *SQL-family conventions*; the leaf
classes fix the *product-specific spelling*. Each layer overrides less.
"""

from __future__ import annotations

from ..ir import Query
from .base import QueryAdapter
from .registry import register


class _SqlAdapter(QueryAdapter):
    """Behaviour common to standard SQL databases."""

    # SQL standard: escape a single quote by doubling it -> 'it''s'
    def _escape_str(self, s: str) -> str:
        return s.replace("'", "''")

    def format_value(self, value) -> str:
        if value is None:
            return "NULL"
        if isinstance(value, bool):
            return "TRUE" if value else "FALSE"
        if isinstance(value, (int, float)):
            return str(value)
        return f"'{self._escape_str(str(value))}'"

    def _paging_clause(self, query: Query) -> str:
        parts = []
        if query.limit is not None:
            parts.append(f"LIMIT {query.limit}")
        if query.offset is not None:
            parts.append(f"OFFSET {query.offset}")
        return " ".join(parts)


@register
class MySQLAdapter(_SqlAdapter):
    name = "mysql"

    def quote_identifier(self, name: str) -> str:
        escaped = name.replace("`", "``")
        return f"`{escaped}`"

    def render_contains(self, lhs: str, value) -> str:
        # MySQL's default collations are case-insensitive, so plain LIKE works.
        return f"{lhs} LIKE '%{self._escape_str(str(value))}%'"


@register
class PostgresAdapter(_SqlAdapter):
    name = "postgres"

    def quote_identifier(self, name: str) -> str:
        escaped = name.replace('"', '""')
        return f'"{escaped}"'

    def render_contains(self, lhs: str, value) -> str:
        # Postgres LIKE is case-sensitive; ILIKE is the case-insensitive form.
        return f"{lhs} ILIKE '%{self._escape_str(str(value))}%'"
