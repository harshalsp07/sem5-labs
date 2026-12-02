# Lab 9 — Buffer Pool Manager

## Implementation

Completed the `LRUReplacer` and `BufferPoolManager` methods in
`buffer_pool.py`. `DiskManager`, `Frame`, the public method signatures, and
`test_buffer_pool.py` were left unchanged.

- **LRU replacement:** An `OrderedDict` tracks only evictable frames, from
  least recently unpinned to most recently unpinned. Pinning removes a
  candidate; unpinning inserts it or moves it to the end. Victim selection
  removes the oldest entry. All four replacer operations take O(1) time.
- **Fetching:** A cache hit increments the pin count without reading disk.
  A miss uses a free frame or an LRU victim. Dirty victims are flushed before
  their page-table entries are removed and their frames reused.
- **Unpinning:** Missing pages and already-unpinned pages return `False`.
  Dirty flags accumulate across users: an unpin with `is_dirty=False` never
  clears a previous modification. A frame becomes evictable only when its
  pin count reaches zero.
- **Flushing:** Only dirty pages are written. A successful write clears the
  dirty flag without changing the pin count or eviction eligibility.
- **Allocation:** New pages are zero-filled and initially pinned once.
  If no frame is available, allocation returns `None` without growing the file.
- **Deletion:** Pinned pages cannot be deleted. Deleting an unpinned page
  removes its mapping and replacer entry, resets the frame, returns it to the
  free list, and calls the supplied disk deallocation method.

The in-memory page table maps resident page IDs to frame IDs. It is not a
persistent page directory: this lab's disk manager locates page `k` directly
at byte offset `k * 4096`.

## Verification

Command:

```sh
python3 -m pytest test_buffer_pool.py -v
```

Result: **12 passed**.

Additional ad hoc assertions passed for multiple pins on one page, cumulative
dirty flags, dirty eviction through `fetch_page`, flushing a pinned page,
avoiding repeated clean-page writes, missing-page operations, frame reset and
reuse after deletion, allocation failure without file growth, and a zero-frame
pool.

## Workload measurements

Each access fetched a page and then unpinned it. Each workload started with
an empty buffer pool over a disk file containing ten pages.

| Workload | Pool frames | Access pattern | Hits | Misses | Disk reads | Hit ratio |
| --- | ---: | --- | ---: | ---: | ---: | ---: |
| Temporal locality | 5 | Pages 0–2, repeated 100 times | 297 | 3 | 3 | 99% |
| Sequential flooding | 3 | Pages 0–9, repeated 5 times | 0 | 50 | 50 | 0% |

The three-page working set fits in the five-frame pool, so only the first
access to each page misses. The ten-page cyclic scan exceeds the three-frame
pool; every page is evicted before its next access, so every access misses.

## Scope and limitations

Pin counts prevent eviction of actively referenced pages under the lab's
single-threaded API; they do not provide thread synchronization. The supplied
disk manager mocks deallocation as a no-op, so deletion does not reclaim disk
space. Writes use its existing file I/O, without adding WAL, `fsync`, or
crash-recovery guarantees.
