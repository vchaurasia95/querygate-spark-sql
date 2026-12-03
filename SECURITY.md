# Security policy

## Supported versions

Security fixes go into the latest release on PyPI (`querygate-spark`). Please upgrade before reporting.

## Reporting a vulnerability

Please **do not open a public issue** for a security problem. Report it privately through GitHub's
private vulnerability reporting instead:

1. Go to the [Security tab](https://github.com/vchaurasia95/querygate-spark-sql/security) of this repository.
2. Click **Report a vulnerability** and fill in the form.

Include the QueryGate version (`querygate --version`), how you ran it (CLI, Python API, pre-commit, LangChain
example), and the smallest steps that reproduce the problem. Leave out real credentials, API keys and
production SQL.

You should get a first reply within 7 days. Once a fix is released, the advisory is published and you are
credited unless you ask not to be.

## Scope

Things that are in scope include:

- API keys or other secrets from the environment or a `.env` file leaking into output, logs or LLM prompts.
- SQL text reaching an LLM provider when the user ran in `--mode rules` or otherwise did not ask for it.
- Gaps in the redaction applied before SQL is sent to an LLM.
- Code execution or file access triggered by crafted SQL, config or `.env` input.

A query that QueryGate wrongly passes or flags is a correctness bug, not a vulnerability. Please file it with the
"False positive / false negative" issue template.
