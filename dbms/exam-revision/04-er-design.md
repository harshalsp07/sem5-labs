# 04 — ER Design → Relational Schema (Lab 5: MediTrack Clinic)

Lab 5 = "take a messy paragraph, produce a correct database". The exam version will hand you a different paragraph (a hospital, a hostel, a delivery service…) and ask for the same workflow. **Learn the workflow, not the clinic.**

---

## 4.1 The workflow (the 2-hour shape of this lab)

```
Read spec → 1. list entities + attributes → 2. list relationships (cardinality + participation)
→ 3. draw ER diagram → 4. map to tables (7-step) → 5. write DDL with constraints
→ 6. insert edge-case data → 7. verification queries → 8. design log (justifications)
```

## 4.2 Step 1–2: reading a spec correctly

**From the MediTrack paragraph, extract:**

| Spec sentence | Design meaning |
|---|---|
| "Each clinic has name, address, phone" | entity `clinic`, simple attributes |
| "Patients register… one or more phone numbers" | **multivalued attribute** → own table `patient_phone` |
| "Doctors work at exactly one clinic" | `doctor` N:1 `clinic`, **total participation** → `NOT NULL` FK |
| "A patient books an appointment at a clinic with a specific doctor for a date and time" | `appointment` is best modelled as an **entity** (it has its own attributes: date, time, reason, status), not just a relationship |
| "a prescription listing one or more drugs, each with dosage and duration" | `prescription` M:N `drug`, and dosage/duration are **relationship attributes** → they live on the junction table |
| "Each completed appointment generates one bill" | 1:1 `appointment`–`bill` |
| "The system must answer: busiest doctors, most-prescribed drugs, revenue per clinic" | your verification queries — design so these are answerable! |

**Cardinality** = how many of the other side one instance relates to (1:1, 1:N, M:N).
**Participation** = total (every instance MUST participate — enforce with `NOT NULL`) vs partial (some may not).

## 4.3 Step 4: the ER → relational mapping rules (the 7-step algorithm, practical version)

| ER construct | Relational mapping |
|---|---|
| Strong entity | its own table, PK = key attribute (surrogate id if no natural key) |
| Multivalued attribute | **separate table** with composite PK `(owner_id, value)` |
| 1:N relationship | FK on the **"many" side** |
| 1:1 relationship | FK on either side + **`UNIQUE`** constraint on the FK column |
| M:N relationship | **junction table**: composite PK of both FKs; relationship attributes live here |
| Total participation | `NOT NULL` on the FK |
| Weak entity | table with owner's PK + its discriminator as composite PK |

Applied to MediTrack:
- `patient_phone(patient_id FK, phone, PK(patient_id, phone))` — multivalued
- `doctor(..., clinic_id NOT NULL REFERENCES clinic ...)` — 1:N, total
- `prescription(appointment_id NOT NULL UNIQUE REFERENCES appointment, ...)` — 1:1 via UNIQUE
- `prescription_drug(prescription_id, drug_id, dosage, duration, PK(prescription_id, drug_id))` — M:N with attributes
- `bill(appointment_id NOT NULL UNIQUE REFERENCES appointment, ...)` — the other 1:1

## 4.4 Step 5: DDL with the required constraint types

```sql
CREATE TABLE patient (
    patient_id  SERIAL PRIMARY KEY,
    name        TEXT NOT NULL,
    dob         DATE NOT NULL,
    blood_group TEXT CHECK (blood_group IN ('A+','A-','B+','B-','AB+','AB-','O+','O-'))
);

CREATE TABLE appointment (
    appointment_id SERIAL PRIMARY KEY,
    patient_id     INTEGER NOT NULL REFERENCES patient(patient_id),
    doctor_id      INTEGER NOT NULL REFERENCES doctor(doctor_id),
    clinic_id      INTEGER NOT NULL REFERENCES clinic(clinic_id),
    appointment_date DATE NOT NULL,
    appointment_time TIME NOT NULL,
    reason         TEXT,
    status         TEXT NOT NULL DEFAULT 'booked'
                   CHECK (status IN ('booked','completed','cancelled'))
);

CREATE TABLE bill (
    bill_id        SERIAL PRIMARY KEY,
    appointment_id INTEGER NOT NULL UNIQUE REFERENCES appointment(appointment_id),
    amount         NUMERIC(10,2) CHECK (amount >= 0),
    status         TEXT NOT NULL DEFAULT 'unpaid' CHECK (status IN ('paid','unpaid'))
);
```

**The constraint checklist they grade against (from your PDF):**
- [ ] PK + FK on every table
- [ ] `NOT NULL` where the spec says required
- [ ] **≥ 3 CHECK constraints** (status enums, `amount >= 0`, blood group)
- [ ] **≥ 1 DEFAULT** (status → 'booked'/'unpaid')
- [ ] Portable types: INTEGER, TEXT, NUMERIC, DATE
- [ ] **Table order matters**: create referenced tables first (`clinic`, `drug` before `appointment`); drop tables in reverse FK order
- [ ] `ON DELETE CASCADE` for dependent data (phones die with the patient); `ON DELETE RESTRICT` to protect references (don't delete a clinic with doctors)

## 4.5 Step 6: data that *proves* the design

Deliberately insert the edge cases (your data.sql did, and the exam may ask why):
- a patient with **no appointments** (proves outer joins / NOT EXISTS work)
- a patient with **two phone numbers** (proves the multivalued mapping)
- an appointment with **no prescription**, a prescription with **no bill** (partial participation)
- bills both **paid and unpaid**

## 4.6 Step 7: the six verification queries (know the patterns)

1. Clinic schedule on a date → 3-table JOIN + `WHERE clinic_id = ? AND appointment_date = ?` + ORDER BY time
2. Busiest doctor → `GROUP BY doctor HAVING/COUNT completed` + `ORDER BY COUNT(*) DESC LIMIT 1`
3. Top-3 prescribed drugs → join through junction, `COUNT(DISTINCT prescription_id)`, tie-break `ORDER BY count DESC, name ASC LIMIT 3`
4. Revenue per clinic incl. zeros → LEFT JOINs with the `status='paid'` filter **in the ON clause** + `COALESCE(SUM(amount), 0)`
5. Patients never completed an appointment → `NOT EXISTS (SELECT 1 FROM appointment a WHERE a.patient_id = p.patient_id AND a.status = 'completed')`
6. Patient's drugs ever prescribed → 5-hop join patient→appointment→prescription→prescription_drug→drug, `SELECT DISTINCT`

## 4.7 Step 8: design justifications (the "explain" marks)

**Connection traps:**
- **Fan trap:** two 1:N relationships chained in the wrong direction imply a false many-to-many (e.g. clinics → doctors + clinics → patients does NOT tell you which patient saw which doctor). MediTrack avoids it by making `appointment` a central entity that connects patient+doctor+clinic directly.
- **Chasm trap:** a missing intermediate entity loses information (e.g. you can't reach a patient's drugs except through a completed appointment — fine here because prescriptions only exist on completed appointments anyway; you must *state* that).

**Rejected alternative (state one in the exam):** storing the drug list as comma-separated text on the prescription — violates **1NF** (non-atomic values), can't join or count drugs, causes update anomalies.

**Normal forms, one line each:**
- **1NF:** atomic values (no lists) → achieved by the junction table.
- **2NF:** 1NF + no partial dependency (no non-key column depending on part of a composite key) → dosage/duration depend on the *whole* (prescription, drug) pair — fine.
- **3NF:** 2NF + no transitive dependencies (non-key → non-key). Drug *name/manufacturer* stored once in `drug`, not repeated per prescription row — that's exactly the transitive dependency you removed.
- Why 3NF here: every table's non-key attributes depend on the key, the whole key, and nothing but the key.

## 4.8 Self-test (answers at the bottom)

1. Spec: "a student can list up to 3 guardian phone numbers." What's the mapping?
2. How do you enforce 1:1 in SQL, in one word?
3. Where do relationship attributes (dosage, duration) go and why?
4. Spec: "every doctor must work at a clinic." Two SQL consequences?
5. What's a fan trap and what entity fixes it in the clinic case?
6. Why is `COUNT(*)` wrong when counting patients per clinic with a LEFT JOIN over appointments?
7. Give the 3NF one-liner and name the dependency type it removes.

<details><summary>Answers</summary>

1. Separate table `guardian_phone(guardian_id, phone)` with composite PK (multivalued attribute).
2. `UNIQUE` on the FK column (prescription.appointment_id UNIQUE).
3. On the junction table `prescription_drug` — they depend on the (prescription, drug) pair, not on either alone.
4. FK `clinic_id NOT NULL` on doctor; `ON DELETE RESTRICT` from clinic's side (can't delete a clinic that still has doctors).
5. A: two chained 1:Ns that imply a false M:N. Fixed by introducing `appointment` as an entity directly linking patient–doctor–clinic.
6. COUNT(*) counts the NULL-padded row of a clinic with no appointments as 1. Use COUNT(a.appointment_id).
7. "Nothing but the key" — removes transitive dependencies (non-key → non-key), e.g. drug name depending on drug_id inside the prescription table.
</details>
