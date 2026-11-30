"""`querygate check` exit codes and output (rules mode: offline)."""
import io
import json
import sys

import pytest

from querygate_spark.cli import main


def write(tmp_path, name, sql):
    p = tmp_path / name
    p.write_text(sql, encoding="utf-8")
    return str(p)


@pytest.mark.parametrize("sql,code", [
    ("SELECT id FROM users", 0),
    ("SELECT total / divisor FROM payments", 1),
    ("SELECT name, COUNT(*) FROM users", 2),
    ("SELECT TRUE && FALSE", 2),
])
def test_exit_codes(no_litellm, tmp_path, capsys, sql, code):
    assert main(["check", "--mode", "rules", write(tmp_path, "q.sql", sql)]) == code


def test_worst_code_over_files(no_litellm, tmp_path):
    a = write(tmp_path, "a.sql", "SELECT id FROM users")
    b = write(tmp_path, "b.sql", "SELECT name, COUNT(*) FROM users")
    assert main(["check", "--mode", "rules", a, b]) == 2


def test_missing_file_is_error(no_litellm, tmp_path, capsys):
    assert main(["check", "--mode", "rules", str(tmp_path / "nope.sql")]) == 3


def test_json_output(no_litellm, tmp_path, capsys):
    code = main(["check", "--mode", "rules", "--json", write(tmp_path, "q.sql", "SELECT 1 / 0")])
    out = json.loads(capsys.readouterr().out)
    assert code == 2 and out["verdict"] == "invalid" and out["stage"] == "rules"
    assert out["messages"][0]["rule"] == "division_by_zero_literal"


def test_stdin(no_litellm, monkeypatch, capsys):
    monkeypatch.setattr(sys, "stdin", io.StringIO("SELECT id FROM users"))
    assert main(["check", "--mode", "rules", "-"]) == 0
    assert "<stdin>: OK" in capsys.readouterr().out


def test_auto_without_llm_prints_notice(no_litellm, tmp_path, capsys):
    assert main(["check", write(tmp_path, "q.sql", "SELECT id FROM users")]) == 0
    assert "rules-only" in capsys.readouterr().out.lower()


def _llm_reply(fake_litellm, with_fix=True):
    fake_litellm.queue = [json.dumps({"isValidSQL": True, "summary": "ok", "warning": True,
                                      "warning_message": "SUM(o.amount) after the join counts each order per item."})]
    if with_fix:
        fake_litellm.queue.append(json.dumps({"suggestion": "If amount is per order, sum orders before joining."}))


LLM_ARGS = ["check", "--mode", "llm", "--model", "gemini/gemini-2.5-flash"]
FANOUT = "SELECT SUM(o.amount) FROM orders o JOIN items i ON i.oid = o.id"


def test_no_suggestion_by_default(fake_litellm, monkeypatch, tmp_path, capsys):
    monkeypatch.setenv("QUERYGATE_API_KEY", "k")
    _llm_reply(fake_litellm, with_fix=False)
    assert main(LLM_ARGS + [write(tmp_path, "q.sql", FANOUT)]) == 1
    assert "suggestion (unverified" not in capsys.readouterr().out and len(fake_litellm.calls) == 1


def test_suggest_flag_prints_labelled_suggestion(fake_litellm, monkeypatch, tmp_path, capsys):
    monkeypatch.setenv("QUERYGATE_API_KEY", "k")
    _llm_reply(fake_litellm)
    assert main(LLM_ARGS + ["--suggest", write(tmp_path, "q.sql", FANOUT)]) == 1
    out = capsys.readouterr().out
    assert "suggestion (unverified, check against your schema): If amount is per order" in out
    _llm_reply(fake_litellm)
    main(LLM_ARGS + ["--suggest", "--json", write(tmp_path, "q.sql", FANOUT)])
    assert json.loads(capsys.readouterr().out)["messages"][-1]["suggestion"].startswith("If amount is per order")


def test_no_suggestions_overrides_env(fake_litellm, monkeypatch, tmp_path, capsys):
    monkeypatch.setenv("QUERYGATE_API_KEY", "k")
    monkeypatch.setenv("QUERYGATE_SUGGEST", "true")
    _llm_reply(fake_litellm, with_fix=False)
    main(LLM_ARGS + ["--no-suggestions", write(tmp_path, "q.sql", FANOUT)])
    assert "suggestion (unverified" not in capsys.readouterr().out and len(fake_litellm.calls) == 1


def test_suggest_and_no_suggestions_conflict(tmp_path, capsys):
    with pytest.raises(SystemExit):
        main(["check", "--suggest", "--no-suggestions", write(tmp_path, "q.sql", FANOUT)])


def test_suggest_with_rules_mode_says_ignored(no_litellm, tmp_path, capsys):
    main(["check", "--mode", "rules", "--suggest", write(tmp_path, "q.sql", "SELECT id FROM users")])
    assert "--suggest needs the LLM" in capsys.readouterr().err
