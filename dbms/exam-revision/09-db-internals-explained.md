# 09 — DB Internals, Explained From Zero

*For you if internals never fully "clicked". No prior assumption — we build everything from one question:*

> **What actually happens inside the machine when you run `SELECT name FROM student WHERE id = 128;`?**

**Time budget:** full read ≈ 45 min. If you only have 20 minutes: sections 1 → 5 → 8 → 9.
Each section ends with a **✓ Check** — if you can answer it, move on.

---

## 1. The story: a query's journey (the map for everything else)

```sql
SELECT name FROM student WHERE id = 128;
```

| Step | What happens | Which lab built it |
|---|---|---|
| 1. Parse | SQL text → internal tree | (Lectures, not ours) |
| 2. Plan | Decide *how* to find the rows — scan the file? use an index? | — |
| 3. **Fetch pages** | The storage layer reads whole **4 KB pages** from the file on disk into memory | **Lab 7a** (heap file, slotted pages) |
| 4. **Decode records** | Turn the raw **bytes** on the page back into values (128, "Zhang", …) | **Lab 7b Part A** (record format) |
| 5. **Filter** | Check each decoded row against `WHERE id = 128` | — |
| 6. Return | Send survivors to you | — |

**Internals = steps 3 and 4** (storage) **plus the answer to "how do I find the right page without reading everything?"** (file organizations — Lab 7b Part B — and the B+ tree — Lab 8).

Keep this map in your head. Every concept below is one box in this journey.

✓ **Check:** In which two steps does the disk actually get read?

---

## 2. Why the disk changes everything

The whole of DBMS internals exists because of one table:

| Where | Latency | Human scale (×10⁹ slower) |
|---|---|---|
| CPU register | ~0.5 ns | 1 second |
| RAM | 50–100 ns | 2–4 minutes |
| **SSD (NVMe)** | 20–100 µs | **7–35 hours** |
| **Magnetic HDD** | 5–10 ms | **2–4 months** |

If RAM access = walking to your desk, an HDD seek = **a trip that takes months**.

**Consequence:** a DBMS's #1 goal is **fewer disk round-trips**, not fewer CPU cycles. All the clever structures (slotted pages, B+ trees, hashing) are different answers to the same question: *"how do we get the data we need in as few disk trips as possible?"*

✓ **Check:** Which is optimized in a DBMS: CPU time or number of disk reads? By roughly how much is disk slower than RAM?

---

## 3. The page — the atom of storage

The disk doesn't sell single bytes. Think of it as a postman who only delivers **fixed-size boxes**:

- You can't request one letter (one record) — the minimum shipment is a box.
- The box in our labs (and SQLite, PostgreSQL, MySQL…) is **PAGE_SIZE = 4096 bytes**.

**Why 4 KB, and not 1 byte or the whole file?**
- 1 byte at a time: you'd pay the full "trip cost" (seek + rotate) for every record — insanely slow.
- The whole file at once: wasteful (you needed one row) and RAM can't hold a 10 GB database.
- 4 KB: one trip, thousands of records worth of capacity, matches how SSDs/HDDs and the OS actually move data.

**Practical consequences (these are exam facts):**
- A file is always a whole number of pages: `file_size = num_pages × 4096`.
- Page `p` lives at **byte offset `p × 4096`** in the file (SQLite numbers pages from 1, so `(p−1) × page_size` — same idea).
- The DBMS never reads "a row" from disk. It reads the **page**, decodes rows from it in memory.

✓ **Check:** A heap file is 20,480 bytes. How many pages? Where does page 3 start (byte offset)?

---

## 4. The heap file — a bag of pages

A **heap file** is the simplest possible file organization: pages in no particular order, records in no particular order. Like a warehouse where boxes are just stacked wherever there was space.

```python
RID = namedtuple("RID", ["page_id", "slot_no"])   # a record's ADDRESS
```

- **Insert:** first-fit — walk pages until one has room, put the record there; if no page has room, **append a new page** to the end of the file. (~2 I/Os: read page, write page.)
- **Get by RID:** jump straight to the page (`page_id × 4096`), look up the slot. 1 read.
- **Scan:** read every page, front to back, and stream the live records.

✓ **Check:** What exactly is stored in a RID, and what two things do you need to turn a RID into record bytes?

---

## 5. The slotted page — the cleverest trick in lab 7a

### The problem
A page is a **fixed** 4096-byte block. Records are **variable** length ("Zhang" vs "Chrisnada de Silva"). Records get inserted and deleted at arbitrary times, and after deletions you get holes. How do you fit shrinky-dink data into a fixed box and still find any record **instantly**?

### The trick: two growth fronts
Look at the page as a corridor with two doors:

```
byte 0                                              byte 4096
┌──────────┬───────────────────────────┬── … ────────┐
│  header  │ slot dir →                │  ← free     │ ← records
│ (4 bytes)│ slot0 slot1 slot2 …       │   space     │   [rec C][rec B][rec A]
│ num_slots│ each slot = (offset, len) │             │        grows ← this way
│ free_end │ grows → this way          │             │
└──────────┴───────────────────────────┴─────────────┘
        "office at the entrance"         "goods stacked from the back"
```

- The **slot directory** (the office) starts at byte 4 and grows **forward**: one 4-byte entry `(offset: u16, length: u16)` per record.
- The **record bytes** are stacked from byte 4096 growing **backward**.
- The **free space** is whatever remains between them.
- A slot entry is that record's **home address inside the page** — to read record i: unpack slot i → jump to `offset` → read `length` bytes. One hop, O(1).

The header is just two u16 numbers: `num_slots` (how many entries in the directory) and `free_end` (where the record region begins).

### Worked example (memorize the method, not the numbers)
Insert `b"Alice"` (5 bytes), then `b"Bob"` (3), then `b"Charlie"` (7):

| Step | num_slots | free_end | slot directory |
|---|---|---|---|
| start | 0 | 4096 | (empty) |
| +Alice | 1 | **4091** | slot0 = (4091, 5) |
| +Bob | 2 | **4088** | slot1 = (4088, 3) |
| +Charlie | 3 | **4081** | slot2 = (4081, 7) |

Alice's bytes sit at 4091…4095; Bob at 4088…4090; Charlie at 4081…4087. The **free space formula**:

```
free_space = free_end − (4 + num_slots × 4)
           = 4081 − (4 + 3×4) = 4081 − 16 = 4065
```

To insert a record of length L you need **L + 4 contiguous bytes** (the bytes themselves *plus one new slot entry*). If free_space is smaller → the page is full → `insert` returns None.

### Delete: the tombstone (the "forwarding address" trick)
You might guess: delete record 1, shift records 2 and 3 left, renumber slots. **Never.** Here's why:

> A RID `(page_id, slot_no)` is like a **house address**. Other structures — above all the B+ tree from Lab 8 — store RIDs in their leaves, like little address books. If you renumber slots, every address book entry past the deleted record now points at the **wrong record**. Disaster, silently.

So instead: **tombstone**. Overwrite the slot with `(0, 0)`, change nothing else.
- O(1), no data movement.
- Slot numbers never change → all RIDs stay valid.
- `get(tombstoned slot)` returns None; scans skip it.
- The dead bytes stay where they are for now — **deletion is deferred cleanup**.

### Compact: defragmentation (the cleanup the delete deferred)
Problem: 10 deleted records of 50 bytes each = 500 dead bytes. Try inserting a 100-byte record → **fails**, because free space is scattered in holes; insert needs **contiguous** bytes.

`compact()` = slide all live records together, tightly against byte 4096:

```python
live = [(i, self.get(i)) for i in range(num_slots) if not tombstoned]  # ① extract FIRST
cur = PAGE_SIZE
for slot_no, rec in live:
    cur -= len(rec); write rec at cur; update slot i's offset          # ② repack
    # slot NUMBER i is kept — tombstones stay tombstones
set header free_end = cur                                              # ③ num_slots unchanged
```

The subtle bit (and a classic exam question): **why extract the records into a list first?** Because you're shifting bytes within the same page — moving record B over the bytes of record C would destroy C before you've copied it. Extract-then-repack avoids overwriting your own source.

✓ **Check:** free_end = 4000, num_slots = 5. (a) free space? (b) can you insert a 40-byte record? (c) why doesn't delete reuse the freed bytes immediately?

---

## 6. The record: how a row becomes bytes (lab 7b, Part A)

A row like `(128, "Zhang", "Comp. Sci.", 102)` has to become a **byte sequence**. Fixed-length would be easy (offsets = schema positions) but wasteful. The lab's format handles both worlds:

```
┌────────────┬─────────────┬────────────────────────┬──────────────┬───────────────┐
│ num_fields │ NULL bitmap │ offset array           │ fixed-length │ variable data │
│    u16     │ ⌈n/8⌉ bytes │ one u16 per VARCHAR    │ fields       │ (VARCHARs)    │
│            │ 1 bit/field │ = its END offset       │              │               │
└────────────┴─────────────┴────────────────────────┴──────────────┴───────────────┘
```

Piece by piece:

1. **num_fields (u16):** lets `decode` verify the record matches the schema.
2. **NULL bitmap:** 1 bit per field, bit i = 1 ⇔ field i is NULL. Bit i lives in byte `i // 8`, at position `i % 8` (LSB first). 4 fields → 1 byte.
3. **Offset array:** one u16 **per VARCHAR field**, each holding that VARCHAR's **end offset** (from record start). VARCHAR k starts where VARCHAR k−1 ended; the first starts at the end of the fixed area.
4. **Fixed fields** (INT `<i` 4B, SMALLINT `<h` 2B, FLOAT `<d` 8B, CHAR(n) = n space-padded bytes) sit at schema-determined positions — **even when NULL** (their slot is zero-filled), so field *i*'s position never depends on the data.
5. **Variable data:** the VARCHAR bytes, in schema order.

### The Zhang example, byte by byte (THE exam calculation)
Schema `(id INT, name VARCHAR, dept_name VARCHAR, tot_cred SMALLINT)`, row `(128, "Zhang", "Comp. Sci.", 102)`:

```
data:      id 4  + "Zhang" 5 + "Comp. Sci." 10 + tot_cred 2   = 21 bytes
overhead:  num_fields 2 + bitmap 1 (4 fields) + 2 offsets × 2  =  7 bytes
total:                                                         = 28 bytes
```

Byte layout: `80 00` (num_fields=4) · `00` (bitmap, no NULLs) · `07 00 12 00` (name ends @7, dept ends @18) · `80 00 00 00` (id=128, smallint slot) · `5A 68 61 6E 67` ("Zhang") `43 6F 6D 70 2E 20 53 63 69 2E` ("Comp. Sci.") `66` (102).

**Why NULL dept_name changes only one thing:** bitmap bit 2 set (byte = `04`), dept's 10 bytes vanish, its end offset repeats name's (7→7 = zero-length).

**The payoff — O(1) field access:** to read VARCHAR k you need just **two reads from the header**: its end (offset entry k) and its start (entry k−1, or var_start for the first). You never decode earlier fields. That's what the offset array buys.

**Fixed vs variable — the trade-off (a favourite "discuss" question):**
- Same row in CHAR(20) fixed format: 4+20+20+2 = **46 bytes** vs 28. Variable wins on space.
- But fixed wins on speed: field *i* is always at a computable offset — no bitmap, no offset chase. Good for sensor/tick logs where rows are uniform and updates overwrite in place.
- Variable wins when data is sparse (many NULLs) or text lengths vary wildly — like real user tables.

✓ **Check:** Schema (INT, VARCHAR, SMALLINT), row (7, 'Hi', NULL). Total bytes? What's in the bitmap?

---

## 7. Finding things fast: file organizations (lab 7b, Part B)

Now the planning question from Section 1: *the table has B pages — how do I find key 42 (or keys 100–200) without reading everything?*

Three classic answers, via analogies:

### Heap = an unsorted pile of books
Looking for one book: pick up volumes until you find it. If the key is uniformly placed, on average you're **halfway** → **~B/2 reads**. A range (all books A–D)? You must look at **every** page: **B reads**. Inserting = drop it on the last pile: ~2 I/Os.

### Sorted = a dictionary
Pages are in key order, and *the pages themselves* are ordered (every key on page i < every key on page i+1). Finding key 42: **binary search over pages** — each probe reads one page and halves the remaining range → **⌈log₂B⌉ + 1 reads** (the +1 = the final page you actually inspect). A range query is beautiful: binary-search to the start, then **walk forward**, stopping when keys exceed the high end — you never read pages that can't match.

### Hashed = a locker room
Locker number = `key % nbuckets`. Finding key 42: compute 42 % nbuckets, open **that one locker** → **1 read**. Fastest possible point lookup. But a range query? Lockers **scatter** consecutive keys (42 and 43 usually land in different lockers) → you must open **every** locker: **all B pages**. Hashing buys point lookups by destroying key locality.

### The table to memorize (B = number of pages)

| Operation | Heap | Sorted | Hashed |
|---|---|---|---|
| Point lookup | ~**B/2** | **⌈log₂B⌉ + 1** | **~1** |
| Range scan | **B** | descend + walk matches | **all B** |
| Insert | ~2 | find + overflow/shift | ~2 (+overflow) |

**Instant practice:** B=512 → 256 / 10 / 1. B=1024 → 512 / 11 / 1. B=400 → 200 / 10 / 1.

### Why not just a sorted file, then?
Your own measurements (N=4000, 10 rec/page): lookup came out 210.7 / 9.7 / 1.0 — the formulas work. **But sorted inserts averaged 16.5 I/Os.** Why? The test inserted keys *bigger than everything loaded* — they always target the **last, full** page, spilling into an ever-deeper overflow chain. Shifting/maintaining order row by row is exactly what sorted files are bad at.

**Real databases fix this with the B+ tree →**

✓ **Check:** B=128 pages: point-lookup cost in each organization? Which would you pick for "orders between two dates", and why is hash the worst there?

---

## 8. The B+ tree — the index real databases use (lab 8)

### The idea in one sentence
A **B+ tree is a multi-level, self-rebalancing directory**: a few "signposts" (internal nodes) at the top, the actual data in sorted order at the bottom (leaves) — and it **stays shallow** no matter how much you insert.

Why shallow matters: every node visit = potentially 1 disk read. Height 3 = ~3 reads for any lookup out of millions of keys. That's the whole magic.

### Anatomy
- **order n** = max children per internal node → max **n−1 keys** per node. (Labs used order 4 → max 3 keys, so splits happen fast enough to trace on paper.)
- **Internal node** = signpost: `keys[]` are separators, `children[]` are sub-trees, with **`len(children) == len(keys) + 1`**. Keys < separator go left, keys ≥ separator go right (descent uses `bisect_right`).
- **Leaf** = data page: parallel `keys[]`/`values[]`, **plus a `next` pointer** to the right-sibling leaf → all leaves form a sorted linked list.
- **Invariants:** all leaves at the same depth (perfect balance — automatic); no node overfull; non-root nodes ≥ ⌈n/2⌉−1 keys; leaf chain globally sorted.

### The splits — the exam's favourite 5 minutes
A node can hold at most n−1 keys. Insert one more → it overflows → **split into two half-full nodes**, and pass a separator to the parent. The two cases differ in ONE crucial way:

**Leaf split → COPY UP.**
Split the (key, value) pairs; the separator (the right leaf's smallest key) is **copied into the parent** but **stays in the leaf** — because it's **real data**. If you "promoted" it out of the leaf, that row would vanish from the data level: lookups for it would fail, range scans would skip it. *Silent data loss.*

**Internal split → PUSH UP.**
An internal node's separator is **pure routing** — it lives nowhere else. The middle key is **moved up** (removed from this level) and the children split so `children = keys + 1` still holds. If you *copied* it instead, the same routing key would appear at two levels — ambiguous routing, wasted space, broken invariant.

> Mnemonic: **leaf separators are cargo (keep a copy); internal separators are signposts (move the sign).**

**Root split:** when the root itself overflows, a brand-new root is created with the separator and the two halves — **the only moment the tree grows in height.** Everything else pushes overflow upward within the same height.

### A miniature trace (order 4 = max 3 keys)
Insert 5, 3, 8 → root leaf `[3,5,8]`.
Insert 1 → `[1,3,5,8]` overflows → **leaf split**: `[1,3]` | `[5,8]`, sep **5 copied up** → new root `[5]` (height 2).
Insert 9, 2, 7 → 7 overflows right leaf → `[5,7]` | `[8,9]`, sep **8 copied up** → root `[5,8]`.
Insert 4 → leftmost leaf splits → `[1,2]` | `[3,4]`, sep **3 copied up** → root `[3,5,8]` (full, not overfull).
Insert 6, 10 → fit. Insert 11 → leaf `[8,9,10,11]` splits, sep 10 copied up → root `[3,5,8,10]` overflows → **internal split (push-up)**: middle key **8 moves up** into a new root → height 3.

(Full step-by-step with diagrams: file 06.)

### Range scan — the leaf chain earns its keep
`range(lo, hi)`: ONE descent to the leaf containing `lo`, then **walk the `next` chain**, emitting keys until the first key > hi. Consecutive keys live in consecutive leaves → sequential reading. Your report's numbers: 1000 matching keys ≈ 22 node visits vs 3000 visits for 1000 separate searches.

### The two "why" comparisons (guaranteed exam material)
- **vs balanced BST:** 5,000 keys in a BST = height ~13 → 13 random disk reads. B+ tree order 50 = height 3–4 → ~1–3 reads, top levels cached in RAM. A BST node has 2 children (tiny fanout); a B+ tree node has 50+ (a whole page of separators) → **fanout is what flattens the tree.**
- **vs hash index:** hash = ~1 read for equality but **useless for ranges** (scattered) and no ordering. B+ tree = slightly more than 1 read for equality (height) but **the best range scans**. Real DBs pick B+ trees because range queries are everywhere.

**Capacity math** (nice-to-know, one line each): max keys with order n, height h = `n^(h−1) × (n−1)` (n=50, h=3 → 122,500). Min = `2 × ⌈n/2⌉^(h−2) × (⌈n/2⌉−1)` (n=50, h=3 → 1,200).

✓ **Check:** Order 6 → max and min keys per node? Which split copies and which pushes — and the one-sentence reason for each?

---

## 9. The real thing: inside an actual SQLite file (lab 7b, Part C)

Your `peek_sqlite.py` opened a **real** database file and found every concept you'd built in miniature:

| You saw in SQLite | It's the same idea as | Notes |
|---|---|---|
| Fixed page size, page p @ `(p−1)×page_size` | `HeapFile.read_page` | same math, SQLite numbers pages from 1 |
| **Big-endian** integers in the file | your lab code was **little-endian** | formats differ; the *idea* of packing is identical |
| Page types 2/5/10/13 (interior index, interior table, leaf index, leaf table) | internal vs leaf nodes | **every table and index is a B-tree** |
| Cell pointer array + cells packed from page end | slot directory + records from the end | SQLite's slotted page |
| **Freeblock chain** after DELETE | tombstoned dead space | pointer removed, bytes linger as a free-space list |
| **VACUUM** | `Page.compact()` | survivors packed to the page end, freeblocks collapse |
| **Freelist** after DROP TABLE (file doesn't shrink) | (new concept) | dropped pages are *recycled*, not returned to the OS — truncating is expensive; only VACUUM rebuilds the file smaller |

The punchline: you didn't build a toy. You built **small versions of SQLite's actual mechanisms**, then saw the real ones in the file.

✓ **Check:** Which SQLite mechanism is the cousin of your tombstone? Of your compact()? What happens to a dropped table's pages?

---

## 10. What comes next (Lab 9 preview — one paragraph)

RAM can't hold the whole database, so a **buffer pool** keeps the *hot* pages in memory: a reading-room of desks (frames). A query asks for a page → buffer manager checks its desk list (page table) → hit: use it; miss: evict a cold page (**LRU**/**Clock**), write it back first if **dirty**, then read the new one. **Pinning** = "don't evict this desk, I'm using it." Concurrency adds **latch crabbing** (lock a node, unlock the parent as you descend). That's Lab 9 — everything you learned here is its foundation.

---

## 11. The 15-minute recap (say these out loud)

| Concept | The essence | The "why" |
|---|---|---|
| Page | 4 KB atomic disk transfer | disk trips are the cost; amortize them |
| Heap file | unordered bag of pages | simplest; cheap inserts |
| Slotted page | directory grows →, records grow ← | variable records in a fixed box + O(1) access |
| RID | (page_id, slot_no) | the address indexes store |
| Tombstone | slot → (0,0), no renumbering | keep every RID valid forever |
| Compact | repack live records from page end | inserts need *contiguous* space |
| Record format | num_fields, bitmap, offsets, fixed, variable | variable-length + NULLs + O(1) field access |
| Heap lookup | ~B/2 | random position → halfway on average |
| Sorted lookup | ⌈log₂B⌉+1 | halve the pages per probe |
| Hash lookup | ~1 | key → bucket, directly |
| B+ tree | shallow directory + linked sorted leaves | few trips for lookups AND ranges |
| Copy-up / push-up | data stays / routing moves | keep the data level complete; keep children=keys+1 |

**Final self-test — if you can answer all 8, you know internals:**
1. Why does a DBMS read pages instead of rows?
2. Draw the slotted page after Alice/Bob/Charlie and one delete.
3. Why must slot numbers never change?
4. A row (INT, VARCHAR, SMALLINT) with a NULL VARCHAR — how many bytes, which bitmap bit?
5. Heap vs sorted vs hashed: point-lookup costs and the reason behind each?
6. In an order-4 tree, insert keys until the root splits — narrate copy-up then push-up.
7. Why do B+ trees beat BSTs *specifically on disks*?
8. DELETE vs VACUUM in SQLite — map both to lab 7a concepts.

---

*You built every one of these mechanisms with your own hands — heapfile.py, record.py, fileorg.py, bptree.py. The exam is asking "do you remember what YOU wrote?" You do.*
