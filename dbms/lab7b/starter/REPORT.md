# Lab 7b Report: Records, File Organizations & the Catalog

**Student:** Harshal (B24CS016)  
**Date:** October 28, 2026  

---

## Question 1: Variable vs Fixed Length

**Question:**  
*Encode the Zhang row with `record.py` (28 bytes). The same row stored with fixed-length `CHAR(20)` columns for name and dept_name takes $4 + 20 + 20 + 2 = 46$ bytes. How many bytes of our format are pure overhead (header, bitmap and offset array)? Describe a table for which fixed-length records would be the better choice.*

### Overhead Calculation
For the student row `(128, "Zhang", "Comp. Sci.", 102)`:
- `id` (`INT`): 4 bytes
- `name` (`VARCHAR`): `"Zhang"` is 5 bytes UTF-8
- `dept_name` (`VARCHAR`): `"Comp. Sci."` is 10 bytes UTF-8
- `tot_cred` (`SMALLINT`): 2 bytes
- **Pure data/payload size:** $4 + 5 + 10 + 2 = 21$ bytes.
- **Total serialized size in our format:** 28 bytes.
- **Pure format overhead:** $28 - 21 = 7$ bytes.

The 7 bytes of overhead consist of:
1. `num_fields` ($u16$): 2 bytes (bytes 0–1)
2. `NULL bitmap` ($\lceil 4 / 8 \rceil$ bytes): 1 byte (byte 2)
3. `offset array` (one $u16$ per each of the 2 `VARCHAR` fields): $2 \times 2 = 4$ bytes (bytes 3–6)  
Total: $2 + 1 + 4 = 7$ bytes.

### When Fixed-Length Records Are Better
Fixed-length records are preferable for tables composed predominantly of numeric, boolean, fixed-size timestamps, or uniformly short codes—for example:
- A high-throughput financial tick/quote log: `(timestamp TIMESTAMP, symbol CHAR(4), price DOUBLE, volume INT)`.
- IoT sensor logs: `(sensor_id INT, recorded_at TIMESTAMP, temperature FLOAT, humidity FLOAT, status_code SMALLINT)`.
- Geo-reference tables with fixed country/currency codes (`CHAR(2)` / `CHAR(3)`).

In these tables, string variance is negligible or nonexistent. Using variable-length records introduces header and offset array overhead without any storage savings. Furthermore, fixed-length records allow the storage engine to compute the exact byte offset of any field and any record using trivial $O(1)$ arithmetic ($offset = row\_index \times row\_size + field\_offset$), eliminating indirection overhead and allowing in-place updates without page shifting or overflow.

---

## Question 2: Where Do NULLs Go?

**Question:**  
*Our format reserves space for a NULL fixed field, while PostgreSQL omits NULL attributes from the tuple entirely. What does each choice gain and lose? Consider record size and the cost of finding field $i$.*

### 1. Our Format (Reserving Slots for NULL Fixed Fields)
- **Gains:**
  - **$O(1)$ Direct Field Access:** Because every fixed column has a deterministic position calculated purely from the schema (`L.fixed_pos[i]`), any fixed field can be located immediately in $O(1)$ time without scanning or decoding preceding columns.
  - **Efficient In-Place Updates:** Changing a fixed field from `NULL` to a non-NULL value (or vice-versa) leaves the record size completely unchanged. No bytes need to be shifted on the page, avoiding page fragmentation and tuple relocation.
- **Loses:**
  - **Wasted Storage:** In sparse tables with many optional fixed fields (e.g., wide schemas where many numeric/date attributes are `NULL`), reserving unused zero-bytes incurs substantial storage overhead.

### 2. PostgreSQL Format (Omitting NULL Attributes from Tuple Data)
- **Gains:**
  - **Storage Compaction:** Excellent space efficiency for sparse tables. If a fixed field is `NULL`, 0 data bytes are stored for it.
- **Loses:**
  - **Offset Calculation Overhead:** Fixed fields no longer reside at fixed byte offsets. To access field $i$, the engine cannot jump straight to an address; it must inspect the NULL bitmap for all preceding fields $0 \dots i-1$, count how many are non-NULL, and compute the accumulated offset.
  - **Tuple Expansion / Fragmentation:** Updating a `NULL` column to a non-NULL value expands the tuple length, requiring moving all subsequent records or creating a new version of the tuple on another page (which PostgreSQL handles via MVCC and out-of-place writes).

---

## Question 3: Measured Costs

**Question:**  
*Paste the two `compare.py` tables (4000 and 20000 records). Compare each measured lookup cost with the formula from Lecture 21 ($B/2$, $\log_2 B$, $1$), using the pages B column. Then explain why sorted inserts cost so many I/Os in this experiment. Hint: every inserted key is larger than all existing keys. What does a real system do about it?*

### Measured Tables

```
N = 4000 records, 10 records/page

Organization    pages B   lookup reads   range reads   insert I/Os
Heap                400          210.7         400.0           2.0
Sorted              400            9.7          11.1          16.5
Hashed              579            1.0         579.0           2.3
```

```
N = 20000 records, 10 records/page

Organization    pages B   lookup reads   range reads   insert I/Os
Heap               2000         1002.6        2000.0           2.0
Sorted             2000           12.0          15.1          18.5
Hashed             2931            1.0        2931.0           2.2
```

### Comparison with Lecture 21 Formulas

| Organization | Theoretical Lookup Formula | $N=4000$ ($B=400$) Formula vs Measured | $N=20000$ ($B=2000$) Formula vs Measured |
| :--- | :--- | :--- | :--- |
| **Heap** | $B / 2$ | $400 / 2 = 200$ reads vs **210.7** | $2000 / 2 = 1000$ reads vs **1002.6** |
| **Sorted** | $\lceil \log_2 B \rceil + 1$ | $\lceil \log_2 400 \rceil + 1 = 9 + 1 = 10$ reads vs **9.7** | $\lceil \log_2 2000 \rceil + 1 = 11 + 1 = 12$ reads vs **12.0** |
| **Hashed** | $\approx 1$ read | $1.0$ read vs **1.0** | $1.0$ read vs **1.0** |

- **Heap:** Unordered scan halts on first match; uniform distribution of keys across pages yields an average lookup of almost exactly $B / 2$. Full ranges require reading all $B$ pages ($400.0$ and $2000.0$).
- **Sorted:** Binary search over $B$ primary pages requires $\lceil \log_2 B \rceil$ probes plus 1 read for the found page. The measurements ($9.7$ and $12.0$) align with theoretical predictions.
- **Hashed:** With bucket count set to $N / (0.8 \times \text{cap})$, load factor is kept below 80%, so primary buckets rarely overflow, achieving an average of exactly $1.0$ read per point lookup.

### Why Sorted Inserts Cost So Many I/Os
In `compare.py`, bulk loaded keys are sampled from $[0, 10n)$, while the 100 test insert keys are sampled from $[10n, 11n)$. Therefore:
1. Every newly inserted key is **strictly larger than all existing keys** in the file.
2. `_find_page(key)` consistently identifies the **very last primary page** (`self.pids[-1]`).
3. Since the last primary page already reached its capacity of 10 records during initial loading, every single insert must follow and extend that specific page's **overflow chain**.
4. With each insert, the overflow chain grows longer (eventually reaching 10 overflow pages). To insert a new record, the implementation must traverse all pages in the chain to find available room or append at the tail. By the 100th insert, traversing and writing to the end of this deep chain takes many page reads and writes, driving average insert I/O up to **16.5** ($N=4000$) and **18.5** ($N=20000$).

### What Real Systems Do About It
Real database management systems do not rely on static arrays of primary pages linked to linear overflow chains. Instead, they implement dynamic index structures such as **B+ Trees**:
- **Node Splitting:** When a leaf page becomes full, the engine splits the page into two nodes (each ~50% full), allocates a new page, and inserts the split key into the parent index node.
- **Dynamic Growth:** Consecutive sequential inserts (e.g., auto-incrementing primary keys) cause right-leaning splits that allocate fresh leaf pages with minimal overhead, maintaining $O(\log_B N)$ tree depth and avoiding unbounded linear overflow chains.
- **Fill Factors:** Systems allow configuring a leaf fill factor (e.g., 70–80%), reserving empty space on each page to accommodate future insertions without immediate splits.

---

## Question 4: Choosing an Organization

**Question:**  
*Pick heap, sorted or hashed for each workload and justify it in one or two sentences:*  
*(a) look up a user by `user_id` on every login;*  
*(b) list all orders placed between two dates;*  
*(c) an append-only audit log that is only ever scanned in full.*

### (a) Look up a user by `user_id` on every login
- **Choice:** **Hashed**
- **Justification:** User authentication involves point lookups by an exact equality key (`user_id = ?`). Hashed files provide immediate direct-bucket access in $O(1)$ page reads ($\approx 1$ I/O), whereas sorted files require logarithmic binary search ($\log_2 B$ reads) and heap files require expensive linear scans ($B/2$ reads).

### (b) List all orders placed between two dates
- **Choice:** **Sorted** (or B+ Tree sorted by date)
- **Justification:** Date filtering is a range query (`BETWEEN date1 AND date2`). In a sorted organization, records are physically ordered by the key, enabling the engine to locate the starting page in $O(\log_2 B)$ reads and sequentially read only the pages covering the requested date window; in contrast, a hashed organization scatters records across all buckets, forcing a full scan of every page in the file.

### (c) An append-only audit log that is only ever scanned in full
- **Choice:** **Heap**
- **Justification:** An audit log requires rapid, unconditional appends and is never queried by specific keys. A heap organization executes inserts in $O(1)$ time by simply appending to the last page (1 read + 1 write) without sorting or index maintenance, and full scans require reading all $B$ pages regardless of file organization.

---

## Question 5: SQLite Under the Microscope

**Question:**  
*Include the outputs of C2 and C3. Explain in your own words how SQLite’s freeblocks correspond to dead space in Lab 7a, and what VACUUM did to page 20. Why did DROP TABLE in C4 not make the file smaller?*

### C2 Output (`python peek_sqlite.py university.db 10 --cells`)
```
page 10 at byte offset 36864
  type                    : leaf table
  first_freeblock         : 0
  num_cells               : 15
  cell_content_start      : 3684
  fragmented_bytes        : 0
  header_len              : 8
  cell_pointer_array_end  : 38
  unallocated_gap         : 3646
  cell pointer array (slot -> offset of the cell in this page):
    slot   0 -> 4068
    slot   1 -> 4038
    slot   2 -> 4012
    slot   3 -> 3986
    slot   4 -> 3959
    slot   5 -> 3935
    slot   6 -> 3904
    slot   7 -> 3873
    slot   8 -> 3850
    slot   9 -> 3822
    slot  10 -> 3796
    slot  11 -> 3765
    slot  12 -> 3739
    slot  13 -> 3713
    slot  14 -> 3684
```

### C3 Output (`takes` table on Page 20)

**1. Initial State (before deletion):**
```
page 20 at byte offset 77824
  type                    : leaf table
  first_freeblock         : 0
  num_cells               : 24
  cell_content_start      : 3382
  fragmented_bytes        : 0
  header_len              : 8
  cell_pointer_array_end  : 56
  unallocated_gap         : 3326
```

**2. After `DELETE FROM takes WHERE semester = 'Spring';`:**
```
page 20 at byte offset 77824
  type                    : leaf table
  first_freeblock         : 3595
  num_cells               : 13
  cell_content_start      : 3503
  fragmented_bytes        : 0
  header_len              : 8
  cell_pointer_array_end  : 34
  unallocated_gap         : 3469
```

**3. After `VACUUM;`:**
```
page 20 at byte offset 77824
  type                    : leaf table
  first_freeblock         : 0
  num_cells               : 13
  cell_content_start      : 3717
  fragmented_bytes        : 0
  header_len              : 8
  cell_pointer_array_end  : 34
  unallocated_gap         : 3683
```

### Freeblocks vs Lab 7a Dead Space
In SQLite's slotted B-tree page format, record payloads (cells) grow upwards from the end of the page (offset 4096 downwards), while the cell pointer array grows downwards from the header (offset 8 downwards). 

When rows are deleted:
- SQLite deletes the corresponding 2-byte slot pointers from the cell pointer array, which reduces `cell_pointer_array_end` from 56 to 34 (freeing $11 \times 2 = 22$ bytes into `unallocated_gap`).
- However, the actual record bytes inside the cell payload area are **not** immediately shifted or overwritten. Instead, SQLite chains these abandoned holes together inside the cell region into an intra-page linked list starting at `first_freeblock` (here, offset 3595).
- These freeblocks correspond directly to the **dead space** in Lab 7a—freed slots whose byte space is fragmented and unusable for contiguous allocation until explicit compaction occurs.

### What VACUUM Did to Page 20
`VACUUM` performed in-page and file-wide **compaction** (identical to `Page.compact` in Lab 7a):
1. It traversed the surviving 13 cells and shifted them contiguously toward the very end of the page, eliminating all intermediate freeblocks (`first_freeblock` returned to 0).
2. It updated the cell pointer array to reflect the new contiguous offsets.
3. This expanded the contiguous free area (`unallocated_gap`) from 3469 bytes to **3683 bytes**, maximizing available contiguous space for future inserts.

### Why `DROP TABLE` in C4 Did Not Make the File Smaller
When `DROP TABLE prereq;` was executed, the file size remained unchanged at 21 pages (86,016 bytes), but `freelist_pages` increased from 0 to 2.

SQLite does not truncate the database file upon `DROP TABLE` because OS file system truncation is an expensive system call that risks fragmentation. Instead, SQLite frees the dropped table's root page and associated index page and appends them to its internal **freelist**. These pages remain allocated on disk so they can be immediately repurposed for future inserts or table creations with zero filesystem allocation cost. The database file only shrinks when an explicit `VACUUM` rebuilds the file into a contiguous database, removing freelist pages and dropping `page_count` to 19.
