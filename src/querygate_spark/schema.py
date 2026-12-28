"""Optional schema: tables, columns and keys, so rules can check what the SQL text alone cannot.

Without a schema QueryGate behaves as before. With one, four more rules run
(see schema_rules.py): join fan-out, unknown column, unknown table and join type mismatch. In LLM
mode the model also sees the schema of the tables the query reads.

Where the schema comes from (first match wins, see `resolve_schema`):

1. `validate(sql, schema=...)` / `querygate check --schema PATH`: a Schema, a dict,
   a path (or list of paths), or CREATE TABLE text. `schema=False` turns it off.
2. QUERYGATE_SCHEMA: one or more paths separated by os.pathsep (':' or ';').
3. Files in the current directory: querygate-schema.sql, querygate-schema.json,
   querygate-schema.yaml / .yml, and target/manifest.json when ./dbt_project.yml
   exists (all that exist are merged).
4. An active SparkSession (only if pyspark is already imported): the catalog is
   read lazily, only for the tables a query references, and cached.

File formats:

- .sql: CREATE TABLE statements (Spark/Databricks dialect by default). Keys come from
  PRIMARY KEY and UNIQUE constraints, inline or table-level.
- dbt manifest.json: keys from unique / unique_combination_of_columns tests and
  primary_key / unique constraints (see Schema.from_dbt_manifest).
- .json / .yaml: {"tables": {"sales.orders": {"columns": {"order_id": "bigint"} or
  ["order_id", ...], "keys": [["order_id"]]}}}. Columns are optional, so a small
  keys-only file can add keys to tables that a DDL file (or no file) describes.
  YAML needs PyYAML installed.

Keys are what the fan-out rule needs: a table's rows repeat under a join unless the
join fixes one of its keys. A table with no known key is never reported.
"""
from __future__ import annotations

import json
import os
import sys
from dataclasses import dataclass, field
from typing import Iterable, Optional

import sqlglot
from sqlglot import exp

DBT_MANIFEST = os.path.join("target", "manifest.json")  # found when ./dbt_project.yml exists
AUTO_FILES = ("querygate-schema.sql", "querygate-schema.json", "querygate-schema.yaml", "querygate-schema.yml")


def _plain_ident(c: str) -> Optional[str]:
    """A dbt test column as a lower-case column name, or None if it is an expression."""
    c = c.strip().strip("`\"[]")
    return c.lower() if c.replace("_", "").isalnum() else None


def _norm(name: str) -> str:
    return ".".join(p.strip().strip("`\"").lower() for p in str(name).split("."))


@dataclass
class Table:
    name: str                                    # normalized, possibly qualified (db.table)
    columns: dict = field(default_factory=dict)  # lower-case name -> type string ("" if unknown)
    keys: list = field(default_factory=list)     # list of frozenset of lower-case column names

    @property
    def has_columns(self) -> bool:
        return bool(self.columns)

    def add_key(self, cols: Iterable[str]):
        k = frozenset(c.lower() for c in cols)
        if k and k not in self.keys:
            self.keys.append(k)

    def describe(self) -> str:
        cols = ", ".join(f"{c} {t}".strip() for c, t in self.columns.items()) or "columns unknown"
        keys = "; ".join("(" + ", ".join(sorted(k)) + ")" for k in self.keys) or "none known"
        return f"{self.name}: {cols}. Unique keys: {keys}."


class Schema:
    """A set of tables. Lookup accepts any suffix of a qualified name:
    'orders' finds 'sales.orders' when only one table has that name."""

    source = "argument"

    def __init__(self, tables: Optional[Iterable[Table]] = None, source: Optional[str] = None):
        self.tables: dict = {}
        if source:
            self.source = source
        for t in tables or ():
            self.add(t)

    def __bool__(self):
        return True

    def __len__(self):
        return len(self.tables)

    def add(self, t: Table):
        old = self.tables.get(t.name)
        if old is None:
            self.tables[t.name] = t
            return
        for c, ty in t.columns.items():
            if c not in old.columns or not old.columns[c]:
                old.columns[c] = ty
        for k in t.keys:
            old.add_key(k)

    def merge(self, other: "Schema") -> "Schema":
        for t in other.tables.values():
            target = self._find(t.name)
            if target is not None and target.name != t.name:
                # keys-only entry written with a shorter name: attach to the full table
                t = Table(target.name, dict(t.columns), list(t.keys))
            self.add(t)
        return self

    def _find(self, name: str) -> Optional[Table]:
        n = _norm(name)
        if n in self.tables:
            return self.tables[n]
        hits = [t for k, t in self.tables.items() if k.endswith("." + n) or n.endswith("." + k)]
        return hits[0] if len(hits) == 1 else None

    def lookup(self, name: str) -> Optional[Table]:
        return self._find(name)

    # ---- constructors ----------------------------------------------------
    @classmethod
    def from_ddl(cls, text: str, dialect: str = "spark", source: Optional[str] = None) -> "Schema":
        s = cls(source=source or "DDL")
        for stmt in sqlglot.parse(text, read=dialect):
            if not isinstance(stmt, exp.Create) or (stmt.args.get("kind") or "").upper() != "TABLE":
                continue
            sch = stmt.this
            if not isinstance(sch, exp.Schema) or not isinstance(sch.this, exp.Table):
                continue
            t = Table(_norm(".".join(p.name for p in sch.this.parts)))
            for e in sch.expressions:
                if isinstance(e, exp.ColumnDef):
                    col = e.name.lower()
                    kind = e.args.get("kind")
                    t.columns[col] = kind.sql(dialect="spark").lower() if kind is not None else ""
                    for cc in e.args.get("constraints") or []:
                        if isinstance(cc.args.get("kind"), (exp.PrimaryKeyColumnConstraint, exp.UniqueColumnConstraint)):
                            t.add_key([col])
                else:
                    for k in ([e] if not isinstance(e, exp.Constraint) else e.expressions):
                        if isinstance(k, exp.PrimaryKey):
                            t.add_key(i.name for i in k.expressions)
                        elif isinstance(k, exp.UniqueColumnConstraint) and isinstance(k.this, exp.Schema):
                            t.add_key(i.name for i in k.this.expressions)
            s.add(t)
        return s

    @classmethod
    def from_mapping(cls, data: dict, source: Optional[str] = None) -> "Schema":
        s = cls(source=source or "mapping")
        tables = data.get("tables", data) if isinstance(data, dict) else {}
        for name, spec in (tables or {}).items():
            spec = spec or {}
            t = Table(_norm(name))
            cols = spec.get("columns") or {}
            if isinstance(cols, dict):
                t.columns = {str(c).lower(): str(ty or "").lower() for c, ty in cols.items()}
            else:
                t.columns = {str(c).lower(): "" for c in cols}
            pk = spec.get("primary_key")
            if pk:
                t.add_key([pk] if isinstance(pk, str) else pk)
            for k in spec.get("keys") or []:
                t.add_key([k] if isinstance(k, str) else k)
            s.add(t)
        return s

    @classmethod
    def from_dbt_manifest(cls, data: dict, source: Optional[str] = None) -> "Schema":
        """Tables and keys from a dbt manifest.json (models, seeds, snapshots and sources).
        Keys come from `unique` tests, dbt_utils `unique_combination_of_columns` tests, and
        primary_key / unique constraints (model-level or on a column). Columns are the ones
        documented in the project; a table with none documented gets keys only."""
        s = cls(source=source or "dbt manifest")
        nodes = dict(data.get("nodes") or {})
        nodes.update(data.get("sources") or {})
        by_id = {}
        for uid, n in nodes.items():
            if n.get("resource_type") not in ("model", "seed", "snapshot", "source"):
                continue
            if (n.get("config") or {}).get("materialized") == "ephemeral":
                continue
            ident = n.get("alias") or n.get("identifier") or n.get("name")
            parts = [p for p in (n.get("database"), n.get("schema"), ident) if p]
            if not ident:
                continue
            t = Table(_norm(".".join(parts)))
            for cname, col in (n.get("columns") or {}).items():
                c = str(col.get("name") or cname).lower()
                t.columns[c] = str(col.get("data_type") or "").lower()
                for con in col.get("constraints") or []:
                    if con.get("type") in ("primary_key", "unique"):
                        t.add_key([c])
            for con in n.get("constraints") or []:
                if con.get("type") in ("primary_key", "unique") and con.get("columns"):
                    t.add_key(con["columns"])
            by_id[uid] = t
        for n in (data.get("nodes") or {}).values():
            if n.get("resource_type") != "test":
                continue
            meta = n.get("test_metadata") or {}
            if (n.get("config") or {}).get("where"):
                continue  # unique only on a subset of rows
            target = n.get("attached_node") or next(iter((n.get("depends_on") or {}).get("nodes") or []), None)
            t = by_id.get(target)
            if t is None:
                continue
            kw = meta.get("kwargs") or {}
            if meta.get("name") == "unique":
                col = kw.get("column_name") or n.get("column_name")
                if isinstance(col, str) and _plain_ident(col):
                    t.add_key([_plain_ident(col)])
            elif meta.get("name") == "unique_combination_of_columns":
                cols = kw.get("combination_of_columns") or []
                if cols and all(isinstance(c, str) and _plain_ident(c) for c in cols):
                    t.add_key([_plain_ident(c) for c in cols])
        for t in by_id.values():
            s.add(t)
        return s

    @classmethod
    def from_file(cls, path: str, dialect: str = "spark") -> "Schema":
        with open(path, encoding="utf-8") as f:
            text = f.read()
        low = path.lower()
        if low.endswith(".json"):
            data = json.loads(text)
            if isinstance(data, dict) and "nodes" in data and "metadata" in data:
                return cls.from_dbt_manifest(data, source=path)
            return cls.from_mapping(data, source=path)
        if low.endswith((".yaml", ".yml")):
            try:
                import yaml
            except ImportError:
                raise ValueError(f"{path}: reading YAML needs PyYAML (pip install pyyaml), or use .json")
            return cls.from_mapping(yaml.safe_load(text) or {}, source=path)
        return cls.from_ddl(text, dialect=dialect, source=path)

    @classmethod
    def from_spark(cls, spark=None) -> "SparkCatalogSchema":
        return SparkCatalogSchema(spark)

    def describe(self, names: Iterable[str]) -> str:
        lines, seen = [], set()
        for n in names:
            t = self.lookup(n)
            if t is not None and t.name not in seen:
                seen.add(t.name)
                lines.append(t.describe())
        return "\n".join(lines)


class SparkCatalogSchema(Schema):
    """Reads tables from a live SparkSession on first use and caches them.
    Keys come from Unity Catalog (information_schema) PRIMARY KEY / UNIQUE
    constraints when available; otherwise tables have columns but no keys."""

    source = "spark catalog"

    def __init__(self, spark=None):
        super().__init__()
        self.spark = spark
        self._missing = set()

    def _session(self):
        if self.spark is None:
            from pyspark.sql import SparkSession
            self.spark = SparkSession.getActiveSession()
        return self.spark

    def lookup(self, name: str) -> Optional[Table]:
        hit = self._find(name)
        if hit is not None:
            return hit
        n = _norm(name)
        if n in self._missing:
            return None
        t = self._load(n)
        if t is None:
            self._missing.add(n)
            return None
        self.tables[n] = t
        return t

    def _load(self, n: str) -> Optional[Table]:
        spark = self._session()
        if spark is None:
            return None
        try:
            fields = spark.table(n).schema.fields
        except Exception:
            return None
        t = Table(n, {f.name.lower(): f.dataType.simpleString() for f in fields})
        try:
            for cols in self._keys(spark, n):
                t.add_key(cols)
        except Exception:
            pass
        return t

    @staticmethod
    def _keys(spark, n):
        info = spark.catalog.getTable(n)
        cat = getattr(info, "catalog", None)
        ns = getattr(info, "namespace", None) or []
        if not cat or not ns:
            return []
        q = (f"SELECT k.constraint_name, k.column_name FROM `{cat}`.information_schema.key_column_usage k "
             f"JOIN `{cat}`.information_schema.table_constraints c ON k.constraint_catalog = c.constraint_catalog "
             f"AND k.constraint_schema = c.constraint_schema AND k.constraint_name = c.constraint_name "
             f"WHERE c.constraint_type IN ('PRIMARY KEY', 'UNIQUE') AND k.table_schema = '{ns[-1]}' "
             f"AND k.table_name = '{info.name}' ORDER BY k.constraint_name, k.ordinal_position")
        groups: dict = {}
        for row in spark.sql(q).collect():
            groups.setdefault(row[0], []).append(row[1])
        return list(groups.values())


# ---- export -----------------------------------------------------------------
def _q(name: str) -> str:
    return "`" + name.replace("`", "``") + "`"


def to_ddl(tables: Iterable[Table]) -> str:
    """CREATE TABLE statements that Schema.from_ddl reads back: the first key becomes the
    PRIMARY KEY, any others UNIQUE constraints."""
    out = []
    for t in tables:
        lines = [f"  {_q(c)} {ty or 'string'}" for c, ty in t.columns.items()]
        for i, k in enumerate(t.keys):
            cols = ", ".join(_q(c) for c in sorted(k))
            lines.append(f"  PRIMARY KEY ({cols})" if i == 0 else f"  UNIQUE ({cols})")
        name = ".".join(_q(p) for p in t.name.split("."))
        out.append(f"CREATE TABLE {name} (\n" + ",\n".join(lines) + "\n);")
    return "\n\n".join(out) + ("\n" if out else "")


def export_schema(spark=None, tables: Optional[Iterable[str]] = None,
                  databases: Optional[Iterable[str]] = None) -> tuple:
    """Read tables from a SparkSession (Unity Catalog keys included) for a schema file.
    tables: names to export; databases: export every table in them; neither: the current
    database. Returns (ddl_text, [names exported], [names that could not be read])."""
    if spark is None:
        from pyspark.sql import SparkSession
        spark = SparkSession.getActiveSession() or SparkSession.builder.getOrCreate()
    names = list(tables or [])
    for db in (databases or ([] if names else [spark.catalog.currentDatabase()])):
        for t in spark.catalog.listTables(db):
            if getattr(t, "isTemporary", False):
                continue
            parts = [getattr(t, "catalog", None)] + list(getattr(t, "namespace", None) or [db]) + [t.name]
            names.append(".".join(p for p in parts if p))
    cat = SparkCatalogSchema(spark)
    found, missing = [], []
    for n in names:
        t = cat.lookup(n)
        (found if t is not None else missing).append(t if t is not None else n)
    header = "-- Generated by `querygate schema export`. Keys come from PRIMARY KEY / UNIQUE constraints;\n" \
             "-- add any missing ones (PRIMARY KEY (...)) so the join fan-out check can use them.\n\n"
    return header + to_ddl(found), [t.name for t in found], missing


# ---- resolution -------------------------------------------------------------
_file_cache: dict = {}


def _load_paths(paths, dialect="spark") -> Optional[Schema]:
    out = None
    for p in paths:
        try:
            key = (os.path.abspath(p), os.path.getmtime(p), dialect)
        except OSError:
            raise ValueError(f"schema file not found: {p}")
        s = _file_cache.get(key)
        if s is None:
            s = _file_cache[key] = Schema.from_file(p, dialect=dialect)
        out = Schema(source=p).merge(s) if out is None else out.merge(s)
        if out.source != p:
            out.source = f"{out.source}, {p}"
    return out


def _active_spark() -> Optional[SparkCatalogSchema]:
    if "pyspark" not in sys.modules:  # never import Spark just to look
        return None
    try:
        from pyspark.sql import SparkSession
        spark = SparkSession.getActiveSession()
    except Exception:
        return None
    if spark is None:
        return None
    cached = _spark_cache.get(id(spark))
    if cached is None:
        cached = _spark_cache[id(spark)] = SparkCatalogSchema(spark)
    return cached


_spark_cache: dict = {}


def resolve_schema(schema=None, env=None) -> Optional[Schema]:
    """Turn the `schema` argument (or the environment) into a Schema, or None."""
    if schema is False:
        return None
    if isinstance(schema, Schema):
        return schema
    if isinstance(schema, dict):
        return Schema.from_mapping(schema)
    if isinstance(schema, (list, tuple)):
        return _load_paths(list(schema))
    if isinstance(schema, str):
        if os.path.exists(schema):
            return _load_paths([schema])
        if "create" in schema.lower() and "table" in schema.lower():
            return Schema.from_ddl(schema)
        raise ValueError(f"schema file not found: {schema}")
    env = os.environ if env is None else env
    if env.get("QUERYGATE_SCHEMA"):
        return _load_paths([p for p in env["QUERYGATE_SCHEMA"].split(os.pathsep) if p.strip()])
    found = [f for f in AUTO_FILES if os.path.isfile(f)]
    if os.path.isfile("dbt_project.yml") and os.path.isfile(DBT_MANIFEST):
        found.append(DBT_MANIFEST)
    if found:
        return _load_paths(found)
    return _active_spark()
