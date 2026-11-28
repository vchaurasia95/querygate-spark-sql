"""Semantic lint rules (v0.4): valid SQL with a text-certain wrong-answer hazard.
All findings are warnings. Examples are invented and not taken from heldout3."""
import pytest

from querygate.tools import rules


def found(sql, rule):
    return [f for f in rules.check(sql) if f.rule == rule]


@pytest.mark.parametrize("sql", [
    "SELECT * FROM shipments WHERE carrier = NULL",
    "SELECT * FROM shipments WHERE carrier <> NULL",
    "SELECT * FROM shipments WHERE carrier != NULL OR weight > 3",
    "SELECT COUNT(*) FROM shipments WHERE NULL = carrier",
])
def test_null_equality_positive(sql):
    fs = found(sql, "null_equality")
    assert fs and fs[0].severity == "warning"


@pytest.mark.parametrize("sql", [
    "SELECT * FROM shipments WHERE carrier IS NULL",
    "SELECT * FROM shipments WHERE carrier IS NOT NULL",
    "SELECT * FROM shipments WHERE carrier <=> NULL",
    "SELECT coalesce(carrier, 'none') FROM shipments",
])
def test_null_equality_negative(sql):
    assert not found(sql, "null_equality")


@pytest.mark.parametrize("sql", [
    "SELECT s.id, w.city FROM shipments s, warehouses w",
    "SELECT s.id FROM shipments s, warehouses w WHERE s.weight > 3",
])
def test_comma_join_positive(sql):
    assert found(sql, "comma_join_no_predicate")


@pytest.mark.parametrize("sql", [
    "SELECT s.id, w.city FROM shipments s, warehouses w WHERE s.warehouse_id = w.id",
    "SELECT s.id, w.city FROM shipments s JOIN warehouses w ON s.warehouse_id = w.id",
    "SELECT s.id, d.day FROM shipments s CROSS JOIN calendar d",   # explicit CROSS JOIN is deliberate
])
def test_comma_join_negative(sql):
    assert not found(sql, "comma_join_no_predicate")


@pytest.mark.parametrize("sql", [
    "SELECT id FROM shipments LIMIT 5",
    "WITH heaviest AS (SELECT id, weight FROM shipments LIMIT 3) SELECT * FROM heaviest",
])
def test_limit_without_order_positive(sql):
    assert found(sql, "limit_without_order")


@pytest.mark.parametrize("sql", [
    "SELECT id FROM shipments ORDER BY weight DESC LIMIT 5",
    "SELECT id FROM shipments",
])
def test_limit_without_order_negative(sql):
    assert not found(sql, "limit_without_order")


@pytest.mark.parametrize("sql", [
    "SELECT w.id, COUNT(s.id) FROM warehouses w LEFT JOIN shipments s ON s.warehouse_id = w.id "
    "WHERE s.carrier = 'acme' GROUP BY w.id",
    "SELECT w.id FROM warehouses w LEFT JOIN shipments s ON s.warehouse_id = w.id WHERE s.weight > 3",
    "SELECT w.id FROM warehouses w LEFT JOIN shipments s ON s.warehouse_id = w.id WHERE s.id IS NOT NULL",
])
def test_left_join_where_positive(sql):
    assert found(sql, "left_join_where_filter")


@pytest.mark.parametrize("sql", [
    "SELECT w.id FROM warehouses w LEFT JOIN shipments s ON s.warehouse_id = w.id AND s.carrier = 'acme'",
    "SELECT w.id FROM warehouses w LEFT JOIN shipments s ON s.warehouse_id = w.id WHERE s.id IS NULL",
    "SELECT w.id FROM warehouses w LEFT JOIN shipments s ON s.warehouse_id = w.id WHERE w.city = 'Oslo'",
    "SELECT w.id FROM warehouses w JOIN shipments s ON s.warehouse_id = w.id WHERE s.weight > 3",
])
def test_left_join_where_negative(sql):
    assert not found(sql, "left_join_where_filter")


@pytest.mark.parametrize("sql", [
    "SELECT id FROM warehouses WHERE id NOT IN (SELECT warehouse_id FROM shipments)",
])
def test_not_in_subquery_positive(sql):
    fs = found(sql, "not_in_subquery")
    assert fs and fs[0].severity == "warning"


@pytest.mark.parametrize("sql", [
    "SELECT id FROM warehouses WHERE id NOT IN (SELECT warehouse_id FROM shipments WHERE warehouse_id IS NOT NULL)",
    "SELECT id FROM warehouses WHERE id NOT IN (1, 2, 3)",
    "SELECT id FROM warehouses w WHERE NOT EXISTS (SELECT 1 FROM shipments s WHERE s.warehouse_id = w.id)",
])
def test_not_in_subquery_negative(sql):
    assert not found(sql, "not_in_subquery")


def test_semantic_findings_never_short_circuit():
    # semantic lint is warning-only, so the verdict is never "invalid"
    v, _ = rules.verdict(rules.check("SELECT * FROM shipments s, warehouses w WHERE s.carrier = NULL LIMIT 3"))
    assert v == "warning"
