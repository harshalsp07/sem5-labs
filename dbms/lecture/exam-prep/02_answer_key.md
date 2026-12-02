# Answer Key — Module III Question Bank

Worked answers for every question in `01_question_bank.md`. Numerical problems show
every step. H = Lecture 19, and so on for figure references.

---

## Lecture 19 — Storage Hierarchy & the Page

**1.** RAM access ≈ **100 ns** (byte-addressable, tens of GB/s). SSD ≈ **100 µs**
(1–7 GB/s, no seek). HDD ≈ **10 ms** (seek + rotation dominate).
RAM→HDD ratio: 10 ms = 10,000,000 ns; 10,000,000 / 100 = **100,000× (5 orders of
magnitude)**. This gap means disk cannot be treated as "slow RAM" — every algorithm
must be organized around blocks of data moved in bulk, not random byte access.

**2.** Mechanical positioning dominates. Seek + rotational wait ≈ **8–10 ms**;
transferring 8 KB ≈ **0.05 ms**. Fixed cost is **> 99.5 %** of total time, so
fetching the *next* 8 KB is effectively "free" → the DBMS must amortize one
positioning cost over many records: transfer whole **pages**.

**3.** PostgreSQL **8 KB**, SQLite **4 KB**, MySQL InnoDB **16 KB**.

**4.** Two reasons from the lecture:
1. **Write ordering for crash recovery (WAL):** the OS may flush dirty pages in any
   order; a DBMS must guarantee log records reach disk *before* the data pages they
   describe, or a power failure can leave unrecoverable state.
2. **Domain-specific eviction:** the OS uses generic LRU, which suffers *sequential-scan
   pollution* — a one-time scan flushes the hot working set (index roots, catalog).
   A DBMS can use knowledge of access patterns to retain hot pages.

**5.** (a) Usable/page = 4096 × 0.90 = **3686 B**. (b) Rows/page = ⌊3686/400⌋ = **9**.
(c) Pages = ⌈500,000/9⌉ = **55,556**. (d) Size = 55,556 × 4 KB ≈ **222.2 MB**.
(e) Time = 222.2 MB / 200 MB/s ≈ **1.11 s**.

**6.** Three reasons: **amortization** (spread the ~9 ms fixed I/O cost over many
records), **alignment** (page boundaries line up with OS filesystem and hardware block
boundaries), **unified abstraction** (records, indexes, logs are all built from pages).

**7.** Disk I/O is orders of magnitude slower than CPU, so algorithm complexity is
measured in **page I/Os**, not CPU cycles. Simple nested loop join:
`Cost = B(R) + B(R)·B(S)` page I/Os. Fewer page I/Os ≈ faster (almost always).

**8.** No — the lesson survives, only the constants change. NVMe is still ~1000× slower
than RAM (100 µs vs 100 ns), transfers are still block-based, and SSD writes suffer
erase-block penalties and write amplification. Page-based design remains optimal.

---

## Lecture 20 — Record Layout & Slotted Pages

**9.** The record header contains an **offset array** for the variable-length fields.
The start of the 2nd VARCHAR is stored as the *end offset of the 1st* (or explicitly
as entry 2 of the offset array). The engine jumps to `base + offset[1]` — O(1).

**10.** A **NULL bitmap** in the record header: **1 bit per column**. Bit **set (1)**
⇒ column is NULL ⇒ **zero bytes** are stored for that field in the data section;
bit clear ⇒ a valid value is present. This both saves space and cleanly distinguishes
NULL from 0 and "" under SQL's 3-valued logic.

**11.** Deletions leave **holes**: dead bytes between live records that can never be
reused (fragmentation), and updates that grow/shrink records make offsets invalid.
Slotted indirection exists to solve exactly this.

**12.** Layout (bottom-up):
```
+--------------------------------------------+
| header | slot0 slot1 slot2 ...  → grows ↓  |
|        (each slot = offset, length)        |
|              FREE SPACE                    |
|  ... recB recA        ← records grow ↑     |
+--------------------------------------------+
```
Header holds page-level info, the number of slots, and `free_space_pointer`
(the lowest byte used by the slot array). Slot entries hold **(record offset, record
length)**. Slot array grows downward from the header; record bytes grow upward from
the page end; they meet at the free space.

**13.** Because the slot **number** never changes — compaction only rewrites the
*offset* stored inside the slot entry. Indexes point to the RID `(page_id, slot_no)`,
which is unchanged, so lookups still resolve in O(1).

**14.** (a) **No.** (b) Only the offset value inside **slot 2's directory entry** in the
page header: 4086 → 4091. (c) Indexes continue to reference `(page_id, 2)` — the RID —
and keep working with zero maintenance.

**15.** RID = **(page_id, slot_number)** — PostgreSQL calls it **ctid =
(block_number, tuple_index)**. The slot number is stable under compaction; the RID
changes only if the record moves to a different page.

**16.** The engine leaves a **tombstone at (page_id, slot_no)** containing a
**forwarding pointer** to the record's new page. Rewrite-in-place would require
updating every secondary index (each index stores RIDs; that means many random I/Os
across B+trees). The forwarding pointer converts all of that into a **single one-hop
pointer lookup** at read time.

**17.** `get` O(1) · `insert` O(1) amortized · `delete` O(1) (slot → tombstone 0xFFFF) ·
`compact` O(N_live). Compaction is **lazy** — triggered only when an insert fails
despite enough aggregate free space — and is bounded by the small page size
(N_live ≤ ~200), so it stays cheap.

**18.** (any two)
- **Free Space Map (FSM):** separate tree tracking approximate free bytes per page →
  O(log N) / O(1) lookup of a target page.
- **Linked list of pages:** header page points to a list of full pages and a list of
  pages with available space — simple, but the chain must be walked.
- **Append-only / page scan:** always append; trivial but wastes space in fragmented files.

**19.** Misaligned multi-byte fields force extra CPU cycles or memory traps, and
padding wastes bytes. Trick: order columns **largest alignment → smallest**
(INT8 → INT4 → INT2 → VARCHAR). Endianness: reading a big-endian page on a
little-endian machine yields **complete garbage** — pick one convention and hold to it
(Lab 7 standardizes little-endian, `"<HH"`).

---

## Lecture 21 — File Organization & the System Catalog

**20.**

| Op | Heap | Sorted | Hash |
|----|------|--------|------|
| Insert | fast | slow (O(N)) | fast |
| Point lookup | O(N) scan | O(log N) | **O(1)** |
| Range scan | O(N) scan | **fast** (sequential) | bad |
| Ordered output | no | **yes** | no |

(a) OLTP orders table → **hashed** (or B+tree index) for O(1) point lookups with fast
inserts. (b) Read-only date-range archive → **sorted** file (sequential range scans,
no writes to worry about).

**21.** Hash: `h(K)` goes **directly** to the target bucket page → O(1) vs heap's O(N)
scan and sorted file's O(log N). Ranges are hopeless in a hash file: consecutive key
values hash to **unrelated** buckets, so a range degenerates to touching everything.

**22.** Clustering = physically storing related records **near each other**. A clustered
index orders the table's own pages by the index key, so range-query results sit on
consecutive pages (sequential I/O). Only **one** key is possible because there is only
**one physical order** of the pages. SQLite rowid tables are clustered by rowid;
PostgreSQL's `CLUSTER` is a one-time reorganization.

**23.** (1) **Random access:** O(1) lookup of page k — no pointer chain to walk.
(2) **Free-space search:** the insert path scans *small directory entries* to find a
page with room, instead of reading actual data pages from disk.

**24.** offset = page_id × PAGE_SIZE = 37 × 8192 = **303,104 bytes**.

**25.** Catalog stores: table definitions (columns, types), index definitions, views,
constraints, statistics. SQLite: **`sqlite_master`**. Bootstrapping: the root catalog
page is at a **fixed, well-known location** (typically **Page 1**) hardcoded into the
file format — opening a database reads page 1 directly; no prior metadata needed.

**26.** `"SQLite format 3\0"` — the magic header string. It identifies the file type
and lets tools (e.g., `xxd`) and the engine validate the file. Everything — tables,
indexes, the catalog — is pages in that one file.

---

## Lecture 22 — Indexes & B+tree Basics

**27.** A sparse index stores pointers only to **selected anchor keys** (e.g., the first
record of each page). Invariant: key K between anchors Aᵢ and Aᵢ₊₁ must live in page i —
true **only if the file is sorted**. In an unordered heap, records go wherever free
space exists, so keys between anchors are scattered arbitrarily and would be missed.

**28.** Reads are fine (binary search O(log₂ N), ranges are sequential), but
**inserts are fatal**: inserting a row in sorted position means sliding records across
pages — O(N) page writes — or overflow pages, which fragment over time. Excellent for
static archives, disastrous for OLTP.

**29.** BST: depth ≈ log₂(10⁶) ≈ **20 levels** → up to 20 disk I/Os per lookup.
B+tree fanout 100: log₁₀₀(10⁶) = **3 levels** → 3 I/Os. Each extra fanout bit
multiplies what one I/O can address; high fanout collapses height.

**30.** (a) 8192 / (8 + 8) = **512 entries** per internal node.
(b) Fanout **≈ 500**. (c) Level 1: **500** records; Level 2: 500² = **250,000**;
Level 3: 500³ = **125 million**; Level 4: 500⁴ = **62.5 billion**.

**31.** h ≤ log_⌈n/2⌉(N). For n = 4 (max 3 keys/node):
- Internal node: max **3 keys / 4 pointers**; min **⌈4/2⌉ − 1 = 1 key** (2 children).
- Leaf node: max **3 KV pairs**; min **⌈3/2⌉ = 2 keys**.
- Root: as few as **1 key / 2 children** (if non-empty). A 4th key ⇒ overflow ⇒ split.
Half-full minimum keeps the tree from degenerating and bounds depth.

**32.** (1) B+tree internal nodes carry **no data records/RIDs**, so many more routing
keys fit per page → **higher fanout → shallower tree → fewer I/Os per lookup**.
(2) Leaves are **linked**, giving fast sequential range scans; and since the vast
majority of keys sit near the bottom, the chance a B-tree finds a key in an upper
level is negligible — not worth the lost fanout.

**33.** Option 1: **key → RID (page_id, slot_no)** — secondary index, rows stay in the
heap file. Option 2: **key → entire data row** — index-organized/clustered table
(SQLite rowid tables, MySQL InnoDB clustered index). Duplicates: store
**(K, [RID₁, RID₂, …])**, or treat **(K, RID)** as one composite unique key.

**34.** Every insert/update/delete on an indexed column must also update **every index
on that table** (each holds a K → RID entry). Batch loads therefore issue multiple
random I/Os per row across all B+trees — the **write tax** / write amplification.

**35.** Selectivity ≈ 50 % (500,000 of 1,000,000 rows). The index route = descend the
tree, then chase **~500,000 RIDs** → up to 500,000 **random** page reads. A sequential
scan reads the whole heap **sequentially** in a fraction of that time. Optimizer
correctly rejects the index.

**36.** Selectivity = matching rows / total rows N. Index wins at **≤ ~1 %**
(a few rows); loses at 30–50 %. SQL:
```sql
CREATE UNIQUE INDEX idx_student_email ON student(email);
CREATE INDEX idx_dept_credits  ON student(dept_name, tot_cred DESC);
```

---

## Lecture 23 — B+tree Operations

**37.** A leaf's separator key **stays in the leaf** because leaves hold the actual
data; the parent needs a *copy* as a routing guidepost (search still must find the key
in the leaf, and range scans read leaves directly). Internal nodes hold **only
routing** keys — retaining the middle key in the child too would duplicate routing
logic and waste page capacity, so it is **pushed up** (moved, not copied).

**38.** When the root overflows, its middle key becomes a **new root** with the two
halves as children; height +1 and **every existing leaf is pushed down exactly one
level simultaneously** → all leaves stay at the same depth → perfectly balanced, with
no rotations (unlike AVL/Red-Black trees).

**39.** Order n = 4 (max 3 keys/node):
1. Insert 1, 2, 3 → single leaf **[1 | 2 | 3]**.
2. Insert 4 → overflow **[1|2|3|4]** ⇒ split into **[1 | 2]** and **[3 | 4]**,
   **copy up 3** → root [3], children [1|2], [3|4].
3. Insert 5 → right leaf has room ⇒ **[3 | 4 | 5]**.
   Final: root **[3]**, leaves **[1|2] ⇄ [3|4|5]**.

**40.** Leaf [10 | 15 | 20] + insert 25 → overflow [10|15|20|25]:
split into **Left [10 | 15]** and **Right [20 | 25]**, **copy up 20** to the parent
(parent gains router 20), and the two leaves are linked: [10|15] ⇄ [20|25].

**41.**
1. **Search:** descend to the leaf containing K; delete (K, V).
2. **Occupancy check:** if leaf still has ≥ **⌈(n−1)/2⌉** keys → done (simple delete).
3. **Case A — borrow (redistribute):** if an immediate sibling has *more than the
   minimum*, move a key over and **adjust the parent separator** to the new boundary.
4. **Case B — merge:** if both siblings are at minimum, merge the node with a sibling
   and **remove the separator from the parent** (parent may underflow → recurse).
5. **Root shrink:** if the root is left with 1 child, drop it → height −1.

**42.** Redistribution touches only the underflowing node, its sibling, and **one
separator in the parent** — no page is deleted, nothing propagates upward. Merging
**deletes a page and a parent separator**, which can make the parent underflow and
**cascade merges all the way to the root**. Cheaper, more local ⇒ always preferred.

**43.** Every new key is greater than all previous keys ⇒ always targets the
**rightmost leaf**. When it fills and splits, the left half is **permanently sealed**
(never receives another insert). Result: every leaf ≈ **50 % occupancy** — half the
disk space wasted. Bulk loading instead fills each leaf ~full and builds upward.

**44.** (1) **Sort** all entries (external sort if needed). (2) Fill **leaf pages**
sequentially to ~full; link them. (3) Build the next level up from the leaves' first
keys, filling internal pages ~full; repeat to the root. I/O complexity:
**O(N log N) + O(N)** — one sort pass plus linear page writes, with ~100 % occupancy.

**45.** Descend to the **first leaf that could contain lo** (standard root-to-leaf
search on lo). Then walk the **linked leaves left→right**, collecting entries while
key ≤ hi; stop at the first key > hi. The **sibling pointers between leaves** make the
sequential walk possible without re-descending from the root.

**46.** Point search **O(logₙ N) = h**; insert/delete **O(h)** (1–2 I/Os; splits/merges
rare and amortized); range scan of k rows **O(h + #leaf-pages-touched)**; bulk load
**O(N log N) + O(N)**. Real-world searches ≈ **1 disk I/O** because the upper levels
(root, internal nodes) stay **cached in RAM** in the buffer pool — only the leaf miss
hits disk.

---

## Lecture 24 — Hashing & Index Selection

**47.** Static hashing fixes the bucket count N: h(K) mod N. Growth sends keys to
occupied buckets → **overflow chains** → lookups that used to be one page I/O become
chain walks, degrading toward a scan. Rebuilding at N′ doubles everything (downtime).

**48.** Global depth **d** = bits used by the directory (2^d directory entries). Local
depth **p** = bits *actually distinguishing* a bucket's keys.
- **Overflow with p < d:** split the bucket in two; **local depth p → p+1**; only the
  directory entries that pointed to the old bucket are re-split between the two new
  buckets. **Directory does NOT double.**
- **Overflow with p = d:** the bucket has exhausted the directory's resolution ⇒
  **double the directory (d → d+1)**, then split the bucket; half the entries are
  copied with a flipped bit.

**49.** **No.** Local p = 2 < global d = 3: the directory already has 2³ = 8 pointers of
resolution. The overflowing bucket simply splits into two buckets each with p = 3, and
the affected pointers are re-pointed. Exactly **one new bucket page** is allocated.

**50.** Base (d = 2, 4 entries, capacity 2):
```
Directory      Buckets (ld shown)
00 ───────────▶ A{00: k}          ld=2
01 ───────────▶ B{01: k}          ld=2
10 ───────────▶ C{10: k}          ld=2
11 ───────────▶ D{11: k}          ld=2
```
One key per bucket ⇒ no overflow. Insert a second 00-key into A:
A overflows at ld = d = 2 ⇒ **double directory to d = 3 (8 entries)** and split A into
A₀{keys ending 00 after the new bit… i.e. 000, ld=3} and A₁{001, ld=3}; entries 000→A₀
and 001→A₁. The other buckets get duplicate pointers: 010 & 011 → B, 100 & 101 → C,
110 & 111 → D (B, C, D still have ld = 2 < 3, each pointed to by two entries).

**51.** Linear hashing: **no directory**; a **split pointer S** advances round-robin,
splitting bucket S (even if the overflow happened elsewhere) and using two hash
functions hᵢ(K) = K mod (2ⁱ·N) and hᵢ₊₁(K) = K mod (2ⁱ⁺¹·N).
Pros: no directory overhead, sequential allocation. Cons: **temporary overflow
chains** survive until the split pointer sweeps around to the overflowing bucket.
Extendible: instant point-lookup guarantee, but directory doubling on deep splits.

**52.** Hash wins point lookups: **O(1)** vs B+tree's O(logₙ N) (a few I/Os). But DBMSs
default to B+trees because hash indexes **cannot do range scans, prefix searches, or
ordered output** — consecutive keys live in unrelated buckets — and B+trees' upper
levels are RAM-cached, so their real-world cost is already ≈ 1 I/O.

**53.** Build on **(customer_id, order_date)**. `customer_id` is the **equality**
column → it must lead, narrowing immediately to customer 1042's few entries; within
that tiny contiguous range, the tree scans `order_date ≥ 2026-01-01`. Reversed,
`order_date` first would select **all orders since 2026 across all customers** —
scattered over thousands of pages — and then couldn't even use customer_id further.

**54.** Index (country, state, city):
- **(a)** Only the **country prefix** is usable: `country = 'India'` is an equality on
  the leading column, but `city = 'Bhilai'` cannot be sought because `state` (the
  middle column) is unspecified — city values within India are not contiguous. Works,
  then filters city within the India range. Partial win.
- **(b)** **Cannot use the index efficiently**: `state` is the second column with no
  leading-column predicate ⇒ sequential scan.
- **(c)** **Full use**: equality, equality, then `city LIKE 'B%'` = a **range** on the
  last column. The ideal pattern (equality first, range last).

**55.** A **covering index** contains **every column** the query references
(SELECT, WHERE, JOIN, ORDER BY). Standard scan: find 10,000 (K, RID) entries → 10,000
**heap fetches** = thousands of random I/Os. Covering: all attributes live **inside the
leaf pages** ⇒ scan contiguous leaf pages sequentially, **never touch the heap** ⇒
random I/O eliminated.

**56.**
| DO index | DO NOT index |
|---|---|
| WHERE columns with high selectivity | Tables under 500 rows |
| Foreign-key columns (speed up joins) | Low-selectivity flags (booleans, status) |
| Columns used in ORDER BY | Write-heavy logging tables |
| Unique identifier columns | Redundant prefixes of existing composites |
| Composite: equality first, then range | Unused/idle indexes |

**57.** Any of: (1) **low selectivity** — predicate matches a large fraction (30–50 %+),
so RID-chasing loses to sequential I/O; (2) index is **not covering** ⇒ heap fetches
dominate; (3) **small table** (fits in a few pages — scan is cheaper than tree descent).

**58.** Each inserted row must add an entry to **every** secondary index on the table:
each one is a separate B+tree descent + leaf write = multiple **random I/Os per row**.
A batch of M rows × I indexes ⇒ M·I random writes — I/O amplification that
collapses ingest throughput.

---

## Lecture 25 — Buffer Pool Management

**59.**
- **Frame:** a physical 4096-byte slot in **RAM** holding one page's bytes.
- **Page table:** hash map **page id → frame id**, lives in **RAM**; O(1) cache lookup.
- **Page directory:** maps **page id → file offset**, lives **on disk**; durable;
  tells the disk manager where each page's bytes are.

**60.** `fetch_page(pid)`:
- **Hit** (page table has pid): **pin_count++**, return frame id.
- **Miss:**
  1. Choose an unpinned victim (pin_count == 0) via the replacement policy;
     abort/wait if none exist.
  2. If victim **is_dirty** → flush its bytes to disk.
  3. Remove victim's old pid from the page table.
  4. Read pid from disk into the frame.
  5. Add mapping pid → frame id.
  6. **pin_count = 1, is_dirty = False**; return frame id.

**61.** Two concurrent worker threads are actively using that frame. Evicting it
(read another page over it) leaves both queries reading **corrupted data** or
segfaulting on memory that now holds a different page. Pin count = "do not touch."

**62.** **LRU** tracks access timestamps; evict the least-recently-referenced frame —
strong performance but timestamp bookkeeping per access. **Clock:** all frames in a
circle with a **usage bit**; the **clock hand** sweeps, giving each bit=1 frame a
second chance (bit → 0) and evicting the first bit=0 frame — an **O(1)-amortized,
hardware-friendly approximation** of LRU with no per-access timestamps.

**63.** Frames 0–7 all have usage bit = 1. The hand inspects all **8 frames** during the
first revolution, flipping every bit 1→0; on the **9th step** it re-inspects frame 0,
sees bit = 0, and evicts **frame 0**. Total: **9 frame inspections**. Afterward frame 0
holds the new page (bit = 1); the other 7 keep bit = 0.

**64.** 3 frames, LRU, sequence **1, 2, 3, 2, 4, 1, 5, 2**:

| Access | Result | Frames (LRU→MRU) | Note |
|--------|--------|------------------|------|
| 1 | miss | [1] | |
| 2 | miss | [1,2] | |
| 3 | miss | [1,2,3] | |
| 2 | **hit** | [1,3,2] | 2 refreshed |
| 4 | miss | [3,2,4] | evict 1 |
| 1 | miss | [2,4,1] | evict 3 |
| 5 | miss | [4,1,5] | evict 2 |
| 2 | miss | [1,5,2] | evict 4 |

Hits = **1**, misses = **7**, evictions = 4. Hit rate = 1/8 = **12.5 %** — the
sequential-flooding effect in miniature.

**65.** With 100 frames and a 10,000-page scan: each scanned page is pinned, used
once, unpinned, and never touched again — under LRU, **every** scan page evicts a
cached page. The **entire hot working set** (index roots, small lookup tables, catalog)
is wiped; when the scan ends, the pool is full of **cold pages never referenced
again**. Defenses: **LRU-K** (K reference timestamps), **2Q** (new pages enter FIFO
queue A1; promoted only if re-referenced), **private ring buffers** (PostgreSQL's
32-frame scan buffer), MRU for scan-tail retention.

**66.** WAL (write-ahead logging): a **dirty page may not be flushed before the log
record describing its change is durable on disk**. On eviction of a dirty page, the
buffer pool must first ensure/force the corresponding WAL flush — otherwise a crash
could leave the page written but its log absent, making the change unrecoverable.

**67.** A sequential scan uses a **private 32-frame ring buffer** instead of shared
buffers: each scanned page cycles through those 32 frames and is released immediately,
so the scan's cold pages never enter — and never evict — the shared pool's hot index
and catalog pages. The 1 TB scan only ever pollutes 32 frames.

---

## Lecture 26 — Volcano Model & External Merge Sort

**68.** Proposed by **Goetz Graefe (1990)**. Every operator is an iterator with
**open()** (initialize state, allocate memory, open children), **next() → Tuple\***
(return next tuple or NULL when exhausted), **close()** (release memory, close
children). Data flows **upward, pull-based (demand-driven)**. Used by **PostgreSQL,
SQLite, MySQL, Oracle, SQL Server**.

**69.** Tuples are pulled only as the root consumer demands them; intermediate results
are **never written to disk between operators** — a tuple can be read, filtered, and
projected in one pass (pipelining), so memory stays minimal. **Blocking** operators
that must see all input before emitting any — **sort, hash build (hash join), and
full aggregation** — must materialize their input.

**70.** RAM cannot hold the file (N pages > B frames), and quicksort needs random
access to the entire array — random disk I/O is catastrophic. Merge sort's **runs can
be built with sequential I/O and merged with bounded memory**: it never needs more
than B frames regardless of N — the universal out-of-core algorithm.

**71.** N = 100,000, B = 101:
(a) Runs R = ⌈N/B⌉ = ⌈100,000/101⌉ = **991 runs** (each ≤ 101 pages).
(b) Fan-in = B−1 = 100 ⇒ passes = ⌈log₁₀₀ 991⌉ = ⌈1.498⌉ = **2 merge passes**.
   Check: pass 1 merges 991 → ⌈991/100⌉ = 10 runs; pass 2 → 1.
(c) Each pass costs 2N I/Os (read N + write N):
   cost = 2N × (1 + passes) = 2 × 100,000 × 3 = **600,000 I/Os**.

**72.** N = 200,000, B = 251:
(a) R = ⌈200,000/251⌉ = **797 runs** (251 × 796 = 199,796 < 200,000 ≤ 251 × 797).
(b) Fan-in = 250 ⇒ pass 1: ⌈797/250⌉ = 4 runs; pass 2: ⌈4/250⌉ = 1 ⇒ **2 merge passes**.
(c) Cost = 2 × 200,000 × (1 + 2) = **1,200,000 I/Os**.

**73.** Pass 0 fills all B frames at a time, sorts in memory, writes a run ⇒ runs of
size **B** ⇒ R = ⌈N/B⌉ runs. Pass 1 merges with fan-in **B−1** (B−1 input buffers +
1 output buffer) ⇒ one pass handles at most B−1 runs ⇒ two passes require
⌈N/B⌉ ≤ B−1, i.e. **N ≤ B(B−1) ≈ B²**.
Minimum B for N = 2,000,000: B(B−1) ≥ 2×10⁶ ⇒ B² − B − 2×10⁶ ≥ 0 ⇒
B ≥ (1 + √(1 + 8×10⁶))/2 ≈ (1 + 2828.4)/2 ≈ 1414.7 ⇒ **B = 1415** frames.

**74.** N ≤ 10,000 × 9,999 × 8 KB ≈ **800 GB**.

**75.** Fill **B−2 frames** as a min-heap. Repeatedly: extract min tuple t → output
buffer; read next input tuple k; **if k ≥ t → push into the active heap** (it can still
join the current run); **if k < t → push into the secondary heap** (reserved for the
next run). When the active heap empties, swap heaps ⇒ start the next run.
Key result: on **random** data, average run length ≈ **2B** pages (the snowplow keeps
growing as tuples sink behind the run's maximum). On **strictly reverse-ordered**
input, every arriving tuple is smaller than everything output so far (the output is
ascending, input descending), so **every tuple goes to the secondary heap
immediately**; the active heap never refills, and each run is only the initial
heap load ≈ B−2 pages — the snowplow never gets to snow.

**76.** PostgreSQL sorts in memory with **quicksort when the dataset fits within
`work_mem`**; raising `work_mem` past the dataset size avoids pass 0's spill to disk
entirely (no external merge). Risk: `work_mem` is **per sort operation per
connection** — on a multi-tenant server, dozens of concurrent queries × a large
`work_mem` ⇒ memory exhaustion, swapping, OOM kills.

---

## Integration answers (sketches)

**77.** (1) **Catalog** (a table on pages, rooted at page 1) → look up `student`'s
columns and its index. (2) **B+tree index on id**: descend root → internal → leaf
(~3 page reads, upper levels cached) → leaf entry **(42, RID)**. (3) **Buffer pool
fetch(RID.page_id)**: page table lookup (hit: pin++; miss: evict via Clock, flush if
dirty, read from page-directory offset). (4) **Slotted page**: use RID.slot_no to
index the slot array → slot holds (offset, length) → slice the record bytes.
(5) Extract `name`, unpin the frame. Data structures: catalog tables, B+tree,
page table (hash), page directory (disk), slot directory (in-page array).

**78.** The database file is one sequence of pages. A **table row** lives inside a
slotted page (RID = page,slot). A **B+tree node** is one page (internal or leaf) whose
leaf entries store RIDs. The **catalog** is itself heap tables of metadata pages.
The **FSM/page directory** track page metadata. Bindings: page id → file offset
(page directory, disk); page id → frame (page table, RAM); key → RID (index leaves);
RID → bytes (slot directory). One address space, one I/O unit.

**79.** (1) **Write tax:** every INSERT now maintains 5 B+trees — 5 extra random-leaf
writes per row (write amplification). (2) **Selectivity matrix violations:** if some
indexed columns are low-selectivity flags (status/boolean) they add maintenance cost
and are never used by the optimizer. (3) **Redundant/unused indexes:** overlapping
prefixes and never-used indexes sit idle in the catalog yet are still updated on every
write — drop them (`DROP INDEX`).

**80.** Build **(dept_name, salary DESC)** — optionally INCLUDE name / append name to
make it covering: `CREATE INDEX ON instructor(dept_name, salary DESC, name);`
Equality on the leading column `dept_name` pins the range; `salary DESC` matches the
ORDER BY so no sort node is needed; with `name` in the leaf, the query is an
**index-only scan** — zero heap fetches, sequential leaf walk in salary order.
