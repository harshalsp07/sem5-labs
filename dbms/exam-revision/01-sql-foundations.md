# 01 — SQL Foundations (Labs 1–3)

Covers: single-table queries, joins, aggregation, subqueries, CTEs.
Exam weight: **highest** — expect 50–60% of the paper to come from here.

---

## 1.1 The logical execution order of a SELECT (memorize this!)

SQL is *written* in one order but *executed* in another. Almost every "why doesn't this work?" question is answered by this:

```
WRITING order                     EXECUTION order
─────────────                     ───────────────
SELECT [DISTINCT]    ←──(5)       1. FROM + JOINs   (build the row set)
FROM / JOIN          ←──(1)       2. WHERE          (filter rows)
WHERE                ←──(2)       3. GROUP BY       (collapse rows into groups)
GROUP BY             ←──(3)       4. HAVING         (filter groups)
HAVING               ←──(4)       5. SELECT         (compute output columns / aggregates)
ORDER BY             ←──(6)       6. ORDER BY       (sort result)
LIMIT                ←──(7)       7. LIMIT          (cut result)
```

**Consequences you MUST know:**
- You cannot use a SELECT alias in **WHERE** (WHERE runs first) — but you CAN in **ORDER BY** (runs after). → Use the raw expression in WHERE, or wrap in a subquery/CTE.
- You cannot use a **window function** in WHERE (window functions compute at step 5). → wrap in a CTE, filter outside. *(This exact sentence was a required answer in your lab PDFs.)*
- **WHERE filters rows; HAVING filters groups.** Aggregate conditions (`COUNT(*) > 3`) can only appear in HAVING.
- `COUNT(*)` counts rows (including NULLs); `COUNT(col)` skips NULLs; `COUNT(DISTINCT col)` counts unique non-NULLs.

---

## 1.2 Single-table toolkit (Lab 2, Part 1)

```sql
-- Columns + computed column with alias
SELECT name, ROUND(salary / 12.0, 2) AS monthly_pay
FROM instructor
WHERE salary > 70000 AND salary < 90000      -- or: BETWEEN 70000 AND 90000
ORDER BY monthly_pay DESC;                    -- alias OK here (runs later)
```

| Tool | Syntax | Gotcha |
|---|---|---|
| Range | `WHERE x BETWEEN a AND b` (inclusive) or `x > a AND x < b` | BETWEEN includes both ends |
| Set | `dept_name NOT IN ('History','Music')` | NULL in the list poisons NOT IN |
| Pattern | `title LIKE '%System%'` AND `title NOT LIKE '%Intro%'` | `%` = any string, `_` = one char; LIKE is case-insensitive for ASCII in SQLite |
| Dedup | `SELECT DISTINCT semester FROM section` | DISTINCT applies to the whole selected row |
| Top-N | `ORDER BY tot_cred DESC, name ASC LIMIT 3` | the second key is your tie-breaker — the lab explicitly asked for it |
| Math | `tot_cred % 10 = 0 AND tot_cred <> 0` | modulo; the lab said "non-zero multiple of 10" — two conditions! |
| Division | `salary / 12.0` | `/12` on integers does **integer division** — always write the `.0` |
| Logic | `CASE WHEN x THEN 'a' WHEN y THEN 'b' ELSE 'c' END` | conditions evaluated in order; ELSE catches the rest |

**CASE example from your lab (salary bands):**
```sql
SELECT name, salary,
       CASE WHEN salary >= 90000 THEN 'High'
            WHEN salary >= 70000 THEN 'Medium'
            ELSE 'Low'
       END AS salary_category
FROM instructor;
```

**Aggregating a whole table:** `SELECT COUNT(*) FROM instructor;` — no GROUP BY needed; result is one row.

---

## 1.3 Joins (Lab 2, Parts 2–4)

### The mental model
A join combines each row of A with matching rows of B. The **join key** is what your schema connects on — and in the university schema many keys are **composite** (multiple columns):

```sql
-- 4-table join with a composite key (instructor → teaches → section → course)
SELECT i.name, c.title
FROM instructor i
JOIN teaches  t ON i.id = t.id                                  -- simple key
JOIN section  s ON t.course_id = s.course_id
               AND t.sec_id   = s.sec_id
               AND t.semester = s.semester
               AND t.year     = s.year                         -- composite key!
JOIN course   c ON s.course_id = c.course_id;
```
Missing ANY part of a composite ON condition = wrong results (usually row explosion).

### INNER JOIN
Only rows with a match on **both** sides survive.

### LEFT (OUTER) JOIN
All rows of the left table survive; unmatched right columns become **NULL**.
```sql
-- Q17: all sections, with instructor if any
SELECT s.course_id, s.sec_id, t.id AS instructor_id
FROM section s
LEFT JOIN teaches t ON s.course_id = t.course_id
                   AND s.sec_id = t.sec_id
                   AND s.semester = t.semester
                   AND s.year = t.year;
```

### ⚠️ THE trap your PDF explicitly warns about (worth easy marks)
> "If you filter on a teaches column in the WHERE clause, you silently turn the LEFT JOIN back into an inner join. Put such conditions in the ON clause."

```sql
-- WRONG: WHERE b.status = 'paid'   → clinics with no paid bills disappear
-- RIGHT: LEFT JOIN bill b ON b.appointment_id = a.appointment_id AND b.status = 'paid'
```
Rule: **conditions on the right table of a LEFT JOIN go in ON. Conditions on the left table go in WHERE.**

### Anti-join — "find the rows with NO match" (appears in labs 2, 3, 5, 6!)
```sql
-- Q18: sections with no instructor        Q20: instructors who teach nothing
SELECT s.*                                  SELECT i.name
FROM section s                              FROM instructor i
LEFT JOIN teaches t ON ...                  LEFT JOIN teaches t ON t.id = i.id
WHERE t.id IS NULL;                         WHERE t.id IS NULL;
```
The NULL test must be on a **right-table column**. Two equivalent alternatives:
```sql
SELECT name FROM instructor i
WHERE NOT EXISTS (SELECT 1 FROM teaches t WHERE t.id = i.id);
```
`NOT EXISTS` is the safest form (NULL-immune). Avoid `NOT IN (SELECT ...)` — if the subquery returns one NULL, every comparison is UNKNOWN and you get **zero rows**.

### COUNT with outer joins — showing zeros (Q19)
```sql
SELECT d.dept_name, COUNT(s.id) AS num_students   -- COUNT(left col) → 0 for empty
FROM department d
LEFT JOIN student s ON s.dept_name = d.dept_name
GROUP BY d.dept_name;
```
`COUNT(*)` would wrongly return 1 for empty departments (a row of NULLs is still a row). This is a favourite "explain the difference" question.

### LEFT-join chains (Q21)
```sql
SELECT c.title, i.name
FROM course c
LEFT JOIN section  s ON s.course_id = c.course_id
LEFT JOIN teaches  t ON t.course_id = s.course_id AND t.sec_id = s.sec_id
                       AND t.semester = s.semester AND t.year = s.year
LEFT JOIN instructor i ON i.id = t.id;
```

### Self-join (Q22, Q23) — alias the same table twice
```sql
-- Pairs of instructors in the same department, no self-pairs, no mirrors
SELECT a.name, b.name
FROM instructor a JOIN instructor b
     ON a.dept_name = b.dept_name AND a.id < b.id;   -- a.id < b.id does BOTH jobs
```
```sql
-- Course + its prerequisite's title: prereq is the bridge, course joined twice
SELECT c.title, p.title AS prereq_title
FROM course c
JOIN prereq  pr ON pr.course_id = c.course_id
JOIN course   p ON p.course_id = pr.prereq_id;
```

### Cross join / row explosion (Q24, Q25 — "explain" questions)
```sql
SELECT COUNT(*) FROM student, department;   -- 105 = 15 students × 7 departments
```
No join condition → every left row pairs with every right row. The one clause that fixes it: **a WHERE/ON join condition** (e.g. `student.dept_name = department.dept_name`).

INNER vs LEFT row counts: `section INNER JOIN teaches` loses the sections nobody teaches (your checkpoint: 2 such rows); `LEFT JOIN` keeps them with NULLs, so **LEFT count = INNER count + 2**.

---

## 1.4 Aggregation (Lab 3, Part 1)

```sql
-- Q1: products + average price per category (empty categories → 0)
SELECT c.cat_name,
       COUNT(p.prod_id) AS num_products,     -- not COUNT(*)!
       COALESCE(AVG(p.price), 0) AS avg_price
FROM categories c
LEFT JOIN products p ON p.cat_id = c.cat_id
GROUP BY c.cat_id, c.cat_name;
```

**The revenue idiom** (used in labs 3, 5, 6, 7):
```sql
SUM(quantity * unit_price)   -- revenue of a line item = quantity × unit_price
```

**Fan-out warning from your PDF:** "you join order_items (one-to-many) — make sure you sum quantity*unit_price, not a per-order value, to avoid double counting." If you join orders→order_items and SUM an order-level column, each order's value is counted once per item row.

**Revenue per country — the 5-table chain (Q3):**
```sql
SELECT cu.country, SUM(oi.quantity * oi.unit_price) AS total_revenue
FROM customers cu
JOIN orders o      ON o.cust_id  = cu.cust_id
JOIN order_items oi ON oi.order_id = o.order_id
JOIN products p    ON p.prod_id  = oi.prod_id
JOIN categories c  ON c.cat_id   = p.cat_id
GROUP BY cu.country
ORDER BY total_revenue DESC;
```

**HAVING (Q4):**
```sql
SELECT c.cust_id, c.name, COUNT(o.order_id) AS num_orders
FROM customers c JOIN orders o ON o.cust_id = c.cust_id
GROUP BY c.cust_id, c.name
HAVING COUNT(o.order_id) > 3;         -- aggregate condition → HAVING, not WHERE
```

**Zeros for never-sold products (Q5):** `LEFT JOIN order_items ... COALESCE(SUM(quantity), 0)`.

**Date grouping (Q6):**
```sql
SELECT strftime('%Y-%m', order_date) AS month, SUM(...) AS total_revenue
FROM orders o JOIN order_items oi ON oi.order_id = o.order_id
GROUP BY month
HAVING SUM(...) > 15000;              -- filter on the aggregate → HAVING
```
SQLite date toolkit: `strftime('%Y', d)`, `strftime('%Y-%m', d)`, `JULIANDAY(a) - JULIANDAY(b)` = days between.

---

## 1.5 Subqueries (Lab 3, Part 2)

| Type | Shape | Example from your lab |
|---|---|---|
| **Scalar** | returns 1 value | products above overall avg price |
| **Correlated** | inner query references outer row | products above *their own category's* avg |
| **EXISTS** | tests "at least one row" | ordered in 2023 but not 2022 |
| **NOT EXISTS** | tests "no rows" | customers who never ordered; division |
| **IN / NOT IN** | membership | ⚠️ unsafe when NULLs possible |

```sql
-- Q8 scalar: above the overall average
SELECT prod_name, price FROM products
WHERE price > (SELECT AVG(price) FROM products);

-- Q9 correlated: above their OWN category's average
SELECT p1.prod_name, p1.price
FROM products p1
WHERE p1.price > (SELECT AVG(p2.price) FROM products p2
                  WHERE p2.cat_id = p1.cat_id);      -- the correlation

-- Q10: never ordered — and WHY NOT IN is risky (the 2-mark answer):
-- if the subquery yields a single NULL cust_id, every `x NOT IN (…)` is
-- UNKNOWN → the query silently returns nothing. NOT EXISTS has no such hole.

-- Q11: ordered in 2023 but NOT in 2022
SELECT c.name FROM customers c
WHERE EXISTS (SELECT 1 FROM orders o WHERE o.cust_id = c.cust_id
                AND strftime('%Y', o.order_date) = '2023')
  AND NOT EXISTS (SELECT 1 FROM orders o WHERE o.cust_id = c.cust_id
                AND strftime('%Y', o.order_date) = '2022');

-- Q12: the most expensive product(s) — `= MAX` handles ties, ORDER BY+LIMIT doesn't
SELECT prod_name, price FROM products
WHERE price = (SELECT MAX(price) FROM products);
```

**Relational division — "bought EVERY Books product" (Q13):**
```sql
SELECT c.name
FROM customers c
WHERE NOT EXISTS (                       -- there is no Books product...
    SELECT 1 FROM products p
    WHERE p.cat_id = (SELECT cat_id FROM categories WHERE cat_name = 'Books')
      AND NOT EXISTS (                   -- ...that this customer didn't buy
          SELECT 1 FROM order_items oi JOIN orders o ON o.order_id = oi.order_id
          WHERE oi.prod_id = p.prod_id AND o.cust_id = c.cust_id));
```
Read it as: **"no Books product exists that this customer has not bought."** To find the "closest" customer when none qualifies: join + `GROUP BY customer ORDER BY COUNT(DISTINCT prod_id) DESC LIMIT 1`.

---

## 1.6 CTEs and recursive CTEs (Lab 3, Part 3)

**CTE = a named subquery that makes complex SQL readable:**
```sql
WITH cust_revenue AS (
    SELECT o.cust_id, SUM(oi.quantity * oi.unit_price) AS revenue
    FROM orders o JOIN order_items oi ON oi.order_id = o.order_id
    GROUP BY o.cust_id
)
SELECT c.country, cu.name, cr.revenue
FROM cust_revenue cr
JOIN customers cu ON cu.cust_id = cr.cust_id
WHERE cr.revenue = (SELECT MAX(revenue) FROM cust_revenue c2
                    WHERE c2.cust_id IN
                      (SELECT cust_id FROM customers WHERE country = cu.country));
-- (cleaner: window function DENSE_RANK per country — see file 02)
```

**Recursive CTE — transitive prerequisites (Q15):**
```sql
WITH RECURSIVE prereq_of(course_id, prereq_id) AS (
    -- BASE: direct prerequisites
    SELECT course_id, prereq_id FROM prereq WHERE course_id = 'CS-347'
    UNION                                      -- UNION (not ALL) = dedup = termination
    -- STEP: prerequisites of prerequisites
    SELECT p.course_id, r.prereq_id
    FROM prereq p JOIN prereq_of r ON p.prereq_id = r.course_id
)
SELECT prereq_id FROM prereq_of;   -- checkpoint: returns CS-101
```
The three parts to name in an exam answer: **base case** (seed rows), **recursive step** (joins the CTE to itself), **termination** (UNION dedups so the working set shrinks / stabilizes).

---

## 1.7 Self-test (answers at the bottom)

1. Why can't you write `WHERE rank <= 2` when `rank` is computed by a window function in the same query?
2. A LEFT JOIN's row count is 30, the matching INNER JOIN's is 27. What do the 3 extra rows contain?
3. `SELECT d.dept_name, COUNT(*) FROM department d LEFT JOIN student s ON ... GROUP BY d.dept_name;` — why is a department with no students reported as 1, and what's the one-token fix?
4. Write the anti-join two ways: instructors who teach nothing.
5. In Q11's shape (in 2023, not 2022), why must the 2022 check use NOT EXISTS rather than a plain WHERE year ≠ '2022'?
6. What does `SELECT COUNT(*) FROM student, section;` return, conceptually?
7. In the division query, why does the inner NOT EXISTS reference both `p.prod_id` and `c.cust_id`?

<details><summary>Answers</summary>

1. Window functions are computed in the SELECT phase (step 5), after WHERE (step 2). Wrap in a CTE and filter in the outer query.
2. Rows from the left table with no match, whose right-hand columns are all NULL.
3. The unmatched left row still forms one row of NULLs, which COUNT(*) counts. Fix: `COUNT(s.id)` (a right-table column → NULLs skipped → 0).
4. `LEFT JOIN teaches t ON t.id = i.id WHERE t.id IS NULL` — or — `WHERE NOT EXISTS (SELECT 1 FROM teaches t WHERE t.id = i.id)`.
5. A customer may have orders in several years; WHERE ≠ '2022' only removes their 2022 rows, it doesn't prove they had none. NOT EXISTS proves absence across ALL their orders.
6. Every student paired with every section: COUNT(students) × COUNT(sections) — a Cartesian product.
7. It's the correlation: the "not bought" check must be per (product, customer) pair — the pair that would prove the customer incomplete.
</details>
