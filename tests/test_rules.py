"""Unit tests for the deterministic rule layer (no API calls)."""
import pytest

from querygate_spark import rules


def kinds(sql):
    return {(f.rule, f.severity) for f in rules.check(sql)}


def rule_names(sql):
    return {f.rule for f in rules.check(sql)}


# ---------------------------------------------------------------- window in clause
@pytest.mark.parametrize("sql", [
    "SELECT id FROM t WHERE ROW_NUMBER() OVER (ORDER BY id) = 1",
    "SELECT id FROM t GROUP BY id HAVING RANK() OVER (ORDER BY id) = 1",
    "SELECT k FROM t GROUP BY ROW_NUMBER() OVER (ORDER BY k)",
])
def test_window_in_clause_positive(sql):
    assert ("window_in_clause", "invalid") in kinds(sql)


@pytest.mark.parametrize("sql", [
    "SELECT id, ROW_NUMBER() OVER (ORDER BY id) AS rn FROM t",
    "SELECT * FROM (SELECT id, RANK() OVER (ORDER BY id) AS r FROM t) WHERE r = 1",
    "SELECT id FROM t WHERE id IN (SELECT id FROM (SELECT id, ROW_NUMBER() OVER (ORDER BY id) rn FROM u) x)",
])
def test_window_in_clause_negative(sql):
    assert "window_in_clause" not in rule_names(sql)


# ------------------------------------------------------ aggregate without GROUP BY
@pytest.mark.parametrize("sql", [
    "SELECT name, COUNT(*) FROM users",
    "SELECT customer_id, SUM(amount) AS s FROM orders",
    "SELECT UPPER(name), MAX(age) FROM users",
])
def test_aggregate_without_group_by_positive(sql):
    assert ("aggregate_without_group_by", "invalid") in kinds(sql)


@pytest.mark.parametrize("sql", [
    "SELECT COUNT(*) FROM users",
    "SELECT 'all' AS label, COUNT(*) FROM users",
    "SELECT name, COUNT(*) FROM users GROUP BY name",
    "SELECT customer_id, SUM(amount) FROM orders GROUP BY ALL",
    "SELECT customer_id, SUM(amount) OVER () AS g FROM orders",
    "SELECT COUNT(*) AS n, n + 1 AS m FROM users",
    "SELECT name FROM users WHERE age > (SELECT AVG(age) FROM users)",
])
def test_aggregate_without_group_by_negative(sql):
    assert "aggregate_without_group_by" not in rule_names(sql)


# ------------------------------------------------------------------- regex literals
@pytest.mark.parametrize("sql", [
    "SELECT * FROM t WHERE s RLIKE 'ab[c'",
    "SELECT * FROM t WHERE s REGEXP '(abc'",
    "SELECT regexp_replace(s, '*abc', 'x') FROM t",
    "SELECT regexp_extract(s, 'a)b', 0) FROM t",
    "SELECT regexp_like(s, 'abc\\\\') FROM t",
    "SELECT split(s, '[') FROM t",
])
def test_bad_regex_positive(sql):
    assert ("bad_regex_literal", "invalid") in kinds(sql)


@pytest.mark.parametrize("sql", [
    "SELECT * FROM t WHERE s RLIKE '^[a-z]+\\\\s[0-9]{2}$'",
    "SELECT regexp_extract(s, '(\\\\d+)', 1) FROM t",
    "SELECT regexp_extract(s, '\\\\p{L}+', 0) FROM t",   # valid in Java, rejected by Python re
    "SELECT regexp_replace(s, pattern_col, 'x') FROM t",  # not a literal
    "SELECT split(s, ',') FROM t",
])
def test_bad_regex_negative(sql):
    assert "bad_regex_literal" not in rule_names(sql)


# ---------------------------------------------------------------- datetime patterns
@pytest.mark.parametrize("sql", [
    "SELECT date_format(ts, 'yyyy-ww') FROM t",
    "SELECT date_format(ts, 'YYYY-MM-dd') FROM t",
    "SELECT unix_timestamp(s, 'dd/MM/yyyy N') FROM t",
    "SELECT to_timestamp(s, 'yyyy-bb-dd') FROM t",
    "SELECT date_format(ts, 'yyyy{MM}') FROM t",
    # Spark concatenates adjacent literals, so this is 'yyyy-MM-ddTHH:mm' (bare T)
    "SELECT date_format(ts, 'yyyy-MM-dd''T''HH:mm') FROM t",
])
def test_bad_datetime_pattern_positive(sql):
    assert ("bad_datetime_pattern", "invalid") in kinds(sql)


@pytest.mark.parametrize("sql", [
    "SELECT date_format(ts, 'yyyy-MM-dd HH:mm:ss') FROM t",
    "SELECT to_date(s, 'dd/MM/yyyy') FROM t",
    "SELECT date_format(ts, \"yyyy-MM-dd'T'HH:mm\") FROM t",   # quoted T inside one literal
    "SELECT date_format(ts, \"EEE, d MMM yyyy\") FROM t",
    "SELECT date_format(ts, fmt_col) FROM t",
])
def test_bad_datetime_pattern_negative(sql):
    assert "bad_datetime_pattern" not in rule_names(sql)


# ------------------------------------------------------------ literal value errors
@pytest.mark.parametrize("sql,rule", [
    ("SELECT CAST('2025-02-30' AS DATE)", "bad_datetime_literal"),
    ("SELECT CAST('2025-13-01' AS DATE)", "bad_datetime_literal"),
    ("SELECT to_timestamp('invalid timestamp')", "bad_datetime_literal"),
    ("SELECT CAST('2025-01-01 25:00:00' AS TIMESTAMP)", "bad_datetime_literal"),
    ("SELECT CAST('abc' AS INT)", "bad_numeric_literal"),
    ("SELECT CAST(200 AS TINYINT)", "numeric_cast_overflow"),
    ("SELECT CAST(-40000 AS SMALLINT)", "numeric_cast_overflow"),
    ("SELECT CAST('3000000000' AS INT)", "numeric_cast_overflow"),
    ("SELECT 1 / 0", "division_by_zero_literal"),
    ("SELECT amount % 0 FROM t", "division_by_zero_literal"),
    ("SELECT mod(a, 0) FROM t", "division_by_zero_literal"),
])
def test_literal_value_errors_positive(sql, rule):
    assert (rule, "invalid") in kinds(sql)


@pytest.mark.parametrize("sql", [
    "SELECT CAST('2024-02-29' AS DATE)",
    "SELECT CAST('2025-07-14' AS DATE)",
    "SELECT CAST('2025-07-14 10:00:00' AS TIMESTAMP)",
    "SELECT to_timestamp('2025-07-14 10:00:00')",
    "SELECT CAST('12' AS INT)",
    "SELECT CAST('NaN' AS DOUBLE)",
    "SELECT CAST(127 AS TINYINT)",
    "SELECT try_cast('abc' AS INT)",
    "SELECT 1 / 2",
    "SELECT amount / 0.5 FROM t",
])
def test_literal_value_errors_negative(sql):
    assert not any(sev == "invalid" for _, sev in kinds(sql))


# ------------------------------------------------------------------ element_at 0
def test_element_at_zero_positive():
    assert ("element_at_zero", "invalid") in kinds("SELECT element_at(items, 0) FROM t")


@pytest.mark.parametrize("sql", [
    "SELECT element_at(items, 1) FROM t",
    "SELECT element_at(items, -1) FROM t",
    "SELECT items[0] FROM t",        # [] is 0-based, so index 0 is fine
    "SELECT try_element_at(items, 0) FROM t",
])
def test_element_at_zero_negative(sql):
    assert "element_at_zero" not in rule_names(sql)


# ------------------------------------------------------------------------ warnings
@pytest.mark.parametrize("sql,rule", [
    ("SELECT CAST(amount_str AS BIGINT) FROM t", "cast_may_fail"),
    ("SELECT CAST(s AS DATE) FROM t", "cast_may_fail"),
    ("SELECT to_date(s, 'yyyy-MM-dd') FROM t", "parse_may_fail"),
    ("SELECT total / divisor FROM t", "division_may_fail"),
    ("SELECT qty % divisor FROM t", "division_may_fail"),
    ("SELECT amount / (id - 1) FROM t", "division_may_fail"),
    ("SELECT items[pos] FROM t", "index_may_fail"),
    ("SELECT element_at(items, pos) FROM t", "index_may_fail"),
    ("SELECT CAST(a * b AS INT) FROM t", "narrow_cast_overflow"),
    ("SELECT age * 100000000 FROM t", "multiply_may_overflow"),
])
def test_warnings_positive(sql, rule):
    assert (rule, "warning") in kinds(sql)


@pytest.mark.parametrize("sql", [
    "SELECT try_cast(amount_str AS BIGINT) FROM t",
    "SELECT total / NULLIF(divisor, 0) FROM t",
    "SELECT try_divide(total, divisor) FROM t",
    "SELECT total / 2 FROM t",
    "SELECT try_element_at(items, pos) FROM t",
    "SELECT items[1] FROM t",
    "SELECT CAST(COUNT(*) AS DOUBLE) FROM t",
    "SELECT age * 2 FROM t",
])
def test_warnings_negative(sql):
    assert not rules.check(sql)


# ----------------------------------------------------------------------- verdict
def test_verdict_prefers_invalid():
    fs = rules.check("SELECT unix_timestamp(s, 'yyyy N') FROM t")
    v, msgs = rules.verdict(fs)
    assert v == "invalid" and any("'N'" in m for m in msgs)


def test_verdict_clean_query():
    assert rules.verdict(rules.check("SELECT id FROM users")) == (None, [])


def test_messages_are_plain():
    for sql in ("SELECT 1 / 0", "SELECT name, COUNT(*) FROM users",
                "SELECT * FROM t WHERE s RLIKE 'ab[c'"):
        for f in rules.check(sql):
            assert "SQLSTATE" not in f.message and "org.apache" not in f.message
            assert f.message.count(".") <= 4
