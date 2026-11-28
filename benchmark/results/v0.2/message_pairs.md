# Error message pairs: blind clarity rating

For each faulty query, two error messages explain the same problem. Rate how clearly each
one tells an end user (not a Spark expert) what is wrong: 1 = unclear, 5 = very clear.
Which side is Spark's own error and which is QueryGate's is randomized per row; the key is
in `message_pairs_key.json`. Do not open it until you have rated every row.

Messages longer than 1200 characters are cut, and the cut is marked.
Note: the formatting of Spark's errors can give away which side is which.

## Pair 01

Query:

    SELECT name, COUNT(*) FROM users

**Message A**

    [MISSING_GROUP_BY] The query does not include a GROUP BY clause. Add GROUP BY or turn it into the window functions using OVER clauses. SQLSTATE: 42803

**Message B**

    Query is syntactically valid Spark SQL.

Clarity A (1-5): ___   Clarity B (1-5): ___

---

## Pair 02

Query:

    SELECT t1.id, t2.name FROM users t1 JOIN orders t2 ON id = t1.id

**Message A**

    The column 'id' in the ON clause is unqualified and ambiguous between the joined tables.

**Message B**

    [AMBIGUOUS_REFERENCE] Reference `id` is ambiguous, could be: [`t1`.`id`, `t2`.`id`]. SQLSTATE: 42704

Clarity A (1-5): ___   Clarity B (1-5): ___

---

## Pair 03

Query:

    SELECT TRUE && FALSE

**Message A**

    The '&&' operator is an invalid expression or an unexpected token in the SQL query.

**Message B**

    [PARSE_SYNTAX_ERROR] Syntax error at or near '&'. SQLSTATE: 42601

Clarity A (1-5): ___   Clarity B (1-5): ___

---

## Pair 04

Query:

    SELECT ARRAY(1, 'two', 3) AS bad_nums

**Message A**

    Invalid ARRAY: element types are not consistent.

**Message B**

    [CAST_INVALID_INPUT] The value 'two' of the type "STRING" cannot be cast to "BIGINT" because it is malformed. Correct the value as per the syntax, or change its target type. Use `try_cast` to tolerate malformed input and return NULL instead. SQLSTATE: 22018

Clarity A (1-5): ___   Clarity B (1-5): ___

---

## Pair 05

Query:

    SELECT name FROM users WHERE name RLIKE '['

**Message A**

    Invalid regex pattern: unclosed character class.

**Message B**

    An error occurred while calling o242.collectToPython.
    : org.apache.spark.SparkException: Job aborted due to stage failure: Task 0 in stage 9.0 failed 1 times, most recent failure: Lost task 0.0 in stage 9.0 (TID 7) (localhost executor driver): java.util.regex.PatternSyntaxException: Unclosed character class near index 0
    [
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
    	at org.apache.spark.sql.execut
    [... cut, 9763 chars total]

Clarity A (1-5): ___   Clarity B (1-5): ___

---

## Pair 06

Query:

    SELECT to_timestamp('invalid timestamp')

**Message A**

    [CAST_INVALID_INPUT] The value 'invalid timestamp' of the type "STRING" cannot be cast to "TIMESTAMP" because it is malformed. Correct the value as per the syntax, or change its target type. Use `try_cast` to tolerate malformed input and return NULL instead. SQLSTATE: 22018

**Message B**

    String cannot be parsed as a valid timestamp.

Clarity A (1-5): ___   Clarity B (1-5): ___

---

## Pair 07

Query:

    SELECT CAST('abc' AS INT)

**Message A**

    Invalid cast; non-numeric string to INT causes a runtime cast error in ANSI mode.

**Message B**

    [CAST_INVALID_INPUT] The value 'abc' of the type "STRING" cannot be cast to "INT" because it is malformed. Correct the value as per the syntax, or change its target type. Use `try_cast` to tolerate malformed input and return NULL instead. SQLSTATE: 22018

Clarity A (1-5): ___   Clarity B (1-5): ___

---

## Pair 08

Query:

    SELECT 1 / 0

**Message A**

    Division by zero triggers an ANSI-mode runtime error.

**Message B**

    [DIVIDE_BY_ZERO] Division by zero. Use `try_divide` to tolerate divisor being 0 and return NULL instead. If necessary set "spark.sql.ansi.enabled" to "false" to bypass this error. SQLSTATE: 22012

Clarity A (1-5): ___   Clarity B (1-5): ___

---

## Pair 09

Query:

    SELECT CAST('2025-02-30' AS DATE)

**Message A**

    [CAST_INVALID_INPUT] The value '2025-02-30' of the type "STRING" cannot be cast to "DATE" because it is malformed. Correct the value as per the syntax, or change its target type. Use `try_cast` to tolerate malformed input and return NULL instead. SQLSTATE: 22018

**Message B**

    Invalid date literal: February 30 does not exist.

Clarity A (1-5): ___   Clarity B (1-5): ___

---

## Pair 10

Query:

    SELECT customer_id FROM orders JOIN customers

**Message A**

    The JOIN has no ON or USING condition, so it becomes a cross join, and the unqualified customer_id is ambiguous between the joined tables.

**Message B**

    [AMBIGUOUS_REFERENCE] Reference `customer_id` is ambiguous, could be: [`customers`.`customer_id`, `orders`.`customer_id`]. SQLSTATE: 42704

Clarity A (1-5): ___   Clarity B (1-5): ___

---

## Pair 11

Query:

    SELECT MAP('k1', 1, 'k2') AS bad_map

**Message A**

    [WRONG_NUM_ARGS.WITHOUT_SUGGESTION] The `map` requires 2n (n > 0) parameters but the actual number is 3. Please, refer to 'https://spark.apache.org/docs/latest/sql-ref-functions.html' for a fix. SQLSTATE: 42605

**Message B**

    Invalid MAP: odd number of arguments leaves a dangling key without value.

Clarity A (1-5): ___   Clarity B (1-5): ___

---

## Pair 12

Query:

    SELECT age*2 AS a2 FROM users WHERE a2 > 10

**Message A**

    The alias 'a2' defined in the SELECT clause cannot be used in the WHERE clause because WHERE is evaluated before SELECT.

**Message B**

    [UNRESOLVED_COLUMN.WITH_SUGGESTION] A column, variable, or function parameter with name `a2` cannot be resolved. Did you mean one of the following? [`age`, `id`, `name`, `user_id`]. SQLSTATE: 42703

Clarity A (1-5): ___   Clarity B (1-5): ___

---

## Pair 13

Query:

    SELECT CAST(200 AS TINYINT)

**Message A**

    [CAST_OVERFLOW] The value 200 of the type "INT" cannot be cast to "TINYINT" due to an overflow. Use `try_cast` to tolerate overflow and return NULL instead. SQLSTATE: 22003

**Message B**

    Overflow: 200 is outside the valid TINYINT range.

Clarity A (1-5): ___   Clarity B (1-5): ___

---

## Pair 14

Query:

    SELECT id FROM users WHERE ROW_NUMBER() OVER (ORDER BY id) = 1

**Message A**

    It is not allowed to use window functions inside WHERE clause.

**Message B**

    Query is syntactically valid Spark SQL.

Clarity A (1-5): ___   Clarity B (1-5): ___

---

## Pair 15

Query:

    SELECT customer_id FROM orders WHERE SUM(amount) > 10 GROUP BY customer_id

**Message A**

    Aggregate functions like SUM() are not allowed in the WHERE clause. They should be used in the HAVING clause after GROUP BY.

**Message B**

    [INVALID_WHERE_CONDITION] The WHERE condition "(sum(amount) > 10)" contains invalid expressions: sum(orders.amount).
    Rewrite the query to avoid window functions, aggregate functions, and generator functions in the WHERE clause. SQLSTATE: 42903

Clarity A (1-5): ___   Clarity B (1-5): ___

---

## Pair 16

Query:

    SELECT o.amount AS amt FROM orders o JOIN customers c ON amt > 0 AND o.customer_id = c.customer_id

**Message A**

    The alias 'amt' defined in the SELECT clause cannot be used in the ON clause. Aliases are not visible in the ON or WHERE clauses.

**Message B**

    [UNRESOLVED_COLUMN.WITH_SUGGESTION] A column, variable, or function parameter with name `amt` cannot be resolved. Did you mean one of the following? [`o`.`id`, `c`.`name`, `o`.`amount`, `o`.`order_id`, `o`.`customer_id`]. SQLSTATE: 42703

Clarity A (1-5): ___   Clarity B (1-5): ___

---

## Pair 17

Query:

    SELECT CASE WHEN age > 30 THEN 'old' ELSE 'young' FROM users

**Message A**

    The CASE expression is missing the required END keyword.

**Message B**

    [PARSE_SYNTAX_ERROR] Syntax error at or near 'age'. SQLSTATE: 42601

Clarity A (1-5): ___   Clarity B (1-5): ___

---

## Pair 18

Query:

    SELECT event_id, CAST(amount_str AS INT) AS amt FROM events

**Message A**

    [CAST_INVALID_INPUT] The value 'twelve' of the type "STRING" cannot be cast to "INT" because it is malformed. Correct the value as per the syntax, or change its target type. Use `try_cast` to tolerate malformed input and return NULL instead. SQLSTATE: 22018

**Message B**

    Query is syntactically valid Spark SQL.

Clarity A (1-5): ___   Clarity B (1-5): ___

---

## Pair 19

Query:

    SELECT date_format(created_at, 'yyyy-bb-dd') AS f FROM events

**Message A**

    Query is syntactically valid Spark SQL.

**Message B**

    Unknown pattern letter: b

Clarity A (1-5): ___   Clarity B (1-5): ___

---

## Pair 20

Query:

    SELECT order_id, amount / (id - 1) AS ratio FROM orders

**Message A**

    [DIVIDE_BY_ZERO] Division by zero. Use `try_divide` to tolerate divisor being 0 and return NULL instead. If necessary set "spark.sql.ansi.enabled" to "false" to bypass this error. SQLSTATE: 22012

**Message B**

    Query is syntactically valid Spark SQL.

Clarity A (1-5): ___   Clarity B (1-5): ___

---

## Pair 21

Query:

    SELECT name FROM users WHERE age > 30 WHERE id = 1

**Message A**

    A SQL query can only contain a single WHERE clause. The provided query has multiple WHERE clauses.

**Message B**

    [PARSE_SYNTAX_ERROR] Syntax error at or near 'WHERE'. SQLSTATE: 42601

Clarity A (1-5): ___   Clarity B (1-5): ___

---

## Pair 22

Query:

    SELECT element_at(split(tags, ','), 5) AS t FROM events

**Message A**

    [INVALID_ARRAY_INDEX_IN_ELEMENT_AT] The index 5 is out of bounds. The array has 2 elements. Use `try_element_at` to tolerate accessing element at invalid index and return NULL instead. SQLSTATE: 22003

**Message B**

    Query is syntactically valid Spark SQL.

Clarity A (1-5): ___   Clarity B (1-5): ___

---

## Pair 23

Query:

    SELECT id, age * 100000000 AS big FROM users

**Message A**

    [ARITHMETIC_OVERFLOW] integer overflow. Use 'try_multiply' to tolerate overflow and return NULL instead. If necessary set "spark.sql.ansi.enabled" to "false" to bypass this error. SQLSTATE: 22003

**Message B**

    Query is syntactically valid Spark SQL.

Clarity A (1-5): ___   Clarity B (1-5): ___

---

## Pair 24

Query:

    SELECT MAX(COUNT(*)) FROM orders

**Message A**

    [NESTED_AGGREGATE_FUNCTION] It is not allowed to use an aggregate function in the argument of another aggregate function. Please use the inner aggregate function in a sub-query. SQLSTATE: 42607

**Message B**

    Nesting aggregate functions like MAX(COUNT(*)) directly in the SELECT clause is not allowed without a GROUP BY clause or a subquery to provide intermediate results.

Clarity A (1-5): ___   Clarity B (1-5): ___

---

## Pair 25

Query:

    SELECT customer_id, amount, SUM(amount) FROM orders GROUP BY customer_id

**Message A**

    Column 'amount' in the SELECT list is not an aggregate expression and not present in the GROUP BY clause.

**Message B**

    [MISSING_AGGREGATION] The non-aggregating expression "amount" is based on columns which are not participating in the GROUP BY clause.
    Add the columns or the expression to the GROUP BY, aggregate the expression, or use "any_value(amount)" if you do not care which of the values within a group is returned. SQLSTATE: 42803

Clarity A (1-5): ___   Clarity B (1-5): ___

---

## Pair 26

Query:

    SELECT customer_id, SUM(amount) FROM orders ORDER BY customer_id GROUP BY customer_id

**Message A**

    [PARSE_SYNTAX_ERROR] Syntax error at or near 'GROUP'. SQLSTATE: 42601

**Message B**

    Incorrect clause order: GROUP BY must appear before ORDER BY.

Clarity A (1-5): ___   Clarity B (1-5): ___

---

## Pair 27

Query:

    SELECT regexp_extract(payload, '(order [0-9]+', 1) AS n FROM events

**Message A**

    [INVALID_PARAMETER_VALUE.PATTERN] The value of parameter(s) `regexp` in `regexp_extract` is invalid: '(order [0-9]+'. SQLSTATE: 22023

**Message B**

    The regex pattern in regexp_extract is invalid: unclosed parenthesis in '(order [0-9]+'.

Clarity A (1-5): ___   Clarity B (1-5): ___

---

## Pair 28

Query:

    SELECT round(age, 1, 2) FROM users

**Message A**

    [WRONG_NUM_ARGS.WITHOUT_SUGGESTION] The `round` requires [1, 2] parameters but the actual number is 3. Please, refer to 'https://spark.apache.org/docs/latest/sql-ref-functions.html' for a fix. SQLSTATE: 42605

**Message B**

    The round function expects 1 or 2 arguments, but 3 were provided.

Clarity A (1-5): ___   Clarity B (1-5): ___

---

## Pair 29

Query:

    SELECT to_date(ts_str, 'yyyy-MM-dd HH:mm') AS d FROM events

**Message A**

    [CANNOT_PARSE_TIMESTAMP] Text '2025-13-45 10:00' could not be parsed: Invalid value for MonthOfYear (valid values 1 - 12): 13. Use `try_to_timestamp` to tolerate invalid input string and return NULL instead. SQLSTATE: 22007

**Message B**

    Query is syntactically valid Spark SQL.

Clarity A (1-5): ___   Clarity B (1-5): ___

---

## Pair 30

Query:

    SELECT id, name, FROM users

**Message A**

    Trailing comma in the SELECT clause. Expected another column or expression after 'name,' but found FROM.

**Message B**

    [TRAILING_COMMA_IN_SELECT] Trailing comma detected in SELECT clause. Remove the trailing comma before the FROM clause. SQLSTATE: 42601

Clarity A (1-5): ___   Clarity B (1-5): ___

---

## Pair 31

Query:

    SELECT name FROM users WHERE (age > 30 AND id < 10

**Message A**

    A closing parenthesis is missing in the WHERE clause condition.

**Message B**

    [PARSE_SYNTAX_ERROR] Syntax error at or near end of input. SQLSTATE: 42601

Clarity A (1-5): ___   Clarity B (1-5): ___

---

## Pair 32

Query:

    SELECT id, name FROM users UNION ALL SELECT order_id FROM orders

**Message A**

    [NUM_COLUMNS_MISMATCH] UNION can only be performed on inputs with the same number of columns, but the first input has 2 columns and the second input has 1 columns. SQLSTATE: 42826

**Message B**

    The number of columns in the SELECT statements for UNION ALL must be the same. The first SELECT has 2 columns, while the second has 1.

Clarity A (1-5): ___   Clarity B (1-5): ___

---
