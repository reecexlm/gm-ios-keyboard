"""
registry.py — turning a string like "postgres" into the right adapter.

Patterns: FACTORY + REGISTRY (self-registration).

The caller should not `import PostgresAdapter` and `new` it — that would hard-
wire every call site to concrete classes and defeat the Strategy pattern. A
factory hides construction behind a name:

    adapter = create_adapter("postgres")

The REGISTRY twist: adapters add *themselves* to the catalogue via the
`@register` decorator at import time. So adding a new backend is a single,
self-contained file — no central list to remember to edit (open/closed
principle in action). The factory just looks up the name.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .base import QueryAdapter

_REGISTRY: dict[str, type["QueryAdapter"]] = {}


def register(cls: type["QueryAdapter"]) -> type["QueryAdapter"]:
    """Class decorator: register an adapter under its `name`.

    Used as `@register` above each concrete adapter. Returns the class
    unchanged so it still behaves normally.
    """
    key = cls.name
    if key in _REGISTRY:
        raise ValueError(f"Adapter name {key!r} is already registered")
    _REGISTRY[key] = cls
    return cls


def create_adapter(name: str) -> "QueryAdapter":
    """FACTORY: build the adapter registered under `name`."""
    try:
        cls = _REGISTRY[name]
    except KeyError:
        available = ", ".join(sorted(_REGISTRY)) or "(none)"
        raise ValueError(
            f"Unknown backend {name!r}. Available: {available}"
        ) from None
    return cls()


def available_backends() -> list[str]:
    return sorted(_REGISTRY)
