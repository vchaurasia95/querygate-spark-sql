"""Schema sources: dbt manifest keys, and `querygate schema export` from a Spark session."""
import json
import types

import pytest

from querygate_spark import validate
from querygate_spark.cli import main
from querygate_spark.schema import Schema, Table, export_schema, resolve_schema, to_ddl

MANIFEST = {
    "metadata": {"dbt_schema_version": "https://schemas.getdbt.com/dbt/manifest/v12.json"},
    "nodes": {
        "model.shop.orders": {"resource_type": "model", "database": "main", "schema": "sales", "name": "orders",
                              "alias": "orders", "columns": {"order_id": {"name": "order_id", "data_type": "bigint"},
                                                             "amount": {"name": "amount"}}},
        "model.shop.order_items": {"resource_type": "model", "database": "main", "schema": "sales",
                                   "name": "order_items", "alias": "order_items", "columns": {},
                                   "constraints": [{"type": "primary_key", "columns": ["item_id"]}]},
        "model.shop.lines": {"resource_type": "model", "database": "main", "schema": "sales", "name": "lines",
                             "columns": {"line_id": {"name": "line_id", "constraints": [{"type": "unique"}]}}},
        "model.shop.tmp": {"resource_type": "model", "schema": "sales", "name": "tmp",
                           "config": {"materialized": "ephemeral"}},
        "test.shop.unique_orders_order_id.1": {
            "resource_type": "test", "attached_node": "model.shop.orders", "column_name": "order_id",
            "test_metadata": {"name": "unique", "kwargs": {"column_name": "order_id"}}},
        "test.shop.combo.2": {
            "resource_type": "test", "depends_on": {"nodes": ["source.shop.raw.events"]},
            "test_metadata": {"name": "unique_combination_of_columns", "namespace": "dbt_utils",
                              "kwargs": {"combination_of_columns": ["event_id", "ts"]}}},
        "test.shop.partial.3": {
            "resource_type": "test", "attached_node": "model.shop.lines", "config": {"where": "x > 1"},
            "test_metadata": {"name": "unique", "kwargs": {"column_name": "order_id"}}},
        "test.shop.expr.4": {
            "resource_type": "test", "attached_node": "model.shop.lines",
            "test_metadata": {"name": "unique", "kwargs": {"column_name": "lower(code)"}}},
        "test.shop.nn.5": {
            "resource_type": "test", "attached_node": "model.shop.orders",
            "test_metadata": {"name": "not_null", "kwargs": {"column_name": "amount"}}},
    },
    "sources": {"source.shop.raw.events": {"resource_type": "source", "database": "main", "schema": "raw",
                                           "name": "events", "identifier": "events_v2", "columns": {}}},
}


def test_dbt_manifest_keys():
    s = Schema.from_dbt_manifest(MANIFEST)
    assert s.lookup("sales.orders").keys == [frozenset({"order_id"})]
    assert s.lookup("main.sales.orders").columns == {"order_id": "bigint", "amount": ""}
    assert s.lookup("order_items").keys == [frozenset({"item_id"})]
    assert s.lookup("lines").keys == [frozenset({"line_id"})]      # where-filtered and expression tests ignored
    assert s.lookup("raw.events_v2").keys == [frozenset({"event_id", "ts"})]
    assert s.lookup("tmp") is None


def test_dbt_manifest_file_and_auto_discovery(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("QUERYGATE_SCHEMA", raising=False)
    (tmp_path / "target").mkdir()
    (tmp_path / "target" / "manifest.json").write_text(json.dumps(MANIFEST))
    assert resolve_schema() is None  # not a dbt project folder
    (tmp_path / "dbt_project.yml").write_text("name: shop\n")
    s = resolve_schema()
    assert s.lookup("orders").keys == [frozenset({"order_id"})]
    r = validate("SELECT SUM(o.amount) FROM sales.orders o JOIN sales.order_items i ON i.order_id = o.order_id",
                 mode="rules")
    assert "join_fanout" in [m.rule for m in r.messages]


def test_plain_json_mapping_still_works(tmp_path):
    p = tmp_path / "s.json"
    p.write_text(json.dumps({"tables": {"t": {"keys": [["a"]]}}}))
    assert resolve_schema(str(p)).lookup("t").keys == [frozenset({"a"})]


def test_to_ddl_round_trips():
    t = Table("main.sales.orders", {"order_id": "bigint", "amount": "decimal(10,2)", "tags": "array<string>"},
              [frozenset({"order_id"}), frozenset({"amount", "tags"})])
    back = Schema.from_ddl(to_ddl([t])).lookup("main.sales.orders")
    assert back.keys == t.keys and list(back.columns) == ["order_id", "amount", "tags"]


class FakeSpark:
    def __init__(self):
        self.tables = {"main.sales.orders": [("order_id", "bigint"), ("amount", "double")],
                       "main.sales.order_items": [("item_id", "bigint"), ("order_id", "bigint")]}
        self.catalog = types.SimpleNamespace(
            currentDatabase=lambda: "sales",
            listTables=lambda db: [types.SimpleNamespace(name=n.split(".")[-1], catalog="main",
                                                         namespace=["sales"], isTemporary=False)
                                   for n in self.tables] + [types.SimpleNamespace(name="v", isTemporary=True)],
            getTable=lambda n: types.SimpleNamespace(catalog="main", namespace=["sales"], name=n.split(".")[-1]))

    def table(self, n):
        if n not in self.tables:
            raise Exception("TABLE_OR_VIEW_NOT_FOUND")
        f = [types.SimpleNamespace(name=c, dataType=types.SimpleNamespace(simpleString=lambda t=t: t))
             for c, t in self.tables[n]]
        return types.SimpleNamespace(schema=types.SimpleNamespace(fields=f))

    def sql(self, q):
        name = q.split("k.table_name = '")[1].split("'")[0]
        rows = {"orders": [("pk", "order_id")], "order_items": []}[name]
        return types.SimpleNamespace(collect=lambda: rows)


def test_export_schema_current_database():
    text, names, missing = export_schema(FakeSpark())
    assert names == ["main.sales.orders", "main.sales.order_items"] and missing == []
    s = Schema.from_ddl(text)
    assert s.lookup("orders").keys == [frozenset({"order_id"})] and s.lookup("order_items").keys == []


def test_export_named_tables_reports_missing():
    _, names, missing = export_schema(FakeSpark(), tables=["main.sales.orders", "nope"])
    assert names == ["main.sales.orders"] and missing == ["nope"]


def test_cli_schema_export(tmp_path, monkeypatch, capsys):
    import querygate_spark.schema as sch
    monkeypatch.setattr(sch, "export_schema", lambda tables, databases: (
        export_schema(FakeSpark(), tables=tables, databases=databases)))
    out = tmp_path / "querygate-schema.sql"
    assert main(["schema", "export", "--database", "sales", "-o", str(out)]) == 0
    assert "PRIMARY KEY (`order_id`)" in out.read_text()
    assert "exported 2 table(s), 1 with a key" in capsys.readouterr().err
