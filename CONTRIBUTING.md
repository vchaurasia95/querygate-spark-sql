# Contributing to QueryGate

Thanks for helping. Bug reports, wrong-verdict reports, new rules and docs fixes are all welcome.
By taking part you agree to follow the [Code of Conduct](CODE_OF_CONDUCT.md).

## Reporting problems

- **Bugs and crashes:** use the *Bug report* issue template. Include the SQL, the QueryGate version
  (`querygate --version`) and the Spark version you target.
- **Wrong verdicts:** if QueryGate flags a valid query or misses a broken one, use the
  *False positive / false negative* template.
- **Security issues:** do not open an issue. See [SECURITY.md](SECURITY.md).

Strip table names, literals and anything else sensitive from SQL before posting it.

## Development setup

```bash
git clone https://github.com/vchaurasia95/querygate-spark-sql
cd querygate-spark-sql
python -m venv .venv && source .venv/bin/activate
pip install -e ".[test,llm]"
python -m pytest
```

The tests never call a real LLM (`tests/conftest.py` installs a fake `litellm`), so no API key or network is
needed. `tests/test_langchain_example.py` also needs `pip install "langchain>=1.0,<2"`; it is skipped without it.
CI runs the suite on Python 3.10 to 3.13.

## Making a change

1. Open an issue first for anything larger than a small fix, so we can agree on the approach.
2. Branch from `master` and keep the pull request focused on one change.
3. Add or update tests. A new or changed rule in `src/querygate_spark/rules.py` needs both positive and
   negative cases in `tests/test_rules.py` (or `tests/test_semantic_rules.py`).
4. Keep the rules layer deterministic and offline. Anything that needs a network call belongs behind the
   LLM stage.
5. Update `README.md` for user-facing behaviour and add a line under *Unreleased* in `CHANGELOG.md`.
6. Make sure `python -m pytest` passes, then open the pull request and fill in the template.

## Releases

Releases are cut by the maintainer; see [RELEASING.md](RELEASING.md).
