-- ============================================================================
-- DDL TEMPLATES — CREATE TABLE patterns for every ER-to-relational situation.
-- Rule of order: create PARENTS first, DROP CHILDREN first (reverse FK order).
-- In SQLite always run:  PRAGMA foreign_keys = ON;   (FKs are OFF by default!)
-- ============================================================================

PRAGMA foreign_keys = ON;

-- ---------------------------------------------------------------------------
-- 0. TYPES CHEAT (SQLite is flexible; these match what your labs use)
--    INTEGER (PK), REAL/FLOAT, TEXT, NUMERIC/DECIMAL(10,2), DATE stored as TEXT
--    PostgreSQL: SERIAL instead of INTEGER PRIMARY KEY AUTOINCREMENT
-- ---------------------------------------------------------------------------

-- ---------------------------------------------------------------------------
-- 1. STRONG ENTITY with surrogate key + constraints
-- ---------------------------------------------------------------------------
CREATE TABLE patient (
    patient_id   INTEGER PRIMARY KEY AUTOINCREMENT,   -- drop AUTOINCREMENT unless needed
    name         TEXT NOT NULL,
    dob          DATE,
    phone        TEXT UNIQUE,                        -- no duplicates allowed
    gender       TEXT CHECK (gender IN ('M','F','Other')),
    weight_kg    REAL CHECK (weight_kg > 0),
    created_at   DATE DEFAULT (date('now'))
);

-- ---------------------------------------------------------------------------
-- 2. 1:N relationship -> FOREIGN KEY on the "many" side (+ referential actions)
-- ---------------------------------------------------------------------------
CREATE TABLE appointment (
    appointment_id INTEGER PRIMARY KEY,
    patient_id     INTEGER NOT NULL REFERENCES patient(patient_id)
                       ON DELETE CASCADE,      -- delete patient -> delete appointments
-- ON DELETE RESTRICT  -> refuse to delete parent if children exist (default is NO ACTION)
-- ON DELETE SET NULL  -> orphan children kept, FK becomes NULL (drop NOT NULL then)
    doctor_id      INTEGER NOT NULL,
    appt_date      DATE NOT NULL,
    status         TEXT NOT NULL DEFAULT 'scheduled'
        CHECK (status IN ('scheduled','completed','cancelled')),
    UNIQUE (doctor_id, appt_date, status)   -- example: one active appt per doctor/day
);

-- ---------------------------------------------------------------------------
-- 3. 1:1 relationship -> FK + UNIQUE (put FK on the "optional" side)
-- ---------------------------------------------------------------------------
CREATE TABLE prescription (
    prescription_id INTEGER PRIMARY KEY,
    appointment_id  INTEGER NOT NULL UNIQUE      -- UNIQUE forces 1:1
                        REFERENCES appointment(appointment_id) ON DELETE CASCADE,
    issued_at       DATE NOT NULL
);

-- ---------------------------------------------------------------------------
-- 4. M:N relationship -> JUNCTION TABLE (relationship attributes live here!)
-- ---------------------------------------------------------------------------
CREATE TABLE prescription_drug (
    prescription_id INTEGER NOT NULL REFERENCES prescription(prescription_id) ON DELETE CASCADE,
    drug_id         INTEGER NOT NULL REFERENCES drug(drug_id),
    dosage          TEXT,                       -- relationship attribute
    duration        TEXT,                       -- relationship attribute
    PRIMARY KEY (prescription_id, drug_id)      -- composite PK = no duplicate pairs
);

-- ---------------------------------------------------------------------------
-- 5. MULTIVALUED attribute -> its own table, composite PK, cascade delete
-- ---------------------------------------------------------------------------
CREATE TABLE patient_phone (
    patient_id INTEGER NOT NULL REFERENCES patient(patient_id) ON DELETE CASCADE,
    phone      TEXT NOT NULL,
    PRIMARY KEY (patient_id, phone)
);

-- ---------------------------------------------------------------------------
-- 6. Weak entity -> PK includes owner's FK
-- ---------------------------------------------------------------------------
CREATE TABLE payment (
    patient_id  INTEGER NOT NULL REFERENCES patient(patient_id) ON DELETE CASCADE,
    payment_no  INTEGER NOT NULL,               -- numbered within each patient
    amount      NUMERIC(10,2) NOT NULL CHECK (amount > 0),
    PRIMARY KEY (patient_id, payment_no)        -- weak-entity style key
);

-- ---------------------------------------------------------------------------
-- 7. Self-referencing FK (referral chains, employees->manager, org charts)
-- ---------------------------------------------------------------------------
CREATE TABLE person (
    person_id    INTEGER PRIMARY KEY,
    name         TEXT NOT NULL,
    referred_by  INTEGER REFERENCES person(person_id)   -- points to same table
);

-- ---------------------------------------------------------------------------
-- 8. ENUM-ish lookup table + FK (instead of CHECK lists)
-- ---------------------------------------------------------------------------
CREATE TABLE status_type (
    code TEXT PRIMARY KEY,
    description TEXT NOT NULL
);
-- ... then: status TEXT NOT NULL REFERENCES status_type(code)

-- ---------------------------------------------------------------------------
-- 9. ALTER / DROP / other utilities
-- ---------------------------------------------------------------------------
-- ALTER TABLE patient ADD COLUMN email TEXT;             -- add column
-- ALTER TABLE patient RENAME TO person;                  -- rename table
-- ALTER TABLE patient RENAME COLUMN name TO full_name;   -- rename column (SQLite 3.25+)
-- DROP TABLE prescription_drug; DROP TABLE prescription; -- children FIRST
-- DROP TABLE IF EXISTS t;                                -- safe re-runs of a script
-- CREATE INDEX idx_appt_patient ON appointment(patient_id);   -- index an FK you query/join on
-- DROP INDEX IF EXISTS idx_appt_patient;

-- ---------------------------------------------------------------------------
-- 10. Views (lab 6 practised these)
-- ---------------------------------------------------------------------------
-- CREATE VIEW dept_avg AS
--     SELECT dept_name, ROUND(AVG(salary),0) AS avg_salary
--     FROM instructor GROUP BY dept_name;
-- DROP VIEW IF EXISTS dept_avg;
-- Query it like a table:  SELECT * FROM dept_avg WHERE avg_salary > 60000;

-- ---------------------------------------------------------------------------
-- ER MAPPING RULES (one line each — write these when asked to justify)
--   strong entity        -> table, PK = key attribute
--   weak entity          -> table, PK = owner FK + partial key
--   1:N                  -> FK on the many side (+ NOT NULL if total)
--   1:1                  -> FK on optional side + UNIQUE
--   M:N                  -> junction table, composite PK, attrs live there
--   multivalued attr     -> separate table (owner FK + value, composite PK)
--   composite attr       -> flatten into columns (street, city, zip)
--   total participation  -> NOT NULL FK; partial -> nullable FK
--   ISA / specialization -> either single table + type column, or child table
--                           with ON DELETE CASCADE FK to parent
-- ---------------------------------------------------------------------------

-- ---------------------------------------------------------------------------
-- TRANSACTION TEMPLATE (Python + SQLite) — for "these two writes must be atomic"
-- ---------------------------------------------------------------------------
-- import sqlite3
-- conn = sqlite3.connect("exam.db")
-- try:
--     conn.execute("BEGIN")
--     # write 1: UPDATE accounts SET balance = balance - 100 WHERE id = 'A'
--     # write 2: UPDATE accounts SET balance = balance + 100 WHERE id = 'B'
--     conn.commit()
--     print("success")
-- except Exception as e:
--     conn.rollback()          # undoes BOTH writes -> atomicity
--     print("rolled back:", e)
-- finally:
--     conn.close()
-- Bank transfer = the classic. Test the failure case explicitly:
-- make write 2 raise (e.g. unknown account, or insert RuntimeError) and show the
-- table is unchanged after rollback.
