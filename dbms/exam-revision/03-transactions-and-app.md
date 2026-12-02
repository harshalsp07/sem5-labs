# 03 — Transactions, Python DB-API & SQL Injection (Lab 4)

Lab 4 = "Programming with a DBMS". Every idea here is a favourite written-answer question because the answers are short and conceptual.

---

## 3.1 The DB-API workflow (know the sequence)

```
connect() → cursor() → execute(...) → commit() or rollback() → close()
```

```python
conn = sqlite3.connect("library.db")     # or psycopg.connect(...)
conn.execute("PRAGMA foreign_keys = ON;")  # SQLite: FKs OFF by default — turn them on!
cur = conn.cursor()
cur.execute("SELECT ...", (param,))
rows = cur.fetchall()
conn.commit()        # make writes permanent
conn.close()
```

**Placeholders (the #1 security idea):**
- SQLite uses `?`, PostgreSQL/psycopg uses `%s`.
- The app keeps ONE global `PH` string so the same SQL text runs on both engines:
```python
PH = "?"          # or "%s"
cur.execute(f"SELECT * FROM books WHERE title LIKE {PH}", (f"%{term}%",))
```

---

## 3.2 The transaction (borrow_book) — be able to reproduce & annotate it

```python
def borrow_book(conn, book_id, member_id):
    try:
        conn.execute("BEGIN")
        # 1. Read current state
        cur = conn.execute(f"SELECT copies FROM books WHERE book_id = {PH}", (book_id,))
        row = cur.fetchone()
        if row is None:
            raise ValueError("no such book")
        if row[0] <= 0:
            raise ValueError("no copies available")       # → jumps to except
        # 2. Write #1: decrement stock
        conn.execute(f"UPDATE books SET copies = copies - 1 WHERE book_id = {PH}",
                     (book_id,))
        # 3. Write #2: record the loan
        conn.execute(f"INSERT INTO loans (book_id, member_id) VALUES ({PH}, {PH})",
                     (book_id, member_id))
        conn.commit()                                     # both writes stick together
        return True
    except Exception:
        conn.rollback()                                   # BOTH writes undone
        return False
```

### The three written answers your README required — memorize these:

**Q (2.1): Which two writes must happen together? What inconsistency if only one happens?**
> Decrementing `books.copies` and inserting the `loans` row. If only one happens, copies and loans disagree — the catalog shows a book borrowed with no loan record (or a loan without stock decreasing), i.e. the database is inconsistent.

**Q (2.1): Where exactly does the rollback occur when copies are 0?**
> In the exception handler: `raise ValueError` when `copies <= 0` jumps to the `except` block, which runs `conn.rollback()`, restoring the state from before `BEGIN`.

**Q (2.2/2.3): How is atomicity proven?**
> Borrowing book 4 (0 copies) returns False, creates **no** loan row, and copies stays 0. Stronger: inject `raise RuntimeError("boom")` **between** the UPDATE and the INSERT — the UPDATE is still undone (copies unchanged before and after). Partial work never survives.

**Atomicity (one-line definition):** a transaction's writes are applied **all or nothing** — commit makes all of them permanent, rollback undoes all of them.

### return_book — the mirror transaction you had to write
```python
def return_book(conn, book_id, member_id):
    try:
        conn.execute("BEGIN")
        cur = conn.execute(
            f"SELECT loan_id FROM loans WHERE book_id = {PH} AND member_id = {PH} "
            f"AND returned = 0", (book_id, member_id))
        row = cur.fetchone()
        if row is None:
            raise ValueError("no outstanding loan")       # business rule = exception
        conn.execute(f"UPDATE loans SET returned = 1 WHERE loan_id = {PH}", (row[0],))
        conn.execute(f"UPDATE books SET copies = copies + 1 WHERE book_id = {PH}",
                     (book_id,))
        conn.commit()
        return True
    except Exception:
        conn.rollback()
        return False
```
Pattern to reuse for ANY exam transaction (e.g. **bank transfer**: debit A → credit B → commit; any failure → rollback): **BEGIN → validate (raise if invalid) → write 1 → write 2 → commit / except → rollback**.

---

## 3.3 SQL injection — the attack, then the fix (Part 3)

### The vulnerable code
```python
def search_books_unsafe(conn, term):
    cur = conn.execute(f"SELECT * FROM books WHERE title LIKE '%{term}%'")  # ← concatenated!
```
The user's text is **pasted into the SQL text**, so the parser can't tell data from code.

### The two attacks from your lab (trace them once, you'll never forget)
Attack 1 — dump all rows:
```
input:   %' OR '1'='1' --
query:   SELECT * FROM books WHERE title LIKE '%' OR '1'='1' --%'
effect:  OR '1'='1' is always true → every row matches; -- comments out the rest
```
Attack 2 — read a DIFFERENT table (worse):
```
input:   %' UNION SELECT member_id, name, name FROM members --
query:   ... WHERE title LIKE '%' UNION SELECT member_id, name, name FROM members --%'
effect:  UNION appends the members table's rows to the book-search result
```

### The fix — parameterized query
```python
def search_books(conn, term):
    cur = conn.execute(f"SELECT * FROM books WHERE title LIKE {PH}", (f"%{term}%",))
```
The driver sends SQL and parameters **separately**; the input can never change the query's structure — `%' OR '1'='1' --` is just a weird literal string to search for. Both attacks then return **0 rows**, while normal searches ("Database") still work.

**The rule your README had to contain (write it verbatim):**
> "Never build SQL by string concatenation; always pass user input through placeholders."

---

## 3.4 SQLite → PostgreSQL portability (Part 4)

Exactly what you had to list:
1. **Placeholder:** `?` → `%s` (handled by the `PH` variable).
2. **Connection string:** `sqlite3.connect(path)` → `psycopg.connect("host=localhost dbname=library user=csl303 password=csl303")`.
3. (If used) `lastrowid` → `RETURNING id` for auto-generated keys; `SERIAL` instead of `INTEGER` for auto-increment PKs — the schema builder in the app already does `loan_id_type = "SERIAL" if BACKEND == "postgres" else "INTEGER"`.

Everything else (SQL logic, transaction handling) is unchanged → *one codebase, two engines*.

---

## 3.5 Constraints in the schema (they can ask you to write DDL)
```sql
CREATE TABLE books (
    book_id INTEGER PRIMARY KEY,
    title   TEXT NOT NULL,
    author  TEXT NOT NULL,
    copies  INTEGER NOT NULL CHECK (copies >= 0)      -- business rule in the DB
);
CREATE TABLE loans (
    loan_id   SERIAL PRIMARY KEY,                     -- auto-increment (PG)
    book_id   INTEGER NOT NULL REFERENCES books(book_id),
    member_id INTEGER NOT NULL REFERENCES members(member_id),
    returned  INTEGER NOT NULL DEFAULT 0
);
```

## 3.6 Self-test (answers at the bottom)

1. State the two changes needed to move the app from SQLite to PostgreSQL.
2. Why does `raise ValueError` inside the try block count as "business logic", not a bug?
3. Borrow succeeds on the DB level but the app crashes *after* commit and before returning — what state is the DB in? What if the crash happens between UPDATE and INSERT?
4. Why can't you just sanitize the attack string with a blocklist instead of using placeholders?
5. What does `PRAGMA foreign_keys = ON` do, and why is it needed in SQLite specifically?

<details><summary>Answers</summary>

1. Placeholder `?` → `%s`, and the connection string (plus optionally lastrowid→RETURNING).
2. It's the *rule* the transaction enforces (no borrowing a 0-copy book). Raising it triggers the rollback path — exactly how the transaction is designed to reject invalid business states.
3. After commit: the loan and decrement are permanent — correct. Between UPDATE and INSERT: rollback undoes the UPDATE, so the DB is exactly as before — that IS atomicity (the "boom" experiment).
4. Blocklists are whack-a-mole (encodings, comments, case variants bypass them); placeholders separate code from data *structurally*, so no input can ever be parsed as SQL.
5. It makes SQLite enforce foreign-key constraints. SQLite ships with FK enforcement OFF by default for backwards compatibility, so every session/connection must enable it.
</details>
