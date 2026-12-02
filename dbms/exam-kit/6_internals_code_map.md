# INTERNALS CODE MAP — labs 7a / 7b / 8: where to change what

Your solution files live in `2_my_solutions/` (renamed to their import names so the
tests run). This is the "small algo update" cheat sheet: exam asks X → open file →
edit the function named here. All 36 tests pass right now — **after every change run:**

```bash
cd 2_my_solutions
python3 -m pytest test_heapfile.py test_record.py test_fileorg.py test_bptree.py -q
python3 compare.py              # cost table (also: python3 compare.py 20000 10)
```

---

## 1. `heapfile.py` — slotted page + heap file (lab 7a)

| Function | What it does |
|---|---|
| `Page.insert(record)` | needs `len+4` free; writes record below `free_end`, appends slot |
| `Page.get(slot_no)` | returns bytes or `None` (out-of-range / tombstone) |
| `Page.delete(slot_no)` | **tombstone**: sets slot to `(0,0)`, keeps `num_slots` |
| `Page.compact()` | re-stacks live records at page end, keeps slot NUMBERS |
| `Page.free_space()` | `free_end − (4 + num_slots×4)` |
| `Page.live_slots()` | yields non-tombstoned slot numbers |
| `HeapFile.insert(record)` | **first-fit** scan of pages; else appends a new page |
| `HeapFile.scan()` | generator: page-by-page, skip tombstones (1 page in memory) |

Constants (top of file): `PAGE_SIZE = 4096`, `HEADER = "<HH"` (num_slots, free_end),
`SLOT = "<HH"` (offset, length), `TOMBSTONE = (0,0)`. Changing `PAGE_SIZE` needs **no
other edits** — `__init__` and `num_pages()` derive from it.

### "Change this" recipes
**Best-fit instead of first-fit** → `HeapFile.insert`: scan ALL pages, remember the
page with the LARGEST `free_space()` that fits, write there:
```python
best_pid, best_slot = None, None
for pid in range(self.num_pages()):
    page = self.read_page(pid)
    if page.free_space() >= len(record) + SLOT_SIZE:
        if best_pid is None or page.free_space() > best_fs:
            best_pid, best_fs = pid, page.free_space()
if best_pid is None:
    ... append new page (unchanged)
else:
    page = self.read_page(best_pid); slot = page.insert(record); write back
```
Cost note: best-fit reads **all B pages** (B I/Os) vs first-fit stopping early — say
this if asked why first-fit is the default.

**Delete by shifting slots (NO tombstone)** → `Page.delete`: after clearing, move the
slot array down by one and decrement `num_slots`:
```python
for i in range(slot_no, self.num_slots - 1):
    self._set_slot(i, *self._slot(i + 1))
self._set_header(self.num_slots - 1, self.free_end)
```
⚠️ The "why not" answer: external structures store RIDs — shifting RENUMBERS every
later slot and breaks them. Tombstones are O(1) and RID-stable.

**Auto-compact after delete** → `HeapFile.delete`: after `page.delete(...)` succeeded,
call `page.compact()` before `write_page`. Slot numbers survive compaction, so RIDs stay valid.

**Update-in-place** (new function, no renumber) → add to `Page`:
```python
def update(self, slot_no, record):
    if slot_no >= self.num_slots or self._slot(slot_no) == TOMBSTONE: return False
    offset, length = self._slot(slot_no)
    if len(record) <= length:                      # fits in old bytes
        self.data[offset:offset+len(record)] = record
        self._set_slot(slot_no, offset, len(record))   # smaller → shortens rec
        return True
    return False                                   # caller: delete+insert → new RID
```

---

## 2. `record.py` — variable-length record format (lab 7b)

Layout in bytes: `[num_fields u16][NULL bitmap ⌈n/8⌉][offset array 2B per VARCHAR][fixed fields][varchar data]`

| Function | What it does |
|---|---|
| `layout(schema)` | computes ALL constant byte positions once (`Layout` fields) |
| `encode(schema, values)` | serialise one row; `None` → set bitmap bit |
| `get_field(schema, data, i)` | read ONE field via bitmap/offsets, no full decode |
| `decode(schema, data)` | whole row → tuple |
| `is_null(data, i)` | bit `i` of bitmap at byte `2 + i//8` |

Constants: `FIXED_FMT` dict (`INT <i` 4B, `SMALLINT <h` 2B, `FLOAT <d` 8B) and the
`STUDENT` schema list — **swap the schema here** for a different table.

### "Change this" recipes
**New / different schema** → replace the `STUDENT` list, e.g.
`ORDERS = [("order_id","INT"), ("cust_id","INT"), ("status","VARCHAR"), ("total","FLOAT")]`.
Overhead = `2 + ⌈n/8⌉ + 2×(#VARCHARs)`; test with `len(encode(...))`.

**Add a fixed type** → one line in `FIXED_FMT`, e.g. `"DATE": struct.Struct("<i")`
(days since epoch) or `"TINYINT": struct.Struct("<b")`. `layout()` picks it up automatically.

**NULL arithmetic they love to ask:** field index `i` → bitmap byte `2 + i//8`,
mask `1 << (i % 8)` (LSB first). 3 fields, value 3 = NULL → bitmap byte = `0b100` = 4.

**Why VARCHAR needs the offset array:** variable length → you can't compute field k's
start without knowing all earlier lengths. Offsets store END positions; field k starts
at `var_start` (k=0) or the previous offset. That's why NULL VARCHAR still writes its
end offset — one offset per VARCHAR ALWAYS, null or not.

**Fixed vs variable answer in one line:** fixed → O(1) access + in-place update, wastes
space (CHAR(n) pads); variable → compact, but access = chase offsets, update may move bytes.

---

## 3. `fileorg.py` — heap vs sorted vs hashed cost model (lab 7b)

Simulated disk (`Disk`) counts `d.reads` / `d.writes`; `reset_counters()` before an experiment.

| Function | What it does |
|---|---|
| `HeapFile.lookup/range` | full scan → **B/2** / **B** |
| `SortedFile._find_page(key)` | **binary search** over primary pages (log₂B) |
| `SortedFile.lookup` | `_find_page` + overflow-chain walk |
| `SortedFile.range` | find page for `lo`, walk forward, **stop early** |
| `HashedFile.h(key)` | `key % nbuckets` |
| `HashedFile.lookup` | read 1 bucket page (+ chain) → **≈1** |

Tunables: `cap=4` (records/page) and `nbuckets=8` are constructor args — vary them per experiment.

### "Change this" recipes
**Linear instead of binary `_find_page`** (they may ask "what if we scan linearly?") →
replace the while-loop body with `return max(i for i, pid in ... )` style; cost jumps
from **⌈log₂B⌉+1 to B/2** — that's the whole answer.
```python
best = 0
for idx, pid in enumerate(self.pids):
    if self.disk.read(pid)["recs"][0][0] <= key: best = idx
    else: break            # keep break for sorted order; drop it for a true full scan
```

**Different hash** → `HashedFile.h`: e.g. `return (key * 2654435761) % self.nbuckets`
(multiplicative mixing → fewer overflow chains when keys are sequential like 1,2,3…).
Argument: `k % n` puts consecutive keys in consecutive buckets (clustering on insertion
order for sorted files is fine, but for adversarial keys it degrades).

**Why inserts into a sorted file are slow** (theory): appends always target the LAST
full page → overflow chain grows unboundedly → lookup in that chain degrades toward
linear. Measured 16.5 I/Os in your report. Fix = B+ tree (splits, no chains).

---

## 4. `bptree.py` — B+ tree (lab 8)

| Function | What it does |
|---|---|
| `BPlusTree(order=n)` | order = max children; node holds ≤ n−1 keys |
| `_find_leaf(key)` | descend via `bisect_right` to the owning leaf |
| `search(key)` | leaf + `bisect_left` → value or None |
| `_split_leaf` | **COPY UP** — sep = `right.keys[0]`, stays in leaf |
| `_split_internal` | **PUSH UP** — middle key removed, returned as sep |
| `_insert(node, key, value)` | recursive; existing key UPDATES value in place |
| `insert(key, value)` | public; root split → new root (only height growth) |
| `range(lo, hi)` | descend once, walk leaf `next` chain, stop at key > hi |
| `check_invariants()` | asserts all 6 invariants — RUN after any change |

### "Change this" recipes
**Different order** → `tree = BPlusTree(6)` or change `DEFAULT_ORDER` (top of file).
Capacity math: max keys `n^(h−1)·(n−1)`; min `2·⌈n/2⌉^(h−2)·(⌈n/2⌉−1)`.

**Left-heavy leaf split** (a classic variant) → in `_split_leaf` change
`mid = len(leaf.keys) // 2` to `mid = (len(leaf.keys) + 1) // 2`.
Separator stays `right.keys[0]` (copy-up) — right leaf just holds fewer pairs;
all invariants still hold (leaf keeps ≥ ⌈n/2⌉−1 keys). Copy-up vs push-up lines do NOT change.

**Count node visits (I/O cost of a search)** → add `self.probes = 0` in `__init__`,
`self.probes += 1` inside `_find_leaf`'s while-loop, print after search.
Expected ≈ height for random keys — matches "1 physical I/O" claim (upper levels cached).

**Duplicates** — if asked: current tree has NO duplicate keys (re-insert = value
update in place, see `_insert` leaf case). Supporting them = store `values` as a list
and append, or add (key, rid) pairs; separators must then carry the row id.

**Deletion** (hard variant, unlikely but possible): find leaf, remove key+value, then
rebalance: borrow from a sibling first, else merge with sibling and pull the separator
down from the parent, recursing up. The tree may shrink only at the root.

**Trace-verbally (what to SAY while drawing):** descend to leaf → insert sorted →
over `max_keys`? split half/half, fix `next` links, copy `right.keys[0]` up → parent
inserts sep+child → parent over? push middle up → root splits? new root (height+1).

---

## 5. `peek_sqlite.py` — SQLite file internals (lab 7b)

`python3 peek_sqlite.py <db>` — dumps header, page types, and the schema table.

- `PAGE_TYPES = {2:"interior index", 5:"interior table", 10:"leaf index", 13:"leaf table"}`
- Page p at byte `(p−1) × page_size`; header = bytes 0–99 of page 1; big-endian ints.
- Exam tie-ins: DELETE → freeblock chain (≈ tombstones), VACUUM → ≈ `Page.compact()`,
  DROP TABLE → freelist (file does NOT shrink — only VACUUM rebuilds it).

---

## The 6 most-likely "modify your code" asks (rank-ordered)

| Ask | File → function | Effort |
|---|---|---|
| change `PAGE_SIZE` / `order` / `nbuckets` / `cap` | constants & ctor args | trivial |
| record size / NULL bitmap for a schema | `record.py` → `encode` + arithmetic | trivial |
| best-fit vs first-fit page selection | `heapfile.py` → `HeapFile.insert` | small |
| delete WITHOUT tombstone (shift slots) | `heapfile.py` → `Page.delete` | small — know the RID caveat |
| left-heavy split / count probes | `bptree.py` → `_split_leaf` / `_find_leaf` | small |
| linear vs binary page find, hash change | `fileorg.py` → `_find_page` / `h` | small — say the new cost |
