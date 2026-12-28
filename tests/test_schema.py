"""Schema loading and the schema rules (join fan-out, unknown column, unknown table)."""
import json
import types

import pytest

from querygate_spark import validate
from querygate_spark.schema import Schema, SparkCatalogSchema, resolve_schema

DDL = """
CREATE TABLE sales.orders (order_id BIGINT PRIMARY KEY, customer_id BIGINT, amount DECIMAL(10,2));
CREATE TABLE sales.order_items (item_id BIGINT, order_id BIGINT, qty INT, CONSTRAINT pk PRIMARY KEY (item_id) RELY);
CREATE TABLE sales.customers (id BIGINT, name STRING, UNIQUE (id));
CREATE TABLE sales.products (product_id INT PRIMARY KEY, price DOUBLE);
CREATE TABLE sales.inventory (lot_id INT PRIMARY KEY, product_id INT, on_hand INT);
CREATE TABLE sales.order_lines (line_id INT PRIMARY KEY, order_id BIGINT, product_id INT, quantity INT);
CREATE TABLE sales.events (event_id BIGINT, order_id BIGINT);
"""


@pytest.fixture
def schema():
    return Schema.from_ddl(DDL)


def rules_of(sql, schema):
    return [m.rule for m in validate(sql, mode="rules", schema=schema).messages]


# ---- loading -----------------------------------------------------------------
def test_ddl_keys_inline_table_level_and_unique(schema):
    assert schema.lookup("orders").keys == [frozenset({"order_id"})]
    assert schema.lookup("sales.order_items").keys == [frozenset({"item_id"})]
    assert schema.lookup("customers").keys == [frozenset({"id"})]
    assert schema.lookup("events").keys == []
    assert schema.lookup("orders").columns["amount"] == "decimal(10, 2)"
    assert schema.lookup("nope") is None


def test_mapping_and_keys_only_merge(schema):
    extra = Schema.from_mapping({"tables": {"events": {"keys": [["event_id"]]}}})
    schema.merge(extra)
    t = schema.lookup("sales.events")
    assert t.keys == [frozenset({"event_id"})] and "order_id" in t.columns


def test_json_file_and_cache(tmp_path):
    p = tmp_path / "s.json"
    p.write_text(json.dumps({"tables": {"t": {"columns": ["a", "b"], "primary_key": "a"}}}))
    s = resolve_schema(str(p))
    assert s.lookup("t").keys == [frozenset({"a"})] and resolve_schema([str(p)]).lookup("t") is not None


def test_auto_discovery_and_env(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("QUERYGATE_SCHEMA", raising=False)
    assert resolve_schema() is None
    (tmp_path / "querygate-schema.sql").write_text("CREATE TABLE t (a INT PRIMARY KEY);")
    assert resolve_schema().lookup("t") is not None
    assert resolve_schema(False) is None
    other = tmp_path / "other.sql"
    other.write_text("CREATE TABLE u (b INT);")
    monkeypatch.setenv("QUERYGATE_SCHEMA", str(other))
    s = resolve_schema()
    assert s.lookup("u") is not None and s.lookup("t") is None


def test_missing_schema_file_is_an_error():
    with pytest.raises(ValueError):
        resolve_schema("does-not-exist.sql")


def test_spark_catalog_reads_only_referenced_tables_and_caches():
    calls = []
    field = lambda n, t: types.SimpleNamespace(name=n, dataType=types.SimpleNamespace(simpleString=lambda: t))
    tables = {"orders": [field("order_id", "bigint"), field("amount", "double")],
              "order_items": [field("item_id", "bigint"), field("order_id", "bigint")]}

    class Spark:
        def table(self, n):
            calls.append(n)
            if n not in tables:
                raise Exception("TABLE_OR_VIEW_NOT_FOUND")
            return types.SimpleNamespace(schema=types.SimpleNamespace(fields=tables[n]))

        catalog = types.SimpleNamespace(getTable=lambda n: types.SimpleNamespace(
            catalog="main", namespace=["sales"], name=n))

        def sql(self, q):
            name = q.split("k.table_name = '")[1].split("'")[0]
            rows = {"orders": [("pk", "order_id")], "order_items": [("pk2", "item_id")]}[name]
            return types.SimpleNamespace(collect=lambda: rows)

    s = SparkCatalogSchema(Spark())
    sql = "SELECT SUM(o.amount) FROM orders o JOIN order_items i ON o.order_id = i.order_id"
    assert "join_fanout" in rules_of(sql, s)
    assert sorted(calls) == ["order_items", "orders"]
    rules_of(sql, s)
    assert len(calls) == 2  # cached
    assert s.lookup("missing") is None and s.lookup("missing") is None and calls.count("missing") == 1


# ---- join fan-out -------------------------------------------------------------
FANOUT = [
    "SELECT o.order_id, SUM(o.amount) FROM orders o JOIN order_items i ON o.order_id = i.order_id GROUP BY o.order_id",
    "SELECT COUNT(c.id) FROM customers c JOIN orders o ON o.customer_id = c.id",
    "SELECT AVG(o.amount) FROM orders o JOIN order_items i USING (order_id)",
    # chasm: order lines and inventory are both many per product
    "SELECT p.product_id, SUM(l.quantity) FROM order_lines l JOIN products p ON l.product_id = p.product_id "
    "JOIN inventory v ON v.product_id = p.product_id GROUP BY p.product_id",
    # pass-through CTE keeps the table's key and still fans out
    "WITH r AS (SELECT * FROM orders WHERE amount > 0) SELECT SUM(r.amount) FROM r JOIN order_items i ON r.order_id = i.order_id",
    "SELECT SUM(CASE WHEN i.qty > 1 THEN o.amount ELSE 0 END) FROM orders o JOIN order_items i ON o.order_id = i.order_id",
]

SAFE = [
    # aggregating the many side
    "SELECT o.order_id, SUM(i.qty) FROM orders o JOIN order_items i ON o.order_id = i.order_id GROUP BY o.order_id",
    # joining a dimension on its key
    "SELECT c.name, SUM(o.amount) FROM orders o JOIN customers c ON o.customer_id = c.id GROUP BY c.name",
    # row counts are intended
    "SELECT COUNT(*) FROM customers c JOIN orders o ON o.customer_id = c.id",
    "SELECT SUM(CASE WHEN c.name = 'x' THEN 1 ELSE 0 END) FROM customers c JOIN orders o ON o.customer_id = c.id",
    "SELECT COUNT(DISTINCT c.id) FROM customers c JOIN orders o ON o.customer_id = c.id",
    "SELECT SUM(DISTINCT o.amount) FROM orders o JOIN order_items i ON o.order_id = i.order_id",
    "SELECT MAX(o.amount) FROM orders o JOIN order_items i ON o.order_id = i.order_id",
    # pre-aggregated before the join
    "WITH it AS (SELECT order_id, SUM(qty) AS q FROM order_items GROUP BY order_id) "
    "SELECT SUM(o.amount) FROM orders o JOIN it ON it.order_id = o.order_id",
    # the joined table's key is fixed by GROUP BY or by a constant
    "SELECT i.item_id, SUM(o.amount) FROM orders o JOIN order_items i ON o.order_id = i.order_id GROUP BY i.item_id",
    "SELECT SUM(o.amount) FROM orders o JOIN order_items i ON o.order_id = i.order_id WHERE i.item_id = 7",
    # the measured row is the (line, product) pair
    "SELECT SUM(l.quantity * p.price) FROM order_lines l JOIN products p ON p.product_id = l.product_id "
    "JOIN orders o ON o.order_id = l.order_id",
    # semi join never repeats rows
    "SELECT SUM(o.amount) FROM orders o LEFT SEMI JOIN order_items i ON o.order_id = i.order_id",
    # a joined table without known keys: stay silent
    "SELECT SUM(o.amount) FROM orders o JOIN events e ON e.order_id = o.order_id",
]


@pytest.mark.parametrize("sql", FANOUT)
def test_fanout_flagged(sql, schema):
    r = validate(sql, mode="rules", schema=schema)
    assert r.verdict == "warning"
    assert "join_fanout" in [m.rule for m in r.messages]


@pytest.mark.parametrize("sql", SAFE)
def test_no_fanout(sql, schema):
    assert "join_fanout" not in rules_of(sql, schema)


def test_fanout_message_names_tables_and_key(schema):
    r = validate(FANOUT[0], mode="rules", schema=schema)
    msg = next(m.text for m in r.messages if m.rule == "join_fanout")
    assert "SUM(o.amount)" in msg and "order_items" in msg and "does not fix its key (item_id), so" in msg
    assert "((" not in msg


def test_no_schema_means_no_schema_rules(schema):
    assert rules_of(FANOUT[0], False) == []


# ---- unknown column / table -------------------------------------------------------
def test_unknown_column_is_invalid(schema):
    r = validate("SELECT o.amt FROM orders o", mode="rules", schema=schema)
    assert r.verdict == "invalid" and r.messages[0].rule == "unknown_column"
    assert validate("SELECT amt FROM orders", mode="rules", schema=schema).verdict == "invalid"


def test_known_columns_aliases_subqueries_and_lambdas_are_fine(schema):
    for sql in ["SELECT amount AS a FROM orders ORDER BY a",
                "SELECT o.amount FROM orders o WHERE o.order_id IN (SELECT order_id FROM order_items WHERE qty > 1)",
                "SELECT * FROM orders o WHERE EXISTS (SELECT 1 FROM order_items i WHERE i.order_id = o.order_id)",
                "SELECT transform(array(1, 2), x -> x + 1) FROM orders"]:
        assert "unknown_column" not in rules_of(sql, schema), sql


def test_unknown_table_is_a_warning(schema):
    r = validate("SELECT x FROM not_there", mode="rules", schema=schema)
    assert r.verdict == "warning" and [m.rule for m in r.messages] == ["unknown_table"]


def test_cte_is_not_an_unknown_table(schema):
    assert rules_of("WITH t AS (SELECT order_id FROM orders) SELECT order_id FROM t", schema) == []


# ---- trace and LLM -------------------------------------------------------------
def test_trace_has_schema_stage(schema):
    r = validate(FANOUT[0], mode="rules", schema=schema)
    st = next(t for t in r.trace if t["stage"] == "schema")
    assert st["found"] == ["orders", "order_items"] and st["missing"] == []


def test_llm_sees_schema_after_the_sql(fake_litellm, schema):
    validate("SELECT o.amount FROM orders o", mode="llm", schema=schema)
    call = fake_litellm.calls[-1]
    user = next(m["content"] for m in call["messages"] if m["role"] == "user")
    assert user.startswith("SELECT o.amount FROM orders o\n\nSchema of the tables")
    assert "sales.orders: order_id bigint" in user and "Unique keys: (order_id)" in user


def test_llm_input_unchanged_without_schema(fake_litellm):
    validate("SELECT o.amount FROM orders o", mode="llm", schema=False)
    user = next(m["content"] for m in fake_litellm.calls[-1]["messages"] if m["role"] == "user")
    assert user == "SELECT o.amount FROM orders o"


# ---- the rule owns fan-out when every table has known keys --------------------------
def _llm_warns(fake, text):
    fake.queue = [json.dumps({"isValidSQL": True, "summary": "ok", "warning": True, "warning_message": text})]


SAFE_DISTINCT = "SELECT COUNT(DISTINCT c.id) FROM customers c JOIN orders o ON o.customer_id = c.id"


def test_llm_fanout_warning_dropped_when_all_tables_have_keys(fake_litellm, schema):
    _llm_warns(fake_litellm, "Joining orders causes a fan-out, but COUNT(DISTINCT c.id) avoids duplicate counting.")
    r = validate(SAFE_DISTINCT, mode="llm", schema=schema)
    assert r.verdict == "valid" and r.messages == []
    merge = next(t for t in r.trace if t["stage"] == "merge")
    assert any("join_fanout rule" in d for d in merge["dropped"])


def test_rule_fanout_still_reported_in_llm_mode(fake_litellm, schema):
    _llm_warns(fake_litellm, "Each order row is duplicated per item, inflating SUM(o.amount).")
    r = validate(FANOUT[0], mode="llm", schema=schema)
    assert [m.rule for m in r.messages] == ["join_fanout"]


def test_other_llm_warnings_kept(fake_litellm, schema):
    _llm_warns(fake_litellm, "c.name may be NULL, so those customers are silently dropped from the result.")
    r = validate(SAFE_DISTINCT, mode="llm", schema=schema)
    assert r.verdict == "warning" and r.messages[0].source == "llm"


def test_llm_fanout_kept_when_a_table_has_no_keys(fake_litellm, schema):
    _llm_warns(fake_litellm, "events has several rows per order, so SUM(o.amount) is double counted.")
    r = validate("SELECT SUM(o.amount) FROM orders o JOIN events e ON e.order_id = o.order_id", mode="llm", schema=schema)
    assert r.verdict == "warning" and r.messages[0].source == "llm"


def test_llm_fanout_kept_without_schema(fake_litellm):
    _llm_warns(fake_litellm, "Joining orders causes a fan-out.")
    assert validate(SAFE_DISTINCT, mode="llm", schema=False).verdict == "warning"


# --- ROW_NUMBER() = 1 keeps one row per partition ---------------------------------------
RN_DDL = """CREATE TABLE orders (order_id INT PRIMARY KEY, user_id INT, amount DOUBLE);
CREATE TABLE events (event_id INT PRIMARY KEY, user_id INT, ts TIMESTAMP, country STRING);"""
RN = "ROW_NUMBER() OVER (PARTITION BY user_id ORDER BY ts DESC)"
RN_TAIL = "SELECT t.country, SUM(o.amount) FROM orders o JOIN t ON o.user_id = t.user_id"


@pytest.mark.parametrize("sql", [
    f"WITH t AS (SELECT *, {RN} AS rn FROM events) {RN_TAIL} WHERE t.rn = 1 GROUP BY t.country",
    f"WITH t AS (SELECT *, {RN} AS rn FROM events) {RN_TAIL} AND t.rn <= 1 GROUP BY t.country",
    f"WITH t AS (SELECT * FROM events QUALIFY {RN} = 1) {RN_TAIL} GROUP BY t.country",
    f"WITH t AS (SELECT *, {RN} AS rn FROM events QUALIFY rn = 1) {RN_TAIL} GROUP BY t.country",
    f"WITH r AS (SELECT *, {RN} AS rn FROM events), t AS (SELECT * FROM r WHERE rn = 1) {RN_TAIL} GROUP BY t.country",
    f"SELECT e.country, SUM(o.amount) FROM orders o JOIN (SELECT event_id, user_id, country, {RN} AS rn "
    "FROM events) e ON o.user_id = e.user_id AND e.rn = 1 GROUP BY e.country",
])
def test_row_number_one_fixes_partition_key(sql):
    r = validate(sql, mode="rules", schema=Schema.from_ddl(RN_DDL))
    assert "join_fanout" not in [m.rule for m in r.messages], sql


@pytest.mark.parametrize("sql", [
    f"WITH t AS (SELECT *, {RN} AS rn FROM events) {RN_TAIL} GROUP BY t.country",               # no filter
    f"WITH t AS (SELECT *, {RN} AS rn FROM events) {RN_TAIL} WHERE t.rn <= 3 GROUP BY t.country",  # top 3
    "WITH t AS (SELECT *, RANK() OVER (PARTITION BY user_id ORDER BY ts DESC) AS rn FROM events) "
    f"{RN_TAIL} WHERE t.rn = 1 GROUP BY t.country",                                            # ties
    "WITH t AS (SELECT user_id, country FROM (SELECT user_id, country, ROW_NUMBER() OVER "
    "(PARTITION BY user_id, country ORDER BY ts) AS rn FROM events) WHERE rn = 1) "
    "SELECT SUM(o.amount) FROM orders o JOIN t ON o.user_id = t.user_id",                      # finer grain
])
def test_row_number_filter_that_keeps_repeats_is_flagged(sql):
    r = validate(sql, mode="rules", schema=Schema.from_ddl(RN_DDL))
    assert "join_fanout" in [m.rule for m in r.messages], sql


# --- join_type_mismatch -------------------------------------------------------------------
TY_DDL = """CREATE TABLE crm.customers (customer_id STRING, code VARCHAR(10), signup DATE, active BOOLEAN, raw BINARY);
CREATE TABLE sales.orders (order_id BIGINT, customer_id BIGINT, amount DECIMAL(10,2), order_ts TIMESTAMP,
  flag INT, cid STRING, signup_str STRING);
CREATE TABLE ref.codes (code STRING, weight DOUBLE);"""


def _types(sql):
    r = validate(sql, mode="rules", schema=Schema.from_ddl(TY_DDL))
    return r.verdict, [m for m in r.messages if m.rule == "join_type_mismatch"]


@pytest.mark.parametrize("sql", [
    "SELECT o.amount FROM sales.orders o JOIN crm.customers c ON o.customer_id = c.customer_id",
    "SELECT o.amount FROM sales.orders o LEFT JOIN crm.customers c ON c.customer_id <=> o.customer_id",
    "SELECT amount FROM sales.orders JOIN crm.customers USING (customer_id)",
    "SELECT o.amount FROM sales.orders o, crm.customers c WHERE c.customer_id = o.customer_id",
    "SELECT o.amount FROM sales.orders o JOIN crm.customers c ON o.order_id = 1 AND o.customer_id = c.code",
    "SELECT o.amount FROM sales.orders o JOIN crm.customers c ON o.signup_str = c.signup",      # string vs date
    "SELECT o.amount FROM sales.orders o JOIN ref.codes r ON o.cid = r.weight",                # string vs double
    "SELECT o.amount FROM sales.orders o JOIN crm.customers c ON o.flag = c.active",           # ANSI only
])
def test_join_type_mismatch_warns(sql):
    verdict, msgs = _types(sql)
    assert verdict == "warning" and len(msgs) == 1 and msgs[0].severity == "warning", sql


def test_join_type_mismatch_message_names_columns_types_and_spark_errors():
    _, (m,) = _types("SELECT o.amount FROM sales.orders o JOIN crm.customers c ON o.customer_id = c.customer_id")
    assert "sales.orders.customer_id (BIGINT)" in m.text and "crm.customers.customer_id (STRING)" in m.text
    assert "CAST_INVALID_INPUT" in m.text and "silently drop" in m.text


@pytest.mark.parametrize("sql", [
    "SELECT o.amount FROM sales.orders o JOIN crm.customers c ON o.order_id = c.signup",       # number vs date
    "SELECT o.amount FROM sales.orders o JOIN crm.customers c ON o.flag = c.raw",              # number vs binary
])
def test_join_type_mismatch_that_spark_cannot_analyze_is_invalid(sql):
    verdict, msgs = _types(sql)
    assert verdict == "invalid" and msgs and "DATATYPE_MISMATCH" in msgs[0].text, sql


@pytest.mark.parametrize("sql", [
    "SELECT o.amount FROM sales.orders o JOIN crm.customers c ON o.cid = c.customer_id",       # string = string
    "SELECT o.amount FROM sales.orders o JOIN crm.customers c ON o.cid = c.code",              # string = varchar
    "SELECT o.amount FROM sales.orders o JOIN crm.customers c ON o.order_ts = c.signup",       # timestamp = date
    "SELECT o.amount FROM sales.orders o JOIN ref.codes r ON o.amount = r.weight",             # decimal = double
    "SELECT o.amount FROM sales.orders o JOIN crm.customers c "
    "ON o.customer_id = CAST(c.customer_id AS BIGINT)",                                        # explicit cast
    "SELECT o.amount FROM sales.orders o JOIN crm.customers c ON c.customer_id = c.code",      # same table
    "SELECT o.amount FROM sales.orders o JOIN other.t x ON o.customer_id = x.customer_id",     # type unknown
    "SELECT o.amount FROM sales.orders o JOIN (SELECT CAST(customer_id AS BIGINT) AS customer_id "
    "FROM crm.customers) c ON o.customer_id = c.customer_id",                                  # cast in subquery
    "WITH c AS (SELECT COUNT(*) AS customer_id FROM crm.customers) "
    "SELECT o.amount FROM sales.orders o JOIN c ON o.customer_id = c.customer_id",             # expression: unknown
    "WITH c AS (SELECT customer_id FROM crm.customers UNION ALL SELECT customer_id FROM sales.orders) "
    "SELECT o.amount FROM sales.orders o JOIN c ON o.customer_id = c.customer_id",             # branches disagree
])
def test_no_join_type_mismatch(sql):
    _, msgs = _types(sql)
    assert msgs == [], sql


def test_join_type_mismatch_silent_when_types_unknown():
    s = Schema.from_mapping({"tables": {"a": {"columns": ["id"]}, "b": {"columns": {"id": "bigint"}}}})
    r = validate("SELECT * FROM a JOIN b ON a.id = b.id", mode="rules", schema=s)
    assert "join_type_mismatch" not in [m.rule for m in r.messages]


def test_join_type_mismatch_needs_a_schema():
    r = validate("SELECT o.amount FROM sales.orders o JOIN crm.customers c ON o.customer_id = c.customer_id",
                 mode="rules", schema=False)
    assert r.verdict == "valid"


@pytest.mark.parametrize("sql", [
    "SELECT o.amount FROM sales.orders o JOIN (SELECT customer_id FROM crm.customers) c "
    "ON o.customer_id = c.customer_id",                                                        # subquery
    "WITH c AS (SELECT customer_id AS cust FROM crm.customers WHERE active) "
    "SELECT o.amount FROM sales.orders o JOIN c ON o.customer_id = c.cust",                    # CTE, renamed
    "WITH c AS (SELECT * FROM crm.customers) "
    "SELECT o.amount FROM sales.orders o JOIN c ON o.customer_id = c.customer_id",             # SELECT *
    "WITH c0 AS (SELECT customer_id, name FROM crm.customers), c AS (SELECT c0.* FROM c0) "
    "SELECT o.amount FROM sales.orders o JOIN c ON o.customer_id = c.customer_id",             # chained CTEs
    "WITH c AS (SELECT customer_id FROM crm.customers GROUP BY customer_id) "
    "SELECT o.amount FROM sales.orders o JOIN c USING (customer_id)",                          # GROUP BY, USING
    "WITH c AS (SELECT CAST(customer_id AS STRING) AS customer_id FROM sales.orders) "
    "SELECT o.amount FROM sales.orders o JOIN c ON o.customer_id = c.customer_id",             # CAST to STRING
    "WITH c AS (SELECT customer_id FROM crm.customers UNION ALL SELECT code FROM crm.customers) "
    "SELECT o.amount FROM sales.orders o JOIN c ON o.customer_id = c.customer_id",             # UNION, all strings
    "WITH o2 AS (SELECT * FROM sales.orders), c AS (SELECT * FROM crm.customers) "
    "SELECT o2.amount FROM o2 JOIN c ON o2.customer_id = c.customer_id",                       # both sides derived
])
def test_join_type_mismatch_follows_subqueries_and_ctes(sql):
    _, msgs = _types(sql)
    assert len(msgs) == 1 and msgs[0].severity == "warning", sql


def test_join_type_mismatch_message_names_derived_column_origin():
    _, (m,) = _types("WITH c AS (SELECT customer_id AS cust FROM crm.customers) "
                     "SELECT o.amount FROM sales.orders o JOIN c ON o.customer_id = c.cust")
    assert "c.cust (STRING, from crm.customers.customer_id)" in m.text, m.text
    assert "sales.orders.customer_id (BIGINT)" in m.text


def test_join_type_mismatch_inside_a_subquery():
    _, msgs = _types("SELECT * FROM (SELECT o.amount FROM sales.orders o JOIN crm.customers c "
                     "ON o.customer_id = c.customer_id) t")
    assert len(msgs) == 1
