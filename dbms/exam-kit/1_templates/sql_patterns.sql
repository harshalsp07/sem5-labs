-- ============================================================================
-- SQL PATTERNS — copy the template, rename tables/columns, run.
-- Every "TESTED" example below runs against exam-kit/3_data/university.db
-- or exam-kit/3_data/store.db — test your renamed version the same way.
-- NOTE: this file is a COPY-PASTE menu, not a script to .read whole.
-- (.read-ing it entirely gives harmless "no such table" errors where a
--  university example meets the store database — that's expected.)
-- ============================================================================

-- ---------------------------------------------------------------------------
-- 0. FIRST MOVES on a new database (always do these first)
-- ---------------------------------------------------------------------------
-- .tables                      -- list tables
-- .schema table_name           -- columns + PK/FK of one table
-- SELECT COUNT(*) FROM t;      -- row counts (spot tiny tables = join traps)
-- SELECT * FROM t LIMIT 5;     -- see real values before writing WHERE

-- ---------------------------------------------------------------------------
-- 1. Single table: filter, sort, limit, CASE buckets
-- ---------------------------------------------------------------------------
-- TEMPLATE
-- SELECT col1, ROUND(numeric / 12.0, 2) AS alias          -- .0 forces float division!
-- FROM your_table
-- WHERE col2 BETWEEN a AND b AND col3 LIKE '%x%' AND col4 NOT IN ('a','b')
-- ORDER BY alias DESC, tiebreaker ASC
-- LIMIT 3;

-- TESTED (university.db)
SELECT name, ROUND(salary / 12.0, 2) AS monthly_pay
FROM instructor
WHERE salary > 70000 AND salary < 90000
ORDER BY monthly_pay DESC
LIMIT 3;

-- CASE bucketing
SELECT name, salary,
    CASE WHEN salary >= 90000 THEN 'High'
         WHEN salary >= 60000 THEN 'Medium'
         ELSE 'Low' END AS band
FROM instructor;

-- ---------------------------------------------------------------------------
-- 2. Multi-table JOIN chain (get ON conditions from .schema FKs!)
--    5-hop example: student -> takes -> section -> course -> department
-- ---------------------------------------------------------------------------
-- TEMPLATE
-- SELECT ...
-- FROM a
-- JOIN b ON a.x = b.x              -- composite key? list EVERY column in ON
-- JOIN c ON b.y = c.y AND b.z = c.z
-- JOIN d ON c.w = d.w
-- WHERE ...
-- GROUP BY ... HAVING ...
-- ORDER BY ...;

-- TESTED (university.db): students + the courses they took in Fall 2009
SELECT s.name, c.title, t.grade
FROM student s
JOIN takes t ON s.id = t.id
JOIN course c ON t.course_id = c.course_id
WHERE t.semester = 'Fall' AND t.year = 2009
ORDER BY s.name, c.title;

-- ---------------------------------------------------------------------------
-- 3. ANTI-JOIN: "find X that has no Y"  (two safe forms)
-- ---------------------------------------------------------------------------
-- TEMPLATE A (NOT EXISTS — always safe):
-- SELECT x.*
-- FROM x
-- WHERE NOT EXISTS (SELECT 1 FROM y WHERE y.fk = x.pk);
-- TEMPLATE B (LEFT JOIN ... IS NULL):
-- SELECT x.* FROM x LEFT JOIN y ON y.fk = x.pk WHERE y.fk IS NULL;
-- !! test the RIGHT-table column for NULL, not the left one.
-- !! NOT IN is dangerous if subquery can return NULL — prefer NOT EXISTS.

-- TESTED (university.db): sections with no instructor assigned
SELECT s.course_id, s.sec_id, s.semester, s.year
FROM section s
WHERE NOT EXISTS (
    SELECT 1 FROM teaches t
    WHERE t.course_id = s.course_id AND t.sec_id = s.sec_id
      AND t.semester = s.semester AND t.year = s.year);

-- TESTED (store.db): customers who never ordered anything
SELECT c.name
FROM customers c
WHERE NOT EXISTS (SELECT 1 FROM orders o WHERE o.cust_id = c.cust_id);

-- ---------------------------------------------------------------------------
-- 4. GROUP BY + HAVING  (money per group, groups with > N rows)
-- ---------------------------------------------------------------------------
-- TEMPLATE
-- SELECT g.key, COUNT(*) AS n, SUM(x.qty * x.price) AS revenue
-- FROM group_table g
-- JOIN child c ON ... JOIN fact f ON ...
-- GROUP BY g.key
-- HAVING COUNT(*) > 3              -- HAVING filters GROUPS, WHERE filters ROWS
-- ORDER BY revenue DESC;

-- TESTED (store.db): revenue per category
SELECT ca.cat_name,
       COUNT(DISTINCT o.order_id) AS n_orders,
       ROUND(SUM(oi.quantity * oi.unit_price), 2) AS revenue
FROM categories ca
JOIN products p ON p.cat_id = ca.cat_id
JOIN order_items oi ON oi.prod_id = p.prod_id
JOIN orders o ON o.order_id = oi.order_id
GROUP BY ca.cat_id, ca.cat_name
ORDER BY revenue DESC;

-- ---------------------------------------------------------------------------
-- 5. LEFT JOIN with a right-table filter  -> put the filter in ON, not WHERE
--    (keeps groups with zero matches; WHERE would silently make it INNER)
-- ---------------------------------------------------------------------------
-- TEMPLATE
-- SELECT a.key, COALESCE(SUM(f.amount), 0) AS total   -- COALESCE turns NULL -> 0
-- FROM a
-- LEFT JOIN f ON f.a_id = a.id AND f.status = 'paid'  -- condition HERE
-- GROUP BY a.key;
-- Remember: COUNT(col) skips NULLs, COUNT(*) doesn't; COUNT(DISTINCT col) after fanout.

-- TESTED (store.db): every category, 0 if it sold nothing
SELECT ca.cat_name, COALESCE(SUM(oi.quantity * oi.unit_price), 0) AS revenue
FROM categories ca
LEFT JOIN products p ON p.cat_id = ca.cat_id
LEFT JOIN order_items oi ON oi.prod_id = p.prod_id
GROUP BY ca.cat_id, ca.cat_name
ORDER BY revenue DESC;

-- ---------------------------------------------------------------------------
-- 6. TOP-N PER GROUP (window function — must sit in a CTE, never in WHERE)
-- ---------------------------------------------------------------------------
-- TEMPLATE
-- WITH agg AS (
--     SELECT grp, sub, metric
--     FROM ... GROUP BY grp, sub
-- ),
-- ranked AS (
--     SELECT *, DENSE_RANK() OVER (PARTITION BY grp ORDER BY metric DESC) AS rnk
--     FROM agg
-- )
-- SELECT * FROM ranked WHERE rnk <= 2;      -- RANK: ties share rank, skip next
--                                            -- DENSE_RANK: ties share, no skip
--                                            -- ROW_NUMBER: strict 1,2,3

-- TESTED (store.db): top-2 products by revenue per category
WITH prod_rev AS (
    SELECT p.cat_id, p.prod_name, SUM(oi.quantity * oi.unit_price) AS rev
    FROM products p JOIN order_items oi ON oi.prod_id = p.prod_id
    GROUP BY p.cat_id, p.prod_name
),
ranked AS (
    SELECT *, DENSE_RANK() OVER (PARTITION BY cat_id ORDER BY rev DESC) AS rnk
    FROM prod_rev
)
SELECT * FROM ranked WHERE rnk <= 2;

-- Top-1 without window functions (correlated subquery):
-- SELECT * FROM t WHERE x = (SELECT MAX(x) FROM t);
-- Tie-break trick: ORDER BY metric DESC, name ASC LIMIT 1.

-- ---------------------------------------------------------------------------
-- 7. "Did X in year A but NOT in year B"  (EXISTS + NOT EXISTS pair)
-- ---------------------------------------------------------------------------
-- TEMPLATE
-- SELECT DISTINCT a.key FROM x a
-- WHERE EXISTS (SELECT 1 FROM events e WHERE e.key = a.key AND e.when = 'A')
--   AND NOT EXISTS (SELECT 1 FROM events e WHERE e.key = a.key AND e.when = 'B');

-- TESTED (university.db): students who took a course in Fall 2009 but not Spring 2010
SELECT DISTINCT s.name
FROM student s
WHERE EXISTS (SELECT 1 FROM takes t WHERE t.id = s.id AND t.semester = 'Fall' AND t.year = 2009)
  AND NOT EXISTS (SELECT 1 FROM takes t WHERE t.id = s.id AND t.semester = 'Spring' AND t.year = 2010);

-- ---------------------------------------------------------------------------
-- 8. "Bought EVERY X" — relational division (double NOT EXISTS)
-- ---------------------------------------------------------------------------
-- TEMPLATE
-- SELECT c.name
-- FROM customer c
-- WHERE NOT EXISTS (                          -- no product exists that...
--     SELECT 1 FROM product p
--     WHERE p.cat_id = (SELECT id FROM category WHERE name = 'X')
--       AND NOT EXISTS (                      -- ...this customer didn't buy it
--           SELECT 1 FROM order_item oi JOIN orders o ON o.id = oi.order_id
--           WHERE oi.prod_id = p.prod_id AND o.cust_id = c.cust_id));

-- TESTED (store.db): customers who bought EVERY product in a category
SELECT c.name
FROM customers c
WHERE NOT EXISTS (
    SELECT 1 FROM products p
    WHERE p.cat_id = (SELECT cat_id FROM categories WHERE cat_name = 'Electronics')
      AND NOT EXISTS (
          SELECT 1 FROM order_items oi JOIN orders o ON o.order_id = oi.order_id
          WHERE oi.prod_id = p.prod_id AND o.cust_id = c.cust_id));

-- ---------------------------------------------------------------------------
-- 9. RECURSIVE CTE — transitive closure (prereq chains, referrals, org charts)
-- ---------------------------------------------------------------------------
-- TEMPLATE
-- WITH RECURSIVE chain(node, source) AS (
--     SELECT child, parent FROM edges WHERE parent = 'start'   -- base case
--     UNION                                                     -- UNION = dedup = termination
--     SELECT e.child, c.node
--     FROM edges e JOIN chain c ON e.parent = c.node
-- )
-- SELECT * FROM chain;

-- TESTED (university.db): ALL prerequisites (direct + indirect) of CS-347
WITH RECURSIVE prereq_of(course_id, prereq_id) AS (
    SELECT course_id, prereq_id FROM prereq WHERE course_id = 'CS-347'
    UNION
    SELECT p.course_id, r.prereq_id
    FROM prereq p JOIN prereq_of r ON p.prereq_id = r.course_id
)
SELECT prereq_id FROM prereq_of;

-- ---------------------------------------------------------------------------
-- 10. LEAD/LAG — gap between consecutive rows per group
-- ---------------------------------------------------------------------------
-- TEMPLATE
-- WITH w AS (
--     SELECT grp, dt, LEAD(dt) OVER (PARTITION BY grp ORDER BY dt) AS nxt
--     FROM events
-- )
-- SELECT grp, dt, nxt,
--        JULIANDAY(nxt) - JULIANDAY(dt) AS gap_days    -- SQLite date arithmetic
-- FROM w WHERE nxt IS NOT NULL;

-- TESTED (store.db): days between each customer's consecutive orders
WITH w AS (
    SELECT cust_id, order_date,
           LEAD(order_date) OVER (PARTITION BY cust_id ORDER BY order_date) AS nxt
    FROM orders
)
SELECT cust_id, order_date, nxt,
       CAST(JULIANDAY(nxt) - JULIANDAY(order_date) AS INTEGER) AS gap_days
FROM w WHERE nxt IS NOT NULL;

-- SQLite date/string kit:
--   strftime('%Y', d) | strftime('%Y-%m', d)      year / year-month buckets
--   JULIANDAY(a) - JULIANDAY(b)                   days between
--   date('now'), date(d, '+30 days')              today / date arithmetic
--   ROUND(x, 2), x / 12.0 (float!), x % 10 (modulo)

-- ---------------------------------------------------------------------------
-- 11. Scalar subquery in SELECT — compare each row against a global number
-- ---------------------------------------------------------------------------
-- TESTED (university.db): each instructor vs their dept average salary
SELECT i.name, i.salary,
       (SELECT ROUND(AVG(i2.salary), 0) FROM instructor i2
        WHERE i2.dept_name = i.dept_name) AS dept_avg
FROM instructor i;

-- ---------------------------------------------------------------------------
-- 12. UNION / INTERSECT / EXCEPT  (both sides must select matching columns)
-- ---------------------------------------------------------------------------
-- TESTED (university.db): people who are students, instructors, or both
SELECT id, name FROM student
INTERSECT
SELECT id, name FROM instructor;

-- ---------------------------------------------------------------------------
-- 13. 60-SECOND VERIFICATION HABITS (do these before submitting!)
-- ---------------------------------------------------------------------------
-- Does row count look sane?          SELECT COUNT(*) ...
-- No accidental Cartesian product?   (row count = product of tables = missing ON)
-- LEFT JOIN groups all present?      (zeros appear, not missing)
-- Division/int vs float?             (salary/12.0 not salary/12)
-- Window function inside WHERE?      (illegal — wrap in CTE first)
