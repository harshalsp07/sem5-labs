# 07 — Practice Questions & Mock Exam

Do these with a timer. Answers at the bottom of each section — no peeking.

---

## PART A — Mock 2-hour lab exam (try this for real)

*Asume you're given a schema `university.db` (or the exam's fresh schema) and a terminal.*

**Q1 (4 marks, ~8 min).** Courses titled with "Database" that are NOT in the Comp. Sci. department — show course_id, title, dept_name, ordered by title.

**Q2 (5 marks, ~10 min).** For each department: the number of instructors and the average salary (rounded to 2 dp). Include departments with no instructors (show 0 and NULL→0 respectively).

**Q3 (6 marks, ~12 min).** Students who have taken a course but received NO grade yet (grade IS NULL) — join through takes/section, return student name, course title, semester, year.

**Q4 (7 marks, ~14 min).** The top 2 departments by TOTAL salaries paid (SUM of instructor salaries). Use DENSE_RANK in a CTE so ties at the top are both included.

**Q5 (6 marks, ~12 min).** Instructors who taught in BOTH 'Fall 2009' and 'Spring 2010' (same instructor, two semesters — think intersection/EXISTS or HAVING COUNT DISTINCT).

**Q6 (8 marks, ~15 min).** Transactions task: given table `enrollments(student_id, course_id, sec_id, seats_taken)` and `courses(course_id, capacity)`, write a Python function `enroll(conn, student_id, course_id)` that inside ONE transaction: checks seats remaining, raises ValueError if full, increments seats_taken, inserts the enrollment row, commits — and rolls back on any error, returning False.

**Q7 (4 marks, ~8 min).** Short answers:
(a) A file has B = 1024 pages. Point-lookup cost (page reads) in a heap file, a sorted file, and a hashed file?
(b) Why must a B+ tree leaf split COPY the separator up while an internal split PUSHES it up?

**Q8 (5 marks, ~10 min).** Given the slotted-page rules (header 4B, slots 4B each, records from byte 4096 downward): records b"AB" (2B), b"CDEF" (4B), b"G" (1B) are inserted in order. For each: the slot contents (offset, length) and the final free_end and free_space.

**Q9 (5 marks, ~10 min).** ER task: "A garage employs mechanics; each mechanic works at exactly one garage. A customer can book many services; each service is for one car, performed by one mechanic, and generates exactly one invoice with items (each item = a part + quantity used)." List the entities, the M:N relationship with its attributes, the two 1:1s, and write the junction-table DDL.

### Expected shape of answers
```sql
-- Q1
SELECT course_id, title, dept_name FROM course
WHERE title LIKE '%Database%' AND dept_name <> 'Comp. Sci.'
ORDER BY title;

-- Q2
SELECT d.dept_name,
       COUNT(i.id) AS num_instructors,
       COALESCE(ROUND(AVG(i.salary), 2), 0) AS avg_salary
FROM department d LEFT JOIN instructor i ON i.dept_name = d.dept_name
GROUP BY d.dept_name;

-- Q3
SELECT s.name, c.title, t.semester, t.year
FROM takes tk
JOIN student s  ON s.id = tk.id
JOIN section  t ON t.course_id = tk.course_id AND t.sec_id = tk.sec_id
               AND t.semester = tk.semester AND t.year = tk.year
JOIN course   c ON c.course_id = tk.course_id
WHERE tk.grade IS NULL;

-- Q4
WITH dept_sal AS (
    SELECT dept_name, SUM(salary) AS total FROM instructor GROUP BY dept_name),
ranked AS (
    SELECT dept_name, total,
           DENSE_RANK() OVER (ORDER BY total DESC) AS rnk
    FROM dept_sal)
SELECT dept_name, total FROM ranked WHERE rnk <= 2;

-- Q5 (one way)
SELECT i.name FROM instructor i
WHERE EXISTS (SELECT 1 FROM teaches t WHERE t.id = i.id
                AND t.semester='Fall' AND t.year=2009)
  AND EXISTS (SELECT 1 FROM teaches t WHERE t.id = i.id
                AND t.semester='Spring' AND t.year=2010);
-- or: GROUP BY i.id HAVING COUNT(DISTINCT (semester, year)) matching both
```

**Q6 sketch:** `BEGIN` → SELECT capacity vs seats_taken → `if seats_taken >= capacity: raise ValueError` → UPDATE seats → INSERT enrollment → `commit(); return True` → `except: rollback(); return False`. The two writes (seats + enrollment) are atomic for the same reason as borrow_book.

**Q7.** (a) 512 / ⌈log₂1024⌉+1 = 10+1 = **11** / **1**. (b) leaf separator = real data (must stay in the leaf or records vanish); internal separator = pure routing (must leave, or children = keys+1 breaks and routing is ambiguous).

**Q8.** slot0 = (4094, 2) [AB @4094], slot1 = (4090, 4) [CDEF @4090], slot2 = (4089, 1) [G @4089]. free_end = 4089, free_space = 4089 − (4 + 3×4) = **4073**.

**Q9.** Entities: garage, mechanic (works_at garage, 1:N total), customer, car, service (entity linking customer+car+mechanic), invoice (1:1 with service), part, service_item (M:N service–part with attribute quantity) → junction:
```sql
CREATE TABLE service_item (
    service_id INTEGER NOT NULL REFERENCES service(service_id),
    part_id    INTEGER NOT NULL REFERENCES part(part_id),
    quantity   INTEGER NOT NULL CHECK (quantity > 0),
    PRIMARY KEY (service_id, part_id));
```

---

## PART B — Rapid-fire concept questions (answers below)

1. What is the atomic unit of disk transfer in a DBMS?
2. Two things a transaction's commit guarantees.
3. The single clause that turns a Cartesian product into a join?
4. `COUNT(*)` vs `COUNT(col)` vs `COUNT(DISTINCT col)`?
5. Why is `NOT IN` risky and what's the safe replacement?
6. A LEFT JOIN's WHERE-clause filter on the right table does what? Where should it go?
7. What do tombstones preserve, and what structure depends on that?
8. free_space formula for a slotted page?
9. Cost of: heap point lookup, sorted point lookup, hashed point lookup (in B)?
10. Why can't a hash index answer range queries?
11. B+ tree order n: max keys per node? min per non-root node?
12. What breaks if `children ≠ keys + 1` in an internal node?
13. Which two SQLite-vs-PostgreSQL differences did your lab app need?
14. What's in the NULL bitmap of a 10-field record, and which bit is field 7?
15. 1NF violation example and its fix?
16. Fan trap in one sentence?
17. What does VACUUM do that DROP TABLE doesn't?
18. `UNION` vs `UNION ALL` — and which one do recursive CTEs need?
19. What does `strftime('%Y-%m', d)` give?
20. The three CTE-chain steps for "top-2 per group"?
21. Why are B+ tree leaves linked?
22. Zhang record: how many bytes for (128,'Zhang','Comp. Sci.',102) with schema (INT, VARCHAR, VARCHAR, SMALLINT), and how much is overhead?
23. What did the "boom" experiment in lab 4 prove?
24. In your heap-file scan, why a generator?
25. One reason sorted files make inserts expensive and what real DBs use instead?

### Answers
1. The page (fixed-size block, e.g. 4096 B). 2. Either all writes are permanent (atomicity) and they survive crashes (durability); lab context: all-or-nothing. 3. A join condition (WHERE/ON). 4. Rows (incl. NULL-duplicates) / non-NULL values / unique non-NULL values. 5. One NULL in the subquery result makes every comparison UNKNOWN → empty result; use NOT EXISTS. 6. Silently converts it to an INNER JOIN; put the condition in the ON clause. 7. Slot numbers (RIDs); secondary indexes/B+ trees store RIDs. 8. free_end − (4 + num_slots×4). 9. ~B/2, ⌈log₂B⌉+1, ~1. 10. Hashing scatters consecutive keys across buckets — a range must visit every bucket. 11. order−1; ⌈order/2⌉−1. 12. The routing structure: a key would have the wrong number of child ranges — search/descent becomes ambiguous (invariant violation). 13. Placeholder ?→%s and the connection string. 14. ⌈10/8⌉ = 2 bytes; field 7 → byte 0 (7//8), bit 7 → mask 1<<7 = 0x80. 15. Comma-separated drug list on prescription; fix = junction table. 16. Two chained 1:N relationships that wrongly imply an M:N between the far ends. 17. VACUUM rebuilds/repacks the file (compacts pages, drops freelist); DROP TABLE only moves pages to the freelist — file stays the same size. 18. UNION dedups (and gives recursive CTEs their termination); UNION ALL keeps duplicates (faster). 19. e.g. '2026-03' — year-month string. 20. Aggregate CTE → ranking CTE (DENSE_RANK OVER (PARTITION BY … ORDER BY …)) → outer filter (rank ≤ 2). 21. To walk consecutive leaves for range scans after a single descent. 22. 28 bytes; 7 bytes overhead (2 num_fields + 1 bitmap + 2×2 offsets) over 21 data bytes. 23. Atomicity — a mid-transaction crash still leaves the DB unchanged thanks to rollback. 24. O(1) memory, streams page-by-page, allows early termination. 25. Appends always hit the last (full) page → deep overflow chains / shifting; real DBs use B+ trees with splits and 70–80% fill.
