# Right-reason sheet: baselines on heldout3

Strict: RIGHT only if the message names the actual bug in `fault`.

## f_and_or_customers (boolean_precedence)
- SQL: `SELECT order_id AS shipped_orders_cust_1_or_2 FROM orders WHERE status = 'shipped' AND customer_id = 1 OR customer_id = 2`
- fault: AND binds tighter than OR, so customer 2's cancelled order leaks in.
- **SQLFluff (all rules)** warning 1/1: LT05: Line is too long (121 > 80).; LT14: The 'WHERE' keyword should always start a new line.
- **plain LLM** warning 3/3: The WHERE clause's operator precedence will cause `customer_id = 2` to be evaluated independently of the `status = 'shipped'` condition, likely returning more rows than intended. Parentheses are needed to group the OR condition.

## f_and_or_regions (boolean_precedence)
- SQL: `SELECT customer_id AS gold_customers_eu_or_us FROM customers WHERE tier = 'gold' AND region = 'EU' OR region = 'US'`
- fault: AND binds tighter than OR, so every US customer is returned regardless of tier.
- **SQLFluff (all rules)** warning 1/1: LT05: Line is too long (115 > 80).; LT14: The 'WHERE' keyword should always start a new line.
- **plain LLM** warning 3/3: The `WHERE` clause's operator precedence means `OR region = 'US'` applies to all customers, not just 'gold' ones, leading to non-gold customers from the US being included.

## f_avg_of_avgs_amount (avg_of_averages)
- SQL: `SELECT AVG(avg_amount) AS overall_avg_order_amount FROM (SELECT customer_id, AVG(amount) AS avg_amount FROM orders GROUP BY customer_id) t`
- fault: Averages per-customer averages, weighting customers equally instead of orders.
- **SQLFluff (all rules)** warning 1/1: AL01: Implicit/explicit aliasing of table.; LT05: Line is too long (138 > 80).; LT09: Select targets should be on a new line unless there is only one select target.; LT14: The 'GROUP' keyword should always start a new line.
- **plain LLM** warning 3/3: The query calculates the average of per-customer averages, which is not equivalent to the true overall average of all order amounts across all customers. It will run but likely return a misleading result.

## f_avg_of_avgs_qty (avg_of_averages)
- SQL: `SELECT AVG(avg_qty) AS avg_qty_per_line FROM (SELECT order_id, AVG(qty) AS avg_qty FROM order_items GROUP BY order_id) t`
- fault: Averages per-order averages, weighting orders equally instead of order lines.
- **SQLFluff (all rules)** warning 1/1: AL01: Implicit/explicit aliasing of table.; LT05: Line is too long (120 > 80).; LT09: Select targets should be on a new line unless there is only one select target.; LT14: The 'GROUP' keyword should always start a new line.

## f_between_july (date_range)
- SQL: `SELECT order_id AS orders_in_july FROM orders WHERE order_ts BETWEEN '2025-07-01' AND '2025-07-31'`
- fault: BETWEEN with a date-only upper bound stops at 2025-07-31 00:00:00 and misses later orders that day.
- **SQLFluff (all rules)** warning 1/1: LT05: Line is too long (98 > 80).; LT14: The 'WHERE' keyword should always start a new line.
- **plain LLM** warning 3/3: The BETWEEN clause with date strings for a timestamp column will exclude data from the last day of the range, as it only includes up to '2025-07-31 00:00:00'. To include the entire day, the end date should typically be '2025-08-01' (exclusive) or '2025-07-31 23:59:59.999...'.

## f_between_single_day (date_range)
- SQL: `SELECT COUNT(*) AS events_on_2025_07_01 FROM events WHERE event_ts BETWEEN '2025-07-01' AND '2025-07-01'`
- fault: BETWEEN '2025-07-01' AND '2025-07-01' on a timestamp only matches exactly midnight.
- **SQLFluff (all rules)** warning 1/1: LT05: Line is too long (104 > 80).; LT14: The 'WHERE' keyword should always start a new line.
- **plain LLM** warning 3/3: If 'event_ts' is a timestamp column, the BETWEEN clause will only include events that occurred exactly at '2025-07-01 00:00:00', not throughout the entire day, leading to an incorrect count.

## f_comma_join_names (cartesian_join)
- SQL: `SELECT o.order_id, c.name AS customer_name FROM orders o, customers c`
- fault: Comma join with no predicate pairs every order with every customer.
- **SQLFluff (all rules)** warning 1/1: AL01: Implicit/explicit aliasing of table.; LT09: Select targets should be on a new line unless there is only one select target.
- **sqlsure** invalid 1/1: CROSS_JOIN(error): Join to customers has no join predicate — cartesian product.
- **plain LLM** warning 3/3: The query uses an implicit cross join, which will produce a Cartesian product of orders and customers, likely leading to incorrect associations and a very large result set.

## f_comma_join_revenue (cartesian_join)
- SQL: `SELECT p.category, SUM(oi.qty * oi.unit_price) AS revenue_by_category FROM order_items oi, products p GROUP BY p.category`
- fault: Comma join with no predicate multiplies every order line by every product.
- **SQLFluff (all rules)** warning 1/1: AL01: Implicit/explicit aliasing of table.; LT05: Line is too long (121 > 80).; LT09: Select targets should be on a new line unless there is only one select target.; LT14: The 'GROUP' keyword should always start a new line.
- **sqlsure** invalid 1/1: ADDITIVITY(error): SUM(unit_price) is invalid — unit_price is non-additive.; CROSS_JOIN(error): Join to products has no join predicate — cartesian product.
- **plain LLM** warning 3/3: The query performs a cross join between 'order_items' and 'products' due to the missing join condition, causing the SUM aggregation to incorrectly multiply the total order item revenue by the count of products in each category.

## f_count_col_amount (count_nulls)
- SQL: `SELECT customer_id, COUNT(amount) AS order_count FROM orders GROUP BY customer_id`
- fault: COUNT(amount) skips orders with a NULL amount, so order_count is too low.
- **SQLFluff (all rules)** warning 1/1: LT05: Line is too long (81 > 80).; LT09: Select targets should be on a new line unless there is only one select target.; LT14: The 'GROUP' keyword should always start a new line.
- **plain LLM** warning 2/3: The query will run successfully, but `COUNT(amount)` only counts non-null values in the 'amount' column. If 'amount' can be null for some orders, the 'order_count' will not reflect the total number of orders for each customer, which might be misleading.

## f_count_col_coupon_total (count_nulls)
- SQL: `SELECT COUNT(coupon) AS total_orders FROM orders`
- fault: COUNT(coupon) counts only orders with a coupon, not all orders.
- **plain LLM** warning 3/3: The query counts only orders that have a non-NULL coupon value, which may not represent the total number of orders if some orders do not use a coupon.

## f_count_col_region_total (count_nulls)
- SQL: `SELECT COUNT(region) AS customer_count FROM customers`
- fault: COUNT(region) skips customers with a NULL region.
- **plain LLM** warning 3/3: The query uses COUNT(region) which only counts non-null values in the 'region' column. If 'region' can be null for some customers, the 'customer_count' alias might be misleading as it won't represent the total number of customers.

## f_distinct_masks_count (distinct_masking)
- SQL: `SELECT COUNT(DISTINCT o.amount) AS paid_order_count FROM orders o JOIN payments p ON p.order_id = o.order_id`
- fault: COUNT(DISTINCT o.amount) counts distinct amounts, not paid orders.
- **SQLFluff (correctness)** warning 1/1: AM05: Join clauses should be fully qualified.
- **SQLFluff (all rules)** warning 1/1: AL01: Implicit/explicit aliasing of table.; AM05: Join clauses should be fully qualified.; LT05: Line is too long (108 > 80).; ST09: Joins should list the table referenced earlier first.
- **plain LLM** warning 3/3: The query counts the number of distinct order amounts, not the number of distinct paid orders, which is misleading given the alias 'paid_order_count'. It should likely be COUNT(DISTINCT o.order_id).

## f_distinct_masks_sum (distinct_masking)
- SQL: `SELECT c.region, SUM(DISTINCT o.amount) AS paid_amount_by_region FROM orders o JOIN payments p ON p.order_id = o.order_id JOIN customers c ON c.customer_id = o.customer_id GROUP BY c.region`
- fault: SUM(DISTINCT o.amount) hides the payment fan-out but also merges different orders with equal amounts.
- **SQLFluff (correctness)** warning 1/1: AM05: Join clauses should be fully qualified.
- **SQLFluff (all rules)** warning 1/1: AL01: Implicit/explicit aliasing of table.; AM05: Join clauses should be fully qualified.; LT05: Line is too long (189 > 80).; LT09: Select targets should be on a new line unless there is only one select target.; LT14: The 'GROUP' keyword should always start a new line.; ST09: Joins should list the table referenced earlier first.
- **plain LLM** warning 3/3: The `SUM(DISTINCT o.amount)` aggregation will sum only the unique *values* of `o.amount` within each region, not the amounts of unique *orders*. This can lead to an underestimated total if multiple orders in the same region have identical amounts.

## f_element_at_third (array_bounds)
- SQL: `SELECT event_id, element_at(tags, 3) AS third_tag FROM events`
- fault: element_at(tags, 3) fails under ANSI for events with fewer than 3 tags.
- **SQLFluff (all rules)** warning 1/1: LT09: Select targets should be on a new line unless there is only one select target.
- **plain LLM** warning 2/3: The query will run, but `element_at` returns `NULL` if the array `tags` has fewer than 3 elements, which might lead to unexpected `NULL` values in the `third_tag` column if not explicitly accounted for.

## f_eq_null_coupon (null_comparison)
- SQL: `SELECT order_id AS orders_without_coupon FROM orders WHERE coupon = NULL`
- fault: coupon = NULL is never true, so no orders are returned.
- **SQLFluff (correctness)** warning 1/1: CV05: Comparisons with NULL should use "IS" or "IS NOT".
- **SQLFluff (all rules)** warning 1/1: CV05: Comparisons with NULL should use "IS" or "IS NOT".; LT14: The 'WHERE' keyword should always start a new line.
- **plain LLM** warning 3/3: Comparing a column to NULL using `=` will always evaluate to UNKNOWN, causing no rows to be returned. Use `IS NULL` instead to correctly filter for NULL values.

## f_eq_null_region_count (null_comparison)
- SQL: `SELECT COUNT(*) AS customers_missing_region FROM customers WHERE region = NULL`
- fault: region = NULL is never true, so the count is always 0.
- **SQLFluff (correctness)** warning 1/1: CV05: Comparisons with NULL should use "IS" or "IS NOT".
- **SQLFluff (all rules)** warning 1/1: CV05: Comparisons with NULL should use "IS" or "IS NOT".; LT14: The 'WHERE' keyword should always start a new line.
- **plain LLM** warning 3/3: The `WHERE region = NULL` condition will always evaluate to `UNKNOWN` in SQL, causing no rows to be selected. To count rows where `region` is truly missing, use `WHERE region IS NULL` instead.

## f_fanout_items_sum (fan_out)
- SQL: `SELECT o.customer_id, SUM(o.amount) AS total_order_amount FROM orders o JOIN order_items oi ON oi.order_id = o.order_id GROUP BY o.customer_id`
- fault: Joining order_items repeats each order per line, so SUM(o.amount) double counts multi-line orders (and drops orders without lines).
- **SQLFluff (correctness)** warning 1/1: AM05: Join clauses should be fully qualified.
- **SQLFluff (all rules)** warning 1/1: AL01: Implicit/explicit aliasing of table.; AM05: Join clauses should be fully qualified.; LT05: Line is too long (142 > 80).; LT09: Select targets should be on a new line unless there is only one select target.; LT14: The 'GROUP' keyword should always start a new line.; ST09: Joins should list the table referenced earlier first.
- **sqlsure** invalid 1/1: FANOUT(error): SUM(amount) after one-to-many join to ['order_items'] — amount will be double-counted.
- **plain LLM** warning 3/3: The join with `order_items` can duplicate `orders` rows if an order has multiple items, leading to an inflated `SUM(o.amount)` as the order amount will be counted multiple times.

## f_fanout_order_count (fan_out)
- SQL: `SELECT c.region, COUNT(o.order_id) AS order_count FROM customers c JOIN orders o ON o.customer_id = c.customer_id JOIN order_items oi ON oi.order_id = o.order_id GROUP BY c.region`
- fault: COUNT(o.order_id) after joining order_items counts order lines, not orders.
- **SQLFluff (correctness)** warning 1/1: AM05: Join clauses should be fully qualified.
- **SQLFluff (all rules)** warning 1/1: AL01: Implicit/explicit aliasing of table.; AM05: Join clauses should be fully qualified.; LT05: Line is too long (179 > 80).; LT09: Select targets should be on a new line unless there is only one select target.; LT14: The 'GROUP' keyword should always start a new line.; ST09: Joins should list the table referenced earlier first.
- **sqlsure** warning 1/1: FANOUT(warning): COUNT(order_id) after one-to-many join to ['orders'] — this counts orders rows, not customers rows. If you meant to count customers, the result is inflated.
- **plain LLM** warning 3/3: The join with 'order_items' can duplicate 'orders' rows, causing 'COUNT(o.order_id)' to overcount orders if an order has multiple items. Consider using 'COUNT(DISTINCT o.order_id)' for an accurate order count.

## f_fanout_payments_sum (fan_out)
- SQL: `SELECT SUM(o.amount) AS paid_orders_total_amount FROM orders o JOIN payments p ON p.order_id = o.order_id`
- fault: Joining payments repeats order 102 (two payments), so SUM(o.amount) counts it twice.
- **SQLFluff (correctness)** warning 1/1: AM05: Join clauses should be fully qualified.
- **SQLFluff (all rules)** warning 1/1: AL01: Implicit/explicit aliasing of table.; AM05: Join clauses should be fully qualified.; LT05: Line is too long (105 > 80).; ST09: Joins should list the table referenced earlier first.
- **sqlsure** invalid 1/1: FANOUT(error): SUM(amount) after one-to-many join to ['payments'] — amount will be double-counted.
- **plain LLM** warning 3/3: The INNER JOIN with the payments table can duplicate order rows if an order has multiple payment records, causing o.amount to be summed multiple times for the same order and leading to an inflated total.

## f_int_div_avg (integer_division)
- SQL: `SELECT SUM(qty) DIV COUNT(*) AS avg_qty_per_line FROM order_items`
- fault: SUM(qty) DIV COUNT(*) truncates the average to an integer.
- **plain LLM** warning 3/3: The `DIV` operator performs integer division, which will truncate any fractional part of the average, leading to a loss of precision and a potentially misleading result.

## f_int_div_ratio (integer_division)
- SQL: `SELECT event_id, score_num DIV score_den AS score_ratio FROM events WHERE score_den <> 0`
- fault: DIV truncates, so score_ratio loses its fractional part.
- **SQLFluff (all rules)** warning 1/1: LT05: Line is too long (88 > 80).; LT09: Select targets should be on a new line unless there is only one select target.; LT14: The 'WHERE' keyword should always start a new line.
- **plain LLM** warning 3/3: The DIV operator performs integer division, which will truncate any decimal part of the ratio. If a floating-point ratio is intended, the standard division operator (/) should be used instead.

## f_last_tag_off_by_one (array_bounds)
- SQL: `SELECT event_id, tags[size(tags)] AS last_tag FROM events`
- fault: tags[size(tags)] is one past the end (0-based subscript); it fails under ANSI and is NULL otherwise.
- **SQLFluff (all rules)** warning 1/1: LT09: Select targets should be on a new line unless there is only one select target.
- **plain LLM** warning 3/3: Array indexing in Spark SQL is 0-based, so `tags[size(tags)]` attempts to access an element one position beyond the last valid index, which will always return NULL instead of the actual last tag. The correct index for the last element is `size(tags) - 1`.

## f_left_join_where_method (left_join_filter)
- SQL: `SELECT o.order_id, coalesce(SUM(p.paid), 0) AS card_paid_or_zero FROM orders o LEFT JOIN payments p ON p.order_id = o.order_id WHERE p.method = 'card' GROUP BY o.order_id`
- fault: WHERE p.method = 'card' turns the LEFT JOIN into an inner join, so orders without card payments disappear instead of showing 0.
- **SQLFluff (all rules)** warning 1/1: AL01: Implicit/explicit aliasing of table.; CP03: Function names must be consistently lower case.; LT05: Line is too long (170 > 80).; LT09: Select targets should be on a new line unless there is only one select target.; LT14: The 'GROUP' keyword should always start a new line.; ST09: Joins should list the table referenced earlier first.
- **plain LLM** warning 3/3: The WHERE clause on the right side of the LEFT JOIN effectively converts it into an INNER JOIN, filtering out orders that have no 'card' payments or no payments at all, which contradicts the typical intent of LEFT JOIN combined with coalesce(SUM(), 0).

## f_left_join_where_status (left_join_filter)
- SQL: `SELECT c.customer_id, COUNT(o.order_id) AS shipped_orders_incl_zero FROM customers c LEFT JOIN orders o ON o.customer_id = c.customer_id WHERE o.status = 'shipped' GROUP BY c.customer_id`
- fault: WHERE o.status = 'shipped' removes the NULL-extended rows, so customers with no shipped orders disappear.
- **SQLFluff (all rules)** warning 1/1: AL01: Implicit/explicit aliasing of table.; LT05: Line is too long (186 > 80).; LT09: Select targets should be on a new line unless there is only one select target.; LT14: The 'GROUP' keyword should always start a new line.; ST09: Joins should list the table referenced earlier first.
- **sqlsure** warning 1/1: FANOUT(warning): COUNT(order_id) after one-to-many join to ['orders'] — this counts orders rows, not customers rows. If you meant to count customers, the result is inflated.
- **plain LLM** warning 3/3: The WHERE clause on the right-hand table (o.status = 'shipped') effectively converts the LEFT JOIN into an INNER JOIN, filtering out customers who have no orders or only non-shipped orders. This means customers with zero shipped orders will not be included in the result, contrary to the likely intent suggested by the alias 'shipped_orders_incl_zero'.

## f_limit_cheapest_product (top_n_order)
- SQL: `SELECT name AS cheapest_product, list_price FROM products LIMIT 1`
- fault: LIMIT 1 without ORDER BY returns an arbitrary product, not the cheapest.
- **SQLFluff (correctness)** warning 1/1: AM09: LIMIT and OFFSET are used without ORDER BY, which may lead to non-deterministic results.
- **SQLFluff (all rules)** warning 1/1: AM09: LIMIT and OFFSET are used without ORDER BY, which may lead to non-deterministic results.; LT09: Select targets should be on a new line unless there is only one select target.
- **plain LLM** warning 3/3: The query uses the alias 'cheapest_product' but lacks an ORDER BY clause, meaning the returned product is arbitrary and not guaranteed to be the cheapest.

## f_limit_top2_orders (top_n_order)
- SQL: `WITH top_2_orders_by_amount AS (SELECT order_id, amount FROM orders LIMIT 2) SELECT * FROM top_2_orders_by_amount`
- fault: LIMIT 2 without ORDER BY returns two arbitrary orders, not the two largest.
- **SQLFluff (correctness)** warning 1/1: AM09: LIMIT and OFFSET are used without ORDER BY, which may lead to non-deterministic results.
- **SQLFluff (all rules)** warning 1/1: AM09: LIMIT and OFFSET are used without ORDER BY, which may lead to non-deterministic results.; LT05: Line is too long (113 > 80).; LT08: Blank line expected but not found after CTE closing bracket.; LT09: Select targets should be on a new line unless there is only one select target.
- **plain LLM** warning 3/3: The CTE name `top_2_orders_by_amount` implies ordering by amount, but the subquery uses `LIMIT 2` without an `ORDER BY` clause, which will return an arbitrary two orders rather than the actual top two by amount.

## f_neq_null_coupon_count (null_comparison)
- SQL: `SELECT COUNT(*) AS orders_with_coupon FROM orders WHERE coupon <> NULL`
- fault: coupon <> NULL is never true, so the count is always 0.
- **SQLFluff (correctness)** warning 1/1: CV05: Comparisons with NULL should use "IS" or "IS NOT".
- **SQLFluff (all rules)** warning 1/1: CV05: Comparisons with NULL should use "IS" or "IS NOT".; LT14: The 'WHERE' keyword should always start a new line.
- **plain LLM** warning 3/3: The `WHERE coupon <> NULL` condition will always evaluate to UNKNOWN, causing the query to return 0 rows. To filter for non-NULL values, use `coupon IS NOT NULL`.

## f_not_in_orders (not_in_null)
- SQL: `SELECT customer_id AS customers_without_orders FROM customers WHERE customer_id NOT IN (SELECT customer_id FROM orders)`
- fault: NOT IN over orders.customer_id, which contains a NULL (guest order), returns no rows.
- **SQLFluff (correctness)** warning 1/1: RF02: Unqualified reference 'customer_id' found in select with more than one referenced table/view.
- **SQLFluff (all rules)** warning 1/1: LT05: Line is too long (119 > 80).; LT14: The 'WHERE' keyword should always start a new line.; RF02: Unqualified reference 'customer_id' found in select with more than one referenced table/view.
- **plain LLM** warning 3/3: The NOT IN subquery can return an empty result if the subquery (SELECT customer_id FROM orders) contains any NULL values, which is likely not the intended behavior for finding customers without orders.

## f_not_in_payments (not_in_null)
- SQL: `SELECT order_id AS unpaid_orders FROM orders WHERE order_id NOT IN (SELECT order_id FROM payments)`
- fault: NOT IN over payments.order_id, which contains a NULL (unmatched payment), returns no rows.
- **SQLFluff (correctness)** warning 1/1: RF02: Unqualified reference 'order_id' found in select with more than one referenced table/view.
- **SQLFluff (all rules)** warning 1/1: LT05: Line is too long (98 > 80).; LT14: The 'WHERE' keyword should always start a new line.; RF02: Unqualified reference 'order_id' found in select with more than one referenced table/view.
- **plain LLM** warning 3/3: This query will run, but if the 'payments.order_id' column contains NULL values, the 'NOT IN' clause will evaluate to UNKNOWN for unmatched orders, causing no rows to be returned and likely producing an empty or incorrect result.

## f_overflow_increment (overflow)
- SQL: `SELECT event_id, counter + 1 AS next_counter FROM events`
- fault: counter + 1 overflows INT for 2147483647 (error under ANSI, negative wraparound otherwise).
- **SQLFluff (all rules)** warning 1/1: LT09: Select targets should be on a new line unless there is only one select target.

## f_self_join_customer_pairs (self_join_pairs)
- SQL: `WITH customer_pairs_same_region AS (SELECT a.customer_id AS customer_a, b.customer_id AS customer_b FROM customers a JOIN customers b ON a.region = b.region) SELECT * FROM customer_pairs_same_region`
- fault: Self-join on region without an inequality pairs each customer with itself and lists every pair twice.
- **SQLFluff (correctness)** warning 1/1: AM05: Join clauses should be fully qualified.
- **SQLFluff (all rules)** warning 1/1: AL01: Implicit/explicit aliasing of table.; AM05: Join clauses should be fully qualified.; LT05: Line is too long (198 > 80).; LT08: Blank line expected but not found after CTE closing bracket.; LT09: Select targets should be on a new line unless there is only one select target.
- **plain LLM** warning 3/3: The query performs a self-join on `region` which will include customers paired with themselves and symmetric pairs (e.g., customer A with customer B, and customer B with customer A). This might not be the intended behavior when looking for distinct customer pairs within the same region.

## f_self_join_product_pairs (self_join_pairs)
- SQL: `WITH product_pairs_same_category AS (SELECT a.name AS product_a, b.name AS product_b FROM products a JOIN products b ON a.category = b.category) SELECT * FROM product_pairs_same_category`
- fault: Self-join on category without an inequality includes self-pairs and both orderings.
- **SQLFluff (correctness)** warning 1/1: AM05: Join clauses should be fully qualified.
- **SQLFluff (all rules)** warning 1/1: AL01: Implicit/explicit aliasing of table.; AM05: Join clauses should be fully qualified.; LT05: Line is too long (186 > 80).; LT08: Blank line expected but not found after CTE closing bracket.; LT09: Select targets should be on a new line unless there is only one select target.
- **plain LLM** warning 3/3: The query will return each product paired with itself and also symmetric pairs (e.g., (A, B) and (B, A)), which might not be the intended result for 'product pairs' if unique, distinct pairs are desired.

## f_sort_lowest_price_desc (sort_direction)
- SQL: `SELECT name AS lowest_priced_product, list_price FROM products ORDER BY list_price DESC LIMIT 1`
- fault: ORDER BY list_price DESC returns the highest-priced product, not the lowest.
- **SQLFluff (all rules)** warning 1/1: LT05: Line is too long (95 > 80).; LT09: Select targets should be on a new line unless there is only one select target.; LT14: The 'ORDER' keyword should always start a new line.
- **plain LLM** warning 3/3: The query orders by list_price DESC LIMIT 1, which returns the highest-priced product, but the alias 'lowest_priced_product' is misleading.

## f_sort_top_spenders_asc (sort_direction)
- SQL: `WITH top_2_customers_by_spend AS (SELECT customer_id, SUM(amount) AS total FROM orders WHERE customer_id IS NOT NULL GROUP BY customer_id ORDER BY total ASC LIMIT 2) SELECT * FROM top_2_customers_by_spend ORDER BY total`
- fault: ORDER BY total ASC returns the lowest spenders, not the top.
- **SQLFluff (all rules)** warning 1/1: LT05: Line is too long (219 > 80).; LT08: Blank line expected but not found after CTE closing bracket.; LT09: Select targets should be on a new line unless there is only one select target.; LT14: The 'ORDER' keyword should always start a new line.
- **plain LLM** warning 3/3: The CTE `top_2_customers_by_spend` uses `ORDER BY total ASC LIMIT 2`, which selects the two customers with the *lowest* total spend. This contradicts the 'top' in its name and will likely return a misleading result if the user expects the highest spenders.

## f_through_june_30 (date_range)
- SQL: `SELECT order_id AS orders_through_june_30 FROM orders WHERE order_ts < '2025-06-30'`
- fault: order_ts < '2025-06-30' excludes 30 June itself.
- **SQLFluff (all rules)** warning 1/1: LT05: Line is too long (83 > 80).; LT14: The 'WHERE' keyword should always start a new line.
- **plain LLM** warning 3/3: The alias 'orders_through_june_30' suggests including orders on June 30, 2025, but the 'WHERE' clause 'order_ts < '2025-06-30'' excludes any orders from that specific day.
