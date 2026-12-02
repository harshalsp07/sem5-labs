# DBMS Lab Exam — Revision Pack (2-Hour Lab Exam)

Covers: Lab 1–8 from your course folder. Read top to bottom the night before; the last section has a minute-by-minute 2-hour game plan.

---

## 0. The 10-Minute Big Picture

The course builds a DBMS bottom-up. Every lab is one layer:

| Lab | Topic | One-liner |
|---|---|---|
| 1 | SQLite basics | Create DB, tables, insert, simple SELECT |
| 2 | **SQL joins** | University schema — INNER/LEFT joins, anti-joins, self-joins |
| 3 | **SQL aggregation + subqueries** | Store schema — GROUP BY, HAVING, EXISTS, CTEs, recursion |
| 4 | **Transactions + security** | Library app — COMMIT/ROLLBACK, SQL injection, parameterized queries |
| 5 | **ER → relational design** | Clinic — multivalued attrs, 1:1 via UNIQUE, M:N junction tables, normalization |
| 6 | **Window functions + views** | StreamFlix — RANK/LEAD, CTE chains, analytics views |
| 7 | **File organizations** | FinPay schema + cost model: Heap vs Sorted vs Hashed |
| 7a | **Heap file + slotted pages** | Page layout, RID, tombstones, compaction |
| 7b | **Record format + file orgs + SQLite internals** | Encode/decode records, I/O cost formulas |
| 8 | **B+ tree index** | Search, insert, splits (copy-up vs push-up), range scan |

**Golden rule of the course:** everything is about *pages on disk*. A query is fast or slow depending on **how many pages (I/Os) it reads**.

---

## 1. SQL Labs (2, 3, 5, 6) — Core Patterns You MUST Memorize

### Pattern 1: The anti-join ("find X that has no Y")
```sql
-- Sections with no instructor
SELECT s.*
FROM section s
LEFT JOIN teaches t ON s.course_id = t.course_id
                   AND s.sec_id = t.sec_id
                   AND s.semester = t.semester
                   AND s.year = t.year
WHERE t.id IS NULL;
```
⚠️ **Trap:** test a **right-table** column for NULL. If you test a left-table column it silently becomes an INNER JOIN.
Safer modern form: `WHERE NOT EXISTS (SELECT 1 FROM teaches t WHERE ...)`. `NOT IN` is dangerous if the subquery can return NULL (compares become UNKNOWN → returns nothing).

### Pattern 2: Aggregation with zeros for missing groups
```sql
-- Revenue per clinic, including clinics with 0 revenue
SELECT c.clinic_id, c.name, COALESCE(SUM(b.amount), 0) AS revenue
FROM clinic c
LEFT JOIN appointment a ON a.clinic_id = c.clinic_id
LEFT JOIN bill b ON b.appointment_id = a.appointment_id
                AND b.status = 'paid'      -- filter goes in ON, not WHERE!
GROUP BY c.clinic_id, c.name;
```
⚠️ **Trap:** putting `b.status='paid'` in WHERE turns LEFT JOIN into INNER JOIN. Filters on the right table of a LEFT JOIN go in the **ON** clause.
Also remember: `COUNT(col)` skips NULLs, `COUNT(*)` doesn't. Use `COUNT(DISTINCT x)` after joins that fan out rows.

### Pattern 3: Top-N per group (window functions)
```sql
WITH genre_watch AS (
  SELECT u.subscription_tier, c.genre, SUM(w.watch_time_minutes) AS total
  FROM watch_history w
  JOIN users u USING (user_id)
  JOIN content c USING (content_id)
  GROUP BY u.subscription_tier, c.genre
),
ranked AS (
  SELECT *, DENSE_RANK() OVER (PARTITION BY subscription_tier
                               ORDER BY total DESC) AS rnk
  FROM genre_watch
)
SELECT * FROM ranked WHERE rnk <= 2;
```
Simple top-1: `ORDER BY count DESC LIMIT 1`. Tie-break: `ORDER BY count DESC, name ASC`.

### Pattern 4: "Bought every X" (relational division — double NOT EXISTS)
```sql
-- Customers who bought EVERY product in Books category
SELECT c.name FROM customers c
WHERE NOT EXISTS (                       -- no Books product exists that...
  SELECT 1 FROM products p
  WHERE p.cat_id = (SELECT cat_id FROM categories WHERE cat_name='Books')
    AND NOT EXISTS (                     -- ...this customer didn't buy it
      SELECT 1 FROM order_items oi JOIN orders o ON o.order_id = oi.order_id
      WHERE oi.prod_id = p.prod_id AND o.cust_id = c.cust_id));
```

### Pattern 5: Recursive CTE (transitive closure)
```sql
WITH RECURSIVE prereq_of(course_id, prereq_id) AS (
  SELECT course_id, prereq_id FROM prereq          -- base case
  UNION                                            -- UNION (not ALL) → terminates
  SELECT p.course_id, r.prereq_id
  FROM prereq p JOIN prereq_of r ON p.prereq_id = r.course_id
)
SELECT * FROM prereq_of WHERE course_id = 'CS-101';
```

### Pattern 6: Row comparisons between rows (LEAD)
```sql
WITH w AS (
  SELECT user_id, watch_date,
         LEAD(watch_date) OVER (PARTITION BY user_id ORDER BY watch_date) AS nxt
  FROM watch_history
)
SELECT user_id, CAST(JULIANDAY(nxt) - JULIANDAY(watch_date) AS INTEGER) AS gap_days
FROM w
WHERE nxt IS NOT NULL AND JULIANDAY(nxt) - JULIANDAY(watch_date) >= 14;
```

### Pattern 7: CASE bucketing
```sql
SELECT name, salary,
  CASE WHEN salary >= 90000 THEN 'High'
       WHEN salary >= 60000 THEN 'Medium'
       ELSE 'Low' END AS band
FROM instructor;
```

### Date/string functions (SQLite-specific — memorize these!)
- `strftime('%Y', d)`, `strftime('%Y-%m', d)` → year, year-month
- `JULIANDAY(d2) - JULIANDAY(d1)` → days between dates
- `LIKE '%System%'`, `NOT LIKE`, `IN (...)`, `BETWEEN a AND b`
- `ROUND(x, 2)`, `x / 12.0` (must be a float or it's integer division!)
- `tot_cred % 10 = 0` (modulo filter)

### DDL you must be able to write from memory
```sql
CREATE TABLE prescription (
  prescription_id INTEGER PRIMARY KEY,
  appointment_id INTEGER NOT NULL UNIQUE REFERENCES appointment(appointment_id),  -- 1:1!
  ...
);
CREATE TABLE prescription_drug (                 -- M:N junction table
  prescription_id INTEGER REFERENCES prescription(prescription_id),
  drug_id INTEGER REFERENCES drug(drug_id),
  dosage TEXT, duration TEXT,                    -- relationship attributes live here
  PRIMARY KEY (prescription_id, drug_id));
-- Multivalued attribute → own table with composite PK + ON DELETE CASCADE
-- DROP TABLE children first, parents last (reverse FK order); PRAGMA foreign_keys = ON;
```
**ER mapping rules (lab 5):** strong entity → table; multivalued attr → separate table; 1:1 → FK + `UNIQUE`; 1:N → FK on the "many" side; M:N → junction table holding relationship attributes; total participation → `NOT NULL` FK.

---

## 2. Lab 4 — Transactions, Atomicity, SQL Injection

### The borrow_book transaction (know this cold)
```python
try:
    conn.execute("BEGIN")
    copies = ... SELECT copies FROM books WHERE book_id=? ...
    if copies <= 0:
        raise ValueError("out of stock")     # → except → rollback
    conn.execute("UPDATE books SET copies = copies - 1 WHERE book_id=?", ...)
    conn.execute("INSERT INTO loans (book_id, member_id) VALUES (?, ?)", ...)
    conn.commit()
    return True
except Exception:
    conn.rollback()      # undoes BOTH writes — atomicity
    return False
```
**Why two writes must be atomic:** decrement copies + insert loan must both happen or neither. Otherwise copies and loans disagree → inconsistent catalog.
**Proof of atomicity:** borrowing a 0-copies book returns False, adds no loan row, copies stays 0. Even a `RuntimeError("boom")` injected *between* the two writes leaves the DB unchanged — rollback undoes the UPDATE.

### SQL injection
```python
# VULNERABLE — string concatenation:
f"SELECT * FROM books WHERE title LIKE '%{term}%'"
# Attack:  x' OR '1'='1   →  WHERE title LIKE '%x' OR '1'='1%'  → all rows!

# SAFE — parameterized (placeholder):
conn.execute("SELECT * FROM books WHERE title LIKE ?", (f"%{term}%",))
```
The attack string is treated as **literal text**, never parsed as SQL. **Rule: never concatenate user input into SQL — always use placeholders.**

### SQLite vs PostgreSQL migration
Only two changes: placeholder `?` → `%s`, and the connection string. Same SQL logic otherwise.

---

## 3. Storage Labs (7a, 7b) — Page Layout & File Organizations

### Slotted page (lab 7a) — draw this diagram in the exam
```
4096-byte page, little-endian:
┌────────────┬───────────────────────────┬─────►  bytes grow
│ num_slots  │ slot0 slot1 slot2 ...     │  ← slot directory, forward (each 4B: offset, length)
│ free_end   │ (2B) (2B) ...             │
├────────────┴───────────────────────────┤
│              FREE SPACE                │   free_space = free_end − (4 + num_slots×4)
├────────────────────────────────────────┤
│        [rec C][rec B][rec A]           │  ← records, backward from byte 4096
└────────────────────────────────────────┘
```
- **RID = (page_id, slot_no)** — the address other structures store.
- **Insert:** write record just below `free_end`, append slot, bump header.
- **Delete = tombstone:** overwrite slot with `(0,0)`, keep `num_slots`. Why not renumber? External indexes hold RIDs — renumbering breaks them. O(1), RID-stable.
- **Compact:** stage live records, rewrite them tightly at page end, update slot offsets only (slot numbers unchanged), reset `free_end`. Needed because insert needs **contiguous** space, not just total free bytes.
- **HeapFile.insert:** first-fit scan over pages; if no page fits, append a new page. **scan:** generator, page-by-page, skip tombstones → only 1 page in memory at a time.

### Record format (lab 7b) — variable-length encoding
```
[num_fields u16][NULL bitmap ⌈n/8⌉ bytes][offset array: 1 u16 per VARCHAR][fixed fields][varchar data]
```
- `INT` `<i` 4B, `SMALLINT` `<h` 2B, `FLOAT` `<d` 8B, `CHAR(n)` = exactly n bytes space-padded, `VARCHAR` = variable.
- NULL → set bit i in bitmap (LSB first), fixed slot stays zero-filled; NULL VARCHAR contributes 0 bytes.
- Example: `(128,"Zhang","Comp. Sci.",102)` = **28 bytes** = 21 data + 7 overhead (2 num_fields + 1 bitmap + 4 offsets). CHAR(20) version = 46 bytes.
- Fixed-length: O(1) field access, in-place updates, wasteful for sparse/variable data. Variable: compact, must chase offsets.

### Cost formulas — THE most likely theory question
Let **B** = number of pages, records fixed size, ~R records/page:

| Operation | Heap | Sorted | Hashed |
|---|---|---|---|
| Point lookup (equality) | **B/2** | **⌈log₂B⌉ + 1** | **≈ 1** |
| Range scan | B | matches + leading pages | **B** (worst!) |
| Insert | 2 (find last page + write) | ~log₂B + shift/overflow | ~2 (bucket + write) |
| Delete | B/2 + 1 | log₂B + 1 | 2 |

**Measured in your report** (N=4000, 10 rec/page, B=400): Heap lookup 210.7 (≈B/2), Sorted 9.7 (≈log₂400+1=10), Hashed 1.0. N=20000: 1002.6 / 12.0 / 1.0. The formulas match — be able to say that.

**Which org for which workload?**
- Point lookup by key (user_id) → **Hashed** (~1 I/O)
- Range queries (orders between dates) → **Sorted** / B+ tree
- Append-only log / full scans → **Heap** (O(1) inserts)
- Why not sorted for inserts? Sequential appends always hit the **last full page** → deep overflow chains → 16.5 I/Os avg. Real systems use **B+ trees** (splits, 70–80% fill).

### SQLite file internals (peek_sqlite)
- Page p lives at byte `(p−1) × page_size`; header = bytes 0–99 of page 1; **integers are big-endian** (your lab code was little-endian — contrast!).
- Every table/index is a B-tree. Page types: 2 = interior index, 5 = interior table, 10 = leaf index, 13 = leaf table. Cells packed from page end; cell pointer array after the 8B (leaf) / 12B (interior) page header.
- DELETE → cell pointers removed, bytes become a **freeblock chain** (= your tombstones). VACUUM → like `Page.compact()`. DROP TABLE → pages go to a **freelist**, file doesn't shrink; only VACUUM rebuilds the file.

---

## 4. Lab 8 — B+ Tree

### Invariants (be able to list & check)
1. All leaves at the **same depth** (perfectly balanced).
2. Keys sorted within every node; leaf chain globally sorted (`next` pointers).
3. Node holds ≤ **order − 1** keys.
4. Non-root nodes hold ≥ **⌈order/2⌉ − 1** keys.
5. Internal node: `len(children) == len(keys) + 1`.
6. Tree grows **only at the root**.

### The two splits — most-asked exam question
- **Leaf split → COPY UP:** split pairs in half; separator = `right.keys[0]` is **copied** to the parent but **stays in the leaf** (it's real data). Fix `next` links: `right.next = leaf.next; leaf.next = right`.
- **Internal split → PUSH UP:** middle key **moves up** (removed from this level); left keeps `keys[:mid]`, right gets `keys[mid+1:]`; children split `[:mid+1]` / `[mid+1:]` so the `children = keys + 1` invariant holds.
- **Why:** pushing up a leaf separator would delete real data from leaf level (lookups/range scans miss it). Copying up an internal separator would duplicate a routing key and break `children = keys+1`.
- Insert into existing key → **update value in place** (no duplicate keys).

### Capacity math (know these two formulas)
With order **n**, height **h**:
- Max keys: `N_max = n^(h−1) × (n−1)` → for n=50, h=3: **50² × 49 = 122,500**; h=4: 6,125,000.
- Min keys (h≥2): `N_min = 2 × ⌈n/2⌉^(h−2) × (⌈n/2⌉ − 1)` → n=50, h=3: **1,200**.
- So 5,000 keys with order 50: fits at h=3, never exceeds h=4 (your test asserts `height <= 4`).

### B+ tree vs balanced BST (why DBs use B+ trees)
BST on 5000 keys = height ~13 → up to 13 random disk I/Os (~130 ms at 10 ms/seek). B+ tree order 50 = 3–4 levels, upper levels cached → ~1 physical I/O. **High fanout keeps the tree shallow = fewer disk seeks.**

### Range scan
One descent to find leaf containing `lo`, then **walk the leaf `next` chain** yielding in-range pairs; stop at first key `> hi`. 1000 matching records ≈ 22 node visits vs 3000 visits doing 1000 individual searches — **>100× fewer**, and leaf-walk is sequential I/O.

---

## 5. Likely Exam Questions for a 2-Hour Lab Exam

Based on what your labs practiced, expect a mix like this (with time budget):

### Section A — SQL queries (~50–60 min, the bulk)
Given a fresh schema + data (they'll give you `schema.sql`), write queries:
1. **Easy single-table** (2–3 min each): SELECT with WHERE, DISTINCT, ORDER BY + LIMIT 3, LIKE, arithmetic (`salary/12.0`), modulo.
2. **Multi-table join** (5 min): 3–4 table join chain, composite-key ON conditions. *They love 5-hop chains like patient→appointment→prescription→drug.*
3. **GROUP BY + HAVING** (5 min): revenue per category/country, `SUM(quantity*unit_price)`, customers with >3 orders, `COUNT(DISTINCT)`.
4. **LEFT JOIN + COALESCE zeros** (5 min): "include ALL clinics/departments, show 0 if none" — the ON-vs-WHERE trap.
5. **Anti-join** (5 min): "students who never appointed", "instructors who teach nothing" — LEFT JOIN…IS NULL or NOT EXISTS.
6. **Top-N per group** (7 min): window function CTE or `ORDER BY … LIMIT 1`.
7. **Correlated subquery / EXISTS combo** (7 min): "ordered in 2023 but NOT in 2022".
8. **"Every X" division query** (7 min): double NOT EXISTS (only if it's a hard paper).
9. **Recursive CTE** (7 min): referral chain / prerequisites (lab7's FinPay schema with `referrer_id` is literally built for this and its queries.sql is empty — suspicious!).
10. **CREATE TABLE with constraints** (5–7 min): FKs, CHECK, UNIQUE for 1:1, junction table for M:N, ON DELETE CASCADE/RESTRICT.

### Section B — Transactions / app modification (~15–25 min)
- "Two operations must happen together — write the transaction with rollback" (borrow/return, transfer money between accounts — **a bank transfer is the classic**: debit A, credit B, commit; rollback on any error).
- "Here's a vulnerable query — show an injection attack string and fix it with placeholders."
- Predict-the-output: "this borrow fails — what is in the table afterwards?" (answer: unchanged).

### Section C — Storage / indexing (~20–30 min, likely short answers)
- **Draw the slotted page layout** after 3 inserts and 1 delete (label header, slots, tombstone, record bytes).
- **Cost calculation:** "File has B=512 pages. Lookup cost in heap? sorted? hashed?" → 256 / ⌈log₂512⌉+1=10 / 1. **Practice arithmetic for powers of 2.**
- "Which file organization for this workload and why?" (3-line justification).
- **B+ tree trace:** insert keys into order-4 tree, show splits — **be able to draw the tree after each split** and say copy-up vs push-up.
- Encode a record: "schema (INT, VARCHAR, SMALLINT), value (5,'Hi',NULL) — how many bytes, what's in the NULL bitmap?" (bitmap bit 2 set).
- "Why does a B+ tree beat a BST on disk?" (fanout → shallow → fewer I/Os).

### Question styles they use (from your lab PDFs)
- "Write a query that…" (most of the paper)
- "Show/explain what happens when…" (rollback, tombstone, split)
- "Why is X needed?" (compaction, parameterized queries, UNION vs UNION ALL, copy-up)
- "Compare/measure" (INNER vs LEFT row counts, cost formulas vs measured)

---

## 6. 2-Hour Time Strategy

| Time | What |
|---|---|
| 0:00–0:05 | Read the WHOLE paper. Open the schema, run `.schema` / look at table list + row counts. Note which questions are worth the most. |
| 0:05–1:05 | SQL queries. Do them **in order of confidence**, not paper order. Test every query against the data before moving on — a wrong-rows query scores 0 even if syntax is perfect. |
| 1:05–1:30 | Transaction/app task. Wrap writes in try/commit/except-rollback. Test the failure case explicitly. |
| 1:30–1:55 | Storage/B+ tree section. Draw diagrams — they're fast marks. Double-check cost formulas: B/2, log₂B+1, 1. |
| 1:55–2:00 | Sanity pass: did every query return sensible-looking rows (no 0 rows where data exists, no exploded row counts from missing join conditions)? |

### Instant-fail traps checklist
- [ ] Join condition missing → Cartesian product (row count = product of tables)
- [ ] LEFT JOIN + WHERE on right table → silently INNER JOIN (put it in ON)
- [ ] SUM over LEFT JOIN without COALESCE → NULL instead of 0
- [ ] COUNT(col) vs COUNT(*) vs COUNT(DISTINCT col) — pick deliberately
- [ ] Integer division `salary/12` vs `salary/12.0`
- [ ] `NOT IN` with possibly-NULL subquery → returns nothing; use NOT EXISTS
- [ ] Forgetting `PRAGMA foreign_keys = ON` in SQLite → FKs not enforced
- [ ] Window function in WHERE → illegal; wrap in CTE/subquery first
- [ ] UNION vs UNION ALL (dedup vs keep; UNION terminates recursive CTEs)
- [ ] Placeholders `?`/`%s` — never f-string user input into SQL

Good luck tomorrow 🎯 — the single highest-value things to re-practice by hand: (1) a LEFT JOIN anti-join, (2) GROUP BY + HAVING revenue query, (3) a DENSE_RANK top-N CTE, (4) borrow_book with rollback, (5) one B+ tree order-4 insert sequence with a leaf split and a root split.
