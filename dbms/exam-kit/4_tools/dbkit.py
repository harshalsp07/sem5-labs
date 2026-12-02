#!/usr/bin/env python3
"""
dbkit.py — exam helper. Use it TWO ways:

1) As a command (fast one-off queries):
   python3 dbkit.py data/university.db "SELECT name FROM student LIMIT 3"
   python3 dbkit.py data/university.db --file myqueries.sql
   python3 dbkit.py data/university.db --tables

2) As a module (copy the functions into your solution):
   from dbkit import connect, q, one, tx
"""
import sqlite3
import sys

# ---------------------------------------------------------------------------
# Connect (SQLite out of the box; swap the function body for PostgreSQL)
# ---------------------------------------------------------------------------
def connect(path="exam.db"):
    conn = sqlite3.connect(path)
    conn.execute("PRAGMA foreign_keys = ON;")   # SQLite: FKs are OFF by default!
    conn.row_factory = sqlite3.Row              # rows behave like dicts: row["name"]
    return conn

# PostgreSQL variant (psycopg 3) — only changes: placeholder %s, conn string.
# def connect_pg():
#     import psycopg
#     return psycopg.connect("host=localhost dbname=exam user=you password=pw")

# ---------------------------------------------------------------------------
# Query helpers
# ---------------------------------------------------------------------------
def q(conn, sql, params=()):
    """Run a SELECT, return a list of dict-like rows."""
    return conn.execute(sql, params).fetchall()

def one(conn, sql, params=()):
    """Run a SELECT, return a single row (or None)."""
    return conn.execute(sql, params).fetchone()

def run(conn, sql, params=()):
    """Run an INSERT/UPDATE/DELETE and commit. Returns rowcount."""
    cur = conn.execute(sql, params)
    conn.commit()
    return cur.rowcount

def load_script(conn, sql_file):
    """Execute a whole .sql file (schema.sql etc.) in one go."""
    conn.executescript(open(sql_file).read())
    conn.commit()

def tx(conn, writes):
    """Atomically run a list of (sql, params). ANY failure rolls back ALL."""
    try:
        conn.execute("BEGIN")
        for sql, params in writes:
            conn.execute(sql, params)
        conn.commit()
        return True
    except Exception as e:
        conn.rollback()
        print(f"rolled back: {e}")
        return False

# ---------------------------------------------------------------------------
# Command-line mode
# ---------------------------------------------------------------------------
def main():
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(1)
    db, arg = sys.argv[1], sys.argv[2]
    conn = connect(db)

    if arg == "--tables":
        for (t,) in q(conn, "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"):
            n = one(conn, f"SELECT COUNT(*) FROM {t}")[0]
            print(f"{t:30s} {n} rows")
    elif arg == "--file":
        load_script(conn, sys.argv[3])
        print(f"executed {sys.argv[3]}")
    elif arg == "--schema":
        for (s,) in q(conn, "SELECT sql FROM sqlite_master WHERE sql IS NOT NULL"):
            print(s, end=";\n")
    else:
        for r in q(conn, arg):
            print(dict(r))

if __name__ == "__main__":
    main()
