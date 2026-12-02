# 10 — What Questions Can Come in the Exam (Predictions & Model Answers)

Organized by question **archetype** — the same 15 shapes cover ~95% of what a DBMS lab exam can ask. For each: what it looks like, what a full-mark answer contains, and typical marks/time. Internals first (your weak spot), then SQL, then design/transactions.

---

## A. INTERNALS question archetypes (highest priority for you)

### A1. "Define / explain in 2–3 sentences" (2–3 marks each, ~3 min)
The 15 definitions they can pick from, with model answers:

| Term | Model answer |
|---|---|
| **Page** | The fixed-size unit (4 KB here) in which the DBMS reads/writes disk. The DBMS never transfers individual records — always whole pages — because a disk trip costs ~100,000× a RAM access. |
| **Heap file** | A file whose pages (and records) are in no particular order. Inserts append cheaply (~2 I/Os); lookups scan ~B/2 pages. |
| **Slotted page** | A page layout with a header, a slot directory growing forward, and records growing backward from the page end — lets variable-length records live in a fixed-size page with O(1) access. |
| **Slot directory** | Array of 4-byte entries `(offset, length)`, one per record; entry i is record i's address inside the page. |
| **RID** | Record ID = (page_id, slot_no) — the physical address of a record, stored by indexes to find it again. |
| **Tombstone** | A deleted slot overwritten with (0,0) instead of renumbering others; O(1) delete that keeps every RID valid. |
| **Compaction** | Repacking all live records tightly against the page end to turn scattered dead space into contiguous free space, without changing slot numbers. |
| **NULL bitmap** | ⌈n/8⌉ bytes, one bit per field; bit set = field is NULL. Lets NULLs occupy zero data bytes. |
| **Offset array** | One u16 per VARCHAR holding its end offset; lets you locate any VARCHAR in O(1) (two reads) without decoding earlier fields. |
| **Overflow page** | An extra page linked off a full primary page (sorted/hashed files) to hold spill records. |
| **Bucket** | A hash file's slot: `h(key) = key % nbuckets` decides which bucket a record lives in. |
| **Fanout** | The number of children per B+ tree internal node (order n). High fanout = shallow tree = few disk reads. |
| **B+ tree** | A balanced multi-level index: internal nodes are routing signposts, leaves hold sorted data linked left-to-right for range scans; grows only at the root. |
| **Freeblock (SQLite)** | A chunk of freed bytes inside a page after DELETE, linked in a chain — SQLite's version of tombstoned dead space. |
| **VACUUM** | SQLite's rebuild: compacts pages, clears freeblocks, and shrinks the file by rebuilding it (DROP TABLE alone never shrinks — pages go to a freelist). |

### A2. "Draw the diagram" (5–8 marks, ~10 min)
Two variants:
- **Slotted page:** "records A(6B), B(9B), C(6B) inserted, then B deleted — draw the page." *Full marks need:* header values (num_slots, free_end), each slot entry `(offset, length)`, B's slot shown as `(0,0)`, records packed from 4096 downward, and the free gap labeled.
- **B+ tree:** "insert these keys into an order-4 tree — draw after each split." *Full marks need:* a drawing per split, the separator labeled **"copied up"** or **"pushed up"**, `next` links on leaves, and the new root after a root split.
Practice both once tonight — muscle memory beats panic. (Worked examples: file 06 §6.4, file 05 §5.3.)

### A3. "Calculate the bytes" (4–6 marks, ~8 min)
Template: **write the layout formula → substitute → total.**
1. Record size: `2 (num_fields) + ⌈n/8⌉ (bitmap) + 2×#VARCHARs (offsets) + Σ fixed sizes + Σ varchar lengths`.
   Example: (INT, VARCHAR, VARCHAR, SMALLINT) = 2+1+4+4+2 = 13 + "Zhang"(5) + "Comp. Sci."(10) = **28 bytes**.
2. Page free space: `free_end − (4 + num_slots×4)`.
3. "Can we insert a 100-byte record?" → need `100 + 4 = 104 ≤ free_space` — and don't forget the slot!
Common trap: forgetting the +4 for the new slot entry, or SMALLINT=2 not 4.

### A4. "Cost calculation / which organization" (4–6 marks, ~8 min)
Given B pages: state the three formulas and compute:
`Heap = B/2 · Sorted = ⌈log₂B⌉+1 · Hashed = 1` (point lookup); range = B / walk / all B.
*Log practice:* log₂128=7, 256=8, 512=9, 1024=10, 2000→11, 4000→12. So B=512 → 256/10/1.
Then the 3-mark justification question — **answer template:**
- Point lookups by id → **Hashed**: h(key) opens one bucket ≈ 1 read.
- Range/date-interval queries → **Sorted** (or B+ tree): binary-search the start, walk in order, stop early; hash must read every page because it scatters neighbors.
- Append-only log / full scans anyway → **Heap**: ~2 I/O inserts, nothing to maintain.

### A5. "Trace the B+ tree" (6–10 marks, ~15 min)
The single most likely internals *practical* question. Method: insert keys one at a time into an order-4 tree; **after every split, redraw** and label copy-up/push-up. Know the two one-line reasons cold:
- Leaf sep **copied** (stays in leaf too) → it's real data; promoting it would delete a record from the leaf level.
- Internal sep **pushed** (removed here) → it's pure routing; keeping a copy breaks `children = keys+1` and double-routes.
(Full 11-key trace using your lab's own keys: file 06 §6.4.)

### A6. "Why?" questions (2–3 marks each — 8 classics with 2-sentence answers)
1. **Why pages, not rows?** One disk trip fetches thousands of records' worth; per-row trips pay the seek cost each time.
2. **Why tombstones, not renumbering?** Indexes store RIDs; renumbering invalidates them — silent wrong lookups. Tombstone = O(1), RID-stable.
3. **Why compact?** Free space after deletes is scattered; inserts need *contiguous* len+4 bytes, not just enough total bytes.
4. **Why extract-then-repack in compact?** You shift bytes within the same buffer — in-place moving would overwrite records you haven't copied yet.
5. **Why copy-up for leaves?** The separator is a real key/value that must remain at the leaf level.
6. **Why B+ tree over BST on disk?** BST height 13 for 5k keys = 13 random I/Os; B+ tree fanout ~50 → height 3–4 → 1–3 I/Os, upper levels cached.
7. **Why not hash for range queries?** `key % nbuckets` scatters consecutive keys across buckets → a range must read every page.
8. **Why are sorted-file inserts so expensive?** Sequential appends always hit the last full page → deep overflow chains (measured 16.5 I/Os) → real systems use B+ trees (splits, ~70–80% fill).

### A7. "Compare / map" questions (3–5 marks)
- Table: Heap vs Sorted vs Hashed (fill A4's table + one use case each).
- Fixed-length vs variable-length records: 46 vs 28 bytes for Zhang; fixed = O(1) offsets, in-place updates, good for sensor logs; variable = compact, good for sparse/textual data.
- SQLite ↔ your lab: freeblock ↔ tombstone, VACUUM ↔ compact(), freelist ↔ "file doesn't shrink". Bonus contrast: SQLite file ints are **big-endian**, your lab packed little-endian.

---

## B. SQL question archetypes (the ~10 shapes, in rough order of likelihood)

| # | Prompt shape | Pattern to write | Ref |
|---|---|---|---|
| 1 | "List/…where…ordered…" | WHERE + ORDER BY + LIMIT, LIKE, arithmetic `/12.0` | 01 §1.2 |
| 2 | "Show each X with its Y" (3–4 tables) | JOIN chain; composite keys in ON | 01 §1.3 |
| 3 | "Number/total per category" | GROUP BY + SUM/COUNT (+ `quantity*unit_price`) | 01 §1.4 |
| 4 | "…more than 3…" | HAVING COUNT(*) > 3 | 01 §1.4 |
| 5 | "Include ALL X (show 0 if none)" | LEFT JOIN + COALESCE, filter in **ON** | 01 §1.3 |
| 6 | "X that have no Y" | LEFT JOIN…IS NULL or NOT EXISTS | 01 §1.3 |
| 7 | "Top-2 per group" | 3-step CTE: aggregate → DENSE_RANK → filter rank≤2 | 02 §2.2 |
| 8 | "In A but not in B" | EXISTS + NOT EXISTS pair | 01 §1.5 |
| 9 | "Every/all X" | double NOT EXISTS (division) | 01 §1.5 |
| 10 | "Chain / levels / prerequisites / referrals" | WITH RECURSIVE (base + step + UNION) | 01 §1.6, 02 §2.6 |

Also possible: "write the CREATE TABLEs" (PK/FK/CHECK/DEFAULT/UNIQUE — see B-DDL below), and "create a view" (LEFT JOIN of pre-aggregated subtables + COALESCE).

**Full-mark habits:** alias tables, comment each answer `-- Q4`, run every query before moving on, add the tie-breaker in ORDER BY, COUNT(col) vs COUNT(*) chosen deliberately.

## C. DDL / design question archetypes

- **"Convert this ER/spec to tables"** (10–15 min): multivalued attr → own table + composite PK; 1:1 → FK + **UNIQUE**; M:N + attributes → junction table; total participation → NOT NULL FK. Add ≥3 CHECKs and a DEFAULT — the rubric explicitly rewards them.
- **"Why is this design wrong?"** comma-separated drug list = 1NF violation → junction table; storing drug name in prescriptions = transitive dependency → not 3NF.
- **"Name a trap"**: fan trap (two chained 1:Ns implying a false M:N — fixed by an entity like `appointment`) / chasm trap (path broken by optional relationships).
- **"Which ON DELETE?"**: dependents (phones, loans) → CASCADE; protectors (clinic of doctors) → RESTRICT.

## D. Transactions / Python question archetypes

1. **"Write the transaction"** (8–12 marks): the 6-line skeleton — BEGIN → validate (raise) → write1 → write2 → commit → except: rollback. Bank transfer (debit+credit) is the classic variant of borrow/return.
2. **"Predict the state"**: borrow fails / RuntimeError between writes → *nothing changed*; say the words "atomicity: all-or-nothing, rollback undoes the UPDATE".
3. **"Show the attack + fix"**: input `%' OR '1'='1' --` (and the UNION leak) → input became SQL via f-string concatenation → fix = placeholder `?`/`%s`; attack strings then match nothing.
4. **"List the changes to move to PostgreSQL"**: placeholder + connection string (+ SERIAL / RETURNING). One sentence on *why* placeholders are safe: code and data travel separately; input can never change query structure.

## E. How marks are usually awarded (read this once)

- **Method > magic answer**: a correct formula with one arithmetic slip still earns most marks; a bare number with no working earns little. Always show the formula line.
- **Explanation questions**: they grade for 2 specific sentences (e.g., "RIDs stay valid" + "O(1)"). Write both, name the concepts.
- **Diagrams**: label everything — headers, tombstones, separators. Unlabeled = lost marks.
- **Queries**: must actually run. Wrong row count = 0 even if the idea was right; test each one.
- **Comments asked in the paper** ("explain in a comment…") are part of the marks — don't skip them.

## F. Last-hour triage (if you retain only 6 things)

1. The SELECT execution order + WHERE vs HAVING (file 01 §1.1)
2. LEFT JOIN anti-join + the ON-vs-WHERE trap (file 01 §1.3)
3. The 3-step DENSE_RANK CTE (file 02 §2.2)
4. The transaction skeleton + one-line atomicity answer (file 03 §3.2)
5. Cost table with instant arithmetic: B/2, ⌈log₂B⌉+1, 1 (file 05 §5.5)
6. Copy-up vs push-up + one-sentence reasons (file 06 §6.3)

Then do the mock exam in file 07 under a real 2-hour timer. Good luck.
