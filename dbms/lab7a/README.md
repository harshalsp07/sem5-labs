# Lab 7a - Heap File with Slotted Pages

Implementation of a page-based storage engine with slotted pages and a heap file in Python.

## Methods Implemented

- `Page.insert`: Appends record bytes from the end of the page upward, adds a slot directory entry, and updates page metadata.
- `Page.delete`: Replaces the slot entry with a `(0, 0)` tombstone in O(1) time without renumbering slots.
- `Page.compact`: Slides surviving records to the end of the page to reclaim dead space while keeping slot assignments intact.
- `HeapFile.scan`: Generator streaming `(RID, record)` tuples for all live records across pages.

## Verification

Run the autograder:
```bash
pytest test_heapfile.py -q
```

Run smoke test:
```bash
python heapfile.py
```

Result: 8/8 tests passed.