"""Verbose output (-v / -vv), Result.trace, and the redaction safeguard."""
import json
import os

import pytest

from querygate_spark import validate
from querygate_spark.cli import main

FAKE_KEY = "sk-fake-QG-secret-0123456789abcdef"


@pytest.fixture(autouse=True)
def _restore_environ():
    saved = dict(os.environ)
    yield
    os.environ.clear()
    os.environ.update(saved)


def sqlfile(tmp_path, sql, name="q.sql"):
    p = tmp_path / name
    p.write_text(sql, encoding="utf-8")
    return str(p)


def test_trace_always_present_rules_only(no_litellm):
    r = validate("SELECT name, COUNT(*) FROM users;  ", mode="rules")
    stages = [t["stage"] for t in r.trace]
    assert stages[:4] == ["config", "input", "parser", "rules"] and stages[-1] == "final"
    rules = next(t for t in r.trace if t["stage"] == "rules")
    assert rules["short_circuit"] and rules["findings"][0]["rule"] == "aggregate_without_group_by"
    inp = next(t for t in r.trace if t["stage"] == "input")
    assert inp["chars_before"] > inp["chars_after"] and inp["normalized"]


def test_verbose_rules_mode(no_litellm, tmp_path, capsys):
    code = main(["check", "-v", "--mode", "rules", sqlfile(tmp_path, "SELECT total / divisor FROM payments")])
    err = capsys.readouterr().err
    assert code == 1
    for part in ("config: .env:", "mode: rules -> rules", "input:", "parser: parsed", "rules: 1 finding(s)",
                 "division_may_fail", "llm: skipped (rules-only mode", "merge: kept rules:division_may_fail",
                 "final: warning (exit code 1"):
        assert part in err, part


def test_verbose_llm_mode(fake_litellm, tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("QUERYGATE_API_KEY", FAKE_KEY)
    fake_litellm.usage = {"prompt_tokens": 1200, "completion_tokens": 40, "total_tokens": 1240}
    fake_litellm.queue = [json.dumps({"isValidSQL": True, "summary": "ok", "warning": True,
                                      "warning_message": "Fan-out double counts the amount."})]
    code = main(["check", "-v", "--mode", "llm", "--model", "gemini/fake-model",
                 sqlfile(tmp_path, "SELECT SUM(o.amount) AS total FROM orders o JOIN items i ON i.oid = o.id")])
    err = capsys.readouterr().err
    assert code == 1
    for part in ("mode: llm -> llm", "model: gemini/fake-model; API key: found via QUERYGATE_API_KEY",
                 "rules: no findings", "llm: called model validator on gemini/fake-model",
                 "tokens: prompt 1200, completion 40, total 1240", "JSON: parsed directly", "verdict: warning",
                 "warning: Fan-out double counts the amount.", "merge: kept llm:warning", "final: warning"):
        assert part in err, part
    assert "raw response" not in err  # only at -vv


def test_verbose_merge_drop_and_json_fallback(fake_litellm, tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("QUERYGATE_API_KEY", FAKE_KEY)
    fake_litellm.queue = ['Sure:\n```json\n{"isValidSQL": true, "summary": "ok", "warning": true, '
                          '"warning_message": "Division by divisor may be zero."}\n```']
    main(["check", "-v", "--mode", "llm", sqlfile(tmp_path, "SELECT total / divisor FROM payments")])
    err = capsys.readouterr().err
    assert "JSON: extracted from a ```json block (fallback)" in err
    assert "dropped llm:warning (repeats rule finding" in err


def test_json_stdout_stays_clean_with_verbose(no_litellm, tmp_path, capsys):
    main(["check", "-v", "--json", "--mode", "rules", sqlfile(tmp_path, "SELECT 1 / 0")])
    cap = capsys.readouterr()
    doc = json.loads(cap.out)  # stdout is pure JSON
    assert doc["verdict"] == "invalid" and isinstance(doc["trace"], list)
    assert "[querygate]" in cap.err and "[querygate]" not in cap.out


def test_vv_prints_truncated_raw_response(fake_litellm, tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("QUERYGATE_API_KEY", FAKE_KEY)
    long_summary = "x" * 3000
    fake_litellm.queue = [json.dumps({"isValidSQL": True, "summary": long_summary})]
    main(["check", "-vv", "--mode", "llm", sqlfile(tmp_path, "SELECT id FROM users")])
    err = capsys.readouterr().err
    assert "raw response:" in err and "[truncated," in err
    assert "x" * 2500 not in err


@pytest.mark.parametrize("flags", [["-v"], ["-vv"], ["-vv", "--json"]])
def test_redaction_never_leaks_key(fake_litellm, tmp_path, monkeypatch, capsys, flags):
    # key supplied through a .env file; the (mocked) model echoes it back in its reply and summary
    (tmp_path / ".env").write_text(f'QUERYGATE_MODEL=gemini/fake-model\nGEMINI_API_KEY="{FAKE_KEY}"\n',
                                   encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("QUERYGATE_DOTENV", "1")
    for v in ("GEMINI_API_KEY", "GOOGLE_API_KEY", "QUERYGATE_MODEL", "QUERYGATE_API_KEY"):
        monkeypatch.delenv(v, raising=False)
    fake_litellm.keys_ok = False
    fake_litellm.queue = [json.dumps({"isValidSQL": False, "summary": f"bad, and your key is {FAKE_KEY}"})]
    code = main(["check", *flags, sqlfile(tmp_path, "SELECT id FROM users")])
    cap = capsys.readouterr()
    assert code == 2
    assert FAKE_KEY not in cap.out and FAKE_KEY not in cap.err
    assert FAKE_KEY[:12] not in cap.out + cap.err  # not even a prefix
    assert "[REDACTED]" in cap.out + cap.err
    if "-vv" in flags and "--json" not in flags:
        assert "API key: found via GEMINI_API_KEY (from .env)" in cap.err
        assert "GEMINI_API_KEY" in cap.err and ".env (keys:" in cap.err


def test_api_base_shows_scheme_and_host_only(fake_litellm, tmp_path, capsys):
    main(["check", "-v", "--mode", "rules", "--api-base", "http://user:pw@localhost:11434/v1/path?token=abc",
          sqlfile(tmp_path, "SELECT id FROM users")])
    err = capsys.readouterr().err
    assert "api_base: http://localhost:11434" in err
    assert "user:pw" not in err and "token=abc" not in err


def test_verbose_shows_suggest_stage(fake_litellm, monkeypatch, tmp_path, capsys):
    monkeypatch.setenv("QUERYGATE_API_KEY", FAKE_KEY)
    fake_litellm.queue = [json.dumps({"isValidSQL": True, "summary": "ok", "warning": True,
                                      "warning_message": "Fan-out double counts amounts."}),
                          json.dumps({"suggestion": "If amount is per order, sum it from orders alone."})]
    sql = "SELECT SUM(o.amount) FROM orders o JOIN items i ON i.oid = o.id"
    main(["check", "--mode", "llm", "--suggest", "-vv", sqlfile(tmp_path, sql)])
    err = capsys.readouterr().err
    assert "suggested fixes: requested" in err
    assert "suggest: called fix suggester" in err and "suggestion: If amount is per order" in err
    assert FAKE_KEY not in err


def test_verbose_says_suggestions_off(fake_litellm, monkeypatch, tmp_path, capsys):
    monkeypatch.setenv("QUERYGATE_API_KEY", FAKE_KEY)
    main(["check", "--mode", "llm", "-v", sqlfile(tmp_path, "SELECT id FROM users")])
    assert "suggested fixes: off (default" in capsys.readouterr().err
