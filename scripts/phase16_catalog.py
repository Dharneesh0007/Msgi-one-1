"""
MSGI One — Phase 16 PostgreSQL Catalog & Safe SQL Identifier Helpers
Provides positional composite FK inspection, PK metadata inspection,
strict identifier validation, and topological reverse-FK ordering.
"""

import re
from typing import Dict, List, Set

_IDENT_RE = re.compile(r"^[a-z_][a-z0-9_]*$")


def validate_ident(name: str) -> str:
    """Validate a PostgreSQL identifier against strict lowercase ASCII rules (fail closed)."""
    if not isinstance(name, str) or not _IDENT_RE.match(name):
        raise ValueError(f"INVALID_SQL_IDENTIFIER: Refusing unsafe identifier '{name}'.")
    return name


def quote_ident(name: str) -> str:
    """Validate and double-quote a PostgreSQL identifier."""
    return f'"{validate_ident(name)}"'


def quote_qualified_table(schema: str, table: str) -> str:
    return f"{quote_ident(schema)}.{quote_ident(table)}"


def _split_regclass(raw: str) -> tuple[str, str]:
    if "." in raw:
        schema, tbl = raw.split(".", 1)
        return validate_ident(schema), validate_ident(tbl)
    return "public", validate_ident(raw)


async def fetch_positional_fks(conn) -> List[Dict]:
    """
    Inspect all public foreign keys preserving exact positional correspondence
    between composite child_cols and parent_cols via UNNEST(...) WITH ORDINALITY.
    """
    rows = await conn.fetch(
        """
        SELECT
            c.conname,
            c.conrelid::regclass::text AS child_table,
            c.confrelid::regclass::text AS parent_table,
            c.confdeltype::text AS del_rule,
            array_agg(a.attname ORDER BY u.ord) AS child_cols,
            array_agg(af.attname ORDER BY u.ord) AS parent_cols
        FROM pg_constraint c
        CROSS JOIN LATERAL unnest(c.conkey, c.confkey) WITH ORDINALITY AS u(child_attnum, parent_attnum, ord)
        JOIN pg_attribute a ON a.attrelid = c.conrelid AND a.attnum = u.child_attnum
        JOIN pg_attribute af ON af.attrelid = c.confrelid AND af.attnum = u.parent_attnum
        WHERE c.contype = 'f' AND c.connamespace = 'public'::regnamespace
        GROUP BY c.oid, c.conname, c.conrelid, c.confrelid, c.confdeltype
        ORDER BY 2, 3, 1;
        """
    )
    result: List[Dict] = []
    for r in rows:
        child_schema, child_tbl = _split_regclass(r["child_table"])
        parent_schema, parent_tbl = _split_regclass(r["parent_table"])
        child_cols = [validate_ident(c) for c in r["child_cols"]]
        parent_cols = [validate_ident(c) for c in r["parent_cols"]]
        if len(child_cols) != len(parent_cols) or not child_cols:
            raise RuntimeError(f"FK_METADATA_CORRUPT: Positional mismatch on {r['conname']}.")
        result.append(
            {
                "conname": r["conname"],
                "child_schema": child_schema,
                "child_table": child_tbl,
                "parent_schema": parent_schema,
                "parent_table": parent_tbl,
                "del_rule": r["del_rule"],
                "child_cols": child_cols,
                "parent_cols": parent_cols,
            }
        )
    return result


async def fetch_table_primary_keys(conn) -> Dict[str, List[str]]:
    """Inspect primary key column lists for every table in public schema."""
    rows = await conn.fetch(
        """
        SELECT
            c.conrelid::regclass::text AS tbl,
            array_agg(a.attname ORDER BY u.ord) AS pk_cols
        FROM pg_constraint c
        CROSS JOIN LATERAL unnest(c.conkey) WITH ORDINALITY AS u(attnum, ord)
        JOIN pg_attribute a ON a.attrelid = c.conrelid AND a.attnum = u.attnum
        WHERE c.contype = 'p' AND c.connamespace = 'public'::regnamespace
        GROUP BY c.oid, c.conrelid;
        """
    )
    pks: Dict[str, List[str]] = {}
    for r in rows:
        tbl = validate_ident(r["tbl"].replace("public.", ""))
        pks[tbl] = [validate_ident(col) for col in r["pk_cols"]]
    return pks


def validate_single_column_pks(pk_map: Dict[str, List[str]], tables: List[str]) -> None:
    """Reject missing or composite primary keys before seeding or rollback."""
    for tbl in tables:
        cols = pk_map.get(tbl)
        if not cols or len(cols) != 1:
            raise RuntimeError(
                f"PK_COMPATIBILITY_ABORT: Table '{tbl}' requires a single-column primary key (found {cols})."
            )


def compute_reverse_fk_order(tables: List[str], fks: List[Dict]) -> List[str]:
    """
    Compute reverse-dependency deletion order (children before parents).
    Safely ignores self-referencing FKs in topological edges and fails closed on multi-table cycles.
    """
    table_set = set(tables)
    children_of: Dict[str, Set[str]] = {t: set() for t in tables}
    for fk in fks:
        child = fk["child_table"]
        parent = fk["parent_table"]
        if child in table_set and parent in table_set and child != parent:
            children_of[parent].add(child)

    state: Dict[str, int] = {}  # 0/absent=unvisited, 1=visiting, 2=done
    order: List[str] = []

    def dfs(node: str) -> None:
        st = state.get(node, 0)
        if st == 2:
            return
        if st == 1:
            raise RuntimeError(f"FK_CYCLE_DETECTED: Cyclic dependency involving '{node}'.")
        state[node] = 1
        for ch in sorted(children_of[node]):
            dfs(ch)
        state[node] = 2
        order.append(node)

    for t in tables:
        dfs(t)
    return order
