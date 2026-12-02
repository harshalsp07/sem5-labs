# Database Management Systems

Database lab work covering SQL, application development, transactions, ER modelling, storage
internals, B+ trees, and buffer-pool management.

## Labs

| Folder | Topic | Main files |
| :--- | :--- | :--- |
| [`lab1/`](./lab1) | SQLite fundamentals and a menu-driven CLI | `app.py`, `sql_solution.sql`, `README.md` |
| [`lab-2/`](./lab-2) | Single-table queries, joins, aggregation | `university.sql`, `lab02_solution.sql` |
| [`lab-3/`](./lab-3) | Multi-table queries and subqueries | `store.sql`, `lab03_solution.sql` |
| [`lab-4/`](./lab-4) | DB-API, transactions, SQL injection, PostgreSQL | `app.py`, `README.md` |
| [`lab-5/`](./lab-5) | ER modelling and schema design | `design.md`, `schema.sql`, `er.png` |
| [`lab-6/`](./lab-6) | Window functions, CTEs, views | `queries.sql`, report |
| [`lab7/`](./lab7) | Advanced SQL practice | `schema.sql`, `data.sql`, `queries.sql` |
| [`lab7a/`](./lab7a) | Heap files and slotted pages | `heapfile.py`, tests, report |
| [`lab7b/`](./lab7b) | Record encoding and file organisations | `fileorg.py`, `record.py`, tests |
| [`lab8/`](./lab8) | B+ trees | `bptree.py`, tests, report |
| [`lab9/`](./lab9) | Buffer pool and replacement policies | `buffer_pool.py`, tests, report |

## Application

[`app.py`](./app.py) is the Lab 4 library-catalog CLI. It supports SQLite by default and
PostgreSQL with `--backend postgres`.

```bash
python -m venv .venv
source .venv/bin/activate
python app.py --selftest
python app.py
```

## Revision material

- [`exam-revision/`](./exam-revision) — a ten-part revision course: SQL foundations, advanced
  SQL, transactions, ER design, storage internals, B+ trees, practice questions, cheat sheet,
  internals explained from zero, and an exam-question guide.
- [`exam-kit/`](./exam-kit) — templates, solved questions, data sets, tools, and a one-page
  formula sheet.
- [`lecture/`](./lecture) — DBMS internals lecture slides, diagrams, and exam-prep notes.
- [`test/`](./test) — additional practice queries.

## Notes

SQLite database files (`*.db`) are generated at runtime and are not committed. Run the
schema/SQL scripts in a lab folder to recreate its database.
