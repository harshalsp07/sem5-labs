# FORMULA CARD — Storage & Indexing (Section C lookup)

Notation: **B** = #pages in file, **R** = records/page, **N** = #records, order **n** = max children per node.

## 1. I/O cost formulas (most-likely theory question)

| Operation | Heap | Sorted | Hashed |
|---|---|---|---|
| Point lookup (equality) | **B/2** | **⌈log₂B⌉ + 1** | **≈ 1** |
| Range scan | **B** | matches + leading pages | **B** (worst!) |
| Insert | **2** | ~log₂B (+ shift/overflow) | **~2** (bucket + write) |
| Delete | **B/2 + 1** | log₂B + 1 | **2** |

Powers of 2 to know cold: log₂512=9, log₂400≈8.6→⌈⌉=9, log₂1024=10.
Lab-measured sanity check (B=400): heap ≈210 (B/2), sorted ≈10, hashed ≈1.0.

**Pick the org:** key/equality lookups → Hashed (or B+ tree) · range queries → Sorted/B+ tree · append-only/scan-everything → Heap.
Why never sorted for heavy inserts: appends always hit the last full page → overflow chains (measured 16.5 I/Os). Real systems use B+ trees (70–80% fill, splits).

## 2. Slotted page (4096 B, little-endian) — be able to DRAW this

```
┌──────────┬──────────────────────────────► bytes grow
│ num_slots│ slot0 slot1 slot2 ... (4B each: offset,length)
│ free_end │          ↓ free_end
├──────────┴───────────────┐
│      FREE SPACE          │  free_space = free_end − (4 + num_slots×4)
├──────────────────────────┤
│   [rec C][rec B][rec A]  │  ← records packed from page end, grow upward
└──────────────────────────┘
```
- RID = (page_id, slot_no). Insert: write at free_end, append slot, bump both.
- **Delete = tombstone**: slot becomes (0,0), num_slots kept. Why? external structures hold RIDs — renumbering breaks them. O(1), RID-stable.
- **Compact**: move live records tight to page end, update slot offsets (numbers unchanged), reset free_end. Needed: insert needs CONTIGUOUS space.
- HeapFile.insert: first-fit page scan; none fits → append page. Scan: generator, one page in memory.

## 3. Record encoding (lab 7b variable-length)

```
[num_fields u16][NULL bitmap ⌈n/8⌉ B][offset array 1×u16 per VARCHAR][fixed fields][varchar bytes]
```
- INT `<i` 4B · SMALLINT `<h` 2B · FLOAT `<d` 8B · CHAR(n) exactly n B (space-padded) · VARCHAR variable.
- NULL → set bit i (LSB first) in bitmap; fixed slot zero-filled; NULL VARCHAR = 0 bytes.
- Overhead = 2 (num_fields) + ⌈n/8⌉ (bitmap) + 2×(#VARCHARs) (offsets).
- Example: (128,"Zhang","Comp. Sci.",102) = 21 data + 7 overhead = **28 B**; CHAR(20) variant = **46 B**.
- Fixed vs variable trade-off: O(1) access + in-place updates vs compact + chase offsets.

## 4. B+ tree

Invariants: all leaves same depth · keys sorted, leaf chain linked by `next` · node ≤ n−1 keys · non-root ≥ ⌈n/2⌉−1 · internal: children = keys+1 · grows only at root.

**The two splits (most-asked):**
- Leaf split → **COPY UP**: separator = right.keys[0] copied to parent, STAYS in leaf. Fix: `right.next = leaf.next; leaf.next = right`.
- Internal split → **PUSH UP**: middle key MOVES up. left = keys[:mid], right = keys[mid+1:], children [:mid+1] / [mid+1:].

Capacity (order n, height h):
- Max keys: `n^(h−1) × (n−1)` → n=50,h=3: 50²×49 = **122,500**
- Min keys (h≥2): `2 × ⌈n/2⌉^(h−2) × (⌈n/2⌉−1)` → n=50,h=3: **1,200**

Why B+ tree beats BST on disk: BST h≈13 (5000 keys) = up to 13 random I/Os; B+ tree order-50 h=3–4 → ~1 physical I/O (top levels cached). Fanout → shallow → fewer seeks.
Range scan: descend once to leaf with lo, walk leaf `next` chain until key > hi. Sequential I/O.
Insert into existing key → update value in place (no duplicate keys).

## 5. SQLite file internals (lab 7b peek)
- Page p at byte `(p−1)×page_size`; header = bytes 0–99 of page 1; integers **big-endian** (lab code was little-endian).
- Page types: 2 interior index · 5 interior table · 10 leaf index · 13 leaf table.
- DELETE → freeblock chain (≈ tombstones) · VACUUM → ≈ compact · DROP → freelist, file does NOT shrink (only VACUUM rebuilds).
