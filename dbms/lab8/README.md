# Lab 8 - B+tree Index

An in-memory B+tree index supporting point lookups, dynamic node splits, root growth, and ordered range scans in Python.

## Methods Implemented

- `search(self, key)`: Traverses to the target leaf via `_find_leaf()` and binary searches keys to return the matching value (or `None`).
- `_split_leaf(self, leaf)`: Splits an overfull leaf into two halves, copies the lowest key of the right leaf up as the separator, and updates the horizontal leaf chain pointers (`leaf.next`).
- `_split_internal(self, node)`: Splits an overfull internal router node, pushes the middle key up to the parent (removing it from the current level), and partitions child pointers such that $\text{len}(children) == \text{len}(keys) + 1$.
- `_insert(self, node, key, value)`: Recursively descends to insert $(key, value)$. In leaves, performs in-place value updates for existing keys or sorted insertions, triggering `_split_leaf()` on overflow. In internal nodes, routes to the appropriate child using `bisect_right()` and incorporates bubbled-up separators and child pointers, triggering `_split_internal()` on overflow.
- `insert(self, key, value)`: Public insertion method that coordinates recursive descent and creates a new root `InternalNode` when the root node overflows, safely increasing tree height.
- `range(self, lo, hi)`: Locates the start leaf using `_find_leaf(lo)` and walks the horizontal `next` linked list, yielding $(key, value)$ pairs in ascending order with early termination when a key exceeds `hi`.

## Verification

Run the autograder test suite:
```bash
pytest test_bptree.py -v
```

Run quiet autograder:
```bash
pytest test_bptree.py -q
```

Run smoke test:
```bash
python3 bptree.py
```

Result: 7/7 tests passed.
