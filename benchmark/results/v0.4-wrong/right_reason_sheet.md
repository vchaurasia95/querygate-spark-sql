# Right-reason check sheet (heldout3)

Strict: a flag is RIGHT only if its message names the actual bug in `fault`.

## f_and_or_customers (boolean_precedence)
- SQL: `SELECT order_id AS shipped_orders_cust_1_or_2 FROM orders WHERE status = 'shipped' AND customer_id = 1 OR customer_id = 2`
- fault: AND binds tighter than OR, so customer 2's cancelled order leaks in.
- **v0.4** warning 3/3 rules=[]: The WHERE clause mixes AND and OR without parentheses. Due to operator precedence, `status = 'shipped'` only applies to `customer_id = 1`, while all orders from `customer_id = 2` are included regardless of status. Add parentheses like `WHERE status = 'shipped' AND (customer_id = 1 OR customer_id = 2)` if the status filter should apply to both customer IDs.

## f_and_or_regions (boolean_precedence)
- SQL: `SELECT customer_id AS gold_customers_eu_or_us FROM customers WHERE tier = 'gold' AND region = 'EU' OR region = 'US'`
- fault: AND binds tighter than OR, so every US customer is returned regardless of tier.
- **v0.4** warning 3/3 rules=[]: The WHERE clause mixes AND and OR without parentheses, so the condition `region = 'US'` applies to all customers, not just 'gold' customers, which may contradict the alias `gold_customers_eu_or_us`. Add parentheses around `(region = 'EU' OR region = 'US')` to ensure the 'gold' filter applies to both regions.

## f_avg_of_avgs_amount (avg_of_averages)
- SQL: `SELECT AVG(avg_amount) AS overall_avg_order_amount FROM (SELECT customer_id, AVG(amount) AS avg_amount FROM orders GROUP BY customer_id) t`
- fault: Averages per-customer averages, weighting customers equally instead of orders.
- **v0.4** warning 3/3 rules=[]: The query computes an average of per-customer averages, which is not the true overall average of all order amounts unless each customer has the same number of orders.

## f_avg_of_avgs_qty (avg_of_averages)
- SQL: `SELECT AVG(avg_qty) AS avg_qty_per_line FROM (SELECT order_id, AVG(qty) AS avg_qty FROM order_items GROUP BY order_id) t`
- fault: Averages per-order averages, weighting orders equally instead of order lines.
- **v0.4** warning 3/3 rules=[]: The query computes an average of per-group averages (AVG(AVG(qty))), which is not the same as an overall average (AVG(qty)) where each row is weighted equally. The name avg_qty_per_line suggests an overall average.

## f_between_july (date_range)
- SQL: `SELECT order_id AS orders_in_july FROM orders WHERE order_ts BETWEEN '2025-07-01' AND '2025-07-31'`
- fault: BETWEEN with a date-only upper bound stops at 2025-07-31 00:00:00 and misses later orders that day.
- **v0.4** warning 3/3 rules=[]: The BETWEEN condition for a timestamp column with a date-only upper bound ('2025-07-31') will exclude all timestamps on that day after midnight. To include the entire last day, use `order_ts < '2025-08-01'` instead of `order_ts <= '2025-07-31'` or `BETWEEN ... AND '2025-07-31'`.

## f_between_single_day (date_range)
- SQL: `SELECT COUNT(*) AS events_on_2025_07_01 FROM events WHERE event_ts BETWEEN '2025-07-01' AND '2025-07-01'`
- fault: BETWEEN '2025-07-01' AND '2025-07-01' on a timestamp only matches exactly midnight.
- **v0.4** warning 3/3 rules=[]: The BETWEEN condition '2025-07-01' AND '2025-07-01' on a timestamp column (event_ts) will only include events at the very start of the day, not the entire day. For the full day, use event_ts >= '2025-07-01' AND event_ts < '2025-07-02'.

## f_comma_join_names (cartesian_join)
- SQL: `SELECT o.order_id, c.name AS customer_name FROM orders o, customers c`
- fault: Comma join with no predicate pairs every order with every customer.
- **rules-only** warning 1/1 rules=['comma_join_no_predicate']: The comma join with 'c' has no join condition, so every row is paired with every row of the other table (a cartesian product).
- **v0.4** warning 3/3 rules=['comma_join_no_predicate']: The comma join with 'c' has no join condition, so every row is paired with every row of the other table (a cartesian product). || The comma join (FROM orders o, customers c) creates a cartesian product. If a matched pairing between orders and customers is intended, add an explicit JOIN condition (e.g., ON o.customer_id = c.customer_id).

## f_comma_join_revenue (cartesian_join)
- SQL: `SELECT p.category, SUM(oi.qty * oi.unit_price) AS revenue_by_category FROM order_items oi, products p GROUP BY p.category`
- fault: Comma join with no predicate multiplies every order line by every product.
- **rules-only** warning 1/1 rules=['comma_join_no_predicate']: The comma join with 'p' has no join condition, so every row is paired with every row of the other table (a cartesian product).
- **v0.4** warning 3/3 rules=['comma_join_no_predicate']: The comma join with 'p' has no join condition, so every row is paired with every row of the other table (a cartesian product). || The FROM clause uses a comma join (Cartesian product) between 'order_items' and 'products'. This will produce incorrect 'revenue_by_category' unless a join condition (e.g., ON oi.product_id = p.id) is added to correctly link order items to their respective products.

## f_count_col_amount (count_nulls)
- SQL: `SELECT customer_id, COUNT(amount) AS order_count FROM orders GROUP BY customer_id`
- fault: COUNT(amount) skips orders with a NULL amount, so order_count is too low.
- **v0.4** warning 3/3 rules=[]: COUNT(amount) skips rows where 'amount' is NULL; if 'order_count' should include all orders, use COUNT(*) or COUNT(order_id) instead.

## f_count_col_coupon_total (count_nulls)
- SQL: `SELECT COUNT(coupon) AS total_orders FROM orders`
- fault: COUNT(coupon) counts only orders with a coupon, not all orders.
- **v0.4** warning 3/3 rules=[]: COUNT(coupon) counts only orders with a non-NULL coupon. If total_orders is meant to count all orders, use COUNT(*) instead.

## f_count_col_region_total (count_nulls)
- SQL: `SELECT COUNT(region) AS customer_count FROM customers`
- fault: COUNT(region) skips customers with a NULL region.
- **v0.4** warning 3/3 rules=[]: COUNT(region) counts only non-NULL regions; if customer_count is meant to count all customers, use COUNT(*) or COUNT(customer_id) instead.

## f_distinct_masks_count (distinct_masking)
- SQL: `SELECT COUNT(DISTINCT o.amount) AS paid_order_count FROM orders o JOIN payments p ON p.order_id = o.order_id`
- fault: COUNT(DISTINCT o.amount) counts distinct amounts, not paid orders.
- **v0.4** warning 3/3 rules=[]: The alias paid_order_count suggests counting distinct orders, but COUNT(DISTINCT o.amount) counts distinct payment amounts. If the intent is to count distinct orders, use COUNT(DISTINCT o.order_id).

## f_distinct_masks_sum (distinct_masking)
- SQL: `SELECT c.region, SUM(DISTINCT o.amount) AS paid_amount_by_region FROM orders o JOIN payments p ON p.order_id = o.order_id JOIN customers c ON c.customer_id = o.customer_id GROUP BY c.region`
- fault: SUM(DISTINCT o.amount) hides the payment fan-out but also merges different orders with equal amounts.
- **v0.4** warning 2/3 rules=[]: SUM(DISTINCT o.amount) will sum each unique order amount once per region. If multiple orders in the same region have the same amount, they will only be counted once, which may not reflect the total 'paid_amount_by_region'. Consider SUM(o.amount) if each order's amount should be counted, or SUM(DISTINCT o.order_id, o.amount) if you need to sum unique order-amount pairs.

## f_element_at_third (array_bounds)
- SQL: `SELECT event_id, element_at(tags, 3) AS third_tag FROM events`
- fault: element_at(tags, 3) fails under ANSI for events with fewer than 3 tags.
- **v0.4** warning 3/3 rules=[]: element_at(tags, 3) may return NULL if the array 'tags' has fewer than 3 elements, or fail if 'tags' is not an array or map. Consider using try_element_at for robustness.

## f_eq_null_coupon (null_comparison)
- SQL: `SELECT order_id AS orders_without_coupon FROM orders WHERE coupon = NULL`
- fault: coupon = NULL is never true, so no orders are returned.
- **rules-only** warning 1/1 rules=['null_equality']: 'coupon = NULL' compares with NULL using =, which is never true, so the condition filters out every row. Use IS NULL / IS NOT NULL.
- **v0.3** warning 3/3 rules=[]: The comparison 'coupon = NULL' will always evaluate to UNKNOWN, which behaves like FALSE in a WHERE clause, and will not return any rows. Use 'coupon IS NULL' to correctly filter for NULL values.
- **v0.4** warning 3/3 rules=['null_equality']: 'coupon = NULL' compares with NULL using =, which is never true, so the condition filters out every row. Use IS NULL / IS NOT NULL.

## f_eq_null_region_count (null_comparison)
- SQL: `SELECT COUNT(*) AS customers_missing_region FROM customers WHERE region = NULL`
- fault: region = NULL is never true, so the count is always 0.
- **rules-only** warning 1/1 rules=['null_equality']: 'region = NULL' compares with NULL using =, which is never true, so the condition filters out every row. Use IS NULL / IS NOT NULL.
- **v0.3** warning 2/3 rules=[]: The condition 'region = NULL' in the WHERE clause will always evaluate to UNKNOWN (which is treated as FALSE), effectively filtering out all rows. To check for NULL values, use 'region IS NULL' instead.
- **v0.4** warning 3/3 rules=['null_equality']: 'region = NULL' compares with NULL using =, which is never true, so the condition filters out every row. Use IS NULL / IS NOT NULL.

## f_fanout_items_sum (fan_out)
- SQL: `SELECT o.customer_id, SUM(o.amount) AS total_order_amount FROM orders o JOIN order_items oi ON oi.order_id = o.order_id GROUP BY o.customer_id`
- fault: Joining order_items repeats each order per line, so SUM(o.amount) double counts multi-line orders (and drops orders without lines).
- **v0.4** warning 3/3 rules=[]: SUM(o.amount) is a parent-level column from the 'orders' table. After joining with 'order_items', if an order has multiple items, the 'o.amount' will be duplicated and summed multiple times, leading to an inflated 'total_order_amount'. Consider using a subquery or DISTINCT if 'o.amount' is the total for the order.

## f_fanout_order_count (fan_out)
- SQL: `SELECT c.region, COUNT(o.order_id) AS order_count FROM customers c JOIN orders o ON o.customer_id = c.customer_id JOIN order_items oi ON oi.order_id = o.order_id GROUP BY c.region`
- fault: COUNT(o.order_id) after joining order_items counts order lines, not orders.
- **v0.4** warning 3/3 rules=[]: COUNT(o.order_id) after joining order_items will count an order multiple times if it has more than one item; order_count needs COUNT(DISTINCT o.order_id) to count unique orders.

## f_fanout_payments_sum (fan_out)
- SQL: `SELECT SUM(o.amount) AS paid_orders_total_amount FROM orders o JOIN payments p ON p.order_id = o.order_id`
- fault: Joining payments repeats order 102 (two payments), so SUM(o.amount) counts it twice.
- **v0.4** warning 3/3 rules=[]: SUM(o.amount) after joining payments will sum the order amount once for each payment an order has, leading to an inflated total if orders have multiple payments. Consider aggregating o.amount before joining, or using SUM(DISTINCT o.amount) if o.amount is unique per order.

## f_int_div_avg (integer_division)
- SQL: `SELECT SUM(qty) DIV COUNT(*) AS avg_qty_per_line FROM order_items`
- fault: SUM(qty) DIV COUNT(*) truncates the average to an integer.
- **v0.3** warning 3/3 rules=['division_may_fail']: 'DIV COUNT ( * )' fails under ANSI (or returns NULL with ANSI off) when COUNT ( * ) is 0. Guard it with NULLIF(COUNT ( * ), 0) or use try_divide.
- **v0.4** warning 3/3 rules=[]: Integer division (DIV) is used for a column named 'avg_qty_per_line', which implies a precise average. Integer division truncates decimals, so consider using regular division (/) for a floating-point result.

## f_int_div_ratio (integer_division)
- SQL: `SELECT event_id, score_num DIV score_den AS score_ratio FROM events WHERE score_den <> 0`
- fault: DIV truncates, so score_ratio loses its fractional part.
- **rules-only** warning 1/1 rules=['division_may_fail']: 'DIV score_den' fails under ANSI (or returns NULL with ANSI off) when score_den is 0. Guard it with NULLIF(score_den, 0) or use try_divide.
- **v0.3** warning 3/3 rules=['division_may_fail']: 'DIV score_den' fails under ANSI (or returns NULL with ANSI off) when score_den is 0. Guard it with NULLIF(score_den, 0) or use try_divide.
- **v0.4** warning 3/3 rules=['division_may_fail']: 'DIV score_den' fails under ANSI (or returns NULL with ANSI off) when score_den is 0. Guard it with NULLIF(score_den, 0) or use try_divide. || Integer division (DIV) is used for 'score_ratio', which implies a precise ratio. DIV truncates decimals, so the result may not be the intended ratio. Consider using '/' for floating-point division if a precise ratio is needed.

## f_last_tag_off_by_one (array_bounds)
- SQL: `SELECT event_id, tags[size(tags)] AS last_tag FROM events`
- fault: tags[size(tags)] is one past the end (0-based subscript); it fails under ANSI and is NULL otherwise.
- **rules-only** warning 1/1 rules=['index_may_fail']: Indexing with [size ( tags )] fails under ANSI (or returns NULL with ANSI off) when the index is outside the array. Use try_element_at (1-based) if an out-of-range index should return NULL.
- **v0.3** warning 3/3 rules=['index_may_fail']: Indexing with [size ( tags )] fails under ANSI (or returns NULL with ANSI off) when the index is outside the array. Use try_element_at (1-based) if an out-of-range index should return NULL.
- **v0.4** warning 3/3 rules=['index_may_fail']: Indexing with [size ( tags )] fails under ANSI (or returns NULL with ANSI off) when the index is outside the array. Use try_element_at (1-based) if an out-of-range index should return NULL. || The array index tags[size(tags)] is likely out of bounds because array indices are 0-based, so the last element is at size(tags) - 1. This will return NULL or cause an error at runtime.

## f_left_join_where_method (left_join_filter)
- SQL: `SELECT o.order_id, coalesce(SUM(p.paid), 0) AS card_paid_or_zero FROM orders o LEFT JOIN payments p ON p.order_id = o.order_id WHERE p.method = 'card' GROUP BY o.order_id`
- fault: WHERE p.method = 'card' turns the LEFT JOIN into an inner join, so orders without card payments disappear instead of showing 0.
- **rules-only** warning 1/1 rules=['left_join_where_filter']: The WHERE condition on p.method removes the NULL rows that the LEFT JOIN adds for unmatched rows, so the LEFT JOIN acts like an INNER JOIN. Move the condition into the ON clause if unmatched rows should stay.
- **v0.4** warning 3/3 rules=['left_join_where_filter']: The WHERE condition on p.method removes the NULL rows that the LEFT JOIN adds for unmatched rows, so the LEFT JOIN acts like an INNER JOIN. Move the condition into the ON clause if unmatched rows should stay.

## f_left_join_where_status (left_join_filter)
- SQL: `SELECT c.customer_id, COUNT(o.order_id) AS shipped_orders_incl_zero FROM customers c LEFT JOIN orders o ON o.customer_id = c.customer_id WHERE o.status = 'shipped' GROUP BY c.customer_id`
- fault: WHERE o.status = 'shipped' removes the NULL-extended rows, so customers with no shipped orders disappear.
- **rules-only** warning 1/1 rules=['left_join_where_filter']: The WHERE condition on o.status removes the NULL rows that the LEFT JOIN adds for unmatched rows, so the LEFT JOIN acts like an INNER JOIN. Move the condition into the ON clause if unmatched rows should stay.
- **v0.4** warning 3/3 rules=['left_join_where_filter']: The WHERE condition on o.status removes the NULL rows that the LEFT JOIN adds for unmatched rows, so the LEFT JOIN acts like an INNER JOIN. Move the condition into the ON clause if unmatched rows should stay.

## f_limit_cheapest_product (top_n_order)
- SQL: `SELECT name AS cheapest_product, list_price FROM products LIMIT 1`
- fault: LIMIT 1 without ORDER BY returns an arbitrary product, not the cheapest.
- **rules-only** warning 1/1 rules=['limit_without_order']: LIMIT without ORDER BY returns an arbitrary set of rows, not the top or first rows by any column. Add ORDER BY if a ranking is intended.
- **v0.4** warning 3/3 rules=['limit_without_order']: LIMIT without ORDER BY returns an arbitrary set of rows, not the top or first rows by any column. Add ORDER BY if a ranking is intended.

## f_limit_top2_orders (top_n_order)
- SQL: `WITH top_2_orders_by_amount AS (SELECT order_id, amount FROM orders LIMIT 2) SELECT * FROM top_2_orders_by_amount`
- fault: LIMIT 2 without ORDER BY returns two arbitrary orders, not the two largest.
- **rules-only** warning 1/1 rules=['limit_without_order']: LIMIT without ORDER BY returns an arbitrary set of rows, not the top or first rows by any column. Add ORDER BY if a ranking is intended.
- **v0.4** warning 3/3 rules=['limit_without_order']: LIMIT without ORDER BY returns an arbitrary set of rows, not the top or first rows by any column. Add ORDER BY if a ranking is intended.

## f_neq_null_coupon_count (null_comparison)
- SQL: `SELECT COUNT(*) AS orders_with_coupon FROM orders WHERE coupon <> NULL`
- fault: coupon <> NULL is never true, so the count is always 0.
- **rules-only** warning 1/1 rules=['null_equality']: 'coupon <> NULL' compares with NULL using <>, which is never true, so the condition filters out every row. Use IS NULL / IS NOT NULL.
- **v0.3** warning 3/3 rules=[]: The condition `coupon <> NULL` will always evaluate to UNKNOWN (or NULL) in SQL, effectively filtering out all rows. To check for non-NULL values, use `coupon IS NOT NULL` instead.
- **v0.4** warning 3/3 rules=['null_equality']: 'coupon <> NULL' compares with NULL using <>, which is never true, so the condition filters out every row. Use IS NULL / IS NOT NULL.

## f_not_in_orders (not_in_null)
- SQL: `SELECT customer_id AS customers_without_orders FROM customers WHERE customer_id NOT IN (SELECT customer_id FROM orders)`
- fault: NOT IN over orders.customer_id, which contains a NULL (guest order), returns no rows.
- **rules-only** warning 1/1 rules=['not_in_subquery']: NOT IN (subquery) returns no rows at all if the subquery returns any NULL. Use NOT EXISTS, or filter NULLs out inside the subquery.
- **v0.4** warning 3/3 rules=['not_in_subquery']: NOT IN (subquery) returns no rows at all if the subquery returns any NULL. Use NOT EXISTS, or filter NULLs out inside the subquery.

## f_not_in_payments (not_in_null)
- SQL: `SELECT order_id AS unpaid_orders FROM orders WHERE order_id NOT IN (SELECT order_id FROM payments)`
- fault: NOT IN over payments.order_id, which contains a NULL (unmatched payment), returns no rows.
- **rules-only** warning 1/1 rules=['not_in_subquery']: NOT IN (subquery) returns no rows at all if the subquery returns any NULL. Use NOT EXISTS, or filter NULLs out inside the subquery.
- **v0.4** warning 3/3 rules=['not_in_subquery']: NOT IN (subquery) returns no rows at all if the subquery returns any NULL. Use NOT EXISTS, or filter NULLs out inside the subquery.

## f_self_join_customer_pairs (self_join_pairs)
- SQL: `WITH customer_pairs_same_region AS (SELECT a.customer_id AS customer_a, b.customer_id AS customer_b FROM customers a JOIN customers b ON a.region = b.region) SELECT * FROM customer_pairs_same_region`
- fault: Self-join on region without an inequality pairs each customer with itself and lists every pair twice.
- **v0.4** warning 3/3 rules=[]: The self-join for customer pairs uses only an equality condition (a.region = b.region), which will pair each customer with themselves and list every distinct pair twice. Add a.customer_id < b.customer_id to the ON clause to get distinct pairs without self-pairing.

## f_self_join_product_pairs (self_join_pairs)
- SQL: `WITH product_pairs_same_category AS (SELECT a.name AS product_a, b.name AS product_b FROM products a JOIN products b ON a.category = b.category) SELECT * FROM product_pairs_same_category`
- fault: Self-join on category without an inequality includes self-pairs and both orderings.
- **v0.4** warning 3/3 rules=[]: The self-join for product pairs with only an equality condition (a.category = b.category) will pair each product with itself and list every pair twice (e.g., (X, Y) and (Y, X)); add a.name < b.name (or a unique ID) to the ON clause for distinct pairs.

## f_sort_lowest_price_desc (sort_direction)
- SQL: `SELECT name AS lowest_priced_product, list_price FROM products ORDER BY list_price DESC LIMIT 1`
- fault: ORDER BY list_price DESC returns the highest-priced product, not the lowest.
- **v0.4** warning 3/3 rules=[]: The alias 'lowest_priced_product' contradicts the ORDER BY list_price DESC LIMIT 1, which selects the highest-priced product. For the lowest, use ORDER BY list_price ASC.

## f_through_june_30 (date_range)
- SQL: `SELECT order_id AS orders_through_june_30 FROM orders WHERE order_ts < '2025-06-30'`
- fault: order_ts < '2025-06-30' excludes 30 June itself.
- **v0.4** warning 3/3 rules=[]: The WHERE condition `order_ts < '2025-06-30'` excludes all orders from June 30, 2025, if `order_ts` is a timestamp. The alias `orders_through_june_30` suggests these orders should be included. Consider `order_ts < '2025-07-01'` or `to_date(order_ts) <= '2025-06-30'`.
