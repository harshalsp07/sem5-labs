# DBMS Internals — Exam Preparation Pack

**Course:** CSL303 / B24CS016 — Database Management Systems (IIT Bhilai)
**Module III: DBMS Internals — Lectures 19–26**

This pack gives you (1) nine hand-drawn Excalidraw diagrams that sketch every core
concept from Module III, and (2) a full question bank, answer key, and mock exam.

---

## 1. What's in this folder

| File | Contents |
|------|----------|
| `00_README.md` | This file — index, opening instructions, study plan |
| `01_question_bank.md` | 70+ questions organized lecture-by-lecture (L19–L26), with marks and difficulty |
| `02_answer_key.md` | Fully worked answers, including every numerical trace step-by-step |
| `03_mock_paper.md` | A 3-hour / 100-mark mock exam paper in exam format |

---

## 2. The diagrams (`../diagrams/`)

Every lecture has one sketch-style diagram plus a roadmap of the whole module.

| Diagram file | Lecture | Core ideas sketched |
|--------------|---------|---------------------|
| `00_module_roadmap.excalidraw` | — | The whole module: storage → files → indexes → buffer pool → execution |
| `01_storage_hierarchy.excalidraw` | L19 | Latency ladder (RAM 100 ns → SSD 100 µs → HDD 10 ms), why pages, why a DBMS builds its own buffer pool, I/O cost model |
| `02_slotted_pages.excalidraw` | L20 | Record layout, NULL bitmap, slotted page anatomy, RID = (page, slot), tombstones, compaction, forwarding pointers |
| `03_file_organization_and_catalog.excalidraw` | L21 | Heap vs sorted vs hashed files, page directory vs linked list, the system catalog, `sqlite_master` |
| `04_btree_basics.excalidraw` | L22 | Dense vs sparse, BST vs B+tree fanout math, height formula, occupancy invariants, B-tree vs B+tree, leaf entry formats, selectivity |
| `05_btree_operations.excalidraw` | L23 | Search, insert (copy-up vs push-up), root split, delete (redistribute vs merge), bulk loading, range scans, sequential-insert problem |
| `06_hashing_and_index_selection.excalidraw` | L24 | Static/extendible/linear hashing, global vs local depth, composite index ordering, covering indexes, when to (not) index |
| `07_buffer_pool.excalidraw` | L25 | Frames, page table vs page directory, pin counts, dirty bit, LRU vs Clock, sequential flooding, WAL |
| `08_query_processing_external_sort.excalidraw` | L26 | Volcano iterator model (open/next/close), pipelining vs blocking, external merge sort passes, 2N-per-pass cost, N ≤ B(B−1), replacement selection |

### How to open the `.excalidraw` files

**Option A — In your browser (no install):**
1. Go to <https://excalidraw.com>
2. Open the downloaded file, or simply **drag and drop** any `.excalidraw` file onto the page.

**Option B — Inside VS Code (recommended while studying):**
1. Install the extension **"Excalidraw"** (`Editor's Toolkit / excalidraw.excalidraw`).
2. Click any `.excalidraw` file in the Explorer — it opens as an editable sketch.

**Option C — VS Code preview only:** the *Excalidraw Viewer* extension renders read-only previews.

Everything is also plain JSON — you can read the raw file in any editor.

---

## 3. Suggested study path (one evening per week?)

| Day | Diagram | Do this |
|-----|---------|---------|
| 1 | `00` + `01` | Read the roadmap; trace the latency ladder; compute the 55,556-page example yourself |
| 2 | `02` | Draw a slotted page from memory; run the compaction trace |
| 3 | `03` | Fill in the heap/sorted/hash comparison table from memory |
| 4 | `04` + `05` | Derive fanout 500 on an 8 KB page; hand-trace inserts 1–5 into order-4 tree; trace one delete |
| 5 | `06` | Hand-trace an extendible-hashing split (d = 2); order columns in a composite index |
| 6 | `07` | Run the LRU trace 1,2,3,2,4,1,5,2; explain Clock in 3 sentences |
| 7 | `08` | Derive 991 runs / 2 passes / 600,000 I/Os; prove the N ≤ B(B−1) bound |
| 8 | — | Attempt `03_mock_paper.md` closed-book; check against `02_answer_key.md` |

---

## 4. The five numerical examples you should be able to redo from scratch

These appear directly (or in slight disguise) in the lectures and in the mock paper:

1. **Storage sizing (L19):** 500,000 rows × 400 B on 4 KB pages at 90 % fill
   → 9 rows/page → **55,556 pages ≈ 222.2 MB → 1.11 s scan at 200 MB/s**.
2. **Tree depth (L22):** 10⁶ keys — BST depth 20 vs B+tree fanout-100 depth **3**;
   8 KB page → fanout ≈ 8192/16 = **500**.
3. **B+tree insert trace (L23):** order n = 4, insert 1,2,3,4,5 → split at 4, copy-up 3.
4. **Extendible hashing (L24):** global depth d = 2; bucket overflow when local depth
   p < d → split only; p = d → **double the directory first**.
5. **External merge sort (L26):** N = 100,000 pages, B = 101 →
   R = ⌈100,000/101⌉ = **991 runs**, passes = ⌈log₁₀₀ 991⌉ = **2**,
   cost = 2N × (1 + passes) = **600,000 I/Os**; two-pass limit **N ≤ B(B−1)**.

---

## 5. Quick revision cheat-sheet (the whole module in 15 lines)

- Disk I/O dominates everything: **RAM ~100 ns, SSD ~100 µs, HDD ~10 ms** → count page I/Os, not CPU cycles.
- A **page** amortizes the ~9 ms fixed positioning cost; PostgreSQL 8 KB, SQLite 4 KB, InnoDB 16 KB.
- DBMS keeps its own buffer pool for **WAL write ordering** and **eviction policy** (sequential-scan pollution).
- **Slotted pages:** slot array grows ↓, records grow ↑, free space in middle; delete = tombstone (0xFFFF); compaction changes offsets, never slot numbers → **RID = (page_id, slot_no) is stable**.
- Updates that grow a record off-page leave a **forwarding pointer** instead of updating every secondary index.
- **Heap = fast inserts / slow lookups; sorted = fast ranges / O(N) inserts; hashed = O(1) point / no ranges.**
- **System catalog** is itself tables, rooted at a fixed page (SQLite: page 1, `sqlite_master`).
- B+tree wins because **fanout ≈ 500** on an 8 KB page → 3–4 levels hold billions of rows; height h ≤ log_⌈n/2⌉(N).
- Leaves hold (key → RID) or the whole row; internal nodes hold routing keys only → **copy-up on leaf split, push-up on internal split**; trees **grow at the root**.
- Deletion: prefer **redistribution** (no page deleted, no cascade) over merge (can cascade upward).
- Bulk loading: sort, fill leaves ~100 %, build bottom-up — avoids the 50 % occupancy of sequential inserts.
- **Extendible hashing:** split bucket if local < global depth; **double directory** only when local = global.
- Composite index rule: **equality columns first, range/ORDER BY last**; covering index = index-only scan, zero heap fetches.
- Buffer pool: **page table** (RAM, page→frame) vs **page directory** (disk, page→offset); **pin count** protects concurrent readers; **dirty bit** saves write-backs.
- **LRU + big sequential scan = sequential flooding**; fixes: Clock, LRU-K, 2Q, private ring buffers.
- Volcano model: every operator is an iterator (**open / next / close**); sort & hash are **blocking**.
- External merge sort: pass 0 makes ⌈N/B⌉ runs; each merge pass = 2N I/Os; two-pass limit **N ≤ B(B−1) ≈ B²**; replacement selection doubles run length (average 2B) on random data.

Good luck — draw the diagrams from memory first, then compare with the files.
