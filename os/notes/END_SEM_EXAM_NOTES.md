# Operating Systems End-Sem Notes — CSL301

**For a written exam with possible code questions.** This guide covers the seven lecture PDFs and the practice sheet in this folder. It does not assume the notes represent the entire syllabus. For compilable lab programs, use the [lab guide](../README.md) and [lab question bank](../OS_LAB_EXAM_QUESTIONS.md).

## How to study from this

1. **Understand:** Read each section until you can explain what the OS tracks and what changes after one operation.
2. **Write:** Close the notes and reproduce Peterson, bounded buffer, Banker's safety test, and FIFO/LRU. Under every algorithm write its initial state and one invariant.
3. **Trace:** On paper do one Banker table, one page replacement table, one TLB calculation, and one inode/descriptor diagram.
4. **Check:** Attempt the [closed-book drills](#7-closed-book-drills) before opening their answers.

| Topic | Lecture sources | What to be able to write |
|---|---|---|
| [1. Synchronization](#1-process-synchronization) | [L1: races and Peterson](Process%20Synchronization_Lecture%201.pdf), [L2: Bakery and locks](Processsyncronization_Lecture%202.pdf), [L3: semaphores and philosophers](ProcessSynchronization_Lecture3.pdf) | Interleaving, entry/exit code, semaphore initial values and order |
| [2. Deadlocks](#2-deadlocks) | [L4–5: detection, prevention, avoidance](ProcessSynchronization_Lecture4%265.pdf) | Graph arrows, Work trace, request and rollback |
| [3. Address translation](#3-virtual-memory-and-address-translation) | [Virtual Memory](Lecture9_VirtualMemory.pdf), [Segmentation and Demand Paging pp. 2–13](Segmentation%20and%20Demand%20Paging.pdf#page=2) | Page/offset or base/limit diagram, page-table size |
| [4. Demand paging and TLB](#4-demand-paging-page-replacement-and-tlb) | [Segmentation and Demand Paging pp. 14–27](Segmentation%20and%20Demand%20Paging.pdf#page=14) | Fault handling, FIFO/LRU/OPT table, weighted access time |
| [5. Filesystems](#5-filesystems-file-descriptors-and-links) | [Filesystem Lecture 1](FS_Lecture1.pdf) | FD tables, inode and link counts, permissions, directory loop |
| [6. Practice sheet](#6-class-practice-sheet-all-ten-answers) | [Class Practice Questions](Practice%20question) | All ten solved, including the tables embedded as images |
| [8. C writing patterns](#8-if-the-paper-asks-for-c) | The lab source files linked below | Banker core, FIFO/LRU, and process-shared POSIX setup |

## 1. Process synchronization

### Races, atomicity and the critical section

A **race condition** occurs when the outcome depends on how concurrent operations interleave. It can happen on one CPU (preemption between steps) or on multiple cores (true overlap). If `counter=5`, an increment and decrement should leave 5. But both can read 5, increment writes 6, then decrement writes 4. The last store wins. `counter++` is a read–modify–write and is not guaranteed atomic in C.

```text
entry section → critical section → exit section → remainder section
```

- **Mutual exclusion:** At most one participant is inside the critical section.
- **Progress:** If nobody is inside and some participants want in, an uninterested participant cannot prevent selection indefinitely.
- **Bounded waiting:** After a process requests entry, there is a bound on how often others can enter before it. This is a bound on overtaking, not on wall-clock time.
- **Atomic operation:** Other participants cannot observe an intermediate step of that operation. A single line of C is not necessarily an atomic operation; an atomic read plus a separate atomic write does not make the pair atomic.
- **Disabling interrupts:** In kernel code, it can prevent interrupt-driven interleaving on the current CPU. It does not stop another core, is not a userspace solution, and should not span long or blocking work.

### Two-process attempts and Peterson

Assume an ideal sequentially consistent model for these proofs.

| Attempt | Entry / exit | What breaks |
|---|---|---|
| Strict alternation | Wait for `turn==i`; exit sets `turn=j`. | Progress. P0 exits and gives the turn to P1, which isn't interested. P0 cannot re-enter. |
| Check then set | Wait for `flag[j]==false`, then set own flag. Clear own flag on exit. | Exclusion. Both can observe false before either publishes true. |
| Set then wait | Set own flag, then wait while the other flag is true. Clear own flag on exit. | Progress. Both can set flags, then spin forever; nobody reaches the exit. |

**Code to write:** `flag[0]=flag[1]=false` initially, `turn` can start at either index. For process `i`:

```text
j = 1 - i
repeat:
    flag[i] = true
    turn = j
    while flag[j] && turn == j: spin
    critical_section()
    flag[i] = false
    remainder_section()
```

If only one contender is interested, the other's flag is false, so it need not wait. If both set their flags, the last writer to `turn` yields to the other. Both cannot simultaneously have a true flag and see `turn` favor themselves in the classical proof. Once a process is waiting, another fresh entry by its rival sets `turn` back in the waiter's favor. This provides bounded waiting under the model. For actual C, plain or `volatile` variables alone are not a portable memory-ordering solution: use appropriate atomics or OS locks.

### Lamport's Bakery — N participants

Use `(ticket, process index)` in lexicographic order. Both arrays start zero. Ticket `0` means not competing. Equal tickets are allowed; `(7,2)` wins over `(7,4)`. `id` here is the array index, not necessarily a Linux PID.

```text
lock(i):
    choosing[i] = true
    number[i] = 1 + max(number[0..N-1])
    choosing[i] = false
    for j = 0 .. N-1, j != i:
        while choosing[j]: spin
        while number[j] != 0 and (number[j], j) < (number[i], i): spin
unlock(i):
    number[i] = 0
```

`choosing[j]` prevents reading zero as “not competing” while `j` is in the middle of publishing a ticket. For example, P0 and P1 can both compute ticket 1; without `choosing`, P1 might see P0's old zero and enter before P0 publishes `(1,0)`. P0 then sees its own pair is smaller and enters too. Compare the full pair, check that the other ticket is nonzero, and do **not** reset everyone else's ticket. This is algorithm pseudocode, not portable C locking code.

### Hardware locks, sleeping locks and semaphores

**Test-and-set/atomic exchange:** Write `1`, return old value, in one atomic operation. Old `0` means you acquired it; old `1` means someone already held it. Separate `while (locked); locked=1;` is a check-then-set race.

```c
#include <stdatomic.h>
static atomic_int locked = 0;

void acquire(void) {
    while (atomic_exchange_explicit(&locked, 1, memory_order_acquire) != 0)
        ;
}
void release(void) {
    atomic_store_explicit(&locked, 0, memory_order_release);
}
```

This is a simple **thread** spinlock example (lecture primitive: `xchg`) with no fairness guarantee. Use spinlocks for short waits where the owner can run and release quickly. A blocking **mutex** has ownership and lets contenders sleep; better for longer waits. Wake-all may cause a **thundering herd**: many waiters run and contend even though only one can succeed. A synchronized wait queue with wake-one limits the herd. The condition check and enqueue/block transition must coordinate with wakeup, or a release can occur just before the waiter sleeps.

A **semaphore** is a permit count; `wait` / `P` / `down` consumes one permit or waits; `post` / `V` / `up` returns/adds one and can wake a waiter. The operations are atomic. A counting semaphore can represent N items/slots; a binary semaphore can be used for exclusion but has no inherent mutex owner. `wait` can be implemented with sleeping, not necessarily spinning.

### Bounded buffer and lost wakeup

In the naive code, consumer reads `count==0` and is preempted before sleeping. Producer inserts the first item and wakes a consumer who isn't asleep yet. Consumer then sleeps on the old decision. With a semaphore, a post before the corresponding wait leaves a permit behind.

```text
Initially: empty=N, full=0, mutex=1; in=out=0
Producer: produce item outside the lock
          wait(empty); wait(mutex)
          buf[in]=item; in=(in+1)%N
          post(mutex); post(full)
Consumer: wait(full); wait(mutex)
          item=buf[out]; out=(out+1)%N
          post(mutex); post(empty)
          consume item outside the lock
```

`empty/full` regulate capacity and readiness; the mutex serializes ring updates, especially with multiple producers or consumers. At operation boundaries the number of empty and full slots totals N; a worker can hold a reserved permit mid-operation. **Capacity wait goes before the mutex:** a producer that holds the mutex while waiting on a full buffer prevents a consumer from freeing a slot. The dual can happen on an empty buffer.

### Dining philosophers

Five philosophers sit in a ring, each needing two neighboring forks. **Left then right** can deadlock when all five hold the left fork. **Release left and retry** may livelock if they repeat in step; randomized backoff can reduce this, not prove fairness. Holding one global mutex across the whole meal prevents deadlock but only allows one eater. Ordering forks by number breaks circular wait; a room semaphore initialized to `N-1` is another way to prevent the all-hold-one cycle in the ordinary fork model.

The lecture's **state + semaphore** solution still permits nonadjacent philosophers to eat concurrently:

```text
Initially state[i]=THINKING for all i, s[i]=0, mutex=1
left(i)=(i+N-1)%N; right(i)=(i+1)%N

test(i):                     # caller holds mutex
    if state[i]==HUNGRY and neither neighbor is EATING:
        state[i]=EATING
        post(s[i])
take_forks(i):
    wait(mutex); state[i]=HUNGRY; test(i); post(mutex)
    wait(s[i])
put_forks(i):
    wait(mutex); state[i]=THINKING
    test(left(i)); test(right(i)); post(mutex)
```

`test` reserves **both** forks by changing state before signalling. Never block on `s[i]` while holding `mutex`. With five forks, each eater uses two disjoint forks, so at most `floor(5/2)=2` eaters. The basic solution avoids the left-first deadlock; it does not by itself guarantee a fair service order.

## 2. Deadlocks

**Deadlock:** A set waits permanently because each member needs an event/resource that only another member of the set can provide. **Starvation:** One waits indefinitely while others may progress. **Livelock:** Processes keep acting or retrying but don't complete useful work.

| Necessary condition | Meaning | Example way to break it |
|---|---|---|
| Mutual exclusion | At least one resource is nonshareable. | Share read-only data or spool work where applicable. |
| Hold and wait | A process holds resources while waiting for more. | Require all-at-once requests, or release held resources before asking. |
| No preemption | Resources cannot be forcibly or safely reclaimed. | Preempt reclaimable resources, possibly with rollback; not applicable to every resource. |
| Circular wait | A cycle of processes waits for one another. | Global order: acquire increasing IDs. Release order need not match for this proof. |

**Handling strategies:** Ignore when handling costs outweigh benefits; **prevent** by breaking a necessary condition; **avoid** by testing whether a proposed grant leaves the state safe; **detect and recover** after a deadlock is present. Recovery can alert, terminate processes, preempt a resource, or roll back to a checkpoint. Victim choice may depend on resources released, cost of lost work, priority and repeat victimization.

### Resource allocation graphs

Circle = process; box with instance dots = resource type. **`P → R` requests. `R → P` allocates an instance.** For one instance of each resource type, a cycle implies deadlock under the standard blocked-request model. No cycle means no deadlock. With multiple instances, a cycle is necessary but not sufficient: a different holder can release another instance and let the cycle unwind. A process with an edge *into* the stuck group can be blocked without being on the cycle.

### Matrix detection versus Banker safety

| Quantity | Meaning |
|---|---|
| `Total` / `Existing` | Total instances of each resource type |
| `Allocation` / `C` / `Has` | What each process already holds |
| `Available` / `A` / `Free` | `Total − column sums of Allocation` |
| `Request` / `R` | What each blocked process is currently asking for |
| `Need` | `Max − Allocation`: what each process may still ask for |

Both algorithms repeatedly find a row that fits `Work`. **Detection uses current `Request`; safety uses `Need`.** Compare every component, not the sum. When a row fits, imagine granting the missing units and then getting everything back. The net change to Work is **only** that process's Allocation:

```text
Work = copy(Available); Finish = false for all; sequence = []
repeat:
    progress = false
    for each i with !Finish[i]:
        if demand[i][j] <= Work[j] for every j:
            Work += Allocation[i]             # vector addition
            Finish[i] = true; append i to sequence; progress = true
until no progress
```

Safety means all rows finish. For detection, rows remaining after the lecture's all-unfinished scan cannot finish in the simulation. A textbook variant initially marks rows with zero Allocation finished so the reported victim set excludes hold-nothing waiters. If asked to match the lecture graph, give the stuck set **and** distinguish cycle members. No need to backtrack over all orders: finishing an eligible row only increases Work.

**Worked detection (lecture notation `T,P,S,C`):**

| Process | Allocation | Request |
|---|---|---|
| P1 | `(0,0,1,0)` | `(2,0,0,1)` |
| P2 | `(2,0,0,1)` | `(1,0,1,0)` |
| P3 | `(0,1,2,0)` | `(2,1,0,0)` |

`Work=(2,1,0,0)`. Only P3 fits initially: after it, Work `(2,2,2,0)`; P2 gives `(4,2,2,1)`; P1 gives `(4,2,3,1)`. If P3's request becomes `(2,1,1,0)`, no process fits and there is a deadlock. If asked to recover by taking the smallest held allocation, remove P1, return its scanner, then P2 and P3 can finish. Do not count the killed process as normally finished.

### Banker request algorithm

1. `Req > Need[p]` in **any** component ⇒ invalid claim.
2. Else `Req > Available` ⇒ wait now, no mutation.
3. Else tentatively `Available -= Req; Allocation[p] += Req; Need[p] -= Req`.
4. Run safety on a local Work copy. If safe, keep the change and give a sequence; if unsafe, **reverse all three** updates and postpone. Reject malformed negative requests before these checks.

**Lecture numerical:** 10 units total. A/B/C hold `(3,2,2)`, max `(9,4,7)`, so free=3 and Need `(6,2,5)`. A safe order is `B,C,A` (`Work: 3→5→7→10`). B requests 2: free becomes 1, B's Need becomes 0, and it still completes first (`Work: 1→5→7→10`); grant. If A already holds 4 and free is 2, B can finish but leaves Work 4, short of A and C's Need of 5; unsafe. Unsafe means **no guaranteed completion sequence for maximum claims**, not necessarily that all processes are already waiting.

For a full multi-resource request and rollback trace, see [Lab 11 Q1](../OS_LAB_EXAM_QUESTIONS.md#q1-bankers-resource-request-lab-11).

## 3. Virtual memory and address translation

### Why virtual memory exists

Each process has a private logical address space: **text/code**, **data** (initialized data and zero-initialized BSS), **heap** (dynamic allocation), **stack** (calls, locals). Typical diagrams show heap and stack growing toward one another; exact layout is architecture/OS dependent. With multiprogramming, keep active portions resident; processes see contiguous virtual ranges even when physical frames are scattered. The **MMU** translates VA→PA and enforces access permissions. The OS builds the mapping, sets the page-table root and handles traps. The same VA in two processes can name different physical frames; the OS can also deliberately map one frame into multiple spaces.

### Paging: equal-sized pages and frames

```text
VA = [ virtual page number | offset ]  →  page table[VPN]  →  PA = [ frame number | same offset ]
```

For page size `B=2^b` bytes, `b` offset bits; `VPN=floor(VA/B)`, `offset=VA mod B`. Physical address `PFN×B + offset`. **Worked:** 4 KiB pages; `VA=0x3ABC` has VPN `3`, offset `0xABC`. If VPN 3 maps to PFN 7, `PA=0x7ABC` (assuming valid, allowed access). Paging avoids external fragmentation for regular page-sized frames, but can waste the tail of the final page (internal fragmentation). Half a page is an approximate average only if the final-page usage is roughly uniform.

**Page-table arithmetic:** for `v` virtual bits, a full single-level table has `2^(v-b)` entries. Multiply by bytes per PTE. Example: 32-bit VA, 4 KiB pages, 4-byte PTEs ⇒ `2^20 × 4 = 4 MiB` per full flat table. A 4 KiB table page holds `4096/4=1024` entries, or 10 index bits. A multilevel table can leave unused branches unallocated, but allocated table pages consume space and an uncached walk adds memory accesses.

### RISC-V xv6 Sv39 — redraw this

```text
VA (low 39 bits):   VPN[2] (9) | VPN[1] (9) | VPN[0] (9) | offset (12)
                    root        middle       leaf for a 4 KiB page
```

Bits 63:39 are copies of bit 38 in a canonical address. Start from the root PPN in `satp`; each index selects a PTE; a nonleaf points to the next table and a leaf provides the physical page number and permissions. `512 entries × 8 bytes = 4 KiB/table`. A normal 4 KiB mapping uses all three levels; higher-level leaves can map superpages. `V` valid, `R/W/X` access, `U` user accessible, `G` global, `A` accessed, `D` dirty. **Don't confuse widths:** the standard Sv39 PTE occupies **64 bits** (8 bytes); its PPN field is **44 bits**. A 44-bit PPN plus the 12-bit page offset yields **56 physical-address bits** in the format; that isn't the PTE size.

### Segmentation and x86 paged segmentation

**Pure segmentation:** logical address `(segment#, offset)`; a segment table entry stores base, limit and protection. In the lecture's **length** convention, require `0 ≤ offset < limit` and allowed access; then `physical = base + offset`. With base 8192, length 600, offset 599 maps to 8791, offset 600 traps. Segments are **variable-sized** logical units, e.g. code/data/stack, and pure segmentation can cause external fragmentation. Don't carry the “equal size” caption from the paging diagram over to segments.

**Paged segments:** divide each segment into fixed-size pages. Conceptually `(seg, page, offset)` → find that segment's page table → find frame → preserve offset. Check segment bounds first. In classic IA-32, segmentation instead produces a **linear** address that is then paged:

```text
16-bit selector + offset
    → select GDT/LDT descriptor (index, table indicator; check privilege/type/limit)
    → descriptor base + offset = linear address
    → directory index (10) | table index (10) | offset (12)
    → physical frame + offset
```

`GDTR` locates the GDT. `CR0.PE` enables protected mode; `CR0.PG` enables paging; `CR3` identifies the page-directory base in this model; **CR2** records the faulting linear address. The `10|10|12` split is classic 32-bit non-PAE paging with 4 KiB pages: `2^20` possible linear pages, **not** a count of segments. Segment count follows the descriptor tables. Legacy x86 xv6 and RISC-V xv6 are distinct cases; don't mix their registers and bit fields.

## 4. Demand paging, page replacement and TLB

### Page-fault handling

Demand paging loads or instantiates pages when needed, not all at startup. A fault can reflect legal-but-not-resident memory **or** invalid/protected access: check before reading disk.

1. CPU traps to the OS; identify the VA, process and access type.
2. Invalid or disallowed? Reject (or handle a deliberate case such as copy-on-write). Otherwise choose a free frame or a victim.
3. If eviction needed, save a modified page when its backing must be updated; invalidate the victim mapping and stale TLB entry. Clean discardable pages don't need a write-back.
4. Read the needed backing page (or zero-fill when appropriate), update PTE and relevant translation state, and resume/retry the instruction. The faulting process can block during I/O; other processes can run.

**Local vs global replacement:** local chooses only from the faulting process's resident set; global may take frames from other processes. **Thrashing:** resident sets too small for active working sets ⇒ constant faults/evictions, high paging I/O and low useful CPU work. Adding more runnable processes can worsen it; reduce multiprogramming or provide enough frames for working sets.

### FIFO, LRU, OPT — rules and code

| Policy | Victim when frames are full | What a hit changes |
|---|---|---|
| FIFO | Page loaded earliest | Nothing in FIFO order |
| LRU | Last referenced furthest in the past | Update its last-used time, **including on hits** |
| OPT (MIN) | Next reference furthest in the future; never used again wins | No queue update; search future only when selecting a victim |

FIFO may show **Belady's anomaly**: more frames can cause more faults. For `1 2 3 4 1 2 5 1 2 3 4 5`, FIFO has **9** faults with 3 frames and **10** with 4. LRU and OPT are stack algorithms and don't exhibit the anomaly for the usual reference-string model. OPT needs future information, so use it as a theoretical comparison.

**Paper code (frame array has `F>0`; all slots initially empty):**

```text
faults=0; hand=0; frame[0..F-1]=EMPTY
for t=0..N-1:
    p=ref[t]
    j=find frame containing p, or NONE
    if j==NONE:
        faults++
        if FIFO:
            j=hand; hand=(hand+1)%F       # advances only on a miss
        else if an empty slot exists:
            j=first empty slot
        else if LRU:
            j=index with smallest last[]
        else:                            # OPT
            for each slot k:
                next[k]=first u>t with ref[u]==frame[k], or infinity
            j=index with greatest next[]
        frame[j]=p
    last[j]=t                            # used by LRU on both hits and faults
```

**Worked trace for practice Q8:** reference string `1 2 3 2 4 1 3 2 4 1`, three initially empty frames. An asterisk marks a fault.

| Reference | 1 | 2 | 3 | 2 | 4 | 1 | 3 | 2 | 4 | 1 | Faults |
|---|---|---|---|---|---|---|---|---|---|---|---:|
| FIFO | `1--*` | `12-*` | `123*` | `123` | `423*` | `413*` | `413` | `412*` | `412` | `412` | **6** |
| LRU | `1--*` | `12-*` | `123*` | `123` | `423*` | `421*` | `431*` | `231*` | `234*` | `214*` | **9** |
| OPT | `1--*` | `12-*` | `123*` | `123` | `143*` | `143` | `143` | `142*` | `142` | `142` | **5** |

OPT beats both here; **LRU can be worse than FIFO on a particular string**. In OPT, at the fifth reference (4) replace 2, whose next use is further away than the next uses of 1 and 3. At the eighth reference (2), 3 is never used again.

### TLB and effective access time

A **TLB** caches translations (VPN and address-space identity where applicable → PFN and permission info), not page contents. A hit skips the page-table walk. A miss can find a valid resident PTE and refill the TLB without a page fault. If the page isn't resident or access isn't permitted, the hardware/OS takes a fault path. On a context switch, use address-space IDs or invalidate affected entries so a stale VPN→PFN from another process isn't used. CAM lookup matches tags by content rather than indexing a full page-table array by VPN.

Let `m` be RAM access time, `t` TLB lookup time, `h` hit rate, and `k` the number of uncached page-table RAM accesses on a miss:

```text
Hit  = t + m
Miss = t + (k+1)m
EAT without faults = h×Hit + (1-h)×Miss
                   = t + m + (1-h)km
```

These formulas assume serial TLB lookup then RAM and no walk cache; use the model in the question. The slide's `2m+t−hm` is the `k=1` case. For `m=200 ns, t=4 ns, h=0.6`, `k=1` ⇒ **284 ns**; if the problem explicitly charges two RAM references for a two-level walk, `k=2` ⇒ **364 ns**. Class practice Q10: `t=10 ms, m=80 ms, h=0.6, k=1` ⇒ `0.6×90 + 0.4×170 = 122 ms`.

If fault probability `p` is per **all** references and `F` is the **total** average cost of a faulted reference, then `EAT=(1-p)×normal + p×F`. If `F` is *extra service* instead, charge it in addition to the normal path under that model. If the question gives a fault rate conditional on TLB miss, convert to overall probability first. Example: `p=.01%=0.0001`, `F=4 ms=4,000,000 ns`, normal `284 ns` ⇒ **683.9716 ns** for total-cost interpretation. Always state your units and the assumed miss path.

## 5. Filesystems, file descriptors and links

A file looks like a persistent byte stream to a program. The filesystem maps its data to storage blocks. A **volume** has a filesystem and may sit on a partition, disk, or storage spanning disks. Directories store name → object mappings and are represented on disk. Single-level directories have global name collisions; per-user two-level directories reduce name clashes but share poorly; a tree gives hierarchical naming. Links allow sharing beyond a strict tree. A symlink can introduce cycles in path traversal.

### Follow the three kinds of state

```text
directory entry: name → inode number
process FD table: small integer → open file description
open file description: current offset + status flags + object reference → inode
inode: type, owner/group/mode, link count, size, timestamps, data mapping
```

`open(path,...)` resolves a name and checks access, creates an open file description and returns a process-local descriptor. `read`/`write` advance its offset where applicable. `lseek` changes that offset on seekable objects; pipes are not seekable. `close` drops a reference. **Separate `open()` calls normally give independent offsets even on the same inode**; `dup` and inherited descriptors after `fork` reference the same open file description and share the offset. Two processes having fd `3` does not itself prove sharing. The lecture uses a shared system-wide table as a simplified model; for an offset question, distinguish an in-memory inode from an open file description.

**Trace:** `fd=open("a", O_RDONLY); d=dup(fd); read(fd,buf,3); read(d,buf,2);` on `abcdef`: first returns `abc`, second `de`, assuming complete reads. A new `open("a",O_RDONLY)` starts independently at offset 0. `close(fd)` does not close `d`.

### Hard links, symbolic links and movement

| | Hard link | Symbolic (soft) link |
|---|---|---|
| Stores | Another directory entry for the **same inode** | A separate inode whose contents are a target pathname |
| Can cross filesystems? | No (`EXDEV`) | Yes |
| Can point at directory? | Normally not allowed | Yes |
| If target name is removed? | Other names still work | May become dangling; the symlink itself still exists |
| Inspect | `stat`, or `lstat` for the named object | `lstat` describes link; `stat` follows; `readlink` returns target text without a NUL terminator |

**Written trace:** Create `a` (links=1), `link("a","b")` (links=2), `symlink("a","s")` (target inode's link count stays 2), `unlink("a")` (links=1, `b` works, `s` dangles). An open descriptor to `a` remains usable. After unlinking `b`, storage can be reclaimed when the last open reference is also gone. A Lab 12 move is `link(src,dst)` **then** `unlink(src)`; equal initial and final link counts and the same inode, but not atomic like same-filesystem `rename()`.

### Permissions and mounting

- `r=4, w=2, x=1`; apply to owner, group and others. `-rwxr-x---` ⇒ `0750`. In ordinary mode-bit exercises, use the one matching class rather than OR-ing all classes together.
- For directories: `r` lets you list names, `x` lets you traverse/search and access a known name, `w` with `x` lets you modify directory entries, subject to rules such as sticky bit. Removing a name depends primarily on parent-directory permissions, not on whether the target file is writable.
- For newly created files, requested permissions are normally masked by `umask`: `0666 & ~0027 = 0640`. `ctime` on Unix is inode status-change time, not necessarily creation time.
- A **mount** attaches a filesystem's root at an existing directory (mount point), e.g. `/media/xyz`; the underlying directory's previous contents are hidden there until unmounted. It does not copy data into the mount directory. Inode numbers identify objects within a filesystem, so compare device and inode together to detect the same file.

### Filesystem code likely to fit on paper

**Copy or cat:** open source read-only, repeatedly read into a buffer, write exactly the returned count (loop for short writes), finish on EOF, close. Check for `-1` separately; `read` does not NUL-terminate. A copy typically also opens a destination with `O_WRONLY|O_CREAT|O_TRUNC` and mode `0644`; check for same inode before truncation. For head, count newlines across chunks and write only up to the fifth one.

```text
dp = opendir(dir); check for NULL
while (e = readdir(dp)) != NULL:
    if e.name begins with '.': continue
    path = join(dir, e.name)
    if lstat(path, &st) fails: report and continue
    print inode, type/mode, link count, uid/gid or names, size, e.name
    if symlink:
        n = readlink(path, target, sizeof(target)-1)
        if n >= 0: target[n] = '\0'; print target
    count++; total += st.size
closedir(dp)
print count, total
```

`readdir` order isn't guaranteed. For exact errors, set `errno=0` just before each `readdir`, check when it returns NULL, and guard path/target truncation. See the [complete Lab 12 listing code](../lab12/myls.c).

## 6. Class practice sheet: all ten answers

| Q | Answer and the method to show |
|---|---|
| 1 | For allocations `121,201,221` and remaining demands `103,012,120`, start `Work=(0,1,2)`. **P1→P0→P2** gives `(2,1,3)→(3,3,4)→(5,5,5)`. Safe if these are the remaining completion demands. |
| 2 | **5** processes max for guaranteed deadlock freedom with six drives and at most two per process. If five hold one each, a spare drive lets one finish. With six holding one each, all can be stuck. General condition for N processes each needing up to k units of one type: `units ≥ N(k−1)+1` for a worst-case guarantee under the same assumptions. |
| 3 | Only swap **(a)** can cause the stated deadlock: on full buffer the producer takes the mutex then waits for a free slot; the consumer cannot enter to remove an item. Swapping the two nonblocking posts in (b) after removal can cause contention, not this deadlock. |
| 4 | **10** can be inside. The erroneous P10 posts on entry and exit. Schedule P10 through repeated iterations, letting correct users consume permits then pausing them inside. Finally pause P10 in its critical section as well. |
| 5 | `L1=P(SX), L2=P(SY), L3=P(SX), L4=P(SY)` or both acquire in the opposite order. The releases shown can differ; consistency matters for acquisition. |
| 6 | `flag[j] && turn == j`. Using OR blocks a lone requester in some states. |
| 7 | **P=`full`, Q=`empty`, R=`empty`, S=`full`**. This question reverses the names: `full=N` tracks *writable slots* and `empty=0` tracks *readable items*. Check meanings before answering. |
| 8 | **OPT 5 < FIFO 6 < LRU 9**. Full trace in §4. |
| 9 | **`P > T > S` with ordinary page-sized two-level page tables and compact per-segment page tables.** See arithmetic below. State the storage layout assumption rather than silently guessing a root size. |
| 10 | **122 ms** for a one-level walk: hit 90 ms, miss 170 ms, weights 0.6 and 0.4. |

**Q9 arithmetic:** process sizes `195+254+45+364=858 KiB` and segment counts `4+5+3+8=20`. Pure segmentation `S=20×8=160 B`. With whole-KiB segment data (or no partial-page padding assumed), segment tables plus compact PTEs cost `T=160+858×4=3592 B`; individual non-page-aligned segments could add some entries. For conventional two-level paging, one 1 KiB leaf table holds `1024/4=256` PTEs. For packed virtual pages starting at a leaf boundary, leaf counts are `1,1,1,2`; leaf storage alone is `5×1024=5120 B`, before roots, so `P>T>S`. If each of the four roots is also one full page, `P=9216 B` under that model. The [sheet](Practice%20question#page=4) doesn't give exact per-segment alignments or mandate a root layout. If an exam instead explicitly says *all tables are compact, pay only for used entries*, don't reuse the full-table calculation: with the same five leaf pointers, `P=858×4+5×4=3452 B`, giving `T>P>S` in that compact model.

## 7. Closed-book drills

Give yourself **60 minutes**. Use one diagram or trace per answer, and write pseudocode where asked.

1. **10 min:** From a counter initially 5, give an interleaving yielding 6 despite one decrement. Write Peterson and describe what the last `turn` write means. Name one assumption behind the proof.
2. **10 min:** Write the two semaphore loops for a buffer of 4. Show what happens if a consumer takes the mutex before waiting for an item on an empty buffer.
3. **12 min:** Single resource: A and B hold 2 each, Max for each is 4, and free=2. Are we safe? A asks for 1; grant or postpone? Reset and answer if A asks for 2 instead.
4. **10 min:** With 1 KiB pages, translate VA 3500 when VPN 3 maps to frame 9. Then compute no-fault EAT for `t=5 ns, m=100 ns, h=.8` and two table accesses on a miss.
5. **10 min:** With two frames and string `1,2,1,3,1,2`, trace FIFO, LRU and OPT. Explain why a FIFO hit must not move the queue pointer.
6. **8 min:** Open a regular file, duplicate its FD, then read 2 bytes through the original. What offset does the duplicate see? If a hard link and a symlink to the original name both exist, what happens when the original name is unlinked?

<details>
<summary>Answers — open after attempting</summary>

1. Both read 5; decrement writes 4; increment writes 6. For each process write `flag[i]=true; turn=j; while(flag[j] && turn==j) {}` and clear its flag on exit. Last writer gives priority to the other contender. Classical reasoning assumes sequential consistency.
2. `empty=4`, `full=0`, `mutex=1`. With empty buffer, incorrectly ordered consumer holds mutex and blocks on `full`; producer can reserve an empty slot but cannot acquire mutex to insert and post `full`.
3. Initially `Need=(2,2)`, safe `A,B` or `B,A`. After granting A 1, Work=1 and A needs 1; A finishes, returns 3, then B can finish. **Grant**. In a separate trial after granting A 2, Work=0 and A needs 0; A returns 4 and B can finish. **Grant** again. The unsafe cases are in §2; do not assume a request is denied just because it leaves few or zero free units.
4. VPN 3, offset `3500−3072=428`; PA `9×1024+428=9644`. Hit 105 ns, miss 305 ns, EAT `0.8×105+0.2×305=145 ns`.
5. FIFO `F F H F F F` = **5**; LRU `F F H F H F` = **4**; OPT `F F H F H F` = **4**. FIFO evicts by insertion age, not reference age.
6. Offset 2 on the duplicated FD. The hard-link name still reaches the inode; the symlink to the vanished original name is dangling; an open FD still reaches the contents.

</details>

## 8. If the paper asks for C

Write the function or the complete program the question asks for. If it only asks for the algorithm, avoid losing time on input menus. Write array sizes and initialization first. For a complete program, add headers, `main`, input/return-value checks and cleanup.

### Banker's safety core (also adaptable to detection)

Assume `N` and `M` are positive fixed constants: processes and resource types. Pass `Need` to check safety, or `Request` for the lecture's all-unfinished detection scan. Return the number of processes that could finish; `seq[0..count-1]` contains their order.

```c
int finish_order(const int avail[M], const int alloc[N][M],
                 const int demand[N][M], int seq[N]) {
    int work[M], done[N] = {0}, count = 0;
    for (int j = 0; j < M; ++j) work[j] = avail[j];
    for (;;) {
        int before = count;
        for (int i = 0; i < N; ++i) {
            if (done[i]) continue;
            int j = 0;
            while (j < M && demand[i][j] <= work[j]) ++j;
            if (j != M) continue;
            for (int k = 0; k < M; ++k) work[k] += alloc[i][k];
            done[i] = 1;
            seq[count++] = i;
        }
        if (count == N || count == before) return count;
    }
}
```

For request handling, write two validation passes before mutating any array, then apply the three updates from §2. A safety return less than `N` means undo all three. Don't reuse partially mutated `Work` across requests.

### FIFO / LRU in C

`F` is a positive fixed frame count. Page numbers are nonnegative here, so `-1` is an empty slot. If asked for trace output too, print the frame array after each reference and mark `hit == -1` as a fault.

```c
int count_faults(const int ref[], int len, int use_lru) {
    int frame[F], last[F] = {0}, hand = 0, faults = 0;
    for (int j = 0; j < F; ++j) frame[j] = -1;
    for (int t = 0; t < len; ++t) {
        int hit = -1, empty = -1;
        for (int j = 0; j < F; ++j) {
            if (frame[j] == ref[t]) hit = j;
            if (frame[j] == -1 && empty == -1) empty = j;
        }
        int slot = hit;
        if (slot == -1) {
            ++faults;
            if (!use_lru) {
                slot = hand;
                hand = (hand + 1) % F;
            } else if (empty != -1) {
                slot = empty;
            } else {
                slot = 0;
                for (int j = 1; j < F; ++j)
                    if (last[j] < last[slot]) slot = j;
            }
            frame[slot] = ref[t];
        }
        last[slot] = t;
    }
    return faults;
}
```

To turn the LRU variant into OPT, scan forward from `t+1` for each resident page when full. Use `len` as “not referenced again”; evict the page with the greatest next index.

### Shared memory, semaphores and process code

- If using **processes** instead of threads, allocate the struct in `mmap(..., MAP_SHARED | MAP_ANONYMOUS, ...)` before `fork`. Check `MAP_FAILED`. Separate globals after `fork` don't serve as shared state.
- For bounded buffer, put `sem_t empty, full, mutex` in that struct. Initialize with `sem_init(&sh->empty, 1, N)`, `sem_init(&sh->full, 1, 0)`, `sem_init(&sh->mutex, 1, 1)`. The middle `1` means shared between processes. Use the wait/post order in §1; handle interrupted waits. Parent waits for all children before destroying semaphores and unmapping.
- To lock a process-shared counter with pthreads: shared `pthread_mutex_t`; `pthread_mutexattr_init`, `pthread_mutexattr_setpshared(..., PTHREAD_PROCESS_SHARED)`, `pthread_mutex_init`; lock around the full increment. Reap children, destroy mutex, unmap. [Complete example](../lab10/LAB-10/mutex_processes.c).
- For low-level file and IPC code, the [lab question bank](../OS_LAB_EXAM_QUESTIONS.md) has exact-count I/O, two-pipe descriptor ownership, and directory-listing exercises. Use them as code-writing practice; the lecture material above is the scope of this guide.

## Last-page memory sheet

- **Peterson:** set own flag → favor other → wait on `other interested AND other favored` → clear flag.
- **Bakery:** choosing → max+1 → wait on `(ticket,index)` → ticket=0.
- **Semaphore:** capacity wait before mutex wait. For philosophers, release global state mutex before sleeping on private semaphore.
- **Deadlock:** four conditions; graph arrows `P→R` request, `R→P` allocation. Detection `Request`; safety `Need`; release `Allocation` in both.
- **Paging:** offset unchanged, `PA=frame×page_size+offset`; segment checks bounds first. TLB miss ≠ page fault.
- **Replacement:** FIFO oldest load; LRU oldest use; OPT farthest future. Count compulsory fills as faults.
- **Filesystem:** names point to inodes; FDs point to open descriptions. `lstat` sees the link; `stat` sees the target; `readlink` needs manual NUL for C strings.
