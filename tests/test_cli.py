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
