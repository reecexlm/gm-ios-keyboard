# Metadata Query Framework — a design-patterns study

A tiny, runnable re-implementation of the idea behind Nue.io's *"metadata based
query framework following GraphQL specs, which supports adaptors for different
databases (mysql, postgres, salesforce SOQL, etc)."*

The goal is **not** production completeness — it's to see *why* the classic
design patterns exist by watching them earn their keep. One backend-agnostic
query object gets translated into three different database languages. Each
pattern is the thing that makes that possible without the code turning into a
pile of `if backend == ...`.

```bash
cd learning/query-framework
python demo.py          # one query -> MySQL, Postgres, SOQL
python tests/test_adapters.py   # or: python -m pytest
```

## The one idea

> Describe *what you want* once, in a form that knows nothing about any
> database. Let a swappable **adapter** turn it into each database's native
> language.

Everything below is in service of that sentence.

## The patterns, and exactly where each lives

| Pattern | File | What it does here | What breaks without it |
|---|---|---|---|
| **Composite** | `query/ir.py` | A filter is a *tree*: `Comparison` (leaf) and `LogicalGroup` (branch) share the `Condition` interface, so `a AND (b OR c)` nests for free. | You'd special-case "single condition" vs "group" everywhere and couldn't nest arbitrarily. |
| **Visitor** | `ir.py` (`accept`) + `adapters/base.py` (`render_*`) | A condition renders itself by *handing itself to the dialect* (double dispatch). The IR never mentions SQL. | Every `Condition` class would need a `to_mysql`/`to_soql`/… method — the IR would depend on every backend. |
| **Adapter** | `adapters/mysql`, `postgres`, `soql` | Each adapts the IR to one target language (quoting, escaping, paging). | The framework core would be riddled with per-database branching. |
| **Strategy** | `adapters/base.py` + the factory | Adapters are interchangeable; "which backend" is a runtime choice, not baked-in structure. | Switching databases would mean editing call sites, not swapping one object. |
| **Template Method** | `adapters/base.py` `translate()`, then `sql.py` | The `SELECT…FROM…WHERE…ORDER BY…LIMIT` skeleton is written **once**; subclasses fill small hooks. `_SqlAdapter` adds a *second* layer for the SQL family. | Every adapter would re-implement a whole SQL builder and drift out of sync. |
| **Builder** | `query/builder.py` | Fluent, readable construction: `QueryBuilder(...).select(...).where(...).limit(...)`. | A 7-positional-arg constructor nobody can read. |
| **Factory + Registry** | `adapters/registry.py` | `create_adapter("postgres")` resolves a name to an adapter; adapters *self-register* via `@register`. | A central `if name == ...` list you must remember to edit for every new backend. |

## How one query flows through them

```
QueryBuilder(...)          BUILDER      →  builds a …
  → Query + Condition tree  COMPOSITE
create_adapter("postgres") FACTORY/REGISTRY  →  picks a …
  → PostgresAdapter         STRATEGY / ADAPTER
adapter.translate(query)   TEMPLATE METHOD   →  fixed clause order, per-DB hooks
  → query.where.accept(adapter)  VISITOR     →  dialect renders each node
  → "SELECT \"id\" … WHERE (\"region\" IN (…) AND …)"
```

## Why these patterns cluster together

Notice they aren't independent tricks — they *compose*:

- **Adapter and Strategy** are two views of the same objects. "Adapter" is the
  intent (translate to a foreign interface); "Strategy" is the usage
  (interchangeable at runtime). Same classes, different lens.
- **Template Method + Visitor** split the two axes of variation cleanly: clause
  *structure* varies little (Template Method locks it), but per-node *rendering*
  varies a lot (Visitor distributes it). Trying to do both with one mechanism is
  where query builders usually rot.
- **Factory + Registry** is what keeps the whole thing *open for extension*: a
  new backend is one new file with a `@register`ed class, and nothing existing
  changes. `tests/test_adapters.py::test_extending_with_a_new_backend_is_one_class`
  proves it in ~6 lines.

## Suggested exercises (to feel the patterns, not just read them)

1. **Add a `sqlite` adapter.** Copy `soql.py`'s shape or extend `_SqlAdapter`.
   You should touch *zero* existing files. (This is the open/closed principle.)
2. **Add a `NOT` operator** to the Composite. Add a `Negation(Condition)` node
   in `ir.py` with an `accept`, and a `render_negation` hook. Watch how the
   Visitor forces you to handle it in every dialect — that compile-time nudge
   is a feature.
3. **Add relationship fields** (`owner.email`). SQL wants a JOIN; SOQL wants
   dot-notation or a subquery. This is the single best illustration of why the
   Adapter boundary exists — the divergence is *large* and stays quarantined.
4. **Swap the Visitor for polymorphism** (put `to_sql` back on the conditions)
   and feel why that's worse once you have three backends: the IR now depends on
   all of them.
5. **Add an in-memory adapter** that *executes* the query against a list of
   dicts instead of emitting a string. It proves the IR is truly backend-
   agnostic — the "database" doesn't even have to be a database.

## File map

```
query/
  ir.py                 Query + Condition composite + Visitor interface
  builder.py            Fluent QueryBuilder + f("field").op(value) helpers
  adapters/
    base.py             QueryAdapter: Template Method + Strategy + Visitor impl
    sql.py              _SqlAdapter (shared) + MySQLAdapter + PostgresAdapter
    soql.py             SoqlAdapter (Salesforce)
    registry.py         @register decorator + create_adapter() factory
demo.py                 one query -> three dialects
tests/test_adapters.py  executable documentation of every pattern above
```
