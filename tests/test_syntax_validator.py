from querygate_spark.parser import validate_sql_syntax


def test_valid_query_parses():
    assert validate_sql_syntax("SELECT id FROM users")["valid"] is True


def test_parse_error_is_false():
    out = validate_sql_syntax("SELECT TRUE && FALSE")
    assert out["valid"] is False
    assert out["message"].startswith("Syntax error")


def test_sqlglot_crash_is_undecided_not_exception(monkeypatch):
    # Older SQLGlot raised IndexError (not ParseError) on MAP with an odd arg count;
    # newer releases raise ParseError. Force an internal crash so the test checks
    # QueryGate's handling, not a particular SQLGlot version's bug.
    import sqlglot

    def crash(*args, **kwargs):
        raise IndexError("list index out of range")

    monkeypatch.setattr(sqlglot, "parse_one", crash)
    out = validate_sql_syntax("SELECT MAP('k1', 1, 'k2') AS bad_map")
    assert out["valid"] is None
    assert "IndexError" in out["message"]
