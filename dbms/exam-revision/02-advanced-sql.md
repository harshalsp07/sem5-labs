# 02 — Advanced SQL: Window Functions, CTE Chains & Views (Labs 6–7)

Labs 6a (StreamFlix) and 7 (FinPay) exist purely to drill the "analytics" question types. Your own `lab-6/queries.sql` solutions are annotated below — recognize them, they may reappear with different data.

---

## 2.1 Window functions vs GROUP BY — the core idea

- **GROUP BY** collapses many rows into **one row per group**. You lose the individual rows.
- **Window functions** compute an aggregate **across** a set of rows but **keep every row**. Each row gets an extra computed column.

```sql
COUNT(*) OVER (PARTITION BY subscription_tier)   -- per-tier count, on every row
```

The general shape:

```sql
FUNCTION(expr) OVER (
    PARTITION BY col        -- optional: split rows into independent windows
    ORDER BY col            -- optional: gives order within the window (needed by RANK/LEAD/framing)
)
```

**The iron rule** (your PDFs literally print it): *you cannot filter on a window column in the same query's WHERE. Compute it in a CTE/subquery, then filter in the outer query.*

---

## 2.2 Ranking functions: ROW_NUMBER vs RANK vs DENSE_RANK

For totals 100, 100, 90:

| Function | Gives | Why |
|---|---|---|
| `ROW_NUMBER()` | 1, 2, 3 | arbitrary tie order, no ties |
| `RANK()` | 1, 1, 3 | ties share a rank, **gaps** after |
| `DENSE_RANK()` | 1, 1, 2 | ties share a rank, **no gaps** |

For "top 2 per group" you want **DENSE_RANK** — if two genres tie for 1st, DENSE_RANK still lets a third genre be ranked 2, so you never under-fill the top 2. (Labs 6 and 7 both specified DENSE_RANK.)

### Worked example — your actual Lab 6 Task 2 solution (top-2 genres per tier):
```sql
WITH genre_watch AS (                        -- STEP 1: aggregate first (plain GROUP BY)
    SELECT u.subscription_tier, c.genre,
           SUM(w.watch_time_minutes) AS total_watch_time
    FROM users u
    JOIN watch_history w ON u.user_id = w.user_id
    JOIN content c       ON w.content_id = c.content_id
    GROUP BY u.subscription_tier, c.genre
),
ranked_genres AS (                           -- STEP 2: rank within each tier
    SELECT subscription_tier, genre, total_watch_time,
           DENSE_RANK() OVER (PARTITION BY subscription_tier
                              ORDER BY total_watch_time DESC) AS genre_rank
    FROM genre_watch
)
SELECT * FROM ranked_genres                  -- STEP 3: filter OUTSIDE the window
WHERE genre_rank <= 2
ORDER BY subscription_tier ASC, genre_rank ASC;
```
This 3-step **aggregate → rank → filter** CTE chain is THE pattern. Rewrite it for any "top X per Y" question (top merchants per category in Lab 7, busiest doctors per clinic, etc.).

---

## 2.3 Aggregates as windows: market share & running totals

`SUM(...) OVER (PARTITION BY ...)` without `ORDER BY` = the **group total on every row** — perfect for shares and percentages (Lab 7 Task 2):

```sql
SUM(merchant_volume) OVER (PARTITION BY category)          -- category total
ROUND(merchant_volume * 100.0 / category_total_volume, 2)  -- market share %
```

With `ORDER BY` it becomes a **running/framing** total (Lab 4 PDF Q16):
```sql
SUM(monthly_orders) OVER (ORDER BY month)          -- running total
SUM(x) OVER (PARTITION BY g ORDER BY d
             ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)  -- explicit frame
MAX(total) OVER ()                                 -- over the WHOLE result set
```

---

## 2.4 LEAD / LAG — comparing consecutive rows

- `LEAD(col) OVER (PARTITION BY p ORDER BY d)` → the **next** row's value (later date)
- `LAG(col)` → the **previous** row's value
- Both return NULL at the boundary → filter `WHERE next IS NOT NULL` to drop it.

### Lab 6 Task 4 — session gap analysis:
```sql
WITH session_lead AS (
    SELECT w.watch_id, w.user_id, u.name, w.watch_date,
           LEAD(w.watch_date) OVER (PARTITION BY w.user_id
                                    ORDER BY w.watch_date) AS next_watch_date
    FROM watch_history w JOIN users u ON u.user_id = w.user_id
)
SELECT *,
    CAST(JULIANDAY(next_watch_date) - JULIANDAY(watch_date) AS INTEGER)
        AS days_until_next_session,
    CASE WHEN JULIANDAY(next_watch_date) - JULIANDAY(watch_date) >= 14
         THEN 'LONG INACTIVITY BREAK' ELSE 'NORMAL' END AS session_gap_flag
FROM session_lead
WHERE next_watch_date IS NOT NULL          -- exclude each user's last session
ORDER BY user_id, watch_date;
```

### Lab 7 Task 4 — velocity fraud detection (same pattern, seconds not days):
```sql
LAG() OVER (PARTITION BY sender_account_id ORDER BY txn_date, txn_time)  -- prev txn
CAST((JULIANDAY(txn_date || ' ' || txn_time)
   - JULIANDAY(prev_txn_date || ' ' || prev_txn_time)) * 86400 AS INTEGER)  -- seconds
-- flag: gap <= 300 AND (amount + prev_amount) >= 2000  → 'RAPID HIGH-VALUE VELOCITY'
```
`JULIANDAY` differences are in **days** → × 86400 for seconds, × 24 for hours.

---

## 2.5 Views (CREATE VIEW) — labs 6 & 7 both end with one

```sql
DROP VIEW IF EXISTS v_content_analytics;
CREATE VIEW v_content_analytics AS
SELECT c.content_id, c.title, c.genre, c.release_year, c.type,
       COALESCE(w.total_views, 0)                        AS total_views,
       ROUND(COALESCE(w.total_minutes, 0) / 60.0, 2)     AS total_watch_hours,
       ROUND(r.avg_rating, 2)                            AS avg_user_rating,   -- stays NULL if unrated
       COALESCE(r.rating_count, 0)                       AS rating_count
FROM content c
LEFT JOIN (SELECT content_id, COUNT(*) AS total_views,
                  SUM(watch_time_minutes) AS total_minutes
           FROM watch_history GROUP BY content_id) w
           ON w.content_id = c.content_id
LEFT JOIN (SELECT content_id, AVG(score) AS avg_rating,
                  COUNT(*) AS rating_count
           FROM ratings GROUP BY content_id) r
           ON r.content_id = c.content_id
WHERE c.release_year >= 2024;
-- verify: SELECT * FROM v_content_analytics ORDER BY total_watch_hours DESC;
```

**Two ideas they want you to state:**
1. **Pre-aggregate in derived tables, THEN join.** Joining raw `watch_history` AND raw `ratings` to `content` would fan out (3 watches × 4 ratings = 12 rows per title — a Cartesian per title) and corrupt every COUNT/SUM.
2. **LEFT JOIN keeps unwatched/unrated titles** (0 views; NULL rating). Filtering `release_year >= 2024` is on the LEFT table, so it's safe in WHERE.

A view = a saved query, no data stored; makes the INNER-vs-LEFT and fan-out decisions once, centrally.

---

## 2.6 The other Lab 7 tasks in one line each (know the shapes)

- **Task 1 cash flow:** classify each transaction by `sender vs receiver` account → conditional SUMs → `CASE WHEN net > 0 THEN 'Surplus' ...` → HAVING filter out zero-activity accounts.
- **Task 3 referral tree (recursive CTE):**
```sql
WITH RECURSIVE referral_tree(user_id, name, referral_depth, referral_chain) AS (
    SELECT user_id, name, 0, name FROM users WHERE referrer_id IS NULL   -- seeds
    UNION
    SELECT u.user_id, u.name, t.referral_depth + 1,
           t.referral_chain || ' -> ' || u.name                          -- path building
    FROM users u JOIN referral_tree t ON u.referrer_id = t.user_id
)
SELECT * FROM referral_tree WHERE referral_depth >= 1;
```
  Depth = counter +1 per level; path = string concatenation `||`; seed = `referrer_id IS NULL`.
- **Task 5 audit view:** users with `kyc_status != 'verified'` AND (a failed/reversed txn **OR** a risk alert ≥ 80) — combine two EXISTS with `OR`, wrap in a view, `COALESCE` the counts.

---

## 2.7 Self-test (answers at the bottom)

1. Why does "top 2 per group" need DENSE_RANK rather than RANK here?
2. Where must the `genre_rank <= 2` filter go, and why?
3. What does `SUM(x) OVER (PARTITION BY g)` (no ORDER BY) compute for each row?
4. LEAD vs LAG — which one gives you the *previous* date?
5. Why join pre-aggregated subtables into a view instead of raw fact tables?
6. In the velocity query, why × 86400?
7. In the recursive referral CTE, what stops it looping forever?

<details><summary>Answers</summary>

1. RANK leaves a gap after ties (1,1,3): two tied 1st-place rows would push the real 2nd-best to rank 3 and it would be wrongly excluded by `rank <= 2`. DENSE_RANK numbers without gaps (1,1,2).
2. In an outer query/CTE. Window functions are computed in the SELECT phase, after WHERE — a same-level WHERE can't see them.
3. The total of x for the row's whole partition, repeated on every row — i.e. the group total without collapsing rows.
4. LAG gives the previous row; LEAD gives the next.
5. Joining two independent 1:N fact tables fans out rows (m × n per key), corrupting COUNT/SUM. Aggregate each relationship separately, then join the 1-row-per-key results.
6. JULIANDAY differences are in days; a day has 86400 seconds.
7. The recursive step only produces a row for a child when its parent row exists; UNION dedups repeated (user, chain) pairs and the depth strictly increases, so the working set terminates once every user is reached.
</details>
