"""
Tests that also read as a tour of the design.

Run:  python -m pytest    (or)   python tests/test_adapters.py
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from query import (  # noqa: E402
    QueryBuilder,
    available_backends,
    create_adapter,
    f,
)
from query.adapters.registry import register  # noqa: E402


def simple_query():
    return (
        QueryBuilder("Account")
        .select("id", "name")
        .where(f("region").eq("US") & f("arr").gte(1000))
        .order_by("name")
        .limit(5)
        .build()
    )


# --- ADAPTER / STRATEGY: same IR, backend-specific output ------------------
def test_identifier_quoting_differs_per_backend():
    q = simple_query()
    assert "`id`" in create_adapter("mysql").translate(q)
    assert '"id"' in create_adapter("postgres").translate(q)
    assert "SELECT id, name" in create_adapter("salesforce").translate(q)


def test_string_escaping_is_backend_specific():
    q = QueryBuilder("Account").where(f("name").eq("O'Brien")).build()
    # SQL family doubles the quote; SOQL uses a backslash.
    assert "'O''Brien'" in create_adapter("mysql").translate(q)
    assert "'O''Brien'" in create_adapter("postgres").translate(q)
    assert "'O\\'Brien'" in create_adapter("salesforce").translate(q)


def test_case_insensitive_contains():
    q = QueryBuilder("Account").where(f("name").contains("acme")).build()
    assert "LIKE '%acme%'" in create_adapter("mysql").translate(q)
    assert "ILIKE '%acme%'" in create_adapter("postgres").translate(q)   # Postgres-only keyword
    assert "LIKE '%acme%'" in create_adapter("salesforce").translate(q)


# --- COMPOSITE: nested boolean logic renders recursively -------------------
def test_nested_boolean_groups():
    q = QueryBuilder("Account").where(
        f("a").eq(1) & (f("b").eq(2) | f("c").eq(3))
    ).build()
    sql = create_adapter("postgres").translate(q)
    # The inner OR is parenthesised inside the outer AND.
    assert '("a" = 1 AND ("b" = 2 OR "c" = 3))' in sql


# --- TEMPLATE METHOD: clause order is fixed for every backend --------------
def test_clause_order_is_stable():
    q = simple_query()
    for backend in available_backends():
        lines = create_adapter(backend).translate(q).splitlines()
        keywords = [ln.split()[0] for ln in lines]
        assert keywords == ["SELECT", "FROM", "WHERE", "ORDER", "LIMIT"]


# --- FACTORY / REGISTRY ----------------------------------------------------
def test_unknown_backend_is_rejected():
    try:
        create_adapter("oracle")
    except ValueError as e:
        assert "Unknown backend" in str(e)
    else:
        raise AssertionError("expected ValueError for unknown backend")


def test_registry_lists_all_self_registered_adapters():
    assert set(available_backends()) == {"mysql", "postgres", "salesforce"}


def test_extending_with_a_new_backend_is_one_class():
    # The open/closed payoff: a whole new backend, no edits to existing files.
    # Reuse the SQL-family base and override only what differs (bracket quoting).
    from query.adapters.sql import _SqlAdapter

    @register
    class SqliteAdapter(_SqlAdapter):
        name = "sqlite-demo"

        def quote_identifier(self, name):
            return f"[{name}]"

        def render_contains(self, lhs, value):
            return f"{lhs} LIKE '%{self._escape_str(str(value))}%'"

    out = create_adapter("sqlite-demo").translate(simple_query())
    assert "[id]" in out
    # keep the registry clean for other tests
    from query.adapters.registry import _REGISTRY
    del _REGISTRY["sqlite-demo"]


if __name__ == "__main__":
    fns = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for fn in fns:
        fn()
        print(f"ok  {fn.__name__}")
    print(f"\n{len(fns)} passed")
