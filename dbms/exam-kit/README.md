# EXAM KIT — everything you need during the 2-hour test, in one folder

No internet needed. Nothing here requires installing anything new.

## 30-second tour

| Path | What it is | When to open it |
|---|---|---|
| `1_templates/sql_patterns.sql` | 13 query patterns, each = template + **tested** example on your own lab data | SQL section (the bulk of the paper) |
| `1_templates/ddl_templates.sql` | CREATE TABLE patterns: 1:1, M:N, multivalued, weak entity, CHECK/FK + transaction template | "design a schema" question |
| `1_templates/python_db.py` | ready connect/query/tx/rollback + `dbkit.py` CLI | app/transaction question |
| `1_templates/sqlite_cli.md` | every dot command + one-liner you'll need | first 5 minutes |
| `2_my_solutions/` | your own verified lab solutions (labs 2–8) | adapt instead of re-typing |
| `3_data/` | every dataset: `.sql` sources **and** ready `.db` files | open and query immediately |
| `4_tools/dbkit.py` | `--tables --schema --file` + one-off query runner | exploring the given DB fast |
| `4_tools/newdb.sh` | build a fresh db from any schema in one command | when they give a `schema.sql` |
| `4_tools/scratch.sql` | paste-your-current-query scratchpad | throughout |
| `5_formula_1pager.md` | cost formulas, B+ tree, slotted page, record size — numbers only | storage/indexing section |
| `6_internals_code_map.md` | **"exam asks X → edit this function"** for heapfile/record/fileorg/bptree + pytest verify loop | "modify your code" tasks |
| `../LAB_EXAM_REVISION.md` | full theory revision (read the night before, NOT during) | last night |

## Exam workflow (memorize this, not theory)

**Minute 0–5 — recon.** Read the whole paper. Then recon the given database:
```bash
python3 4_tools/dbkit.py given.db --tables      # tables + row counts
python3 4_tools/dbkit.py given.db --schema      # columns, PKs, FKs
```
They give a `schema.sql` instead? Build it instantly:
```bash
cd 4_tools && ./newdb.sh /tmp/exam.db given_schema.sql
```

**Minute 5–65 — SQL section.**
1. Copy the matching pattern from `1_templates/sql_patterns.sql` (anti-join, group-by, top-N, division, recursive...).
2. Rename tables/columns using `--schema` output.
3. Paste into `4_tools/scratch.sql`, run, **check the rows look sane**, next question.
```bash
sqlite3 -init 4_tools/sqliterc /tmp/exam.db     # then: .read 4_tools/scratch.sql
```

**Minute 65–90 — transaction/app.** Open `1_templates/ddl_templates.sql` (bottom) or `python_db.py` → copy `tx()` / borrow-book pattern → add parameterized placeholders. Test the FAILURE case explicitly (rollback proof).

**Minute 90–115 — storage/indexing.** Look up numbers in `5_formula_1pager.md`: B/2, log₂B+1, 1 · copy-up vs push-up · tombstone · NULL bitmap arithmetic.
Got a "modify your code" task instead? Open `6_internals_code_map.md` — it names the exact function to edit for each variant, with the ready edit. Verify with `python3 -m pytest test_heapfile.py test_record.py test_fileorg.py test_bptree.py -q` in `2_my_solutions/`.

**Last 5 min.** Sanity pass: no 0-row answers where data exists, no row-count explosions (missing ON), floats have `.0`, `PRAGMA foreign_keys=ON` if you created tables.

## Golden rules (the instant-fail traps)
- `PRAGMA foreign_keys = ON;` after every SQLite connect
- LEFT JOIN right-table filter goes in **ON**, not WHERE
- window functions never in WHERE — wrap in CTE
- `salary/12.0` (float), `NOT EXISTS` (not `NOT IN`), `COALESCE(SUM(...),0)`
- never f-string user input into SQL — always `?` placeholders
- test EVERY query against the data before moving on

Good luck! 🎯
