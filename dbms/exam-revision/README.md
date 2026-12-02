# DBMS Lab Exam — Detailed Revision Notes

Built from YOUR labs (lab1–lab8), your actual code, and the exact task descriptions from the lab PDFs.

## How to use these notes

| Time available | What to read |
|---|---|
| Full evening (~2.5 h) | Read every file in order, do the self-tests at the end of each |
| ~1.5 hours | Files 01, 03, 05, 06 (SQL patterns, transactions, storage, B+ tree) |
| ~45 minutes | File 08 (cheat sheet) + File 07 (practice questions, answers only) |
| Exam morning | File 08 only, then the trap checklist in File 07 |

## The files, in study order

1. **[01-sql-foundations.md](01-sql-foundations.md)** — Labs 1–3: how SELECT actually executes, single-table queries, every kind of JOIN, aggregation, subqueries, CTEs. *The heart of the exam.*
2. **[02-advanced-sql.md](02-advanced-sql.md)** — Labs 6–7: window functions (RANK, DENSE_RANK, LEAD/LAG, SUM OVER), CTE chains, views, date arithmetic — with your own StreamFlix solutions annotated.
3. **[03-transactions-and-app.md](03-transactions-and-app.md)** — Lab 4: DB-API, atomic transactions, rollback, SQL injection (both attack strings from your lab), parameterized queries, SQLite→PostgreSQL.
4. **[04-er-design.md](04-er-design.md)** — Lab 5: entities → ER diagram → the 7-step mapping algorithm → constraints → connection traps → 3NF. *The "design from a spec" question.*
5. **[05-storage-internals.md](05-storage-internals.md)** — Labs 7a/7b: storage hierarchy, slotted pages byte-by-byte, tombstones, compaction, record encoding with the Zhang worked example, Heap vs Sorted vs Hashed cost formulas (with practice calculations), SQLite file internals.
6. **[06-bptree.md](06-bptree.md)** — Lab 8: B+ tree structure, search, insert, a **full worked insert trace on an order-4 tree** (using your own smoke-test keys), copy-up vs push-up, capacity math, range scans.
7. **[07-practice-questions.md](07-practice-questions.md)** — A mock exam in the 2-hour format + 30 rapid-fire concept questions **with answers**.
8. **[08-cheatsheet.md](08-cheatsheet.md)** — One-page formula sheet, syntax patterns, and the trap checklist to read right before you enter the lab.
9. **[09-db-internals-explained.md](09-db-internals-explained.md)** — ⭐ **Internals from zero**: the journey of a query, why pages exist, slotted pages byte-by-byte, record formats, file organizations, B+ trees — built with analogies and ✓checks. *Read this if internals never fully clicked (full read ≈ 45 min, rush path ≈ 20 min).*
10. **[10-exam-questions-guide.md](10-exam-questions-guide.md)** — ⭐ **Every question archetype they can ask**: 7 internals question types with model answers, the 10 SQL shapes, design/transaction patterns, how marks are awarded, and last-hour triage.

Also in this folder's parent: `LAB_EXAM_REVISION.md` — the earlier condensed pack (good final-hour skim).

## The 5 things most likely to be on your exam

1. A multi-join query with GROUP BY + HAVING on a fresh schema (~60 min of paper)
2. An anti-join: "find the rows that DON'T have a match"
3. A top-N-per-group query with DENSE_RANK() wrapped in a CTE
4. A transaction with commit/rollback + explaining atomicity (borrow/transfer pattern)
5. Cost-formula arithmetic (B/2, log₂B+1, 1) and one B+ tree split trace
