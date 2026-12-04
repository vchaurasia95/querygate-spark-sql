"""infer_keys: the LLM states which columns identify a row; the join_fanout rule decides."""
import json

from querygate_spark import validate
from querygate_spark.schema import Schema
from querygate_spark.schema_rules import GuessedSchema, tables_needing_keys

import sqlglot

DDL = """
CREATE TABLE orders (order_id BIGINT PRIMARY KEY, customer_id BIGINT, amount DOUBLE);
CREATE TABLE events (event_id BIGINT, order_id BIGINT, kind STRING);
"""
FAN = "SELECT SUM(o.amount) FROM orders o JOIN events e ON e.order_id = o.order_id"
OK = "SELECT SUM(o.amount) FROM orders o JOIN customers c ON c.id = o.customer_id"


def keys_reply(d):
    return json.dumps({"keys": d})


def test_tables_needing_keys():
    s = Schema.from_ddl(DDL)
    assert tables_needing_keys(sqlglot.parse_one(FAN, read="spark"), s) == ["events"]
    assert tables_needing_keys(sqlglot.parse_one(FAN, read="spark"), None) == ["orders", "events"]
    assert tables_needing_keys(sqlglot.parse_one("SELECT COUNT(*) FROM orders o JOIN events e ON 1=1"), None) == []
    assert tables_needing_keys(sqlglot.parse_one("SELECT SUM(amount) FROM orders"), None) == []


def test_guessed_schema_keeps_declared_keys_and_filters_columns():
    g = GuessedSchema(Schema.from_ddl(DDL), {"orders": [["amount"]], "events": [["event_id"], ["nope"]]})
    assert g.lookup("orders").keys == [frozenset({"order_id"})]
    t = g.lookup("events")
    assert t.keys == [frozenset({"event_id"})] and t.guessed


def test_off_by_default(fake_litellm):
    validate(FAN, mode="llm", schema=Schema.from_ddl(DDL))
    assert len(fake_litellm.calls) == 1


def test_inferred_keys_with_schema_flag_fanout(fake_litellm):
    fake_litellm.queue = [keys_reply({"events": [["event_id"]]}), '{"isValidSQL": true, "summary": "ok"}']
    r = validate(FAN, mode="llm", schema=Schema.from_ddl(DDL), infer_keys=True)
    assert r.verdict == "warning" and [m.rule for m in r.messages] == ["join_fanout"]
    assert "inferred by the LLM" in r.messages[0].text
    st = next(t for t in r.trace if t["stage"] == "keys")
    assert st["tables"] == ["events"] and st["keys"] == {"events": [["event_id"]]}
    user = fake_litellm.calls[0]["messages"][-1]["content"]
    assert "- events (keys needed): event_id, order_id, kind" in user and "- orders (unique keys: (order_id)): " in user


def test_inferred_keys_without_schema(fake_litellm):
    fake_litellm.queue = [keys_reply({"orders": [["order_id"]], "events": [["event_id"]]}),
                          '{"isValidSQL": true, "summary": "ok"}']
    r = validate(FAN, mode="llm", schema=False, infer_keys=True)
    assert [m.rule for m in r.messages] == ["join_fanout"]
    assert "columns not listed" in fake_litellm.calls[0]["messages"][-1]["content"]


def test_dimension_joined_on_its_key_is_fine_and_llm_fanout_dropped(fake_litellm):
    fake_litellm.queue = [keys_reply({"orders": [["order_id"]], "customers": [["id"]]}),
                          json.dumps({"isValidSQL": True, "summary": "ok", "warning": True,
                                      "warning_message": "The join to customers may duplicate order rows."})]
    r = validate(OK, mode="llm", schema=False, infer_keys=True)
    assert r.verdict == "valid"


def test_no_key_guessed_means_silent(fake_litellm):
    fake_litellm.queue = [keys_reply({"events": []}), '{"isValidSQL": true, "summary": "ok"}']
    r = validate(FAN, mode="llm", schema=Schema.from_ddl(DDL), infer_keys=True)
    assert r.verdict == "valid"


def test_key_call_failure_is_not_fatal(fake_litellm):
    fake_litellm.queue = [RuntimeError("boom"), '{"isValidSQL": true, "summary": "ok"}']
    r = validate(FAN, mode="llm", schema=Schema.from_ddl(DDL), infer_keys=True)
    assert r.verdict == "valid" and "error" in next(t for t in r.trace if t["stage"] == "keys")


def test_env_turns_it_on(fake_litellm, monkeypatch):
    monkeypatch.setenv("QUERYGATE_INFER_KEYS", "1")
    validate(FAN, mode="llm", schema=Schema.from_ddl(DDL))
    assert len(fake_litellm.calls) == 2
