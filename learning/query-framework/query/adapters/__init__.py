"""Adapters package.

Importing this package imports each concrete adapter module, which runs the
`@register` decorators as a side effect and populates the factory registry.
That is why `create_adapter("mysql")` works without the caller importing
`MySQLAdapter` directly.
"""

from .registry import available_backends, create_adapter, register  # noqa: F401

# Side-effect imports: these must run so the adapters self-register.
from . import soql, sql  # noqa: F401,E402

__all__ = ["available_backends", "create_adapter", "register"]
