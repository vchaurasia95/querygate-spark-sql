""".env support: parsing, precedence, opt-out, explicit file, missing default."""
import os

import pytest

from querygate_spark import dotenv, validate
from querygate_spark.cli import main
from querygate_spark.config import resolve


@pytest.fixture(autouse=True)
def _restore_environ():
    """load_dotenv writes into os.environ directly; put it back after each test."""
    saved = dict(os.environ)
    yield
    os.environ.clear()
    os.environ.update(saved)


def test_parse_edge_cases():
    text = "\n".join([
        "# full-line comment",
        "",
        "PLAIN=value",
        "export EXPORTED=yes",
        "SPACED = spaced value  ",
        "INLINE=abc # trailing comment",
        "HASH_NO_SPACE=abc#def",
        "SINGLE='a # not a comment \\n literal'",
        'DOUBLE="line1\\nline2 \\"quoted\\""',
        'DOUBLE_COMMENT="x" # comment after quotes',
        "EMPTY=",
        "EMPTY_QUOTED=''",
        "not a valid line",
        "1BAD=key starts with digit",
        'UNTERMINATED="oops',
        "DUP=first",
        "DUP=second",
    ])
    d = dotenv.parse(text)
    assert d["PLAIN"] == "value" and d["EXPORTED"] == "yes" and d["SPACED"] == "spaced value"
    assert d["INLINE"] == "abc" and d["HASH_NO_SPACE"] == "abc#def"
    assert d["SINGLE"] == "a # not a comment \\n literal"
    assert d["DOUBLE"] == 'line1\nline2 "quoted"' and d["DOUBLE_COMMENT"] == "x"
    assert d["EMPTY"] == "" and d["EMPTY_QUOTED"] == ""
    assert "1BAD" not in d and "UNTERMINATED" not in d and d["DUP"] == "second"
    assert len([k for k in d if k.startswith("not")]) == 0


def test_real_env_wins_over_dotenv(tmp_path):
    f = tmp_path / ".env"
    f.write_text("A=from_file\nB=from_file\n", encoding="utf-8")
    env = {"A": "real"}
    keys = dotenv.load_dotenv_once(str(f), env=env, force=True)
    assert env == {"A": "real", "B": "from_file"} and keys == ["B"]


def test_default_dotenv_in_cwd_and_kwargs_win(tmp_path, monkeypatch, fake_litellm):
    (tmp_path / ".env").write_text("QUERYGATE_MODEL=openai/from-dotenv\nQUERYGATE_TIMEOUT=7\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("QUERYGATE_DOTENV", "1")
    monkeypatch.delenv("QUERYGATE_MODEL", raising=False)
    monkeypatch.delenv("QUERYGATE_TIMEOUT", raising=False)
    s = resolve()
    assert s.model == "openai/from-dotenv" and s.timeout == 7.0
    assert resolve(model="anthropic/kwarg").model == "anthropic/kwarg"


def test_opt_out(tmp_path, monkeypatch):
    (tmp_path / ".env").write_text("QG_TEST_OPTOUT=1\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    for off in ("0", "false", "No", "off"):
        dotenv._reset_for_tests()
        monkeypatch.setenv("QUERYGATE_DOTENV", off)
        assert dotenv.load_dotenv_once() == []
    assert "QG_TEST_OPTOUT" not in os.environ


def test_missing_default_file_is_silent(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("QUERYGATE_DOTENV", "1")
    assert dotenv.load_dotenv_once() == []


def test_no_parent_directory_search(tmp_path, monkeypatch):
    (tmp_path / ".env").write_text("QG_TEST_PARENT=1\n", encoding="utf-8")
    sub = tmp_path / "child"
    sub.mkdir()
    monkeypatch.chdir(sub)
    monkeypatch.setenv("QUERYGATE_DOTENV", "1")
    assert dotenv.load_dotenv_once() == [] and "QG_TEST_PARENT" not in os.environ


def test_explicit_file_via_env_var(tmp_path, monkeypatch):
    f = tmp_path / "custom.env"
    f.write_text("QG_TEST_EXPLICIT=yes\n", encoding="utf-8")
    monkeypatch.setenv("QUERYGATE_DOTENV", "1")
    monkeypatch.setenv("QUERYGATE_ENV_FILE", str(f))
    monkeypatch.delenv("QG_TEST_EXPLICIT", raising=False)
    assert dotenv.load_dotenv_once() == ["QG_TEST_EXPLICIT"] and os.environ["QG_TEST_EXPLICIT"] == "yes"


def test_explicit_file_missing_is_an_error(tmp_path, monkeypatch):
    monkeypatch.setenv("QUERYGATE_DOTENV", "1")
    with pytest.raises(FileNotFoundError):
        dotenv.load_dotenv_once(str(tmp_path / "nope.env"))


def test_cli_env_file_missing_exits_3(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("QUERYGATE_DOTENV", "1")
    q = tmp_path / "q.sql"
    q.write_text("SELECT 1", encoding="utf-8")
    assert main(["check", "--mode", "rules", "--env-file", str(tmp_path / "missing.env"), str(q)]) == 3


def test_api_key_from_dotenv_enables_llm_in_auto(tmp_path, monkeypatch, fake_litellm):
    fake_litellm.keys_ok = False  # nothing from LiteLLM's own environment check
    (tmp_path / ".env").write_text('GEMINI_API_KEY="dotenv-test-key"\n', encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("QUERYGATE_DOTENV", "1")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    fake_litellm.queue = ['{"isValidSQL": true, "summary": "ok"}']
    r = validate("SELECT id FROM users")
    assert r.mode == "llm" and r.stage == "model_validator" and r.llm_called
    assert fake_litellm.calls[0]["api_key"] == "dotenv-test-key"
