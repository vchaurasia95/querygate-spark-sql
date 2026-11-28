# Error message pairs (heldout2): blind clarity rating

Each faulty heldout2 query has two messages about it: Spark's native error and QueryGate v0.3's
message (its invalid summary, or its runtime warning). Rate how clearly each tells an end user
(not a Spark expert) what is wrong or what could go wrong: 1 = unclear, 5 = very clear.
Sides are randomized per pair; the key is in `message_pairs_key.json`. Do not open it until
every pair is rated.

Messages longer than 1200 characters are cut, and the cut is marked.
Spark's formatting may give away which side is which.

## Pair 01

Query:

    SELECT customer_id, COUNT(*) AS n FROM orders

**Message A**

    The SELECT list mixes aggregate functions with customer_id, which is not aggregated, and the query has no GROUP BY. Spark needs every non-aggregated column to appear in GROUP BY.

**Message B**

    [MISSING_GROUP_BY] The query does not include a GROUP BY clause. Add GROUP BY or turn it into the window functions using OVER clauses. SQLSTATE: 42803

Clarity A (1-5): ___   Clarity B (1-5): ___

---

## Pair 02

Query:

    SELECT o.amount AS amt FROM orders o WHERE amt IS NOT NULL

**Message A**

    [UNRESOLVED_COLUMN.WITH_SUGGESTION] A column, variable, or function parameter with name `amt` cannot be resolved. Did you mean one of the following? [`id`, `amount`, `order_id`, `customer_id`]. SQLSTATE: 42703

**Message B**

    The alias 'amt' defined in the SELECT list is not visible in the WHERE clause. Aliases can only be referenced in GROUP BY, HAVING, and ORDER BY clauses.

Clarity A (1-5): ___   Clarity B (1-5): ___

---

## Pair 03

Query:

    SELECT items[pos] AS picked FROM payments

**Message A**

    [INVALID_ARRAY_INDEX] The index 5 is out of bounds. The array has 1 elements. Use the SQL function `get()` to tolerate accessing element at invalid index and return NULL instead. SQLSTATE: 22003

**Message B**

    Indexing with [pos] fails under ANSI (or returns NULL with ANSI off) when the index is outside the array. Use try_element_at (1-based) if an out-of-range index should return NULL.

Clarity A (1-5): ___   Clarity B (1-5): ___

---

## Pair 04

Query:

    SELECT CAST(amount_str AS BIGINT) AS amt FROM payments

**Message A**

    CAST(amount_str AS BIGINT) fails at runtime under ANSI (or returns NULL with ANSI off) for any value that cannot be converted to BIGINT. Use try_cast(amount_str AS BIGINT) if bad values should become NULL.

**Message B**

    [CAST_INVALID_INPUT] The value 'abc' of the type "STRING" cannot be cast to "BIGINT" because it is malformed. Correct the value as per the syntax, or change its target type. Use `try_cast` to tolerate malformed input and return NULL instead. SQLSTATE: 22018

Clarity A (1-5): ___   Clarity B (1-5): ___

---

## Pair 05

Query:

    SELECT CAST(created_str AS DATE) AS d FROM payments

**Message A**

    CAST(created_str AS DATE) fails at runtime under ANSI (or returns NULL with ANSI off) for any value that cannot be converted to DATE. Use try_cast(created_str AS DATE) if bad values should become NULL.

**Message B**

    [CAST_INVALID_INPUT] The value '31/12/2025' of the type "STRING" cannot be cast to "DATE" because it is malformed. Correct the value as per the syntax, or change its target type. Use `try_cast` to tolerate malformed input and return NULL instead. SQLSTATE: 22018

Clarity A (1-5): ___   Clarity B (1-5): ___

---

## Pair 06

Query:

    CREATE TABLE t2 (id INT name STRING) USING parquet

**Message A**

    [PARSE_SYNTAX_ERROR] Syntax error at or near 'name'. SQLSTATE: 42601

**Message B**

    There is a missing comma between the column definitions 'id INT' and 'name STRING' in the CREATE TABLE statement.

Clarity A (1-5): ___   Clarity B (1-5): ___

---

## Pair 07

Query:

    SELECT date_format(created_ts, 'yyyy-ww') AS wk FROM payments

**Message A**

    The datetime pattern 'yyyy-ww' in date_format is invalid: 'w' is a week-based pattern letter, which Spark does not support since 3.0.

**Message B**

    [INCONSISTENT_BEHAVIOR_CROSS_VERSION.DATETIME_PATTERN_RECOGNITION] You may get a different result due to the upgrading to Spark >= 3.0:
    Fail to recognize 'yyyy-ww' pattern in the DateTimeFormatter.
    1) You can set "spark.sql.legacy.timeParserPolicy" to "LEGACY" to restore the behavior before Spark 3.0.
    2) You can form a valid datetime pattern with the guide from 'https://spark.apache.org/docs/latest/sql-ref-datetime-pattern.html'. SQLSTATE: 42K0B

Clarity A (1-5): ___   Clarity B (1-5): ___

---

## Pair 08

Query:

    SELECT pay_id, total / divisor AS per_unit FROM payments

**Message A**

    [DIVIDE_BY_ZERO] Division by zero. Use `try_divide` to tolerate divisor being 0 and return NULL instead. If necessary set "spark.sql.ansi.enabled" to "false" to bypass this error. SQLSTATE: 22012

**Message B**

    '/ divisor' fails under ANSI (or returns NULL with ANSI off) when divisor is 0. Guard it with NULLIF(divisor, 0) or use try_divide.

Clarity A (1-5): ___   Clarity B (1-5): ___

---

## Pair 09

Query:

    SELECT element_at(items, 0) AS first_item FROM payments

**Message A**

    [INVALID_INDEX_OF_ZERO] The index 0 is invalid. An index shall be either < 0 or > 0 (the first element has index 1). SQLSTATE: 22003

**Message B**

    element_at(..., 0) is invalid: element_at counts from 1 (or from -1 at the end), so index 0 always fails.

Clarity A (1-5): ___   Clarity B (1-5): ___

---

## Pair 10

Query:

    SELECT id, name FROM WHERE age > 3

**Message A**

    [UNRESOLVED_COLUMN.WITHOUT_SUGGESTION] A column, variable, or function parameter with name `age` cannot be resolved.  SQLSTATE: 42703

**Message B**

    A table name is missing after the FROM keyword. The query encountered the WHERE keyword where a table name was expected.

Clarity A (1-5): ___   Clarity B (1-5): ___

---

## Pair 11

Query:

    SELECT customer_id, SUM(amount) FROM orders GROUP BY customer_id HAVING amount > 1

**Message A**

    The HAVING clause condition 'amount > 1' refers to a non-aggregated column 'amount' that is not present in the GROUP BY clause. HAVING conditions must use aggregate functions or columns from the GROUP BY clause.

**Message B**

    [UNRESOLVED_COLUMN.WITH_SUGGESTION] A column, variable, or function parameter with name `amount` cannot be resolved. Did you mean one of the following? [`sum(amount)`, `orders`.`customer_id`]. SQLSTATE: 42703

Clarity A (1-5): ___   Clarity B (1-5): ___

---

## Pair 12

Query:

    SELECT id FROM users WHERE id IN (1, 2

**Message A**

    The IN clause is missing a closing parenthesis after the list of values.

**Message B**

    [PARSE_SYNTAX_ERROR] Syntax error at or near 'IN'. SQLSTATE: 42601

Clarity A (1-5): ___   Clarity B (1-5): ___

---

## Pair 13

Query:

    SELECT qty + 1 AS next_qty FROM payments

**Message A**

    [ARITHMETIC_OVERFLOW] integer overflow. Use 'try_add' to tolerate overflow and return NULL instead. If necessary set "spark.sql.ansi.enabled" to "false" to bypass this error. SQLSTATE: 22003

**Message B**

    Query is syntactically valid Spark SQL.

Clarity A (1-5): ___   Clarity B (1-5): ___

---

## Pair 14

Query:

    SELECT name FROM users u JOIN customers c ON u.user_id = c.customer_id

**Message A**

    Query is syntactically valid Spark SQL.

**Message B**

    [AMBIGUOUS_REFERENCE] Reference `name` is ambiguous, could be: [`c`.`name`, `u`.`name`]. SQLSTATE: 42704

Clarity A (1-5): ___   Clarity B (1-5): ___

---

## Pair 15

Query:

    SELECT qty % divisor AS rem FROM payments

**Message A**

    '% divisor' fails under ANSI (or returns NULL with ANSI off) when divisor is 0. Guard it with NULLIF(divisor, 0) or use try_divide.

**Message B**

    [DIVIDE_BY_ZERO] Division by zero. Use `try_divide` to tolerate divisor being 0 and return NULL instead. If necessary set "spark.sql.ansi.enabled" to "false" to bypass this error. SQLSTATE: 22012

Clarity A (1-5): ___   Clarity B (1-5): ___

---

## Pair 16

Query:

    SELECT id FROM users ORDER BY

**Message A**

    [PARSE_SYNTAX_ERROR] Syntax error at or near 'ORDER'. SQLSTATE: 42601

**Message B**

    The ORDER BY clause is incomplete because it is missing the expressions (like column names) that specify how the results should be ordered.

Clarity A (1-5): ___   Clarity B (1-5): ___

---

## Pair 17

Query:

    SELECT regexp_replace(note, '*abc', 'x') AS cleaned FROM payments

**Message A**

    [INVALID_PARAMETER_VALUE.PATTERN] The value of parameter(s) `regexp` in `regexp_replace` is invalid: '*abc'. SQLSTATE: 22023

**Message B**

    The regular expression '*abc' in regexp_replace is invalid: a quantifier (*, + or ?) has nothing before it to repeat. Spark fails when it compiles the pattern at runtime.

Clarity A (1-5): ___   Clarity B (1-5): ___

---

## Pair 18

Query:

    SELECT pay_id FROM payments WHERE note RLIKE 'ab[c'

**Message A**

    The regular expression 'ab[c' after RLIKE is invalid: a '[' character class is never closed. Spark fails when it compiles the pattern at runtime.

**Message B**

    An error occurred while calling o1752.collectToPython.
    : org.apache.spark.SparkException: Job aborted due to stage failure: Task 0 in stage 164.0 failed 1 times, most recent failure: Lost task 0.0 in stage 164.0 (TID 132) (localhost executor driver): java.util.regex.PatternSyntaxException: Unclosed character class near index 3
    ab[c
       ^
    	at java.base/java.util.regex.Pattern.error(Pattern.java:2045)
    	at java.base/java.util.regex.Pattern.clazz(Pattern.java:2709)
    	at java.base/java.util.regex.Pattern.sequence(Pattern.java:2156)
    	at java.base/java.util.regex.Pattern.expr(Pattern.java:2086)
    	at java.base/java.util.regex.Pattern.compile(Pattern.java:1798)
    	at java.base/java.util.regex.Pattern.<init>(Pattern.java:1445)
    	at java.base/java.util.regex.Pattern.compile(Pattern.java:1110)
    	at org.apache.spark.sql.catalyst.expressions.GeneratedClass$GeneratedIteratorForCodegenStage1.init(Unknown Source)
    	at org.apache.spark.sql.execution.WholeStageCodegenEvaluatorFactory$WholeStageCodegenPartitionEvaluator.eval(WholeStageCodegenEvaluatorFactory.scala:47)
    	at org.apache.spark.sql.execution.WholeStageCodegenExec.$anonfun$doExecute$4(WholeStageCodegenExec.scala:772)
    	at org.apache.spa
    [... cut, 9671 chars total]

Clarity A (1-5): ___   Clarity B (1-5): ___

---

## Pair 19

Query:

    SELECT to_date(created_str, 'yyyy-MM-dd') AS d FROM payments

**Message A**

    [CANNOT_PARSE_TIMESTAMP] Text '31/12/2025' could not be parsed at index 0. Use `try_to_timestamp` to tolerate invalid input string and return NULL instead. SQLSTATE: 22007

**Message B**

    to_date(created_str, ...) fails at runtime under ANSI (or returns NULL with ANSI off) for any value that does not match the expected format. Use try_to_timestamp if non-matching values should become NULL.

Clarity A (1-5): ___   Clarity B (1-5): ___

---

## Pair 20

Query:

    SELECT unix_timestamp(created_str, 'dd/MM/yyyy N') AS u FROM payments

**Message A**

    [INVALID_DATETIME_PATTERN.ILLEGAL_CHARACTER] Unrecognized datetime pattern: dd/MM/yyyy N. Illegal pattern character found in datetime pattern: N. Please provide legal character. SQLSTATE: 22007

**Message B**

    The datetime pattern 'dd/MM/yyyy N' in unix_timestamp is invalid: 'N' is a pattern letter Spark does not support.

Clarity A (1-5): ___   Clarity B (1-5): ___

---

## Pair 21

Query:

    SELECT x.id FROM users u

**Message A**

    [UNRESOLVED_COLUMN.WITH_SUGGESTION] A column, variable, or function parameter with name `x`.`id` cannot be resolved. Did you mean one of the following? [`u`.`id`, `u`.`age`, `u`.`name`, `u`.`user_id`]. SQLSTATE: 42703

**Message B**

    The alias 'x' used in the SELECT clause is not defined in the FROM clause.

Clarity A (1-5): ___   Clarity B (1-5): ___

---

## Pair 22

Query:

    SELECT u.id FROM users u JOIN orders o USING (order_id)

**Message A**

    [UNRESOLVED_USING_COLUMN_FOR_JOIN] USING column `order_id` cannot be resolved on the left side of the join. The left-side columns: [`age`, `id`, `name`, `user_id`]. SQLSTATE: 42703

**Message B**

    Query is syntactically valid Spark SQL.

Clarity A (1-5): ___   Clarity B (1-5): ___

---

## Pair 23

Query:

    SELECT customer_id FROM orders GROUP BY ROW_NUMBER() OVER (ORDER BY customer_id)

**Message A**

    [MISSING_AGGREGATION] The non-aggregating expression "customer_id" is based on columns which are not participating in the GROUP BY clause.
    Add the columns or the expression to the GROUP BY, aggregate the expression, or use "any_value(customer_id)" if you do not care which of the values within a group is returned. SQLSTATE: 42803

**Message B**

    ROW_NUMBER() OVER (...) is a window function used in the GROUP BY clause. Spark computes window functions after WHERE, GROUP BY and HAVING, so they cannot appear there.

Clarity A (1-5): ___   Clarity B (1-5): ___

---

## Pair 24

Query:

    SELECT id FROM users GROUP BY id HAVING RANK() OVER (ORDER BY id) = 1

**Message A**

    It is not allowed to use window functions inside HAVING clause.

**Message B**

    RANK() OVER (...) is a window function used in the HAVING clause. Spark computes window functions after WHERE, GROUP BY and HAVING, so they cannot appear there.

Clarity A (1-5): ___   Clarity B (1-5): ___

---
