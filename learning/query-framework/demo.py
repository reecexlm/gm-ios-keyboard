"""
demo.py — one query object, three database dialects.

Run it:  python demo.py

Watch what happens: we build a *single* backend-agnostic `Query`, then hand it
to three different adapters. Nothing about the query changes — only the adapter
strategy does — yet the output is valid MySQL, valid Postgres, and valid SOQL.
That is the entire thesis of the framework in ~10 lines.
"""

from query import QueryBuilder, available_backends, create_adapter, f


def build_example_query():
    # BUILDER pattern: read it top-to-bottom like a sentence.
    # The `&` / `|` build a COMPOSITE filter tree underneath.
    return (
        QueryBuilder("Account")
        .select("id", "name", "arr", "region")
        .where(
            (f("region").in_(["US", "EU"]))
            & (f("arr").gt(1000))
            & (
                f("name").contains("acme's")     # note the apostrophe — escaping differs!
                | f("owner").eq("rep@nue.io")
            )
        )
        .order_by("arr", descending=True)
        .limit(10)
        .offset(20)
        .build()
    )


def main():
    query = build_example_query()

    for backend in available_backends():
        # FACTORY: string -> adapter. STRATEGY: swap backend, nothing else moves.
        adapter = create_adapter(backend)
        print(f"\n=== {backend.upper()} " + "=" * (40 - len(backend)))
        print(adapter.translate(query))


if __name__ == "__main__":
    main()
