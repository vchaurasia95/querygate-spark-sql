import sqlglot
from sqlglot.errors import ParseError


def validate_sql_syntax(sql: str) -> dict:
    """
    Validate the syntax of a SQL query using SQLGlot (Spark dialect).

    Parameters:
        sql (str): The SQL query string to validate.

    Returns:
        dict: {
            "valid": True | False | None,
            "message": str,
        }
        valid is True when SQLGlot parses the query, False when SQLGlot raises a
        ParseError, and None when SQLGlot crashes with any other exception
        (e.g. IndexError on MAP with an odd argument count). None means the
        parser could not decide; callers should fall back to the model validator.
    """
    try:
        sqlglot.parse_one(sql, read="spark")
        return {"valid": True, "message": "SQL syntax is valid."}
    except ParseError as e:
        return {"valid": False, "message": f"Syntax error: {e}"}
    except Exception as e:  # SQLGlot internal crash: undecided, not a verdict
        return {
            "valid": None,
            "message": f"Parser could not decide ({type(e).__name__}: {e})",
        }
