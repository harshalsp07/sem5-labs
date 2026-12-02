# Question Bank — Module III: DBMS Internals (Lectures 19–26)

Tags: **[C]** conceptual · **[N]** numerical · **[T]** trace/design · **[W]** why/explain
Difficulty: ★ easy · ★★ moderate · ★★★ exam-tricky
Marks are indicative of the weight each question deserves in a real exam.

---

## Lecture 19 — Storage Hierarchy & the Page

1. **[C][W] ★** Why can a DBMS not treat disk as an extension of RAM? Give the latency
   ladder with actual numbers (RAM, SSD, HDD) and the ratio between RAM and HDD.
   *(2–3 marks)*

2. **[C][W] ★★** During an 8 KB read from a magnetic disk, which part of the access
   dominates the time — seek/rotation or the transfer? Give the approximate figures and
   explain what design decision this ratio forces on the DBMS. *(3 marks)*

3. **[C] ★** State the default page sizes of PostgreSQL, SQLite, and MySQL/InnoDB. *(2 marks)*

4. **[C][W] ★★** Give the two primary reasons why a production DBMS builds its own
   buffer pool manager instead of relying on the OS's virtual memory / page cache. *(4 marks)*

5. **[N] ★★** A table has 500,000 rows of 400 bytes each, stored on 4 KB (4096 B) pages
   with a 90 % fill factor. Compute:
   (a) usable bytes per page, (b) rows per page, (c) total pages,
   (d) total data size in MB, (e) sequential scan time at 200 MB/s. *(6 marks)*

6. **[C][W] ★★** Why is the *page* (not the tuple, not the file) chosen as the unit of
   I/O? Give the three reasons from the lecture. *(3 marks)*

7. **[C][W] ★★** What is the internalization principle "count the I/Os"? Write the cost
   formula for a simple nested-loop join in terms of B(R) and B(S). *(3 marks)*

8. **[C][W] ★** NVMe SSDs have no seek penalty. Does this invalidate the page-based
   storage model? Justify with numbers. *(3 marks)*

---

## Lecture 20 — Record Layout & Slotted Pages

9. **[C][T] ★★** A table has 4 fixed-length columns and 2 VARCHAR columns. Describe
   how the record header supports variable-length fields, and how the engine finds the
   *second* VARCHAR in O(1) time. *(3 marks)*

10. **[C] ★** How are NULLs stored? Explain the NULL bitmap: how many bits, where it
    lives, what a set bit means, and what is physically stored for that field. *(3 marks)*

11. **[C] ★** Why does naive back-to-back record packing fail? What property of real
    workloads breaks it? *(2 marks)*

12. **[T] ★★** Draw the full layout of a slotted page (header, slot array, records,
    free space). Label: free_space_pointer, slot entry contents (offset, length), and
    the direction each region grows. *(4 marks)*

13. **[C][W] ★★** In a slotted page, compaction slides live records and changes their
    byte offsets. Why does this NOT break secondary index pointers? *(3 marks)*

14. **[N][T] ★★** Worked trace: during compaction, Record C moves from offset 4086 to
    offset 4091 in page P, slot 2. (a) Does its RID change? (b) What exactly is updated?
    (c) What do indexes referencing this record use? *(4 marks)*

15. **[C] ★** Define RID. What is its PostgreSQL name? State its two components and
    which one is stable under compaction. *(2 marks)*

16. **[C][T] ★★★** An UPDATE makes a record grow so that it no longer fits on its
    original page. Describe the forwarding-pointer strategy and explain why it beats
    updating every secondary index. What stays at the old RID? *(4 marks)*

17. **[N] ★** Give the time complexity of: get(slot), insert(record), delete(slot),
    compact(). Why is compaction acceptable despite being O(N_live)? *(3 marks)*

18. **[C] ★★** Name and contrast two mechanisms for finding a page with free space
    across a heap file (FSM vs linked list vs append-only — any two). *(3 marks)*

19. **[C] ★** Why must column order in a schema be chosen carefully for fixed-width
    records? State the optimization trick. What goes wrong if you read a big-endian
    file on a little-endian machine? *(3 marks)*

---

## Lecture 21 — File Organization & the System Catalog

20. **[C][N] ★★** For a table with 10⁶ rows, fill in the comparison of heap, sorted, and
    hashed organizations: cost of point lookup, range query, insert, and ordered output.
    Then state which organization you would choose for (a) an OLTP orders table,
    (b) a read-only archive queried by date ranges. *(5 marks)*

21. **[C][W] ★★** Why does a *hashed* file win for point lookups but lose badly for
    range scans? Compare with heap and sorted costs. *(3 marks)*

22. **[C][W] ★★** What is clustering? Why can a table be clustered on **only one** key?
    Name one DBMS where the table itself is a clustered index. *(3 marks)*

23. **[C][W] ★★** Page directory vs linked pages: give the two advantages of a directory
    (random access + free-space search). *(3 marks)*

24. **[N] ★** With an 8 KB page size, compute the byte offset of page 37. What formula
    maps page id → offset in a single-file heap? *(2 marks)*

25. **[C] ★★** What metadata does the system catalog store? Name the catalog table in
    SQLite and explain how *bootstrapping* works — how does the DBMS find the catalog
    when it knows nothing about the file yet? *(4 marks)*

26. **[C] ★** What are the first 16 bytes of a SQLite database file, and why do they
    matter? *(2 marks)*

---

## Lecture 22 — Indexes & B+tree Basics

27. **[C][W] ★★** Dense vs sparse index: what does a sparse index store, and why does it
    work only on a sorted file? Why can't you build a sparse index on an unordered heap?
    *(3 marks)*

28. **[C][N] ★★** Why is a plain sorted file (pages in key order) a bad main-table
    organization for OLTP despite O(log₂ N) searches? *(3 marks)*

29. **[N][W] ★★** Suppose we store 10⁶ records. In a balanced BST, what is the tree
    depth? With a B+tree of fanout n = 100? Conclude why fanout matters. *(4 marks)*

30. **[N] ★★★** On an 8 KB page with 8-byte keys and 8-byte child pointers:
    (a) entries per internal node? (b) approximate fanout?
    (c) how many records can levels 1, 2, 3, 4 address? *(5 marks)*

31. **[C][N] ★★** Write the height bound h ≤ log_⌈n/2⌉(N) and the occupancy invariants
    for order n = 4: max/min keys for internal nodes, max/min for leaves, and the root's
    special case. *(4 marks)*

32. **[C][W] ★★★** Why is the B+tree preferred over the classical B-tree for large
    databases, even though a B-tree can sometimes find a key at an internal node?
    Give two reasons. *(4 marks)*

33. **[C] ★★** What two physical formats can a B+tree leaf entry take? Name the DBMS
    that uses the index-organized format, and the two ways of handling duplicate keys.
    *(3 marks)*

34. **[C][W] ★★** The "write tax": what must happen to every index when a row is
    inserted? What is write amplification during batch loads? *(3 marks)*

35. **[N][W] ★★** A table of 1,000,000 students has an index on `is_graduated` (a
    boolean). A query filters `is_graduated = TRUE`, matching ≈ 500,000 rows. Explain
    why the optimizer refuses the index and prefers a sequential scan. *(4 marks)*

36. **[C] ★** Define selectivity, and state the selectivity range where a secondary
    index wins vs loses. Write the SQL for: a unique index on email, and a composite
    index on (dept_name, tot_cred DESC). *(3 marks)*

---

## Lecture 23 — B+tree Operations

37. **[C][W] ★★★** Copy-up vs push-up: why must the separator key be **copied up**
    during a leaf split, but **pushed up** during an internal split? *(4 marks)*

38. **[C][W] ★★★** B+trees grow at the root, never at the leaves. Explain how a root
    split adds height, and prove (in one sentence each) that this keeps the tree
    perfectly balanced and rotation-free. *(4 marks)*

39. **[T] ★★★** Worked trace: insert keys 1, 2, 3, 4, 5 into an initially empty B+tree
    of order n = 4 (max 3 keys/node). Show the tree after each overflow, with the
    copied-up separators. *(6 marks)*

40. **[T] ★★** Trace a leaf split in an order-4 tree: leaf [10 | 15 | 20] is full and we
    insert 25. Show before/after, the new separator, and the sibling links. *(4 marks)*

41. **[C][T] ★★★** Give the 5-step deletion strategy (search → occupancy check →
    borrow → merge → root shrink) with the exact minimum-occupancy condition that
    decides between borrow and merge. *(5 marks)*

42. **[C][W] ★★★** Why do we always prefer **redistribution** over merging when a leaf
    underflows? State precisely what each option modifies and what can cascade. *(4 marks)*

43. **[C][W] ★★** Insert keys 1, 2, 3, …, 1,000,000 in strictly ascending order into an
    empty B+tree. What will the average leaf occupancy be, and why? How does bulk
    loading avoid this? *(4 marks)*

44. **[C][T] ★★** Describe the bulk-loading algorithm (sort → fill leaves → build
    internal level → repeat) and its I/O complexity. *(4 marks)*

45. **[T][C] ★★** Write/describe the range_scan algorithm: where do you descend to
    first, and how do you walk results between lo and hi? What structural feature makes
    this possible? *(4 marks)*

46. **[C][N] ★** Give the I/O complexity of point search, insert, delete, range scan of
    k rows, and bulk load of N rows. Why are real-world searches ≈ 1 disk I/O even for
    a 4-level tree? *(4 marks)*

---

## Lecture 24 — Hashing & Index Selection

47. **[C][W] ★** Static hashing: what breaks when the table grows — how do overflow
    chains degrade performance? *(2 marks)*

48. **[C][T] ★★★** Extendible hashing: define global depth d and local depth p.
    When a bucket overflows, what are the two cases (p < d vs p = d) and exactly what
    happens in each? *(5 marks)*

49. **[C][W] ★★** In extendible hashing with d = 3, a bucket with p = 2 overflows. Does
    the directory double? Justify. *(3 marks)*

50. **[T] ★★** Draw the directory (d = 2) and buckets for keys hashing to 00, 01, 10, 11
    with capacity 2 per bucket. Then insert one more key hashing to 00 and show the
    split (capacity 2 still). *(5 marks)*

51. **[C][W] ★★** Linear hashing vs extendible hashing: mechanism (split pointer, two
    hash functions) and the pros/cons of each. *(4 marks)*

52. **[C][W] ★★** Hash index vs B+tree showdown: which wins for point lookups, and why
    does every DBMS still default to B+trees? *(3 marks)*

53. **[C][T] ★★★** A hot query is `WHERE customer_id = 1042 AND order_date >= '2026-01-01'`.
    Which composite index order should you build and why? What goes wrong with the
    opposite order? *(4 marks)*

54. **[T] ★★★** Composite index on (country, state, city). Which of these can use it
    efficiently? Justify each.
    (a) `country = 'India' AND city = 'Bhilai'`
    (b) `state = 'Chhattisgarh'`
    (c) `country = 'India' AND state = 'CG' AND city LIKE 'B%'` *(6 marks)*

55. **[C][W] ★★** Covering index: define it, and explain why an index-only scan of
    10,000 rows beats a standard index scan's 10,000 heap fetches. *(4 marks)*

56. **[C] ★★** Write the DO / DO-NOT index matrix (at least 5 entries each side).
    *(4 marks)*

57. **[C][W] ★★** Under what circumstances will the optimizer choose a sequential table
    scan even when a valid B+tree index exists on the filtered column? *(3 marks)*

58. **[C][W] ★★** Explain write amplification caused by secondary indexes during heavy
    batch insertions. *(3 marks)*

---

## Lecture 25 — Buffer Pool Management

59. **[C] ★★** Distinguish: frame, page table, page directory. For each, state its role
    and whether it lives in RAM or on disk. *(3 marks)*

60. **[C][T] ★★** Give the complete `fetch_page` algorithm for both cache-hit and
    cache-miss cases, including the dirty-flush and pin-count updates. *(5 marks)*

61. **[C][W] ★★** Pin count: what does a frame with pin count = 2 mean, and what
    corruption occurs if the buffer pool evicts it anyway? *(3 marks)*

62. **[C] ★★** LRU vs Clock (second chance): how does each pick a victim, what does the
    clock hand and usage bit do, and why is Clock preferred in practice? *(4 marks)*

63. **[N][T] ★★** Trace a Clock pool with 8 frames where every frame is unpinned with
    usage bit = 1, and the hand starts at frame 0. A new
    page must be loaded: exactly how many frames does the hand inspect before eviction,
    and which frame dies? *(3 marks)*

64. **[N][T] ★★★** Trace a 3-frame buffer pool (initially empty) under pure LRU for the
    access sequence **1, 2, 3, 2, 4, 1, 5, 2**. Record hits, misses, and evictions.
    Final hit rate? *(5 marks)*

65. **[C][W] ★★★** Sequential flooding: with 100 frames and a 10,000-page sequential
    scan, what does pure LRU do to the buffer pool, and why is that disastrous?
    Name three defenses. *(5 marks)*

66. **[C][W] ★★★** How does the WAL protocol constrain buffer-pool eviction? What must
    happen before a dirty page may be written out? *(3 marks)*

67. **[C][W] ★** How does PostgreSQL's 32-frame private ring buffer protect a 1 TB
    sequential scan from evicting hot shared-buffer pages? *(3 marks)*

---

## Lecture 26 — Volcano Model & External Merge Sort

68. **[C] ★★** The Volcano iterator model: name its proposer, the three-method
    interface, the direction of data flow, and three systems that use it. *(4 marks)*

69. **[C][W] ★★** Pipelining vs materialization: why does the iterator model keep the
    memory footprint small, and which operators *cannot* stream (must materialize)?
    *(3 marks)*

70. **[C][W] ★★** Why does in-memory quicksort fail for disk-resident data, and what
    property of merge sort makes it the universal out-of-core algorithm? *(3 marks)*

71. **[N][T] ★★★** N = 100,000 pages, B = 101 buffer frames.
    (a) runs after pass 0, (b) merge passes required (show the log), (c) total I/O cost
    using the 2N-per-pass formula. *(6 marks)*

72. **[N][T] ★★★** N = 200,000 pages, B = 251 frames.
    (a) initial runs, (b) merge passes, (c) total I/O cost. *(6 marks)*

73. **[N] ★★★** Prove the two-pass sorting limit N ≤ B(B−1): why does pass 0 produce
    runs of size B and why can pass 1 merge only B−1 of them? Then find the **minimum
    B** to sort N = 2,000,000 pages in at most 2 passes. *(5 marks)*

74. **[N] ★★** With B = 10,000 buffer pages (8 KB pages), what is the maximum table
    size sortable in two passes? *(2 marks)*

75. **[C][W] ★★★** Replacement selection (snowplow): give the algorithm (two heaps,
    the k ≥ t test) and the key result on random data. Why does it fail to produce 2B
    runs on strictly reverse-ordered input? *(5 marks)*

76. **[C][W] ★★** PostgreSQL: how does increasing `work_mem` turn an external merge
    sort into an in-memory quicksort, and what is the risk of setting `work_mem` too
    high on a multi-tenant server? *(4 marks)*

---

## Integration questions (cross-lecture)

77. **[C][W] ★★★** Walk a single `SELECT name FROM student WHERE id = 42` query through
    the whole stack: catalog → index (B+tree descent) → RID → buffer pool fetch →
    slotted-page slot resolution. Name the data structure at each step. *(8 marks)*

78. **[C][W] ★★★** "Everything is a page." Show how a table row, a B+tree node, the
    catalog, and the free space map all live in pages, and how RIDs, page directories,
    and the page table bind them together. *(6 marks)*

79. **[C][W] ★★★** A DBA complains: "We added five indexes and INSERT throughput
    collapsed." Diagnose with three distinct concepts from L22/L24 (write tax,
    selectivity matrix, low-selectivity/unused indexes). *(6 marks)*

80. **[C][W] ★★★** Design a composite + covering index for
    `SELECT name, salary FROM instructor WHERE dept_name = 'Music' ORDER BY salary DESC`.
    State the column order and why the scan becomes index-only. *(5 marks)*
