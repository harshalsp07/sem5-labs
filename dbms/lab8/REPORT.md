# Lab 8: B+tree Index Implementation & Analysis Report

**Course:** DBMS Internals  
**Deliverable:** `bptree.py`, `REPORT.md`  

---

## Question 1: Copy Up vs. Push Up Mechanics

### 1. Architectural Distinction Between Nodes
In a B+tree, nodes serve fundamentally different purposes:
- **Leaf Nodes (Data Carriers):** Store the actual key-value pairs (or data record pointers / RIDs in a real DBMS). Every inserted key must reside in exactly one leaf node so that records can be retrieved.
- **Internal Nodes (Pure Routers):** Store separator keys and child pointers (`children`). They contain no payload values and serve solely as routing guideposts directing search operations to the appropriate subtree.

### 2. Why Leaf Splits Must "Copy Up"
When an overfull leaf node splits:
- The node is partitioned into a left leaf and a right leaf around `mid = len(keys) // 2`.
- The smallest key of the right leaf (`right.keys[0]`) is chosen as the separator and **copied up** to the parent internal node.
- **Reason:** The key in `right.keys[0]` represents an actual stored user record. If it were removed from the leaf level, that record would no longer exist in the database. Thus, it remains in the right leaf as data while being duplicated in the parent as a routing boundary.

### 3. Why Internal Splits Must "Push Up"
When an overfull internal node splits:
- The separator key at `mid = len(keys) // 2` is chosen to be **pushed up** to the parent.
- This key is **removed** from the current level (`left.keys = keys[:mid]`, `right.keys = keys[mid+1:]`).
- **Reason:** Internal nodes hold only routing boundaries. The middle key $K_{mid}$ perfectly delineates all keys in the left child subtrees ($< K_{mid}$) from all keys in the right child subtrees ($\ge K_{mid}$). Retaining $K_{mid}$ at the child level would be redundant. Furthermore, internal nodes must strictly satisfy the child-pointer invariant: $\text{len}(children) = \text{len}(keys) + 1$. Pushing the middle key up partitions $k$ keys into $\lfloor k/2 \rfloor$ left keys and $k - 1 - \lfloor k/2 \rfloor$ right keys, and partitions $k+1$ children into $\lfloor k/2 \rfloor + 1$ left children and $k - \lfloor k/2 \rfloor$ right children, keeping the invariant exact on both sides.

---

### Failure Scenarios and Database Anomalies

#### (a) If a leaf split pushes up (removes) the separator key from the leaf:
- **Silent Data Loss (Missing Records):** The record $(K_{mid}, V_{mid})$ is permanently lost from the storage layer. Although $K_{mid}$ exists in the internal routing guideposts, it does not exist in any leaf node.
- **Lookup Failures:** A point lookup for $K_{mid}$ (`search(K_{mid})`) will follow internal router pointers ($\ge K_{mid}$) to the right leaf. Because $K_{mid}$ was deleted from the leaf, the binary search on the leaf will fail and return `None` (record not found).
- **Incomplete Range Scans:** A sequential scan across the leaf chain will skip $K_{mid}$, producing corrupted and incomplete query results.

#### (b) If an internal split copies up (retains) the separator key in the child node:
- **Child Count Invariant Violation:** An internal node requires exactly $\text{len}(keys) + 1$ children. If $K_{mid}$ is retained in the right (or left) internal node without an associated child pointer, the node has $\text{len}(children) = \text{len}(keys)$, violating the fundamental B+tree invariant and causing index-out-of-bounds errors during navigation.
- **Redundant & Ambiguous Routing Logic:** Retaining the separator key inside the child creates duplicate decision boundaries at multiple levels, leading to undefined or ambiguous routing paths.
- **Capacity & Space Waste:** Internal node space is limited (typically sized to a 4 KB or 8 KB disk page). Storing unnecessary duplicate router keys wastes space, reduces node fanout, and prematurely forces higher tree heights.

---

## Question 2: Fanout and Height Derivation

### (a) Mathematical Formulas for Minimum and Maximum Keys
Let $n$ be the order of the B+tree (maximum children per node, maximum keys per node $M = n - 1$), and let $h$ be the height of the tree ($h = 1$ when the tree consists only of a single root leaf).

In a B+tree, all data keys are stored exclusively in the leaf nodes at level $h$.

#### 1. Maximum Number of Keys ($N_{max}(h)$):
When all nodes are completely full:
- Root has $n$ children.
- Each subsequent internal level multiplies the number of nodes by $n$.
- Number of leaf nodes at level $h$:
  $$\text{Leaves}_{max}(h) = n^{h-1}$$
- Each leaf node holds the maximum capacity of $n - 1$ keys.
- **Formula:**
  $$N_{max}(h) = n^{h-1} \cdot (n - 1)$$

*(Note: For $h = 1$, $n^0 \cdot (n - 1) = n - 1$, which correctly represents a full single leaf root).*

#### 2. Minimum Number of Keys ($N_{min}(h)$):
For $h \ge 2$, when all nodes are minimally occupied:
- The root internal node must have at least 2 children.
- Every non-root internal node must have at least $\lceil n/2 \rceil$ children.
- Number of leaf nodes at level $h$:
  $$\text{Leaves}_{min}(h) = 2 \cdot \left(\lceil n/2 \rceil\right)^{h-2}$$
- Every non-root leaf node must hold at least $\lceil n/2 \rceil - 1$ keys.
- **Formula (for $h \ge 2$):**
  $$N_{min}(h) = 2 \cdot \left(\lceil n/2 \rceil\right)^{h-2} \cdot \left(\lceil n/2 \rceil - 1\right)$$

*(For $h = 1$, the minimum number of keys is 1 for a non-empty tree, or 0 if completely empty).*

---

### (b) Theoretical Maximum Capacity for Order $n = 50$
For order $n = 50$:
- Maximum keys per leaf = $n - 1 = 49$.
- Maximum fanout = $50$.

#### Height $h = 3$:
$$\text{Leaves}_{max}(3) = 50^{3-1} = 50^2 = 2,500\text{ leaf nodes}$$
$$N_{max}(3) = 2,500 \times 49 = 122,500\text{ keys}$$

#### Height $h = 4$:
$$\text{Leaves}_{max}(4) = 50^{4-1} = 50^3 = 125,000\text{ leaf nodes}$$
$$N_{max}(4) = 125,000 \times 49 = 6,125,000\text{ keys}$$

#### Capacity Analysis for 5,000 Keys:
With $n = 50$, minimum fanout is $\lceil 50/2 \rceil = 25$, and minimum keys per leaf is $25 - 1 = 24$.
At $h = 3$:
$$N_{min}(3) = 2 \cdot 25^{3-2} \cdot 24 = 2 \cdot 25 \cdot 24 = 1,200\text{ keys}$$
Because $1,200 \le 5,000 \le 122,500$, a dataset of 5,000 keys easily fits within height $h = 3$ (and never exceeds height $h = 4$, even under adversarial insertion sequences).

---

### (c) Balanced Binary Search Tree (BST) Comparison

#### Number of Levels for a Balanced BST:
A balanced Binary Search Tree containing $N = 5,000$ keys has height:
$$h_{BST} = \lceil \log_2(N + 1) \rceil = \lceil \log_2(5001) \rceil = \lceil 12.288 \rceil = 13\text{ levels}$$

#### Expected Disk I/O Comparison:
Assuming each node is stored on an independent disk page:
- **B+tree ($n = 50$):**
  - Height is at most 3 (or 4).
  - Traversal requires descending through at most 3 to 4 nodes.
  - Because the root and level-2 internal nodes are frequently accessed and stay pinned in the buffer pool cache, a point lookup typically incurs only **1 physical disk I/O** (the leaf fetch), and at most 3 disk I/Os cold.
- **Balanced Binary Search Tree:**
  - Traversal must visit 13 distinct nodes from root to leaf.
  - Because BST nodes have a fanout of only 2 and pointers are scattered across arbitrary disk blocks, caching is ineffective for lower levels.
  - A point lookup requires **13 random disk I/Os**.
- **Latency Impact:**
  - On a mechanical hard drive with 10 ms seek latency:
    - BST: $13 \times 10\text{ ms} = 130\text{ ms}$ per query.
    - B+tree: $1 \times 10\text{ ms} = 10\text{ ms}$ (cached) or $3 \times 10\text{ ms} = 30\text{ ms}$ (cold).
  - The B+tree provides a **$4.3\times$ to $13\times$ reduction** in disk I/O latency.

---

## Question 3: Range Scan Complexity Comparison

### Scenario:
- Query: Retrieve all records where $1000 \le \text{account\_id} \le 2000$.
- Matching records: 1,000 records.
- Tree parameters: Height $h = 3$, 50 entries per leaf node.

---

### 1. Node Visits Using `range()` Implementation (Single Descent + Leaf Scan)
The `range(lo, hi)` algorithm operates in two phases:
1. **Descent Phase:** Calls `_find_leaf(1000)` to descend from the root to the first matching leaf.
   $$\text{Nodes visited during descent} = h = 3\text{ nodes (Root, Internal, Leaf 1)}$$
2. **Horizontal Scan Phase:** Traverses right sibling leaves using the `next` pointer.
   $$\text{Leaf nodes spanning 1,000 records} = \frac{1000\text{ records}}{50\text{ records/leaf}} = 20\text{ leaf nodes}$$
   - The first leaf is already visited in the descent phase.
   - The scan advances through the next 19 leaves.
   - Upon reaching the 20th leaf (or inspecting the 21st leaf to observe the first key $> 2000$ and terminate), at most 20 to 21 leaves are touched.
3. **Total Node Visits:**
   $$\text{Total visits} = 2\text{ internal nodes} + 20\text{ leaves} = \mathbf{22\text{ node visits}}$$
   *(or 23 node visits if counting the lookahead to the terminating leaf)*.

---

### 2. Node Visits Using 1,000 Individual `search(k)` Point Lookups
If the application instead executes 1,000 independent point queries:
- Each call to `search(k)` initiates a new descent from the root to a leaf node.
- Each lookup visits $h = 3$ nodes.
- **Total Node Visits:**
  $$\text{Total visits} = 1,000 \times 3 = \mathbf{3,000\text{ node visits}}$$

---

### 3. Implications for Relational Database Performance
- **Order of Magnitude Speedup:** The leaf-chained range scan reduces the number of node visits from 3,000 down to 22 — an improvement of **over $136\times$**.
- **Sequential Disk I/O vs. Random Traversal:**
  - In a storage engine, leaf pages that are adjacent in the B+tree leaf chain are frequently allocated contiguously on disk in extent blocks.
  - The horizontal leaf walk converts random root-to-leaf index descents into fast sequential reads, enabling aggressive hardware pre-fetching and OS read-ahead.
- **Query Optimizer Strategy:**
  - Relational query optimizers (e.g., PostgreSQL, SQLite, MySQL InnoDB) leverage this property. For range predicates (`BETWEEN`, `>`, `<`, `>=`) and sorted retrievals (`ORDER BY`), an **Index Range Scan** is vastly preferred over repeated index seeks or full table scans.

---

## Question 4: In-Memory vs. Disk-Backed B+trees (Preview of Lab 9)

### 1. Physical Representation of Child Pointers on Disk
In memory, child pointers are virtual memory addresses / Python object references (`id(child)` or pointer memory addresses like `0x7ffee...`).

In a disk-backed DBMS (such as SQLite, PostgreSQL, or MySQL InnoDB):
- Virtual memory addresses are transient and invalid across process restarts or different memory mappings.
- On disk, a child pointer is stored as a fixed-size integer **Page ID** (`page_id` / `BlockId`, typically a 32-bit or 64-bit integer, e.g., `uint32_t`).
- The storage manager maps the `page_id` to a physical byte offset on disk using:
  $$\text{Disk File Offset} = \text{page\_id} \times \text{PAGE\_SIZE}$$
  (e.g., in Postgres with 8 KB pages, Page ID 5 is located at byte offset $5 \times 8192 = 40,960$).

---

### 2. DBMS Buffer Pool Manager Interaction During Traversal
When the B+tree descends from a parent node to a child node:
1. The B+tree reads the child's `page_id` from the parent's pointer array.
2. The tree requests the page from the **Buffer Pool Manager** via `fetch_page(page_id)`.
3. **Lookup & Cache Hit:**
   - The Buffer Pool Manager consults its internal Page Table (hash map mapping `page_id` $\to$ `frame_id`).
   - If the requested page is already cached in a buffer pool frame in RAM, it immediately returns a pointer to the frame in memory.
4. **Cache Miss & Eviction:**
   - If the page is not in RAM, the Buffer Pool Manager identifies an available buffer frame.
   - If all frames are occupied, it invokes a replacement algorithm (such as LRU, Clock, or 2Q) to choose a victim page.
   - If the victim page has its dirty bit set (`is_dirty == True`), the manager writes the victim's contents back to disk.
   - The manager then issues a disk read to load `page_id` into the newly freed frame, records the mapping in the Page Table, and returns the frame pointer.

---

### 3. Role of Page "Pinning" and "Unpinning"
Because multiple concurrent queries share the buffer pool and buffer frames can be evicted, pages must be protected during active use:

- **Page Pinning (`pin_page` / `pin_count` increment):**
  - When `fetch_page(page_id)` is invoked, the Buffer Pool Manager increments the page's reference counter: `pin_count += 1`.
  - While `pin_count > 0`, the page is considered "pinned".
  - **Eviction Safety:** The replacement policy is strictly forbidden from evicting a pinned page. This guarantees that memory addresses remain valid and page contents are not overwritten while an active thread traverses or modifies the node.
- **Page Unpinning (`unpin_page` / `pin_count` decrement):**
  - As soon as the traversal has finished reading the keys and obtained the child pointer, the thread calls `unpin_page(page_id, is_dirty)`.
  - This decrements the pin count: `pin_count -= 1`.
  - If modifications were made (e.g. node split or key insert), `is_dirty` is flagged as `True` so the Buffer Pool Manager knows to flush changes to disk before eventual eviction.
  - When `pin_count == 0`, the frame becomes unpinned and eligible for eviction.
- **Latch Crabbing (Coupling Protocol):**
  - In concurrent B+trees, threads pin and read-latch the child page *before* unpinning and releasing the latch on the parent page. This crabbing protocol prevents race conditions, splits, or structural modifications from invalidating the descent path.

---

## Test Verification and Autograder Output

All tests in `test_bptree.py` pass cleanly with zero warnings or errors.

```bash
$ pytest test_bptree.py -v
============================= test session starts ==============================
platform linux -- Python 3.14.8, pytest-9.1.1, pluggy-1.6.0 -- /usr/bin/python3
cachedir: .pytest_cache
rootdir: /home/harshal/course/dbms/lab8
collecting ... collected 7 items

test_bptree.py::test_search_on_empty_and_single PASSED                   [ 14%]
test_bptree.py::test_sequential_insert_and_search PASSED                 [ 28%]
test_bptree.py::test_update_existing_key_no_duplicate PASSED             [ 42%]
test_bptree.py::test_random_insert_keeps_invariants PASSED               [ 57%]
test_bptree.py::test_range_scan_basic PASSED                             [ 71%]
test_bptree.py::test_range_scan_on_shuffled_sparse_keys PASSED           [ 85%]
test_bptree.py::test_large_tree_stays_shallow PASSED                     [100%]

============================== 7 passed in 0.04s ===============================
```
