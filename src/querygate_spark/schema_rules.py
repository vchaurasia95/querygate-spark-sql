"""Rules that need a schema (see schema.py). They run only when a schema is given.

- join_fanout (warning): SUM / AVG / COUNT(col) without DISTINCT reads a table whose
  rows a join can repeat. A joined table repeats the measured table's rows unless the
  query fixes one of the joined table's keys: through equality join conditions back to
  the measured table (or to tables already fixed), an equality with a constant, or the
  GROUP BY. Tables with no known key are assumed safe, so the rule stays silent rather
  than guess. SUM(CASE WHEN ... THEN 1 ELSE 0 END) and similar row counts are treated
  like COUNT(*), which counts joined rows on purpose, and are not reported.
- unknown_column (invalid): a qualified column that a schema table does not have, or an
  unqualified column that no table in its FROM has (when all of them are fully known).
- unknown_table (warning): a table the schema does not describe. A warning, because a
  schema file often covers only part of a warehouse.
- join_type_mismatch: a join condition (ON, USING, or an equality between two tables in
  WHERE) compares columns whose schema types do not match. STRING against a number, date,
  timestamp or boolean is a warning: Spark casts the string side, so with ANSI on (the
  default from Spark 4.0) a value that does not parse fails the query with
  CAST_INVALID_INPUT, and with ANSI off it becomes NULL and the row silently drops out of
  the join. A number against a date or timestamp, or BINARY against anything but STRING /
  BINARY, is invalid (DATATYPE_MISMATCH at analysis); a number against a boolean fails only
  with ANSI on, so it is a warning. Types follow subqueries and CTEs (columns passed through,
  also via *, and CAST(x AS t); UNION branches when they agree). Silent when a type is unknown.
"""
from __future__ import annotations

import re

from sqlglot import exp
from sqlglot.optimizer.scope import Scope, traverse_scope

from .rules import Finding

_DUP_SENSITIVE = (exp.Sum, exp.Avg, exp.Count)


class _UF:
    def __init__(self):
        self.p = {}

    def find(self, x):
        self.p.setdefault(x, x)
        while self.p[x] != x:
            self.p[x] = self.p[self.p[x]]
            x = self.p[x]
        return x

    def union(self, a, b):
        self.p[self.find(a)] = self.find(b)


class _Source:
    """One FROM / JOIN item of a scope: a schema table, a derived table, or unknown."""

    def __init__(self, alias, name=None, table=None, columns=None, keys=None, kind="unknown"):
        self.alias, self.name, self.table = alias, name, table
        self.columns = columns      # set of lower-case names, or None if unknown
        self.keys = keys or []      # list of frozenset; empty = unknown
        self.kind = kind            # "table" | "derived" | "unknown"
        self.ranks = {}             # ROW_NUMBER() column -> frozenset of its PARTITION BY columns
        self.types = {}             # column -> (type string, "table.column" it comes from)
        if table is not None:
            self.types = {c: (ty, f"{name}.{c}") for c, ty in table.columns.items() if ty}


def _table_name(t: exp.Table) -> str:
    return ".".join(p.name for p in t.parts)


def _first_row_filter(p):
    """The expression a predicate keeps at 1 (x = 1, x <= 1, x < 2), or None."""
    def one(e, n=1):
        return isinstance(e, exp.Literal) and not e.is_string and e.name == str(n)
    if isinstance(p, exp.EQ):
        if one(p.right):
            return p.left
        if one(p.left):
            return p.right
    if isinstance(p, exp.LTE) and one(p.right) or isinstance(p, exp.GTE) and one(p.left):
        return p.left if isinstance(p, exp.LTE) else p.right
    if isinstance(p, exp.LT) and one(p.right, 2) or isinstance(p, exp.GT) and one(p.left, 2):
        return p.left if isinstance(p, exp.LT) else p.right
    return None


def _row_number_partition(e):
    """PARTITION BY expressions of ROW_NUMBER() OVER (...), or None for any other expression.
    RANK() and DENSE_RANK() are left out: ties give several rows rank 1."""
    if isinstance(e, exp.Window) and isinstance(e.this, exp.RowNumber):
        return list(e.args.get("partition_by") or [])
    return None


def _inner_sources(scope: Scope, schema) -> dict:
    return {a: _source(a, s, schema) for a, (_, s) in scope.selected_sources.items()
            if not (isinstance(s, Scope) and s.is_udtf)}


def _projection_types(scope: Scope, inner: dict, schema) -> list:
    """(output name, (type, origin) or None) for each output column of a derived table, in order.
    A column passed through (also via *) keeps the type and origin of the column it projects,
    CAST(x AS t) has type t, anything else is unknown. A UNION / INTERSECT / EXCEPT is typed by
    position, only where every branch has the same type family. None if the columns are unknown."""
    sel = scope.expression
    if isinstance(sel, exp.SetOperation):
        # set_operation_scopes in current sqlglot, union_scopes in older releases
        parts = getattr(scope, "set_operation_scopes", None) or getattr(scope, "union_scopes", None) or []
        branches = [_projection_types(b, _inner_sources(b, schema), schema) for b in parts]
        if len(branches) < 2 or any(br is None or len(br) != len(branches[0]) for br in branches):
            return None
        out = []
        for i, (name, v) in enumerate(branches[0]):
            vals = [br[i][1] for br in branches]
            fams = {_type_family(x[0]) if x else None for x in vals}
            out.append((name, v if len(fams) == 1 and None not in fams else None))
        return out
    if not isinstance(sel, exp.Select):
        return None
    out = []
    for p in sel.expressions:
        if isinstance(p, exp.Star) or (isinstance(p, exp.Column) and isinstance(p.this, exp.Star)):
            srcs = [inner[p.table]] if isinstance(p, exp.Column) and p.table in inner else list(inner.values())
            for src in srcs:
                if src.columns is None:
                    return None
                out += [(c, src.types.get(c)) for c in sorted(src.columns)]
            continue
        body = p.this if isinstance(p, exp.Alias) else p
        while isinstance(body, exp.Paren):
            body = body.this
        v = None
        if isinstance(body, exp.Column):
            a = _resolve(body, inner)
            if a is not None:
                v = inner[a].types.get(body.name.lower())
        elif isinstance(body, exp.Cast) and body.args.get("to") is not None:
            v = (body.args["to"].sql(dialect="spark").lower(), None)
        out.append(((p.alias_or_name or "").lower(), v))
    return out


def _derived_types(scope: Scope, inner: dict, schema) -> dict:
    return {n: v for n, v in _projection_types(scope, inner, schema) or [] if n and v is not None}


def _derived_info(scope: Scope, schema, inner=None):
    """Columns, keys and ROW_NUMBER() columns of a derived table (subquery or CTE)."""
    sel = scope.expression
    if not isinstance(sel, exp.Select):
        return None, [], {}
    if inner is None:
        inner = _inner_sources(scope, schema)
    outs, origin, own_rank = set(), {}, {}
    for p in sel.expressions:
        if isinstance(p, exp.Star) or (isinstance(p, exp.Column) and isinstance(p.this, exp.Star)):
            srcs = [inner[p.table]] if isinstance(p, exp.Column) and p.table in inner else list(inner.values())
            for s in srcs:
                if s.columns is None:
                    return None, [], {}
                for c in s.columns:
                    outs.add(c)
                    origin[c] = (s.alias, c)
            continue
        name = (p.alias_or_name or "").lower()
        if not name:
            continue
        outs.add(name)
        col = p.this if isinstance(p, exp.Alias) else p
        if isinstance(col, exp.Column):
            origin[name] = (col.table, col.name.lower())
        elif _row_number_partition(col) is not None:
            own_rank[name] = _row_number_partition(col)

    def out_of(alias, c):
        """Output name that projects column c of inner source alias (or of any source)."""
        for out, (t, oc) in origin.items():
            if oc == c and (not alias or not t or t == alias):
                return out
        return None

    def outs_of(exprs, alias=None):
        names = set()
        for e in exprs:
            if isinstance(e, str):
                n = out_of(alias, e)
            elif isinstance(e, exp.Column):
                n = out_of(e.table or alias, e.name.lower())
            else:
                n = None
            if n is None:
                return None
            names.add(n)
        return frozenset(names)

    ranks = {n: k for n, part in own_rank.items() if (k := outs_of(part)) is not None}
    joined = bool(sel.args.get("joins"))
    keys = []
    single = next(iter(inner.values())) if len(inner) == 1 and not joined else None
    if single is not None and sel.args.get("group") is None:
        for rn, part in single.ranks.items():  # ROW_NUMBER() column passed through
            out, k = out_of(single.alias, rn), outs_of(part, single.alias)
            if out is not None and k is not None:
                ranks[out] = k
    # rows filtered to the first ROW_NUMBER() of each partition are unique on its PARTITION BY
    where, qualify = sel.args.get("where"), sel.args.get("qualify")
    filters = [(p, False) for p in _conjuncts(where.this if where is not None else None)]
    filters += [(p, True) for p in _conjuncts(qualify.this if qualify is not None else None)]
    for p, after_window in filters:
        x = _first_row_filter(p)
        k = None
        if _row_number_partition(x) is not None and after_window:
            k = outs_of(_row_number_partition(x))
        elif isinstance(x, exp.Column) and after_window and not x.table and x.name.lower() in ranks:
            k = ranks[x.name.lower()]
        elif isinstance(x, exp.Column) and not after_window and single is not None:
            if (not x.table or x.table == single.alias) and x.name.lower() in single.ranks:
                k = outs_of(single.ranks[x.name.lower()], single.alias)
        if k is not None:
            keys.append(k)
    if sel.args.get("distinct"):
        keys.append(frozenset(outs))
    group = sel.args.get("group")
    if group is not None:
        gnames = set()
        for g in group.expressions:
            hit = None
            for p in sel.expressions:
                body = p.this if isinstance(p, exp.Alias) else p
                if body == g or (isinstance(g, exp.Column) and not g.table and g.name.lower() == (p.alias_or_name or "").lower()):
                    hit = (p.alias_or_name or "").lower()
                    break
            if hit is None:
                gnames = None
                break
            gnames.add(hit)
        if gnames:
            keys.append(frozenset(gnames))
    elif len(inner) == 1 and not sel.args.get("joins"):
        # pass-through of one table: its keys survive if all key columns are projected
        (s,) = inner.values()
        back = {}
        for out, (_, c) in origin.items():
            back.setdefault(c, out)
        for k in s.keys:
            if all(c in back for c in k):
                keys.append(frozenset(back[c] for c in k))
    return outs, keys, ranks


def _source(alias, src, schema) -> _Source:
    if isinstance(src, exp.Table):
        name = _table_name(src)
        t = schema.lookup(name)
        if t is None:
            return _Source(alias, name)
        return _Source(alias, name, t, set(t.columns) or None, list(t.keys), "table")
    if isinstance(src, Scope):
        inner = _inner_sources(src, schema) if isinstance(src.expression, exp.Select) else {}
        cols, keys, ranks = _derived_info(src, schema, inner)
        out = _Source(alias, None, None, cols, keys, "derived")
        out.ranks = ranks
        out.types = _derived_types(src, inner, schema)
        return out
    return _Source(alias)


def _resolve(col: exp.Column, sources: dict):
    """Alias of the source a column belongs to, or None."""
    if col.table:
        return col.table if col.table in sources else None
    name = col.name.lower()
    hits = [a for a, s in sources.items() if s.columns is not None and name in s.columns]
    if len(hits) == 1:
        return hits[0]
    if not hits and len(sources) == 1:
        return next(iter(sources))
    return None


def _conjuncts(e):
    if e is None:
        return []
    if isinstance(e, exp.And):
        return _conjuncts(e.left) + _conjuncts(e.right)
    if isinstance(e, exp.Paren):
        return _conjuncts(e.this)
    return [e]


def _value_columns(e):
    """Columns whose values an aggregate adds up (not the ones that only pick rows)."""
    if isinstance(e, exp.Distinct):
        return None
    if isinstance(e, exp.Paren):
        return _value_columns(e.this)
    if isinstance(e, exp.Case):
        out = []
        for i in e.args.get("ifs") or []:
            out += _value_columns(i.args.get("true")) or []
        if e.args.get("default") is not None:
            out += _value_columns(e.args["default"]) or []
        return out
    if isinstance(e, exp.If):
        return (_value_columns(e.args.get("true")) or []) + (_value_columns(e.args.get("false")) or [])
    if isinstance(e, (exp.Predicate, exp.Not, exp.And, exp.Or)):
        return []  # SUM(x = 1) counts rows
    if isinstance(e, exp.Cast):
        return _value_columns(e.this)
    if isinstance(e, exp.Column):
        return [e]
    out = []
    for child in e.iter_expressions() if e is not None else []:
        if isinstance(child, (exp.Subquery, exp.Select)):
            continue
        out += _value_columns(child) or []
    return out


def _fanout(scope: Scope, sources: dict, findings: list):
    sel = scope.expression
    if not isinstance(sel, exp.Select) or len(sources) < 2:
        return
    uf, const = _UF(), "#const"
    semi = set()
    where = sel.args.get("where")
    preds = list(_conjuncts(where.this if where is not None else None))
    for j in sel.args.get("joins") or []:
        alias = j.this.alias_or_name if isinstance(j.this, (exp.Table, exp.Subquery)) else None
        if (j.args.get("kind") or "").upper() in ("SEMI", "ANTI"):
            semi.add(alias)
        preds += _conjuncts(j.args.get("on"))
        for u in j.args.get("using") or []:
            name = u.name.lower()
            for a, s in sources.items():
                if a != alias and s.columns is not None and name in s.columns:
                    uf.union(f"{a}.{name}", f"{alias}.{name}")
    for p in preds:
        x = _first_row_filter(p)
        if isinstance(x, exp.Column):
            a = _resolve(x, sources)
            part = sources[a].ranks.get(x.name.lower()) if a else None
            if part is not None and part not in sources[a].keys:
                sources[a].keys = sources[a].keys + [part]  # rn = 1 keeps one row per partition
        if not isinstance(p, (exp.EQ, exp.NullSafeEQ)):
            continue
        sides = []
        for side in (p.left, p.right):
            if isinstance(side, exp.Column):
                a = _resolve(side, sources)
                sides.append(f"{a}.{side.name.lower()}" if a else None)
            elif isinstance(side, exp.Literal) or isinstance(side, exp.Boolean):
                sides.append(const)
            else:
                sides.append(None)
        if None not in sides:
            uf.union(*sides)
    grouped = set()
    group = sel.args.get("group")
    for g in (group.expressions if group is not None else []):
        if isinstance(g, exp.Column):
            a = _resolve(g, sources)
            if a:
                grouped.add(f"{a}.{g.name.lower()}")
    members = {}
    for k in list(uf.p):
        members.setdefault(uf.find(k), set()).add(k)

    def bound(alias, col, fixed):
        node = f"{alias}.{col}"
        if node in grouped:
            return True
        for m in members.get(uf.find(node), {node}):
            if m == const or m in grouped or m.split(".", 1)[0] in fixed:
                return True
        return False

    def repeating(xs):
        fixed = set(xs) | semi
        changed = True
        while changed:
            changed = False
            for a, s in sources.items():
                if a in fixed:
                    continue
                if not s.keys or any(all(bound(a, c, fixed) for c in k) for k in s.keys):
                    fixed.add(a)  # unknown keys: assumed safe
                    changed = True
        return [sources[a] for a in sources if a not in fixed]

    for agg in sel.find_all(*_DUP_SENSITIVE):
        if agg.find_ancestor(exp.Select) is not sel or agg.find_ancestor(exp.Window):
            continue
        arg = agg.this
        if isinstance(arg, exp.Distinct) or isinstance(arg, exp.Star) or arg is None:
            continue
        # the measured row is the combination of every table the value reads,
        # e.g. SUM(l.quantity * p.unit_price) measures (line, product) pairs
        xs = []
        for c in _value_columns(arg) or []:
            a = _resolve(c, sources)
            if a is not None and a not in semi and a not in xs:
                xs.append(a)
        if not xs:
            continue
        rep = repeating(xs)
        if not rep:
            continue
        y = rep[0]
        ykeys = " or ".join("(" + ", ".join(sorted(k)) + ")" for k in y.keys)
        what = " and ".join(sources[a].name or a for a in xs)
        yname = y.name or y.alias
        fn = agg.sql(dialect="spark")
        findings.append(Finding(
            "join_fanout", "warning",
            f"{fn} aggregates rows of {what}, but the join to {yname} does not fix "
            + (f"its key {ykeys}" if len(y.keys) == 1 else f"one of its keys {ykeys}")
            + f", so each {what} row can appear once per matching {yname} row and is "
            f"counted several times. Aggregate {yname} before joining, or join on its key.",
            fn))


_TYPE_FAMILY = {
    "string": "string", "varchar": "string", "char": "string", "text": "string",
    "tinyint": "number", "byte": "number", "smallint": "number", "short": "number", "int": "number",
    "integer": "number", "bigint": "number", "long": "number", "float": "number", "real": "number",
    "double": "number", "decimal": "number", "dec": "number", "numeric": "number",
    "date": "datetime", "timestamp": "datetime", "timestamp_ntz": "datetime", "timestamp_ltz": "datetime",
    "boolean": "boolean", "bool": "boolean", "binary": "binary",
}


def _type_family(ty):
    """'string' | 'number' | 'datetime' | 'boolean' | 'binary', or None (unknown, complex, interval)."""
    if not ty:
        return None
    base = re.split(r"[\s(<]", ty.strip().lower(), maxsplit=1)[0]
    return _TYPE_FAMILY.get(base)


def _mismatch(f1, f2):
    """Severity for comparing two type families in a join, or None when Spark handles it."""
    if f1 == f2 or None in (f1, f2):
        return None
    pair = {f1, f2}
    if "string" in pair:
        return None if "binary" in pair else "warning"
    if pair == {"number", "boolean"}:
        return "warning"   # DATATYPE_MISMATCH with ANSI on; with ANSI off 0/1 compare as booleans
    return "invalid"       # number vs date/timestamp, binary vs non-string: DATATYPE_MISMATCH


def _column_type(alias, name, sources):
    """(type, label) of a column, e.g. ("string", "c.customer_id (STRING, from crm.customers.customer_id)")."""
    s = sources.get(alias)
    v = s.types.get(name) if s is not None else None
    if v is None:
        return None, None
    ty, origin = v
    if s.kind == "table":
        return ty, f"{origin} ({ty.upper()})"
    return ty, f"{alias}.{name} ({ty.upper()}" + (f", from {origin})" if origin else ")")


def _join_types(scope: Scope, sources: dict, findings: list):
    sel = scope.expression
    if not isinstance(sel, exp.Select) or len(sources) < 2:
        return
    pairs = []   # ((alias, col), (alias, col), text)
    where = sel.args.get("where")
    preds = list(_conjuncts(where.this if where is not None else None))
    for j in sel.args.get("joins") or []:
        preds += _conjuncts(j.args.get("on"))
        alias = j.this.alias_or_name if isinstance(j.this, (exp.Table, exp.Subquery)) else None
        for u in j.args.get("using") or []:
            name = u.name.lower()
            for a, s in sources.items():
                if a != alias and s.columns is not None and name in s.columns:
                    pairs.append(((a, name), (alias, name), f"USING ({u.name})"))
                    break
    for p in preds:
        if not isinstance(p, (exp.EQ, exp.NullSafeEQ)):
            continue
        if not (isinstance(p.left, exp.Column) and isinstance(p.right, exp.Column)):
            continue  # an explicit CAST on either side is the fix, so it is not reported
        sides = [(_resolve(c, sources), c.name.lower()) for c in (p.left, p.right)]
        if None in (sides[0][0], sides[1][0]) or sides[0][0] == sides[1][0]:
            continue
        pairs.append((sides[0], sides[1], p.sql(dialect="spark")))
    for (a1, c1), (a2, c2), text in pairs:
        (t1, n1), (t2, n2) = _column_type(a1, c1, sources), _column_type(a2, c2, sources)
        sev = _mismatch(_type_family(t1), _type_family(t2))
        if sev is None:
            continue
        what = f"{text} compares {n1} with {n2}"
        if sev == "invalid":
            msg = (f"{what}. Spark cannot compare these types and fails with "
                   f"DATATYPE_MISMATCH. Join on columns of matching types.")
        elif "boolean" in (_type_family(t1), _type_family(t2)) and "string" not in (_type_family(t1), _type_family(t2)):
            msg = (f"{what}. With ANSI mode on (the default from Spark 4.0) Spark fails with "
                   f"DATATYPE_MISMATCH. CAST one side to the other's type.")
        else:
            other = t2 if _type_family(t1) == "string" else t1
            msg = (f"{what}. Spark casts the STRING side to {other.upper()}: with ANSI mode on (the default "
                   f"from Spark 4.0) any value that does not parse fails the query with CAST_INVALID_INPUT, "
                   f"and with ANSI off it becomes NULL and those rows silently drop out of the join. "
                   f"Store both keys with the same type, or CAST explicitly (TRY_CAST to skip bad values).")
        findings.append(Finding("join_type_mismatch", sev, msg, text))


def _unknowns(scope: Scope, sources: dict, findings: list):
    for a, s in sources.items():
        if s.kind == "unknown" and s.name:
            findings.append(Finding("unknown_table", "warning",
                                    f"Table {s.name} is not in the schema, so its columns and keys were not checked.",
                                    s.name))
    sel = scope.expression
    if not isinstance(sel, exp.Select):
        return
    aliases = {(p.alias or "").lower() for p in sel.expressions if isinstance(p, exp.Alias)}
    for col in scope.columns:
        if col.find_ancestor(exp.Lambda) or isinstance(col.this, exp.Star):
            continue
        if col.find_ancestor(exp.Select) is not sel:
            continue  # belongs to a nested query (traverse_scope lists those columns here too)
        name = col.name.lower()
        if col.table:
            s = sources.get(col.table)
            if s is not None and s.kind == "table" and s.columns is not None and name not in s.columns:
                findings.append(Finding("unknown_column", "invalid",
                                        f"Column {col.sql(dialect='spark')} does not exist in {s.name} "
                                        f"(per the schema). Spark fails with UNRESOLVED_COLUMN.", col.sql(dialect="spark")))
        elif sources and all(s.columns is not None for s in sources.values()) and name not in aliases \
                and not any(name in s.columns for s in sources.values()) and not scope.parent:
            findings.append(Finding("unknown_column", "invalid",
                                    f"Column {col.name} is not in any table of this query's FROM clause "
                                    f"(per the schema). Spark fails with UNRESOLVED_COLUMN.", col.name))


def check(tree, schema) -> list:
    """Findings that need the schema. Never raises."""
    findings = []
    try:
        scopes = traverse_scope(tree)
    except Exception:
        return findings
    for scope in scopes:
        try:
            sources = {a: _source(a, s, schema) for a, (_, s) in scope.selected_sources.items()
                       if not (isinstance(s, Scope) and s.is_udtf)}
            _fanout(scope, sources, findings)
            _join_types(scope, sources, findings)
            _unknowns(scope, sources, findings)
        except Exception:
            continue
    seen, out = set(), []
    for f in findings:
        k = (f.rule, f.token)
        if k not in seen:
            seen.add(k)
            out.append(f)
    return out


# How an LLM warning talks about join fan-out (see covers_fanout).
FANOUT_TEXT = re.compile(r"fan.?out|duplicat|double.?count|over.?count|inflat|one-to-many|many-to-many"
                         r"|more than once|repeat\w*\s+(?:\w+\s+)?rows?", re.I)


def covers_fanout(tree, schema) -> bool:
    """True when every base table the query reads is in the schema with at least one key.
    The join_fanout rule then decides fan-out on its own, and core drops an LLM warning about
    it (on the benchmark the LLM flagged correct queries that already used DISTINCT or
    pre-aggregation, while the rule had no false alarms)."""
    if schema is None or tree is None:
        return False
    tables = referenced_tables(tree)
    if not tables:
        return False
    for name in tables:
        t = schema.lookup(name)
        if t is None or not t.keys:
            return False
    return True


def referenced_tables(tree) -> list:
    """Base tables a query reads (CTE names excluded), in order of appearance."""
    out = []
    try:
        for scope in traverse_scope(tree):
            for _, s in scope.selected_sources.values():
                if isinstance(s, exp.Table):
                    n = _table_name(s)
                    if n not in out:
                        out.append(n)
    except Exception:
        pass
    return out
