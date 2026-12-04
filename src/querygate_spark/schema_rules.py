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
        self.guessed = False        # keys came from the LLM (GuessedSchema), not the schema


def _table_name(t: exp.Table) -> str:
    return ".".join(p.name for p in t.parts)


def _derived_info(scope: Scope, schema):
    """Columns and keys of a derived table (subquery or CTE) from its SELECT."""
    sel = scope.expression
    if not isinstance(sel, exp.Select):
        return None, []
    inner = {a: _source(a, s, schema) for a, (_, s) in scope.selected_sources.items()}
    outs, origin = set(), {}
    for p in sel.expressions:
        if isinstance(p, exp.Star) or (isinstance(p, exp.Column) and isinstance(p.this, exp.Star)):
            srcs = [inner[p.table]] if isinstance(p, exp.Column) and p.table in inner else list(inner.values())
            for s in srcs:
                if s.columns is None:
                    return None, []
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
    keys = []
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
    return outs, keys


def _source(alias, src, schema) -> _Source:
    if isinstance(src, exp.Table):
        name = _table_name(src)
        t = schema.lookup(name) if schema is not None else None
        if t is None:
            return _Source(alias, name)
        src_ = _Source(alias, name, t, set(t.columns) or None, list(t.keys), "table")
        src_.guessed = getattr(t, "guessed", False)
        return src_
    if isinstance(src, Scope):
        cols, keys = _derived_info(src, schema)
        return _Source(alias, None, None, cols, keys, "derived")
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
            f"{fn} aggregates rows of {what}, but the join to {yname} does not fix one of its keys "
            f"({ykeys}), so each {what} row can appear once per matching {yname} row and is "
            f"counted several times. Aggregate {yname} before joining, or join on its key."
            + (f" (The keys of {yname} were inferred by the LLM; add them to the schema to confirm.)"
               if y.guessed else ""),
            fn))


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


def check(tree, schema, fanout_only=False) -> list:
    """Findings that need the schema. Never raises. fanout_only: only join_fanout (used with a
    GuessedSchema, whose tables are not a real schema)."""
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
            if not fanout_only:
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


class GuessedSchema:
    """A schema plus keys the LLM inferred for tables the schema has no key for (or does not
    have at all). The base schema's keys always win; `base` may be None."""

    def __init__(self, base, guesses: dict):
        self.base = base
        self.guesses = {k.lower(): [frozenset(c.lower() for c in key) for key in v if key]
                        for k, v in (guesses or {}).items()}
        self.guesses = {k: v for k, v in self.guesses.items() if v}

    def _guess(self, name):
        n = name.lower()
        if n in self.guesses:
            return self.guesses[n]
        short = n.rsplit(".", 1)[-1]
        hits = [v for k, v in self.guesses.items() if k.rsplit(".", 1)[-1] == short]
        return hits[0] if len(hits) == 1 else None

    def lookup(self, name):
        from .schema import Table
        t = self.base.lookup(name) if self.base is not None else None
        if t is not None and t.keys:
            return t
        g = self._guess(name)
        if g is None:
            return t
        cols = dict(t.columns) if t is not None else {}
        if cols:
            g = [k for k in g if k <= set(cols)]
            if not g:
                return t
        out = Table(t.name if t is not None else name.lower(), cols, list(g))
        out.guessed = True
        return out


def tables_needing_keys(tree, schema) -> list:
    """Base tables with no known key in a FROM clause that joins two or more sources and adds
    up values with SUM / AVG / COUNT(col) (no DISTINCT). Their keys decide join fan-out, so the
    LLM is asked to infer them. Empty when every such table has a key."""
    out = []
    try:
        scopes = traverse_scope(tree)
    except Exception:
        return out
    for scope in scopes:
        sel = scope.expression
        srcs = scope.selected_sources
        if not isinstance(sel, exp.Select) or len(srcs) < 2:
            continue
        aggs = [a for a in sel.find_all(*_DUP_SENSITIVE)
                if a.find_ancestor(exp.Select) is sel and not a.find_ancestor(exp.Window)
                and a.this is not None and not isinstance(a.this, (exp.Distinct, exp.Star))]
        if not aggs:
            continue
        for _, s in srcs.values():
            if isinstance(s, exp.Table):
                n = _table_name(s)
                t = schema.lookup(n) if schema is not None else None
                if (t is None or not t.keys) and n not in out:
                    out.append(n)
    return out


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
