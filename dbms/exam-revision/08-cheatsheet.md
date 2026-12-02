# 08 — Final Cheat Sheet (read this right before the exam)

## Execution order (explains 90% of "why won't this run")
`FROM → WHERE → GROUP BY → HAVING → SELECT → ORDER BY → LIMIT`
→ alias/window functions unusable in WHERE; aggregate filters go in HAVING.

## The 10 SQL patterns
```sql
-- 1. Anti-join (rows with no match)
SELECT ... FROM a LEFT JOIN b ON ... WHERE b.key IS NULL;
-- 1b. NULL-safe version
SELECT ... FROM a WHERE NOT EXISTS (SELECT 1 FROM b WHERE b.a_id = a.id);

-- 2. Outer-join zeros (right-table filter goes in ON!)
LEFT JOIN bill b ON b.x = a.x AND b.status = 'paid'   → COALESCE(SUM(b.amount), 0)

-- 3. Revenue idiom        4. Top-1
SUM(quantity * unit_price)      ORDER BY cnt DESC, name ASC LIMIT 1;

-- 5. Top-N per group (3-step CTE)
WITH agg AS (SELECT g, m, SUM(x) s ... GROUP BY g, m),
ranked AS (SELECT *, DENSE_RANK() OVER (PARTITION BY g ORDER BY s DESC) rnk FROM agg)
SELECT ... WHERE rnk <= 2;

-- 6. Consecutive rows
LEAD(col) OVER (PARTITION BY p ORDER BY d)  →  filter WHERE next IS NOT NULL
LAG(col)  OVER (PARTITION BY p ORDER BY d)  →  previous row

-- 7. "Has EVERY x?" (division)
WHERE NOT EXISTS ( ... AND NOT EXISTS (...per (x, customer) pair...) )

-- 8. Recursive closure
WITH RECURSIVE r AS (base SELECT ... UNION recursive SELECT joining r) SELECT ...

-- 9. Self-join pairs, no mirrors
FROM t a JOIN t b ON a.dept = b.dept AND a.id < b.id

-- 10. CASE buckets
CASE WHEN x >= h THEN 'High' WHEN x >= m THEN 'Med' ELSE 'Low' END
```

## SQLite one-liners
`strftime('%Y-%m', d)` · `JULIANDAY(b) - JULIANDAY(a)` = days · `* 86400` = seconds ·
`ROUND(x,2)` · `x / 12.0` (float division!) · `x % 10 = 0 AND x <> 0` ·
`PRAGMA foreign_keys = ON;` (SQLite needs this every session)

## DDL recipe (design question)
- Multivalued attr → own table, composite PK · 1:N → FK on many side (`NOT NULL` if total)
- 1:1 → FK + `UNIQUE` · M:N (+ attributes) → junction table, composite PK, attrs live there
- ≥3 CHECKs, ≥1 DEFAULT · create referenced tables first / drop in reverse ·
  `ON DELETE CASCADE` (dependents) vs `RESTRICT` (protect)

## Transaction recipe
```python
try: conn.execute("BEGIN")
     validate (raise ValueError if business rule broken)
     write1; write2          # e.g. UPDATE copies / INSERT loans
     conn.commit(); return True
except: conn.rollback(); return False
```
Two writes together = atomicity; rollback in `except` undoes partial work. Proven by: failed borrow → no loan row, copies unchanged, even with RuntimeError injected between the writes.
**Injection:** `f"...LIKE '%{term}%'"` → attack `%' OR '1'='1' --` returns everything; `%' UNION SELECT ... FROM members --` leaks tables. Fix = placeholder `?`/`%s`. Rule: *never concatenate user input into SQL.*

## Slotted page (PAGE_SIZE 4096, little-endian)
```
header (num_slots u16, free_end u16) | slot dir (4B each: offset,length) | free | records ↓ from 4096
free_space = free_end − (4 + num_slots×4)        new_offset = free_end − len(record)
delete → slot = (0,0) tombstone (no renumber — RIDs must stay valid for indexes)
compact → extract live records first, repack from 4096 down, update offsets only
insert needs len + 4 CONTIGUOUS bytes (why compaction exists)
```

## Record format
```
[num_fields u16][NULL bitmap ⌈n/8⌉B][u16 END-offset per VARCHAR][fixed fields][varchar data]
bit i of NULL bitmap → byte i//8, mask 1<<(i%8), LSB first
VARCHAR k: start = var_start or offset[k-1]; end = offset[k]  → O(1) field access
Zhang (INT, VARCHAR, VARCHAR, SMALLINT) = 21 data + 7 overhead = 28 bytes
```

## Cost table (B pages) — with instant practice numbers
| Op | Heap | Sorted | Hashed |
|---|---|---|---|
| Point lookup | B/2 | ⌈log₂B⌉+1 | 1 |
| Range | B | matches only | all B |
| Insert | 2 | log₂B+shift | 2 (+overflow) |

B=512 → 256 / 10 / 1 · B=1024 → 512 / 11 / 1 · B=400 → 200 / 10 / 1 · B=2000 → 1000 / 12 / 1.
Workload → choice: point lookup → hash; ranges → sorted/B+tree; append-only log → heap.

## B+ tree (order n: ≤ n−1 keys/node; min ⌈n/2⌉−1 non-root)
- **Leaf split = COPY UP** (separator = right.keys[0], stays in leaf — it's data; fix next links).
- **Internal split = PUSH UP** (middle key leaves the level; children split [:mid+1]/[mid+1:] → children = keys+1 preserved).
- Root split = the ONLY height increase. Duplicate key → update value in place.
- Invariants: leaves same depth · keys sorted · no overfull · min keys · children=keys+1 · leaf chain sorted.
- Capacity: `N_max = n^(h−1)·(n−1)`; n=50,h=3 → 122,500. `N_min = 2·⌈n/2⌉^(h−2)·(⌈n/2⌉−1)`; n=50,h=3 → 1,200.
- Range scan: 1 descent + walk leaf `next` chain (1000 keys ≈ 22 visits vs 3000 searches).
- vs BST: BST(5000) height 13 random I/Os; B+tree n=50 height 3–4, fanout → ~1–3 I/Os.

## SQLite file facts
page p @ (p−1)×page_size · file ints are **big-endian** (your lab code: little) · every table/index = B-tree ·
page types: 2 int-idx, 5 int-tbl, 10 leaf-idx, 13 leaf-tbl · DELETE → freeblock chain (=tombstones) ·
VACUUM = compact() · DROP TABLE → freelist (file doesn't shrink)

## The trap checklist (30-second pre-exam read)
- [ ] Missing join condition → Cartesian product
- [ ] LEFT JOIN + WHERE on right table → silent INNER JOIN (move to ON)
- [ ] SUM over LEFT JOIN without COALESCE → NULL not 0
- [ ] COUNT(*) vs COUNT(col) vs COUNT(DISTINCT col)
- [ ] Integer division: `/12` vs `/12.0`
- [ ] NOT IN + NULL subquery → empty result (use NOT EXISTS)
- [ ] Window column filtered in same-level WHERE → wrap in CTE
- [ ] UNION (dedup, terminates recursion) vs UNION ALL
- [ ] PRAGMA foreign_keys = ON in SQLite
- [ ] f-string SQL = injection; use `?`/`%s`
- [ ] Composite keys: EVERY column in the ON clause
- [ ] B+ tree: leaf sep = copy; internal sep = push

*Good luck — you've built every one of these systems yourself. Trust the code you wrote.*
