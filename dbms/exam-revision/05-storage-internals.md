# 05 — Storage Internals: Pages, Records & File Organizations (Labs 7a, 7b)

This is the "DBMS internals" material — diagrams, byte math, and the cost table. Short-answer gold.

---

## 5.1 Why pages? The storage hierarchy (your lab PDF's table)

| Layer | Latency | Human scale (×10⁹) |
|---|---|---|
| CPU registers | ~0.5 ns | 1 second |
| L1–L3 cache | 1–20 ns | 2 s – 1 min |
| DRAM | 50–100 ns | 2–4 minutes |
| NVMe SSD | 20–100 µs | **7–35 hours** |
| Magnetic HDD | 5–10 ms | **2–4 months** |

Disk is ~100,000× slower than RAM → the DBMS minimizes the **number of disk accesses**, not CPU work. Hence:

> **The page is the atomic unit of disk transfer.** The DBMS never reads individual records from disk — always whole pages. Yours: **PAGE_SIZE = 4096 bytes**.

## 5.2 The heap file (lab 7a)

A heap file = sequence of pages, unordered. **Page k lives at byte offset k × PAGE_SIZE.**
```python
RID = namedtuple("RID", ["page_id", "slot_no"])   # the ADDRESS of a record
```
**Insert strategy:** first-fit — scan pages in order, insert into the first with room; if none, append a new page. Cost ≈ 2 I/O (read page, write page).

## 5.3 The slotted page — the diagram to draw from memory

```
byte 0                                              byte 4096
┌──────────┬──────────────────────────┬── ... ───────┐
│  header  │ slot dir →               │   ← free     │ ← records
│ (4 bytes)│ slot0 slot1 slot2 …      │    space     │    (grow ↓ from end)
│ num_slots│ (offset,length) each 4B  │              │  [rec C][rec B][rec A]
│ free_end │                          │              │
└──────────┴──────────────────────────┴──────────────┘
```
- Header: `(num_slots: u16, free_end: u16)` — little-endian `struct.Struct("<HH")`, 4 bytes.
- Slot i lives at `4 + 4i`; each slot = `(offset: u16, length: u16)`.
- Records grow **downward from byte 4096**; slot directory grows forward.
- `free_space() = free_end − (4 + num_slots × 4)` ← **this formula will be on the exam.**

### Worked example (from your PDF): insert b"Alice" (5B), b"Bob" (3B), b"Charlie" (7B)
| After | num_slots | free_end | slot contents |
|---|---|---|---|
| Alice | 1 | 4091 | slot0 = (4091, 5) |
| Bob | 2 | 4088 | slot1 = (4088, 3) |
| Charlie | 3 | 4081 | slot2 = (4081, 7) |

free_space = 4081 − (4 + 12) = **4065**.

### The four operations (your implementations, annotated)

**insert(record) → slot_no | None** — need room for record **+ one new slot entry**:
```python
needed = len(record) + SLOT_SIZE            # e.g. 5 + 4 = 9 for b"Alice"
if self.free_space() < needed: return None  # page full
new_offset = self.free_end - len(record)    # write just below free_end
self.data[new_offset:new_offset+len(record)] = record
self._set_slot(self.num_slots, new_offset, len(record))
self._set_header(self.num_slots + 1, new_offset)
```

**delete(slot_no) → bool — the tombstone:**
```python
self._set_slot(slot_no, 0, 0)   # TOMBSTONE = (0, 0); num_slots UNCHANGED
```
**Why tombstones instead of renumbering? (2-mark classic)** Secondary indexes (the B+ tree of Lab 8) store **RIDs**. If slots were renumbered on delete, every index entry pointing past the deleted record would go stale. A tombstone is O(1), never renumbers, and `get()` on it returns None.

**compact() — defragmentation:**
```python
live = [(i, self.get(i)) for i in range(num_slots) if slot(i) != TOMBSTONE]  # 1. extract first!
cur = PAGE_SIZE
for slot_no, rec in live:                    # 2. repack from the end, tightly
    new_offset = cur - len(rec)
    write rec; self._set_slot(slot_no, new_offset, len(rec))  # 3. slot NUMBERS kept
    cur = new_offset
self._set_header(self.num_slots, cur)        # 4. num_slots unchanged
```
**Why compaction is needed (2-mark classic):** insert requires *contiguous* free space. Ten deleted 50-byte records = 500 dead bytes, but a 100-byte insert still fails if no single contiguous gap fits. Extract-then-repack avoids overwriting a record while shifting.

**scan() — generator:**
```python
for pid in range(self.num_pages()):
    page = self.read_page(pid)
    for slot_no in page.live_slots():
        yield (RID(pid, slot_no), page.get(slot_no))
```
**Why a generator?** Streams one page at a time — O(1) memory regardless of file size; supports early termination.

---

## 5.4 Record encoding (lab 7b, Part A)

```
┌────────────┬─────────────┬──────────────────────┬───────────────┬────────────────┐
│ num_fields │ NULL bitmap │ offset array (1 u16  │ fixed-length  │ variable-length│
│    u16     │ ⌈n/8⌉ bytes │ per VARCHAR: END off)│ fields        │ data           │
└────────────┴─────────────┴──────────────────────┴───────────────┴────────────────┘
```
- Types: `INT` `<i` 4B · `SMALLINT` `<h` 2B · `FLOAT` `<d` 8B · `CHAR(n)` exactly n bytes space-padded · `VARCHAR` variable.
- NULL bitmap: bit i = 1 means field i is NULL — byte `i // 8`, bit `i % 8`, LSB first.
- Fixed NULL fields keep their (zero) slot → **every fixed field is at a constant offset**.
- NULL VARCHAR stores 0 bytes; its end offset equals the previous VARCHAR's end.
- Offset array gives **O(1) access to any VARCHAR**: two reads (start = entry k−1 or var_start; end = entry k) without decoding preceding fields.

### Worked example — THE exam calculation (Zhang row)
Schema `STUDENT = (id INT, name VARCHAR, dept_name VARCHAR, tot_cred SMALLINT)`, row `(128, "Zhang", "Comp. Sci.", 102)`:

```
data bytes:   id 4B  +  "Zhang" 5B  +  "Comp. Sci." 10B  +  tot_cred 2B  = 21
overhead:     num_fields 2B + bitmap 1B (4 fields) + 2 offsets × 2B       = 7
total:        28 bytes
```
Layout: offsets start at 2+1=3; two VARCHARs → offset array ends at 3+4=7 = var_start. Bytes: `80 00 | 00 | 07 00 12 00 | 80 00 00 00 | 5A 68 61 6E 67 43 6F 6D 70 2E 20 53 63 69 2E 66 00 66`.

**Compare:** fixed-length CHAR(20) version = 4+20+20+2 = **46 bytes** (vs 28). When is fixed better? Numeric/sensor/tick logs — O(1) offset arithmetic, in-place updates. When variable? Sparse NULLs, varying text — compact.

**NULL design trade-off (report question):** this format reserves space for NULL fixed fields (fast access, wasted bytes); PostgreSQL omits NULLs from the tuple (compact, but finding field *i* requires walking the bitmap).

---

## 5.5 File organizations: Heap vs Sorted vs Hashed (lab 7b, Part B)

Simulated `Disk` counts every page read/write. Page = `{"recs": [(key, payload)...], "next": pid|None}`, capacity `cap`.

### THE cost table (memorize; B = number of pages)
| Operation | Heap | Sorted | Hashed |
|---|---|---|---|
| Point lookup | **~B/2** | **⌈log₂B⌉ + 1** | **~1** |
| Range scan | **B** (everything) | descend + walk matching pages | **all pages** (scatter) |
| Insert | ~2 | find page + overflow/shift | ~2 (+overflow) |
| Delete | B/2 + 1 | log₂B + 1 | 2 |

### Worked cost calculations (practice the arithmetic!)
**B = 512 pages:** heap = 512/2 = **256**; sorted = ⌈log₂512⌉+1 = ⌈9⌉+1 = **10**; hashed = **1**.
**B = 400** (your measured setup): heap ≈ 200 (measured 210.7); sorted = ⌈log₂400⌉+1 = ⌈8.64⌉+1 = 9+1 = **10** (measured 9.7); hashed **1** (measured 1.0).
**B = 1024:** 512 / 11 / 1. **B = 2000:** 1000 (measured 1002.6) / ⌈10.97⌉+1 = 12 (measured 12.0) / 1.
> Being able to say "my measured numbers match Lecture 21's formulas" is exactly what the lab rewarded.

### How each one works (the algorithms you implemented)
- **Sorted:** primary pages in key order; overflow chains for spill. `_find_page(key)` = **binary search over pages** (each probe = 1 read) returning the last page whose first key ≤ key. `range(lo,hi)`: binary-search to lo, then walk pages **in order**, stop when a page's first key > hi — never reads pages that can't match.
- **Hashed:** `h(key) = key % nbuckets`. Insert walks the bucket's chain to the first page with room (allocates overflow if full). Lookup = read bucket + chain ≈ 1 read. Range = **must read every page** — hashing destroys key locality.
- **Heap:** unordered; lookup scans ~half the file; range scans all of it; insert appends (cheap).

### Your measured table (quote one row if asked to "discuss")
| N=4000, 10 rec/page | pages B | lookup | range | insert |
|---|---|---|---|---|
| Heap | 400 | 210.7 | 400.0 | 2.0 |
| Sorted | 400 | 9.7 | 11.1 | 16.5 |
| Hashed | 579 | 1.0 | 579.0 | 2.3 |

Why are sorted inserts expensive (16.5)? The test inserts keys *larger than everything loaded* → they always target the **last, full** page → deep overflow chain every time. Real systems use **B+ trees** instead (splits keep pages ~70–80% full and the tree shallow).

### "Which organization for this workload?" (3-mark favourite)
- Point lookup by user_id → **Hashed** (~1 I/O)
- Orders between two dates → **Sorted** (later: B+ tree) — supports range scans
- Append-only audit log → **Heap** — O(1) appends, and you read everything anyway
- Need BOTH fast point lookup and ranges → B+ tree (one structure does both)

## 5.6 Inside a real SQLite file (lab 7b, Part C — peek_sqlite)

- Page p is at byte `(p−1) × page_size`; DB header = bytes 0–99 of page 1.
- **Integers are BIG-endian in the file format** (contrast your lab code's little-endian — a likely quiz point).
- **Every table/index is a B-tree.** Page types: **2** interior index, **5** interior table, **10** leaf index, **13** leaf table. Page header: 8 bytes (leaf) / 12 (interior) — `type, first_freeblock, num_cells, cell_content_start, fragmented_bytes, rightmost_child`; then a cell-pointer array; **cells packed from the page end**.
- **DELETE** removes the cell pointer but leaves the bytes as a **freeblock chain** (`first_freeblock` ≠ 0) — SQLite's version of your tombstones.
- **VACUUM** = your `compact()`: survivors shift to the page end, `first_freeblock` → 0.
- **DROP TABLE doesn't shrink the file**: its pages move to a **freelist** (avoiding costly truncation); only VACUUM rebuilds the file smaller (your experiment: 21 → 19 pages, file size unchanged until then).

---

## 5.7 Self-test (answers at the bottom)

1. free_end = 4000, num_slots = 5. How much free space? Can a 40-byte record be inserted?
2. Why does delete NOT decrement num_slots or renumber slots?
3. A page holds records of 6, 9, 6 bytes (inserted in that order). Give each record's offset and the final free_end.
4. Record (INT, VARCHAR, SMALLINT) = (7, 'Hi', NULL). Total bytes? Which bitmap bit is set?
5. B = 128 pages. Point-lookup cost in heap / sorted / hashed?
6. Why is hashed range-scan cost B (worst), but hashed point-lookup cost 1 (best)?
7. SQLite's freeblock is analogous to which lab 7a concept? VACUUM to which method?

<details><summary>Answers</summary>

1. 4000 − (4 + 5×4) = 3976 free. A 40-byte record needs 44 → yes, easily.
2. RIDs must stay valid: indexes (Lab 8's B+ tree) store (page_id, slot_no); renumbering would silently redirect them to wrong records. Tombstoning is O(1) and stable.
3. Alice-style layout: rec1 @ 4090 (6B, free_end 4090), rec2 @ 4081 (9B, 4081), rec3 @ 4075 (6B, 4075). free_end = 4075.
4. Header: 2 (num_fields) + 1 (bitmap, 3 fields) + 0 offset array (no VARCHARs… wait, there IS a VARCHAR) — offset array 2 bytes → fixed start at 2+1+2 = 5. Bytes: 4 (INT) + 2 (SMALLINT slot, zeroed) + 2 ('Hi') = **10 bytes total**; bitmap bit 1 (the VARCHAR, i=1) is set → bitmap byte = 0x02.
5. 64 / ⌈log₂128⌉+1 = 7+1 = 8 / 1.
6. Hashing scatters consecutive keys across buckets (key % nbuckets), so a range must touch every bucket; but any single key maps to exactly one bucket → 1 read.
7. Freeblock chain ↔ tombstoned (dead) space; VACUUM ↔ Page.compact().
</details>
