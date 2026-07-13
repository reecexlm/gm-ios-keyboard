"""A tiny metadata-driven query framework, built to learn design patterns.

Public surface:

    from query import QueryBuilder, f, create_adapter, available_backends

    q = (QueryBuilder("Account")
            .select("id", "name")
            .where(f("region").eq("US") & f("arr").gt(1000))
            .limit(10)
            .build())

    print(create_adapter("postgres").translate(q))
"""

from .adapters import available_backends, create_adapter
from .builder import QueryBuilder, f
from .ir import (
    Comparison,
    Condition,
    LogicalGroup,
    LogicalOp,
    Operator,
    Query,
)

__all__ = [
    "QueryBuilder",
    "f",
    "create_adapter",
    "available_backends",
    "Query",
    "Condition",
    "Comparison",
    "LogicalGroup",
    "LogicalOp",
    "Operator",
]
