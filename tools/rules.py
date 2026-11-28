"""Deterministic Spark SQL checks that need no schema and no API call.

Runs between SQLGlot and the LLM. Each finding has a severity:

- "invalid": certain to fail in Spark (at analysis, or at runtime under ANSI;
  literal value errors also fail or silently return NULL with ANSI off).
  The pipeline returns this verdict without calling the LLM.
- "warning": valid SQL that may fail at runtime under ANSI, or silently
  produce NULL / wraparound with ANSI off, depending on the data.

Two views of the query are used:
- the SQLGlot AST (Spark dialect) for structural checks (window functions,
  GROUP BY), and
- the SQLGlot token stream for value checks, because the Spark dialect
  rewrites datetime format strings and maps CAST and TRY_CAST to the same
  node; tokens keep the text exactly as written.
"""
import calendar
import re
from dataclasses import asdict, dataclass

import sqlglot
from sqlglot import exp
from sqlglot.dialects.spark import Spark
from sqlglot.tokens import TokenType


@dataclass
class Finding:
    rule: str
    severity: str  # "invalid" | "warning"
    message: str
    token: str

    def to_dict(self):
        return asdict(self)


# ----------------------------------------------------------------- helpers

def _unescape_spark(s: str) -> str:
    """Spark string-literal escapes (spark.sql.parser.escapedStringLiterals=false)."""
    out, i = [], 0
    simple = {"'": "'", '"': '"', "\\": "\\", "n": "\n", "t": "\t", "r": "\r",
              "b": "\b", "0": "\0", "Z": "\x1a"}
    while i < len(s):
        c = s[i]
        if c == "\\" and i + 1 < len(s):
            n = s[i + 1]
            if n in simple:
                out.append(simple[n]); i += 2; continue
            if n in "%_":
                out.append("\\" + n); i += 2; continue
            if n == "u" and re.fullmatch(r"[0-9a-fA-F]{4}", s[i + 2:i + 6] or ""):
                out.append(chr(int(s[i + 2:i + 6], 16))); i += 6; continue
            out.append(n); i += 2; continue
        out.append(c); i += 1
    return "".join(out)


class _Call:
    def __init__(self, name, name_tok, args):
        self.name, self.name_tok, self.args = name, name_tok, args  # args: list[list[Token]]

    def string_arg(self, idx):
        """The value if argument idx consists only of string literals, else None.
        Spark concatenates adjacent literals: 'a' 'b' (and 'a''b') mean 'ab'."""
        if idx < len(self.args) and self.args[idx] \
                and all(t.token_type == TokenType.STRING for t in self.args[idx]):
            return "".join(_unescape_spark(t.text) for t in self.args[idx])
        return None

    def number_arg(self, idx):
        a = self.args[idx] if idx < len(self.args) else []
        if len(a) == 1 and a[0].token_type == TokenType.NUMBER:
            return a[0].text
        if len(a) == 2 and a[0].token_type == TokenType.DASH and a[1].token_type == TokenType.NUMBER:
            return "-" + a[1].text
        return None


def _match_paren(tokens, i, open_t=TokenType.L_PAREN, close_t=TokenType.R_PAREN):
    depth = 0
    for j in range(i, len(tokens)):
        if tokens[j].token_type == open_t:
            depth += 1
        elif tokens[j].token_type == close_t:
            depth -= 1
            if depth == 0:
                return j
    return None


def _split_args(toks):
    args, cur, depth = [], [], 0
    for t in toks:
        if t.token_type in (TokenType.L_PAREN, TokenType.L_BRACKET):
            depth += 1
        elif t.token_type in (TokenType.R_PAREN, TokenType.R_BRACKET):
            depth -= 1
        if t.token_type == TokenType.COMMA and depth == 0:
            args.append(cur); cur = []
        else:
            cur.append(t)
    if cur or args:
        args.append(cur)
    return args


def _calls(tokens):
    out = []
    for i, t in enumerate(tokens[:-1]):
        if tokens[i + 1].token_type != TokenType.L_PAREN:
            continue
        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", t.text or ""):
            continue
        j = _match_paren(tokens, i + 1)
        if j is None:
            continue
        out.append(_Call(t.text.upper(), t, _split_args(tokens[i + 2:j])))
    return out


def _cast_parts(call):
    """For CAST/TRY_CAST(expr AS type): (expr_tokens, type_name_upper) or None."""
    if len(call.args) != 1:
        return None
    toks = call.args[0]
    depth = 0
    for k, t in enumerate(toks):
        if t.token_type in (TokenType.L_PAREN, TokenType.L_BRACKET):
            depth += 1
        elif t.token_type in (TokenType.R_PAREN, TokenType.R_BRACKET):
            depth -= 1
        elif depth == 0 and t.token_type == TokenType.ALIAS and t.text.upper() == "AS":
            if k + 1 < len(toks):
                return toks[:k], toks[k + 1].text.upper()
    return None


def _is_literal(toks):
    if len(toks) == 1 and toks[0].token_type in (TokenType.STRING, TokenType.NUMBER,
                                                 TokenType.NULL, TokenType.TRUE, TokenType.FALSE):
        return True
    return len(toks) == 2 and toks[0].token_type == TokenType.DASH and toks[1].token_type == TokenType.NUMBER


def _text(toks):
    return " ".join(t.text if t.token_type != TokenType.STRING else f"'{t.text}'" for t in toks)


# ------------------------------------------------------------ value checks

INT_RANGES = {
    "TINYINT": (-128, 127), "BYTE": (-128, 127),
    "SMALLINT": (-32768, 32767), "SHORT": (-32768, 32767),
    "INT": (-2**31, 2**31 - 1), "INTEGER": (-2**31, 2**31 - 1),
    "BIGINT": (-2**63, 2**63 - 1), "LONG": (-2**63, 2**63 - 1),
}
NUMERIC_TYPES = set(INT_RANGES) | {"DOUBLE", "FLOAT", "REAL", "DECIMAL", "DEC", "NUMERIC"}
DATETIME_TYPES = {"DATE", "TIMESTAMP", "TIMESTAMP_NTZ", "TIMESTAMP_LTZ"}
_NUMERIC_STR = re.compile(r"^\s*[+-]?(\d+(\.\d*)?|\.\d+)([eE][+-]?\d+)?[dDfFlLsSyY]?\s*$")
_FLOAT_WORDS = {"nan", "infinity", "+infinity", "-infinity", "inf", "+inf", "-inf"}
_DATE_STR = re.compile(r"^\s*([+-]?\d{4,7})(?:-(\d{1,2})(?:-(\d{1,2}))?)?(?P<rest>[ T].*)?\s*$")
_TIME_STR = re.compile(r"^[ T]\s*(\d{1,2})(?::(\d{1,2})(?::(\d{1,2})(?:\.\d{1,9})?)?)?\s*"
                       r"(Z|UTC|GMT|[+-]\d{1,2}(:?\d{2})?|[A-Za-z]+/[A-Za-z_]+)?\s*$")


def _date_problem(s, with_time):
    """Return a reason string if Spark cannot convert s to DATE/TIMESTAMP, else None."""
    m = _DATE_STR.match(s)
    if not m:
        return "it is not in a date format Spark understands (yyyy-MM-dd)"
    y, mo, d = int(m.group(1)), m.group(2), m.group(3)
    if mo is not None and not 1 <= int(mo) <= 12:
        return f"month {int(mo)} does not exist"
    if d is not None:
        last = calendar.monthrange(y if 1 <= y <= 9999 else 2000, int(mo))[1]
        if not 1 <= int(d) <= last:
            return f"day {int(d)} does not exist in {calendar.month_name[int(mo)]} {y}"
    rest = m.group("rest")
    if rest and with_time:
        t = _TIME_STR.match(rest)
        if not t:
            return "the time part is not in a format Spark understands (HH:mm:ss)"
        hh, mm, ss = t.group(1), t.group(2), t.group(3)
        if int(hh) > 23 or (mm and int(mm) > 59) or (ss and int(ss) > 59):
            return "the time part is out of range"
    return None


# Spark 3+ datetime patterns (DateTimeFormatterHelper): allowed letters, and
# letters Spark rejects (week-based, unsupported, or unknown to Java).
_ALLOWED_DT = set("GyDMLdQqEFahKkHmsSVzOXxZ")
_WEEK_BASED = set("YWwuec")
_UNSUPPORTED = set("AnNp")


def _datetime_pattern_problem(p):
    i = 0
    while i < len(p):
        c = p[i]
        if c == "'":  # quoted literal text; '' is a literal quote
            j = i + 1
            while j < len(p):
                if p[j] == "'":
                    if j + 1 < len(p) and p[j + 1] == "'":
                        j += 2; continue
                    break
                j += 1
            i = j + 1
            continue
        if c in "{}#":
            return c, f"'{c}' is a reserved character in datetime patterns"
        if c.isascii() and c.isalpha() and c not in _ALLOWED_DT:
            if c in _WEEK_BASED:
                return c, f"'{c}' is a week-based pattern letter, which Spark does not support since 3.0"
            if c in _UNSUPPORTED:
                return c, f"'{c}' is a pattern letter Spark does not support"
            return c, f"'{c}' is not a valid datetime pattern letter"
        i += 1
    return None


_REGEX_FATAL = ("missing ), unterminated subpattern", "unbalanced parenthesis",
                "unterminated character set", "nothing to repeat",
                "bad escape (end of pattern)", "multiple repeat")


def _regex_problem(p):
    """Compile with Python re as an approximation of java.util.regex. Only
    errors that Java also raises are reported (Python rejects some valid Java
    syntax such as \\p{L}, so other errors are ignored)."""
    try:
        re.compile(p)
    except re.error as e:
        msg = str(e)
        for f in _REGEX_FATAL:
            if msg.startswith(f):
                plain = {
                    "missing ), unterminated subpattern": "a '(' group is never closed",
                    "unbalanced parenthesis": "there is a ')' without a matching '('",
                    "unterminated character set": "a '[' character class is never closed",
                    "nothing to repeat": "a quantifier (*, + or ?) has nothing before it to repeat",
                    "bad escape (end of pattern)": "it ends with a lone backslash",
                    "multiple repeat": "two quantifiers are stacked on the same item",
                }[f]
                return plain
    return None


REGEX_FUNCS = {"REGEXP_EXTRACT": 1, "REGEXP_EXTRACT_ALL": 1, "REGEXP_REPLACE": 1,
               "REGEXP_LIKE": 1, "REGEXP_COUNT": 1, "REGEXP_INSTR": 1, "REGEXP_SUBSTR": 1,
               "RLIKE": 1, "REGEXP": 1, "SPLIT": 1}
DATETIME_FMT_FUNCS = {"DATE_FORMAT": 1, "TO_DATE": 1, "TO_TIMESTAMP": 1, "TRY_TO_TIMESTAMP": 1,
                      "TO_TIMESTAMP_NTZ": 1, "TO_TIMESTAMP_LTZ": 1, "UNIX_TIMESTAMP": 1,
                      "TO_UNIX_TIMESTAMP": 1, "FROM_UNIXTIME": 1}
STRING_PARSE_FUNCS = {"TO_DATE", "TO_TIMESTAMP", "TO_TIMESTAMP_NTZ", "TO_TIMESTAMP_LTZ",
                      "UNIX_TIMESTAMP", "TO_UNIX_TIMESTAMP", "TO_NUMBER"}


def _token_checks(sql):
    tokens = Spark().tokenize(sql)
    calls = _calls(tokens)
    f = []

    # regex literals (functions and infix RLIKE / REGEXP)
    for c in calls:
        if c.name in REGEX_FUNCS:
            p = c.string_arg(REGEX_FUNCS[c.name])
            if p is not None and (why := _regex_problem(p)):
                f.append(Finding("bad_regex_literal", "invalid",
                                 f"The regular expression '{p}' in {c.name.lower()} is invalid: {why}. "
                                 "Spark fails when it compiles the pattern at runtime.", p))
    for i, t in enumerate(tokens[:-1]):
        if t.text.upper() in ("RLIKE", "REGEXP") and tokens[i + 1].token_type == TokenType.STRING:
            k, parts = i + 1, []
            while k < len(tokens) and tokens[k].token_type == TokenType.STRING:
                parts.append(_unescape_spark(tokens[k].text))
                k += 1
            p = "".join(parts)  # Spark concatenates adjacent string literals
            if why := _regex_problem(p):
                f.append(Finding("bad_regex_literal", "invalid",
                                 f"The regular expression '{p}' after {t.text.upper()} is invalid: {why}. "
                                 "Spark fails when it compiles the pattern at runtime.", p))

    for c in calls:
        # datetime pattern literals
        if c.name in DATETIME_FMT_FUNCS:
            p = c.string_arg(DATETIME_FMT_FUNCS[c.name])
            if p is not None and (prob := _datetime_pattern_problem(p)):
                letter, why = prob
                f.append(Finding("bad_datetime_pattern", "invalid",
                                 f"The datetime pattern '{p}' in {c.name.lower()} is invalid: {why}.", letter))
        # one-argument to_date / to_timestamp of a string literal
        if c.name in ("TO_DATE", "TO_TIMESTAMP") and len(c.args) == 1:
            s = c.string_arg(0)
            if s is not None and (why := _date_problem(s, c.name == "TO_TIMESTAMP")):
                f.append(Finding("bad_datetime_literal", "invalid",
                                 f"{c.name.lower()}('{s}') cannot be converted: {why}. "
                                 "Spark raises an error with ANSI on and returns NULL with it off.", s))
        # element_at with literal index 0
        if c.name == "ELEMENT_AT" and len(c.args) == 2 and c.number_arg(1) in ("0", "-0"):
            f.append(Finding("element_at_zero", "invalid",
                             "element_at(..., 0) is invalid: element_at counts from 1 (or from -1 at the end), "
                             "so index 0 always fails.", "0"))
        # CAST of literals
        if c.name in ("CAST", "TRY_CAST"):
            parts = _cast_parts(c)
            if not parts:
                continue
            expr, typ = parts
            safe = c.name == "TRY_CAST"
            if not safe and _is_literal(expr):
                lit = expr[-1]
                if typ in DATETIME_TYPES and lit.token_type == TokenType.STRING:
                    s = _unescape_spark(lit.text)
                    if why := _date_problem(s, typ != "DATE"):
                        f.append(Finding("bad_datetime_literal", "invalid",
                                         f"CAST('{s}' AS {typ}) cannot succeed: {why}. Spark raises an error "
                                         "with ANSI on and returns NULL with it off.", s))
                elif typ in NUMERIC_TYPES and lit.token_type == TokenType.STRING:
                    s = _unescape_spark(lit.text)
                    if not _NUMERIC_STR.match(s) and not (typ in ("DOUBLE", "FLOAT", "REAL")
                                                         and s.strip().lower() in _FLOAT_WORDS):
                        f.append(Finding("bad_numeric_literal", "invalid",
                                         f"CAST('{s}' AS {typ}) cannot succeed: '{s}' is not a number. Spark "
                                         "raises an error with ANSI on and returns NULL with it off.", s))
                    elif typ in INT_RANGES and re.fullmatch(r"\s*[+-]?\d+\s*", s):
                        lo, hi = INT_RANGES[typ]
                        if not lo <= int(s) <= hi:
                            f.append(Finding("numeric_cast_overflow", "invalid",
                                             f"CAST('{s.strip()}' AS {typ}) overflows: {typ} holds {lo} to {hi}.",
                                             s.strip()))
                elif typ in INT_RANGES and lit.token_type == TokenType.NUMBER:
                    txt = "".join(t.text for t in expr)
                    if re.fullmatch(r"-?\d+", txt):
                        lo, hi = INT_RANGES[typ]
                        if not lo <= int(txt) <= hi:
                            f.append(Finding("numeric_cast_overflow", "invalid",
                                             f"CAST({txt} AS {typ}) overflows: {typ} holds {lo} to {hi}. "
                                             "Spark raises an error with ANSI on and wraps around with it off.",
                                             txt))
            elif not safe and not _is_literal(expr):
                if typ in NUMERIC_TYPES | DATETIME_TYPES and not _numeric_expr(expr):
                    f.append(Finding("cast_may_fail", "warning",
                                     f"CAST({_text(expr)} AS {typ}) fails at runtime under ANSI (or returns NULL "
                                     f"with ANSI off) for any value that cannot be converted to {typ}. "
                                     f"Use try_cast({_text(expr)} AS {typ}) if bad values should become NULL.",
                                     _text(expr)))
                if typ in ("TINYINT", "BYTE", "SMALLINT", "SHORT", "INT", "INTEGER") \
                        and any(t.token_type in (TokenType.PLUS, TokenType.STAR, TokenType.DASH) for t in expr):
                    f.append(Finding("narrow_cast_overflow", "warning",
                                     f"The arithmetic inside CAST(... AS {typ}) can exceed the {typ} range, which "
                                     "fails under ANSI and wraps around with ANSI off. Cast to a wider type "
                                     "(BIGINT or DECIMAL) or use try_cast.", typ))
        # string parsing of non-literals
        # only with an explicit format (or to_number): a one-argument to_date /
        # to_timestamp is usually applied to a timestamp column and cannot fail
        if c.name in STRING_PARSE_FUNCS and c.args and not _is_literal(c.args[0]) \
                and (len(c.args) >= 2 or c.name == "TO_NUMBER"):
            alt = "try_to_timestamp" if c.name != "TO_NUMBER" else "try_to_number"
            f.append(Finding("parse_may_fail", "warning",
                             f"{c.name.lower()}({_text(c.args[0])}, ...) fails at runtime under ANSI (or returns "
                             "NULL with ANSI off) for any value that does not match the expected format. "
                             f"Use {alt} if non-matching values should become NULL.", _text(c.args[0])))
        # element_at / MOD by non-literals
        if c.name == "ELEMENT_AT" and len(c.args) == 2 and not _is_literal(c.args[1]):
            f.append(Finding("index_may_fail", "warning",
                             f"element_at(..., {_text(c.args[1])}) fails under ANSI (or returns NULL with ANSI "
                             "off) when the index is past the end of the array. Use try_element_at if an "
                             "out-of-range index should return NULL.", _text(c.args[1])))
        if c.name in ("MOD", "PMOD") and len(c.args) == 2:
            if c.number_arg(1) is not None and float(c.number_arg(1)) == 0:
                f.append(Finding("division_by_zero_literal", "invalid",
                                 f"{c.name.lower()}(..., 0) divides by zero. Spark raises an error with ANSI on "
                                 "and returns NULL with it off.", "0"))
            elif not _is_literal(c.args[1]) and not _guarded(c.args[1]):
                f.append(Finding("division_may_fail", "warning",
                                 f"{c.name.lower()}(..., {_text(c.args[1])}) fails under ANSI (or returns NULL with "
                                 "ANSI off) when the divisor is 0. Guard it with NULLIF(divisor, 0) or use "
                                 "try_mod.", _text(c.args[1])))

    # binary / % DIV operators
    for i, t in enumerate(tokens[:-1]):
        is_div = t.token_type in (TokenType.SLASH, TokenType.MOD) or t.text.upper() == "DIV" \
            or (t.token_type == TokenType.PERCENT)
        if not is_div or i == 0:
            continue
        nxt = tokens[i + 1]
        op = t.text
        if nxt.token_type == TokenType.NUMBER:
            try:
                zero = float(re.sub(r"[dDfFlLsSyYbB]+$", "", nxt.text)) == 0
            except ValueError:
                zero = False
            if zero:
                f.append(Finding("division_by_zero_literal", "invalid",
                                 f"'{op} {nxt.text}' divides by zero. Spark raises an error with ANSI on and "
                                 "returns NULL with it off.", f"{op} {nxt.text}"))
            continue
        divisor = _operand(tokens, i + 1)
        # COUNT(...) is 0 only for a global aggregate over no rows: too noisy to warn
        is_count = bool(divisor) and divisor[0].text.upper() == "COUNT"
        if divisor and not is_count and not _guarded(divisor) and not _is_literal(divisor):
            f.append(Finding("division_may_fail", "warning",
                             f"'{op} {_text(divisor)}' fails under ANSI (or returns NULL with ANSI off) when "
                             f"{_text(divisor)} is 0. Guard it with NULLIF({_text(divisor)}, 0) or use "
                             "try_divide.", _text(divisor)))

    # arr[expr] with a non-literal index
    for i, t in enumerate(tokens):
        if t.token_type == TokenType.L_BRACKET and i > 0 and tokens[i - 1].token_type in (
                TokenType.VAR, TokenType.R_PAREN, TokenType.R_BRACKET, TokenType.IDENTIFIER):
            j = _match_paren(tokens, i, TokenType.L_BRACKET, TokenType.R_BRACKET)
            inner = tokens[i + 1:j] if j else []
            if inner and not _is_literal(inner):
                f.append(Finding("index_may_fail", "warning",
                                 f"Indexing with [{_text(inner)}] fails under ANSI (or returns NULL with ANSI off) "
                                 "when the index is outside the array. Use try_element_at (1-based) if an "
                                 "out-of-range index should return NULL.", _text(inner)))

    # multiplication by a large constant
    for i, t in enumerate(tokens):
        if t.token_type == TokenType.STAR and 0 < i < len(tokens) - 1:
            for side in (tokens[i - 1], tokens[i + 1]):
                if side.token_type == TokenType.NUMBER and re.fullmatch(r"\d+", side.text) \
                        and int(side.text) >= 1_000_000:
                    f.append(Finding("multiply_may_overflow", "warning",
                                     f"Multiplying by {side.text} can overflow INT or BIGINT, which fails under "
                                     "ANSI and wraps around with ANSI off. Cast an operand to a wider type "
                                     "(e.g. DECIMAL) first.", side.text))
                    break
    return f


def _operand(tokens, i):
    """Tokens of the operand starting at i: a parenthesised group, a function
    call, or a (possibly dotted) identifier."""
    if i >= len(tokens):
        return None
    t = tokens[i]
    if t.token_type == TokenType.L_PAREN:
        j = _match_paren(tokens, i)
        return tokens[i:j + 1] if j else None
    if i + 1 < len(tokens) and tokens[i + 1].token_type == TokenType.L_PAREN:
        j = _match_paren(tokens, i + 1)
        return tokens[i:j + 1] if j else None
    out = [t]
    k = i + 1
    while k + 1 < len(tokens) and tokens[k].token_type == TokenType.DOT:
        out += tokens[k:k + 2]
        k += 2
    return out


def _guarded(toks):
    """True if the divisor is wrapped in NULLIF(...) (possibly in parentheses)."""
    names = [t.text.upper() for t in toks if t.token_type not in (TokenType.L_PAREN,)]
    return bool(names) and names[0] in ("NULLIF", "NULLIFZERO")


def _numeric_expr(toks):
    """Heuristic: expression is already numeric (arithmetic, numeric function,
    nested cast), so casting it to a number cannot hit a bad string."""
    first = toks[0].text.upper() if toks else ""
    if first in ("CAST", "TRY_CAST", "COUNT", "SUM", "AVG", "ROUND", "ABS", "LENGTH",
                 "FLOOR", "CEIL", "SIZE"):
        return True
    return any(t.token_type in (TokenType.PLUS, TokenType.STAR, TokenType.SLASH) for t in toks)


# ------------------------------------------------------- structural checks

def _own(node, root):
    """True if node belongs to root's SELECT scope (not inside a nested query)."""
    p = node.parent
    while p is not None and p is not root:
        if isinstance(p, (exp.Select, exp.Subquery)):
            return False
        p = p.parent
    return True


def _structural_checks(tree):
    f = []
    for sel in tree.find_all(exp.Select):
        # window function in WHERE / GROUP BY / HAVING
        for key, clause in (("where", "WHERE"), ("group", "GROUP BY"), ("having", "HAVING")):
            part = sel.args.get(key)
            if not part:
                continue
            for w in part.find_all(exp.Window):
                if _own(w, sel):
                    fn = w.this.sql(dialect="spark") if w.this else "window function"
                    f.append(Finding("window_in_clause", "invalid",
                                     f"{fn} OVER (...) is a window function used in the {clause} clause. Spark "
                                     f"computes window functions after WHERE, GROUP BY and HAVING, so they cannot "
                                     f"appear there.", fn.split("(")[0]))
                    break
        # aggregates mixed with bare columns and no GROUP BY
        if sel.args.get("group") is None:
            projections = sel.expressions
            if any(isinstance(p, exp.Star) for p in projections):
                continue
            aliases = {p.alias.lower() for p in projections if isinstance(p, exp.Alias)}
            has_agg, bare = False, []
            for p in projections:
                for a in p.find_all(exp.AggFunc):
                    if _own(a, sel) and not a.find_ancestor(exp.Window):
                        has_agg = True
                for col in p.find_all(exp.Column):
                    if not _own(col, sel) or col.find_ancestor(exp.AggFunc) or col.find_ancestor(exp.Window):
                        continue
                    if not col.table and col.name.lower() in aliases:
                        continue  # lateral alias reference
                    bare.append(col.sql(dialect="spark"))
            if has_agg and bare:
                f.append(Finding("aggregate_without_group_by", "invalid",
                                 f"The SELECT list mixes aggregate functions with {', '.join(bare)}, which is "
                                 "not aggregated, and the query has no GROUP BY. Spark needs every "
                                 "non-aggregated column to appear in GROUP BY.", bare[0]))
    return f


# ------------------------------------------------------- semantic lint (v0.4)
# Valid SQL that runs, but whose text makes a wrong answer certain or very
# likely. Reported as warnings: Spark does not reject these queries.

def _table_names(node):
    """Alias (or name) of a FROM/JOIN table expression, lower-cased."""
    if isinstance(node, exp.Table):
        return {(node.alias_or_name or "").lower()}
    if isinstance(node, exp.Subquery) and node.alias:
        return {node.alias.lower()}
    return set()


def _semantic_checks(sql, tree):
    f = []
    # x = NULL / x <> NULL / x != NULL (never true; <=> is the null-safe operator)
    for cmp in tree.find_all(exp.EQ, exp.NEQ):
        if isinstance(cmp.expression, exp.Null) or isinstance(cmp.this, exp.Null):
            op = "=" if isinstance(cmp, exp.EQ) else "<>"
            f.append(Finding("null_equality", "warning",
                             f"'{cmp.sql(dialect='spark')}' compares with NULL using {op}, which is never true, so "
                             f"the condition filters out every row. Use IS NULL / IS NOT NULL.", op + " NULL"))
    explicit_cross = bool(re.search(r"\bCROSS\s+JOIN\b", sql, re.I))
    for sel in tree.find_all(exp.Select):
        # LIMIT without ORDER BY in the same SELECT
        if sel.args.get("limit") is not None and sel.args.get("order") is None:
            f.append(Finding("limit_without_order", "warning",
                             "LIMIT without ORDER BY returns an arbitrary set of rows, not the top or first rows by "
                             "any column. Add ORDER BY if a ranking is intended.", "LIMIT"))
        joins = sel.args.get("joins") or []
        where = sel.args.get("where")
        for j in joins:
            right = _table_names(j.this)
            # comma join with no predicate linking the new table to the others
            if (j.args.get("kind") or "").upper() == "CROSS" and not j.args.get("on") and not j.args.get("using") \
                    and not explicit_cross and right:
                linked = False
                if where is not None:
                    for pred in where.find_all(exp.EQ, exp.NEQ, exp.GT, exp.GTE, exp.LT, exp.LTE):
                        tabs = {c.table.lower() for c in pred.find_all(exp.Column) if c.table}
                        if tabs & right and tabs - right:
                            linked = True
                            break
                if not linked:
                    name = next(iter(right))
                    f.append(Finding("comma_join_no_predicate", "warning",
                                     f"The comma join with '{name}' has no join condition, so every row is paired "
                                     "with every row of the other table (a cartesian product).", name))
            # LEFT JOIN whose right-side table is filtered in WHERE
            if (j.args.get("side") or "").upper() == "LEFT" and where is not None and right:
                for col in where.find_all(exp.Column):
                    if not col.table or col.table.lower() not in right:
                        continue
                    if col.find_ancestor(exp.Select) is not sel:
                        continue  # belongs to a nested query
                    parent = col.parent
                    if isinstance(parent, exp.Is) and isinstance(parent.expression, exp.Null) \
                            and not isinstance(parent.parent, exp.Not):
                        continue  # o.key IS NULL: deliberate anti-join
                    f.append(Finding("left_join_where_filter", "warning",
                                     f"The WHERE condition on {col.sql(dialect='spark')} removes the NULL rows that "
                                     f"the LEFT JOIN adds for unmatched rows, so the LEFT JOIN acts like an INNER "
                                     f"JOIN. Move the condition into the ON clause if unmatched rows should stay.",
                                     col.sql(dialect='spark')))
                    break
    # NOT IN (subquery): any NULL in the subquery makes the result empty
    for n in tree.find_all(exp.Not):
        inn = n.this
        if isinstance(inn, exp.In) and inn.args.get("query") is not None:
            sub = inn.args["query"]
            subsel = sub.this if isinstance(sub, exp.Subquery) else sub
            guarded = False
            sw = subsel.args.get("where") if isinstance(subsel, exp.Select) else None
            if sw is not None:
                for isn in sw.find_all(exp.Not):
                    if isinstance(isn.this, exp.Is) and isinstance(isn.this.expression, exp.Null):
                        guarded = True
            if not guarded:
                f.append(Finding("not_in_subquery", "warning",
                                 "NOT IN (subquery) returns no rows at all if the subquery returns any NULL. Use "
                                 "NOT EXISTS, or filter NULLs out inside the subquery.", "NOT IN"))
    return f


# ------------------------------------------------------------------ public

def check(sql, tree=None):
    """Return a list of Finding for one Spark SQL query (empty if nothing found).
    `tree` is an optional pre-parsed SQLGlot expression (Spark dialect)."""
    findings = []
    try:
        findings += _token_checks(sql)
    except Exception:
        pass  # rules are best-effort; never break the pipeline
    try:
        if tree is None:
            tree = sqlglot.parse_one(sql, read="spark")
        findings += _structural_checks(tree)
    except Exception:
        pass
    try:
        if tree is not None:
            findings += _semantic_checks(sql, tree)
    except Exception:
        pass
    # de-duplicate (same rule + token)
    seen, out = set(), []
    for x in findings:
        k = (x.rule, x.token)
        if k not in seen:
            seen.add(k)
            out.append(x)
    return out


def verdict(findings):
    """Summarize findings: ("invalid", messages) | ("warning", messages) | (None, [])."""
    inv = [x.message for x in findings if x.severity == "invalid"]
    if inv:
        return "invalid", inv
    warn = [x.message for x in findings if x.severity == "warning"]
    return ("warning", warn) if warn else (None, [])
