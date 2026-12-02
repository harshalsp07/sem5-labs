# SQLite CLI — the commands you need in the first 5 minutes

## Start + read your kit's settings (nice output)
```bash
sqlite3 -init exam-kit/4_tools/sqliterc exam-kit/3_data/university.db
```

## Dot commands (no semicolon needed)
| Command | What it does |
|---|---|
| `.tables` | list all tables |
| `.schema table_name` | CREATE statement of one table (shows columns, PK, FKs!) |
| `.schema` | every table's CREATE statement |
| `.read path/to/file.sql` | run a .sql file |
| `.headers on` / `.mode column` | readable output (in sqliterc) |
| `.mode box` | pretty boxed output (SQLite ≥ 3.34) |
| `.nullvalue NULL` | show NULLs clearly instead of blanks |
| `.output results.txt` / `.output stdout` | redirect / stop redirecting |
| `.import data.csv t` | load CSV: first `.mode csv`, then create table first |
| `.quit` | exit |

## Shell one-liners (no interactive session needed)
```bash
sqlite3 db.sqlite "SELECT * FROM t LIMIT 5;"          # single query
sqlite3 db.sqlite < queries.sql                        # run whole file
sqlite3 db.sqlite ".schema" | less                     # dump schema
sqlite3 db.sqlite "SELECT count(*) FROM t;"            # quick count
```

## Python one-liners (equivalents)
```bash
python3 exam-kit/4_tools/dbkit.py db.sqlite --tables          # tables + row counts
python3 exam-kit/4_tools/dbkit.py db.sqlite --schema          # CREATE statements
python3 exam-kit/4_tools/dbkit.py db.sqlite "SELECT ..."      # run one query
python3 exam-kit/4_tools/dbkit.py db.sqlite --file my.sql     # run a file
```

## Gotchas
- `PRAGMA foreign_keys = ON;` per connection — FKs are OFF by default in SQLite.
- Dot commands do NOT work inside a `.sql` file run with `< file.sql`; use `.read`.
- Dates are TEXT in SQLite — compare with ISO format strings `'2024-01-31'`.
