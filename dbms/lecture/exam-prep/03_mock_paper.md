# Mock Examination — DBMS Internals (Module III)

**Course:** CSL303 / B24CS016 — Database Management Systems
**Scope:** Lectures 19–26 (Storage, Files, Indexes, Buffer Pool, Execution)
**Time:** 3 hours · **Maximum marks: 100**

---

## Instructions

1. Attempt **all** questions. Marks are indicated in brackets.
2. For all numerical questions, **show every step** — method carries marks.
3. Assume 4 KB pages and "one page I/O = one read or write of one page"
   unless stated otherwise.
4. Notation: N = table size in pages, B = buffer pool frames, R = number of runs,
   n = B+tree order (maximum keys per node).
5. Suggested time budget: Part A ≈ 25 min, Part B ≈ 75 min, Part C ≈ 55 min,
   Part D ≈ 25 min. Keep 10 min for review.
6. Closed book. Attempt from memory first, then grade yourself against
   `02_answer_key.md` and the question bank.

---

## Part A — Short Answer (10 × 2 = 20 marks)

**A1.** Give the access latencies of RAM, SSD, and HDD, and state the RAM→HDD ratio.

**A2.** State the default page sizes of PostgreSQL, SQLite, and MySQL InnoDB.

**A3.** Write the RID of a record and name PostgreSQL's equivalent term.

**A4.** What does a tombstone (0xFFFF) in a slot mean, and which operation writes it?

**A5.** Fill in: heap point lookup = ____, sorted point lookup = ____, hashed point
lookup = ____ (in page-I/O terms).

**A6.** An 8 KB page holds 8-byte keys and 8-byte child pointers. Estimate the B+tree
fanout.

**A7.** In extendible hashing, when a bucket overflows with local depth p and global
depth d, state the two possible actions depending on p vs d.

**A8.** Name the three fields a buffer pool frame header tracks, and the purpose of each.

**A9.** Write the three-method interface every Volcano iterator implements.

**A10.** In external merge sort, what is the merge fan-in in one pass, and why is one
buffer reserved?

---

## Part B — Structured Questions (5 × 8 = 40 marks)

**B1. The physical layer end-to-end.** (8)
(a) Explain why the ~9 ms positioning cost of a disk read forces page-based I/O,
using the 8 KB transfer figure. (3)
(b) Give the two reasons a DBMS implements its own buffer pool rather than trusting
the OS page cache. (3)
(c) State the internalization principle and the simple nested-loop-join cost formula
in terms of B(R) and B(S). (2)

**B2. Slotted pages.** (8)
(a) Draw a slotted page: header, slot array, records, free space — showing the
direction each region grows and what a slot entry stores. (3)
(b) Record C in page P, slot 2 is compacted from offset 4086 to 4091. Does its RID
change? What exactly is updated? Why do secondary indexes keep working? (3)
(c) An UPDATE grows a record beyond its page. Describe the forwarding-pointer
strategy and the cost it avoids. (2)

**B3. B+tree structure and operations.** (8)
(a) State the occupancy invariants (max/min keys) for internal nodes, leaves, and the
root of an order-n tree. (3)
(b) Copy-up vs push-up: why does a leaf split copy the separator while an internal
split pushes it? (3)
(c) Why is redistribution always preferred over merging on underflow? (2)

**B4. Index selection.** (8)
A web app runs the hot query
`SELECT order_id, total FROM orders WHERE customer_id = 1042 AND status = 'shipped' AND order_date >= '2026-01-01' ORDER BY order_date;`
The orders table has 50 million rows; `status` takes 3 distinct values.
(a) Design the composite B+tree index (column order!) and justify each position. (4)
(b) Why should you probably **not** index `status`? (2)
(c) Rewrite the query's index so that it becomes an index-only scan, and name the
property that makes the scan index-only. (2)

**B5. External merge sort.** (8)
(a) Derive the two-pass sorting limit N ≤ B(B−1). (4)
(b) N = 100,000 pages, B = 101: compute runs after pass 0, merge passes, and total
I/O cost. (4)

---

## Part C — Long Answer (2 × 15 = 30 marks)

**C1. Design: from schema to physical layout.** (15)
You are building a mini-DBMS (Lab 7–9 style) for a university database: tables
`student(id, name, email, dept_name, tot_cred)` (1 M rows) and
`enrollment(s_id, c_id, semester, grade)` (20 M rows). The workload is:
- point lookup of a student by id (very frequent),
- enrollment lookups by s_id (very frequent),
- range scan of enrollments for one student ordered by semester,
- weekly batch INSERT of 500,000 enrollments.

(a) Choose a file organization for each table and justify against the
heap/sorted/hash trade-off table. (4)
(b) Design the slotted-page record layout for `student`: header contents, NULL
bitmap, column ordering for alignment, and endianness choice. (4)
(c) Design the indexes: state every index you would create, its column order, and
whether it is dense/sparse and clustered/secondary. Include at least one covering
index. (4)
(d) Identify the write-tax consequence of your index set for the weekly batch insert,
and state which index (if any) you would drop. (3)

**C2. Buffer pool and execution.** (15)
A reporting query sequentially scans a 10,000-page table while OLTP queries keep
a hot working set of ~40 index/catalog pages cached. The buffer pool has 100 frames,
Clock replacement.
(a) Trace the damage: explain precisely how the scan causes sequential flooding under
this configuration. (4)
(b) Explain the Clock algorithm's mechanics (usage bit, second chance, hand) and its
worst-case inspection cost across B frames. (4)
(c) Name and explain two defenses (LRU-K / 2Q / ring buffer / MRU) and how each
protects the hot set. (4)
(d) The scan's output feeds an ORDER BY on a column with random values. The buffer
pool has 120 frames. Compute: runs after pass 0, merge passes, and total I/O cost.
Can this sort finish in two passes? (3)

---

## Part D — Analysis Challenge (1 × 10 = 10 marks)

**D1. The DBA's dilemma.** (10)
A startup's DBA reports three symptoms after migrating to production:
1. "INSERT throughput collapsed after we added five indexes."
2. "Our dashboard query `WHERE is_active = TRUE` got *slower* after we indexed
   `is_active` (a boolean; 80 % of rows are TRUE)."
3. "Every morning, a 30-minute sequential report makes all other queries slow until
   it finishes — even though the buffer pool is 64 GB."

Diagnose each symptom using a distinct concept from Module III, and prescribe a fix.
Name each concept precisely (e.g., "write amplification," "selectivity," "sequential
flooding / ring buffer").

---
---

## Answer map (for self-grading only — do not read before attempting)

| Question | Concept to hit | Related bank Qs |
|----------|---------------|-----------------|
| A1–A5 | L19 latency ladder; L20 RID, tombstone; L21 org table | 1, 3, 15, 17, 20 |
| A6–A10 | L22 fanout; L24 hashing depths; L25 frame header; L26 iterator & fan-in | 30, 48, 59, 68, 71 |
| B1 | Positioning cost > 99.5 %; WAL + eviction policy; B(R)+B(R)·B(S) | 2, 4, 7 |
| B2 | Slotted layout; compaction changes offset not slot; forwarding pointer | 12, 14, 16 |
| B3 | Invariants; copy-up vs push-up; redistribute before merge | 31, 37, 42 |
| B4 | Equality first, range last; low-selectivity flags; covering index | 53, 56, 55 |
| B5 | Runs of size B; fan-in B−1; cost 2N(1+passes) | 71, 73 |
| C1 | Org trade-offs; record layout; dense/sparse, clustered/secondary; write tax | 20, 9, 33, 34, 79 |
| C2 | Sequential flooding; Clock; defenses; merge sort math (N=10,000, B=120) | 63, 65, 67, 72 |
| D1 | Write amplification; selectivity (80 % match); ring buffer/2Q | 58, 35, 65, 67 |

*C2(d) check: R = ⌈10,000/120⌉ = 84 runs; fan-in 119 ⇒ 1 merge pass suffices
(⌈84/119⌉ = 1); two passes total; cost = 2 × 10,000 × 2 = 40,000 I/Os.*

*Good luck — remember: draw first, compute second, conclude last.*
