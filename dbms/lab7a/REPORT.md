# Lab 7a: Heap File Analysis Report

## 1. Slotted Page Layout & Free Space Management

Each 4096-byte page divides space between header/slots at the front and raw record data at the back:
- Bytes 0–3 store the page header: `num_slots` (2 bytes) and `free_end` (2 bytes).
- The slot directory starts at byte 4 and grows forward (`4 + 4 * slot_no`). Each entry is a 4-byte `(offset, length)` pair.
- Record payloads are placed at the end of the page and grow backward from byte 4096 toward byte 0.

Contiguous free space is the gap between the end of the slot directory and `free_end`:
```python
free_space = free_end - (4 + num_slots * 4)
```
An insert requires `len(record) + 4` bytes (payload plus one new slot entry). Storing records backwards from 4096 and slots forward from byte 4 maximizes available free space in the middle without needing predefined limits on slot count or record lengths.

## 2. Tombstone Deletion & RID Stability

When `delete(slot_no)` is called, the slot entry is set to `(0, 0)` (tombstone) instead of being removed:
- `num_slots` is not decremented.
- Other slots are not shifted or renumbered.
- The record's data bytes are left as dead space until compaction.

This preserves RID stability. In database systems, records are addressed by `RID = (page_id, slot_no)`. Secondary indexes (like B+ trees) store these RIDs as pointers. If deleting a record caused remaining slots to shift down, every index referencing those slots would become invalid, requiring expensive index-wide updates for every delete. Using tombstones keeps deletion an O(1) metadata operation and ensures existing RIDs remain consistent.

## 3. In-Page Compaction Mechanics

Over time, deleted records leave fragmented dead space between `free_end` and byte 4096. Because new inserts require contiguous space before `free_end`, the page can run out of insert room even if the total bytes of deleted records is large.

`compact()` defragments the page:
1. It scans all slots and copies surviving `(slot_no, record_bytes)` into a temporary list. Staging records in memory first prevents source bytes from being overwritten while shifting in-place.
2. It resets `cur_free_end = 4096` and writes each surviving record tightly against the end of the page, moving backward.
3. For each survivor, it updates only the slot's `offset` field. The `slot_no` never changes, and deleted slots remain `(0, 0)`.
4. It updates the header with the new `free_end`.

After compaction, all live data forms a single contiguous block at the end of the page, all dead space is merged back into contiguous free space, and external RIDs remain valid.

## 4. Heap File Scan via Generator

`HeapFile.scan()` is implemented as a Python generator using `yield` rather than returning a list of all records:
- **Memory usage:** In a real database, heap files can be tens or hundreds of gigabytes. Loading all records into a Python list would exhaust memory. The generator keeps only one page (4 KB) in memory at a time.
- **Pipelining and early termination:** Queries with `LIMIT` or queries stopped early by an iterator consume only the pages they need.
- **Tombstone filtering:** For each page read from disk, `page.live_slots()` iterates over the slot directory and skips any slot marked `(0, 0)`, yielding only valid `(RID(pid, slot_no), record)` tuples.

## Test Results

```bash
$ pytest test_heapfile.py -q
........                                                                 [100%]
8 passed in 0.08s
```
All 8 autograder tests pass cleanly.
