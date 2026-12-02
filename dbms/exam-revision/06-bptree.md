# 06 — B+ Tree Index (Lab 8)

The indexing lab. Exam favourites: **trace inserts and draw splits**, **copy-up vs push-up**, **capacity math**.

---

## 6.1 Structure and conventions

- `order` = **maximum number of children** per node → a node holds at most **order − 1 keys** (`max_keys`). Default order 4 → max 3 keys.
- **Leaf:** parallel `keys[]` + `values[]`, plus `next` pointer to the right-sibling leaf (the leaf chain enables range scans). **Leaves hold the actual data.**
- **Internal:** `keys[]` (separators) + `children[]`, with **`len(children) == len(keys) + 1`**. Separator k routes: `children[i]` holds keys < `keys[i]` ≤ `children[i+1]` keys (descent uses `bisect_right`).
- Tree grows **only at the root**.

### The invariants (your `check_invariants` — memorize the list)
1. All leaves at the **same depth** (tree is perfectly balanced — height is automatic).
2. Keys sorted within every node; leaf chain globally sorted.
3. No node overfull: `len(keys) ≤ order − 1`.
4. Non-root nodes ≥ `min_keys = ⌈order/2⌉ − 1`.
5. Internal: `len(children) == len(keys) + 1`.
6. Root (internal) has ≥ 1 key; tree height changes only via root split.

## 6.2 Search

```python
leaf = self._find_leaf(key)          # descend: i = bisect_right(node.keys, key)
i = bisect_left(leaf.keys, key)
return leaf.values[i] if i < len(leaf.keys) and leaf.keys[i] == key else None
```
Cost = **height of the tree** node visits (each is 1 disk read in a real system).

## 6.3 The two splits — know both cold

**Leaf split → COPY UP** (`_split_leaf`):
```python
mid = len(keys) // 2
right gets keys[mid:], left keeps keys[:mid]
right.next = leaf.next; leaf.next = right          # fix the leaf chain
return (right.keys[0], right)   # separator = smallest right key — COPIED up, STAYS in leaf
```

**Internal split → PUSH UP** (`_split_internal`):
```python
mid = len(keys) // 2
sep = keys[mid]                  # the middle key LEAVES this level
left: keys[:mid], children[:mid+1]
right: keys[mid+1:], children[mid+1:]
return (sep, right)
```

**The exam question: why copy-up for leaves but push-up for internals?**
- Leaf separator is **real data** (the smallest key of the right leaf). Pushing it up would *delete the record from the leaf level* → lookups miss it, range scans skip it → silent data loss.
- An internal separator is **pure routing**. Keeping a copy would duplicate it at two levels → ambiguous routing, wasted fanout, and `children = keys + 1` breaks.

**Insert flow:** leaf → insert in sorted position (**key exists → update value in place**, no duplicates) → split if `> max_keys`. Internal → descend, if child split then insert (sep, new_child) here → split self if overfull. Root split → **new root with [sep] and [old_root, right] — the only height increase.**

## 6.4 FULL WORKED TRACE — order 4, inserting 5, 3, 8, 1, 9, 2, 7, 4, 6, 10, 11

(These are exactly your smoke-test keys — max 3 keys/node.)

**Insert 5, 3, 8** → root leaf `[3,5,8]` (full but not overfull).

**Insert 1** → `[1,3,5,8]` = 4 keys > 3 → **leaf split**: mid = 2 → left `[1,3]`, right `[5,8]`, separator **5 copied up**. Root split → new root:
```
        [5]
       /   \
   [1,3]   [5,8]      leaf chain: [1,3] → [5,8]      height 2
```

**Insert 9** → right leaf: `[5,8,9]`. **Insert 2** → left leaf: `[1,2,3]`.

**Insert 7** → right leaf `[5,7,8,9]` overfull → **leaf split**: left `[5,7]`, right `[8,9]`, sep **8 copied up**. Root absorbs: `[5,8]`, children `[1,2,3] [5,7] [8,9]`.

**Insert 4** → leftmost leaf `[1,2,3,4]` overfull → **leaf split**: `[1,2]` + `[3,4]`, sep **3 copied up**. Root inserts sep 3 at index 0:
```
        [3,5,8]
       /   |   \
   [1,2] [3,4] [5,7]→[8,9]→... wait — children: [1,2] [3,4] [5,7] [8,9]
```
Root = `[3,5,8]` (3 keys, OK).

**Insert 6** → routes to 3rd child: `[5,6,7]`. **Insert 10** → 4th child: `[8,9,10]`.

**Insert 11** → `[8,9,10,11]` overfull → **leaf split**: `[8,9]` + `[10,11]`, sep **10 copied up**. Root tries to absorb → `[3,5,8,10]` = 4 keys > 3 → **INTERNAL split (push-up!)**: mid = 2, sep = keys[2] = **8 pushed up** (removed from root level); left keys `[3,5]` with children `[[1,2],[3,4],[5,7]]`; right keys `[10]` with children `[[8,9],[10,11]]`. New root:
```
              [8]                          ← height 3 (grown at root only)
            /    \
        [3,5]     [10]
        / | \     /  \
  [1,2][3,4][5,7] [8,9] [10,11]
```
Note key 8 now exists **only as the internal separator** — it was pushed up, and as a routing key. (The data key 8 lives in leaf `[8,9]`.)

**Practice drawing this yourself; check against:** all leaves at depth 3 ✓; every node ≤ 3 keys ✓; every internal has children = keys+1 ✓.

## 6.5 Range scan

```python
curr = self._find_leaf(lo)             # ONE descent
while curr is not None:
    for k, v in zip(curr.keys, curr.values):
        if k > hi: return              # early stop — done
        if k >= lo: yield (k, v)
    curr = curr.next                   # walk the leaf chain
```
No per-key descent: the leaf chain turns a range query into a **sequential scan**. (Your report's numbers: 1000 matching records ≈ 22 node visits vs 3000 for 1000 individual searches — **>100× fewer**.)

## 6.6 Capacity math (order n, height h)

- **Max keys:** `N_max = n^(h−1) × (n−1)`
  - n=50, h=3: 50² × 49 = **122,500** · h=4: 50³ × 49 = **6,125,000**
- **Min keys (h ≥ 2):** `N_min = 2 × ⌈n/2⌉^(h−2) × (⌈n/2⌉ − 1)`
  - n=50, h=3: 2 × 25 × 24 = **1,200**
- Your test: 5,000 keys, order 50 → fits at h=3 (1,200 ≤ 5,000 ≤ 122,500), asserted `height ≤ 4`.

## 6.7 Why B+ trees on disk? (vs BST, vs hash)

- **vs balanced BST:** BST on 5,000 keys has height ⌈log₂5001⌉ = **13** → 13 random disk reads (~130 ms at 10 ms/seek). B+ tree with order 50 has height 3–4 and huge fanout → upper levels get cached → ~1 physical I/O hot. **Shallow tree = few disk seeks.** Extra: leaves are linked → efficient range scans; BST range = tree walk.
- **vs hash index:** hash = O(1) point lookups but **useless for ranges** (scatter) and no ordering; B+ tree = O(log n) lookups AND the best range scans. That's why DBs index with B+ trees.
- **Disk-backed preview (Lab 9):** child pointers become page IDs; a **buffer pool** (page table, LRU eviction, dirty bits, pinning) caches pages; **latch crabbing** allows concurrent descents.

## 6.8 Self-test (answers at the bottom)

1. Order 6 → max keys? min keys (non-root)?
2. Inserting into an order-4 leaf `[2,4,6]` the key 5 — show the split and the separator.
3. Same but the key is 4 — what happens instead of a split?
4. After a leaf split, which leaf does the separator key live in — left, right, or both?
5. Order 4 (max 3 keys), height 3 — max number of keys in the whole tree?
6. Why does the root split increase height by exactly 1 and never anything else?
7. Your tree has 5,000 keys, order 50. Range query for 1,000 consecutive keys — roughly how many node visits, and why so few?

<details><summary>Answers</summary>

1. max = 5, min = ⌈6/2⌉ − 1 = 2.
2. `[2,4,5,6]` overfull → mid = 2 → left `[2,4]`, right `[5,6]`, separator = 5 **copied up** (5 stays in the right leaf).
3. No split: key 4 exists → **update its value in place** (duplicate keys are not stored).
4. In the **right leaf only** (and copied into the parent). "Both" would duplicate data; "left" is wrong — it's the right leaf's smallest key.
5. N_max = 4² × 3 = **48**.
6. A split result (sep, right) is incorporated by the parent; only the root has no parent, so it alone responds by creating a new root one level higher. All other splits push overflow upward within the existing height.
7. ~1 descent (≤ 3 nodes) + walking ~1,000/50 = 20 leaves ≈ **~23 node visits** — the leaf `next` chain makes it sequential instead of 1,000 separate descents (~3,000 visits).
</details>
