# Spark SQL Syntax Validator (LLM-Powered)

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24633580.svg)](https://doi.org/10.5281/zenodo.24633580)

This project is a strict, schema-agnostic **Spark SQL grammar validator** powered by a Large Language Model (LLM). It validates Spark SQL queries for **syntactic correctness only** — without making any assumptions about schema, table names, column names, or data types.

---

## 📁 Project Structure

```
.
├── agent.py                          # Entry point for running the validation agent
├── requirements/
│   ├── error_interpreter.py         # PROMPT for Error Interpreter Agent
│   └── model_validator.py           # PROMPT for Model Validator Agent
├── tools/
│   └── syntax_validator.py          # Python library to parse SQL query using SQLGlot
├── custom_agent/                    # Directory for coordinator agent logic
├── .env                             # Environment configuration (e.g., API keys)
├── .gitignore
├── LICENSE
├── README.md
├── requirements.txt                 # Python dependencies
```

---

## 🚀 How It Works

1. SQL query is loaded into `session.state.sql_to_validate`
2. `syntax_validator.py` checks for Spark SQL grammar violations based on a strict LLM prompt
3. The LLM returns a JSON object indicating if the query is syntactically valid or not
4. If invalid, the summary field explains **only syntactic errors**

---

## ✅ What It Detects

- Clause misordering (e.g., SELECT after FROM)
- Use of `SELECT` aliases in `WHERE` clause
- Window functions used in `WHERE` (invalid)
- Unqualified or ambiguous column references in JOIN/WHERE
- Aggregate functions used without proper `GROUP BY`
- Reserved keyword misuse
- Dangling commas, incorrect parentheses, malformed expressions
- JOINs without `ON` or `USING`
- Invalid subqueries or nested SELECTs

---

## 🧪 Example

### Query:
```sql
SELECT t1.id, t2.name
FROM users t1
JOIN orders t2
ON id = t1.id
```

### Output:
```json
{
  "isValidSQL": false,
  "summary": "Ambiguous column reference: 'id' in ON clause could refer to multiple tables. Qualify it with a table alias."
}
```

---

## 🐍 Programmatic use

```python
# from the repo root (the folder name may contain hyphens, so load by path)
import validate
result = validate.validate("SELECT name FROM users WHERE")
# {'isValidSQL': False, 'summary': '...', 'stage': 'error_interpreter',
#  'latency_ms': {'parser': ..., 'llm': ..., 'total': ...}, 'raw_response': '...', ...}
```

Or from the command line: `python validate.py "SELECT ..."`. `agent.py` still exposes
`root_agent` for the ADK runner.

## 🧪 Tests and benchmark

- Unit tests (no API calls): `python -m pytest -c tests/pytest.ini tests`
- Benchmark against Spark 4.0.1 ground truth: see [`benchmark/README.md`](benchmark/README.md)
  and the latest report in [`benchmark/results/report.md`](benchmark/results/report.md).

---

## 🧠 Powered By

- LLM (e.g., OpenAI GPT-4, Claude, etc.)
- Spark SQL grammar rules embedded in the prompt
- Python-based orchestration

---

## 📖 Citation

If you use QueryGate or its benchmark, please cite it via the DOI above (see [CITATION.cff](CITATION.cff)).

---

## 📝 License

Apache License 2.0 (see [LICENSE](LICENSE)). Benchmark queries and results under `benchmark/` are licensed CC BY 4.0 (see [benchmark/LICENSE-DATA](benchmark/LICENSE-DATA)).

---

## 📬 Contact

Created by [Vishal Chaurasia](mailto:vchaurasia95@gmail.com)
