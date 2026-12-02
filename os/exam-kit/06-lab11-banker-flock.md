# Lab 11 — Banker's algorithm and `flock` philosophers

**Sources:** [Lab 11 handout](../lab11/Operating%20Systems%20Lab%2011.pdf), [`bankers_request.c`](../lab11/bankers_request.c), [`philosophers.c`](../lab11/philosophers.c), and the two question images ([Q1](../lab11/Qestion1.png), [Q2](../lab11/Question2.png)). The programs in [`code/`](code/) are the exam-ready versions: [`bankers_request.c`](code/bankers_request.c).

**What this lab is really testing:** two different ways to stop a bad interleaving. Banker **avoids** deadlock by refusing requests that leave no safe completion order. The philosophers exercise **prevents** deadlock by imposing a global order on lock acquisition. You must be able to run both traces exactly and explain why a request that fits in `Available` can still be refused.

## Concept map

```text
Banker (avoidance)                      Philosophers (prevention)
--------------------                    ------------------------
request <= Need?  no -> ERROR           each fork = /tmp/forkN.lock
request <= Available? no -> WAIT        flock(fd, LOCK_EX) = hold fork
tentative grant                         bad: left then right  -> cycle
is_safe()?                              fix: lower number first -> no cycle
  yes -> GRANTED (keep state)           parent watchdog: 8 s, then SIGKILL
  no  -> DENIED (roll back)
```

| Idea | What to remember |
|---|---|
| `Need` | `Max - Allocation`; the most a process can still ask for. |
| Safe state | At least one order exists in which every process can finish with its remaining `Need`. |
| `Work` | A local copy of `Available` used only for the safety simulation. |
| ERROR | The request exceeds the process's remaining maximum claim; never grant. |
| WAIT | The request is valid but does not fit in current `Available`; retry later. |
| DENIED | The request fits, but granting it would leave an unsafe state; roll back and wait. |
| `flock` | Advisory whole-file lock; `LOCK_EX` blocks, `LOCK_UN` releases. |
| Lock file | The **name** persists; the **lock** disappears when the last fd is closed or the holder dies. |
| Circular wait | The bad philosophers hold left and wait right; the ring closes. |
| Global order | Acquiring forks in increasing numeric order makes a cycle impossible. |
| Watchdog | Parent polls `waitpid(..., WNOHANG)` for 8 s, then kills and reaps survivors. |

## Question map

| Questions | Topic |
|---|---|
| Q1–Q3 | Full request algorithm, exact four-request trace, initial safety |
| Q4–Q6 | Deep trace of the grant, WAIT/DENIED/ERROR distinction, rollback |
| Q7–Q9 | `is_safe`, sequence order, safe vs unsafe vs deadlocked, fairness |
| Q10–Q12 | Bad philosophers, barrier, fixed ordering proof |
| Q13–Q15 | `flock` semantics, lock-file lifecycle, fork traps |
| Q16–Q18 | Watchdog, testing, debugging |
| Q19–Q20 | Comparisons, code traps, rapid fire |

## Q1. Write `request_resources()` from memory. What is the exact check order?

```c
bool request_resources(int p, int req[])
{
    /* 0. Validate the caller and the request shape. */
    if (p < 0 || p >= P || req == NULL) {
        printf(" ERROR: invalid process or request\n");
        return false;
    }
    for (int j = 0; j < R; ++j) {
        if (req[j] < 0) {
            printf(" ERROR: resource requests must be nonnegative\n");
            return false;
        }
    }

    /* 1. Never exceed the process's declared maximum. */
    for (int j = 0; j < R; ++j) {
        if (req[j] > need[p][j]) {
            printf(" ERROR: P%d asked for more than its maximum claim\n", p);
            return false;
        }
    }

    /* 2. Enough free resources right now? */
    for (int j = 0; j < R; ++j) {
        if (req[j] > available[j]) {
            printf(" WAIT: not enough resources available now\n");
            return false;
        }
    }

    /* 3. Tentatively grant. */
    for (int j = 0; j < R; ++j) {
        available[j]    -= req[j];
        allocation[p][j] += req[j];
        need[p][j]      -= req[j];
    }

    /* 4. Keep the grant only if the new state is safe. */
    int seq[P];
    if (is_safe(seq)) {
        printf(" GRANTED: new state is safe, sequence");
        for (int i = 0; i < P; ++i) printf(" P%d", seq[i]);
        printf("\n");
        return true;
    }

    /* 5. Roll back every field changed in step 3. */
    for (int j = 0; j < R; ++j) {
        available[j]    += req[j];
        allocation[p][j] -= req[j];
        need[p][j]      += req[j];
    }
    printf(" DENIED: granting would leave the system unsafe, P%d must wait\n", p);
    return false;
}
```

**Why the order matters.** The three failure messages mean different things:

| Check | Failure | Meaning | Can retry? |
|---|---|---|---|
| `req > need[p]` | `ERROR` | The process violated its declared maximum claim. | No; the request is invalid. |
| `req > available` | `WAIT` | Valid request, not enough free resources now. | Yes, after releases. |
| `is_safe` false | `DENIED` | Granting would leave no guaranteed completion order. | Yes, later or with a smaller request. |

If you check `Available` before `Need`, a request that exceeds `Need` but happens to fit in `Available` gets `WAIT` (or worse, a tentative grant with a negative `Need`). That corrupts the model. The handout explicitly puts `Need` first.

**Why a negative request is an error.** A negative request would **increase** `Available` and `Need` and decrease `Allocation`; it is a disguised release. The lab's full algorithm rejects it. (A real system would have a separate `release_resources()` call.)

**Why `req == NULL` is checked before dereferencing.** `req[j]` would crash otherwise. It is not a Banker concept, just defensive C.

## Q2. Run the four Lab 11 requests. Give the exact output and the state after each.

**Initial data.** `P = 5`, `R = 3`, resource types A, B, C.

```c
available          = {3, 3, 2};
max[P][R]          = {{7,5,3}, {3,2,2}, {9,0,2}, {2,2,2}, {4,3,3}};
allocation[P][R]   = {{0,1,0}, {2,0,0}, {3,0,2}, {2,1,1}, {0,0,2}};
```

**Initial `Need = Max - Allocation`:**

| Process | A | B | C |
|---|---:|---:|---:|
| P0 | 7 | 4 | 3 |
| P1 | 1 | 2 | 2 |
| P2 | 6 | 0 | 0 |
| P3 | 0 | 1 | 1 |
| P4 | 4 | 3 | 1 |

**Total instances.** A = 0+2+3+2+0 + 3 = 10; B = 1+0+0+1+0 + 3 = 5; C = 0+0+2+1+2 + 2 = 7. This invariant (`sum Allocation + Available = total`) must hold after every grant and rollback. Use it to catch arithmetic errors.

**Exact program output:**

```text
Request 1: P1 asks (1,0,2)
 GRANTED: new state is safe, sequence P1 P3 P4 P0 P2
Request 2: P4 asks (3,3,0)
 WAIT: not enough resources available now
Request 3: P0 asks (0,2,0)
 DENIED: granting would leave the system unsafe, P0 must wait
Request 4: P3 asks (1,0,0)
 ERROR: P3 asked for more than its maximum claim
Final Available: 2 3 0
```

**State transitions:**

| Step | Request | Decision | Available after | Allocation change | Need change |
|---|---|---|---|---|---|
| 0 | — | — | 3 3 2 | initial | initial |
| 1 | P1 (1,0,2) | GRANTED | 2 3 0 | P1: 2 0 0 → 3 0 2 | P1: 1 2 2 → 0 2 0 |
| 2 | P4 (3,3,0) | WAIT | 2 3 0 | none | none |
| 3 | P0 (0,2,0) | DENIED | 2 3 0 | none (rolled back) | none (rolled back) |
| 4 | P3 (1,0,0) | ERROR | 2 3 0 | none | none |

Only request 1 changes the state. Requests 2–4 are rejected before or after a tentative change that is undone. The final `Available` is `(2,3,0)` because P1's grant consumed one A and two C.

**Why request 1 is safe.** The deep trace is in Q4. The program prints the first safe sequence its scan finds, **P1 P3 P4 P0 P2**.

**Why request 4 is an ERROR, not a WAIT.** P3's `Need` is `(0,1,1)`. It asks for one A; `1 > 0`. This is an invalid claim, even though `Available[0] = 2` would fit. Checking `Available` first would hide the bug.

## Q3. Is the initial state safe? Find a safe sequence and show why one pass is not enough.

**Safety simulation.** `Work = Available = (3,3,2)`. Scan P0..P4 repeatedly; finish any process whose `Need <= Work`, then add its `Allocation` to `Work`.

**First pass:**

```text
Work = 3 3 2
P0: Need 7 4 3 -> A 7 > 3, no
P1: Need 1 2 2 -> fits
    Work += Alloc P1 (2,0,0) -> 5 3 2
P2: Need 6 0 0 -> A 6 > 5, no
P3: Need 0 1 1 -> fits
    Work += Alloc P3 (2,1,1) -> 7 4 3
P4: Need 4 3 1 -> fits
    Work += Alloc P4 (0,0,2) -> 7 4 5
```

**Second pass:**

```text
P0: Need 7 4 3 -> fits
    Work += Alloc P0 (0,1,0) -> 7 5 5
P2: Need 6 0 0 -> fits
    Work += Alloc P2 (3,0,2) -> 10 5 7
```

All five finished. One valid sequence is **P1, P3, P4, P0, P2**, exactly what the program prints.

**Why a single pass is wrong.** P0 is scanned before P1. At that moment `Work` is `(3,3,2)` and P0 needs `(7,4,3)`, so a one-pass algorithm would mark P0 unfinishable. Only after P1, P3, and P4 finish does `Work` grow enough for P0. The outer `while` re-scans until no progress is possible. This is the most common implementation bug in the safety algorithm.

**Is the safe sequence unique?** No. After P1 and P3 finish, `Work = (7,4,3)`, so P0 also fits before P4. `P1, P3, P0, P4, P2` is another valid sequence. Any order that satisfies the fit rule is correct; the printed one depends on the scan order. Do not mark a different valid order wrong.

**Does a safe sequence have to be the actual execution order?** No. It is a **certificate** that the state can avoid deadlock under the worst-case assumption that every process eventually requests its entire remaining `Need`. The real processes may request less or finish earlier.

**Initial total check.** If you add `Allocation` rows and `Available`, you get `(10,5,7)`, the total instances stated in the handout. A grant moves units between `Available` and one `Allocation` row; it never changes the total.

## Q4. Trace request 1 (`P1` asks `(1,0,2)`) in full. Why is it granted?

**Step 1: validate.**

- P1 `Need = (1,2,2)`. Request `(1,0,2)` is componentwise `<=`, so it is within the claim.
- `Available = (3,3,2)`. Request `(1,0,2)` is `<=`, so it fits now.

**Step 2: tentative grant.**

```text
Available        = 3 3 2 - 1 0 2 = 2 3 0
Allocation[P1]   = 2 0 0 + 1 0 2 = 3 0 2
Need[P1]         = 1 2 2 - 1 0 2 = 0 2 0
```

**Step 3: safety with `Work = (2,3,0)`.**

```text
Pass 1
P0: Need 7 4 3 -> no
P1: Need 0 2 0 -> fits
    Work += Alloc P1 (3,0,2) -> 5 3 2
P2: Need 6 0 0 -> A 6 > 5, no
P3: Need 0 1 1 -> fits
    Work += Alloc P3 (2,1,1) -> 7 4 3
P4: Need 4 3 1 -> fits
    Work += Alloc P4 (0,0,2) -> 7 4 5

Pass 2
P0: Need 7 4 3 -> fits
    Work += Alloc P0 (0,1,0) -> 7 5 5
P2: Need 6 0 0 -> fits
    Work += Alloc P2 (3,0,2) -> 10 5 7
```

All five finish, so the state is safe. The sequence is **P1, P3, P4, P0, P2**. The grant is kept.

**Why P1 can finish even though it just received resources.** Its remaining `Need` is only `(0,2,0)`, and `Work` has three B units. It finishes its work, returns `(3,0,2)`, and that is what allows P3 and P4 to proceed.

**A subtle point.** The safety algorithm “finishes” P1 immediately in the simulation. That does **not** mean P1 has finished in reality. It means “assuming P1 eventually asks for its remaining Need `(0,2,0)`, the system can supply it, and P1 can then release everything.” The simulation is a what-if, not a schedule.

**What if the request were larger?** A request of `(1,1,2)` would leave P1 `Need = (0,1,0)`; `Work` would be `(2,2,0)`; P1 fits, returns `(3,1,2)` → `(5,3,2)`, and the rest likely still finish. A request of `(1,2,2)` completes P1's claim; `Work = (2,1,0)`, P1 needs `(0,0,0)`, returns `(3,2,2)` → `(5,3,2)`, then P3, P4, P0, P2 still fit. Both are safe. The interesting failures are requests that take a resource needed by a process that must finish first.

## Q5. Explain request 2 (WAIT), request 3 (DENIED) and request 4 (ERROR) using the state after request 1.

**State after request 1:**

```text
Available = (2,3,0)
Allocation:
  P0 0 1 0   Need 7 4 3
  P1 3 0 2   Need 0 2 0
  P2 3 0 2   Need 6 0 0
  P3 2 1 1   Need 0 1 1
  P4 0 0 2   Need 4 3 1
```

**Request 2: P4 asks `(3,3,0)` → WAIT.**

- `Need[P4] = (4,3,1)`, so `(3,3,0) <= Need`: valid.
- `Available = (2,3,0)`. For A, `3 > 2`: not enough free now.
- Print WAIT and return **before** changing any state.

WAIT is temporary. If P1, P2, P3 or P0 finish and release A, P4 can retry. A WAIT is not a claim that the request is unsafe; it simply cannot be satisfied at this instant.

**Request 3: P0 asks `(0,2,0)` → DENIED.**

- `Need[P0] = (7,4,3)`: valid.
- `Available = (2,3,0)`: B has 3, request 2, so it fits. Tentatively grant:

```text
Available      = (2,1,0)
Allocation[P0] = (0,3,0)
Need[P0]       = (7,2,3)
```

Safety with `Work = (2,1,0)`:

```text
P0: Need 7 4 3 -> A 7 > 2, no
P1: Need 0 2 0 -> B 2 > 1, no
P2: Need 6 0 0 -> A 6 > 2, no
P3: Need 0 1 1 -> C 1 > 0, no
P4: Need 4 3 1 -> A 4 > 2, no
```

No process can finish. The state is **unsafe**, so the tentative grant is rolled back:

```text
Available      = (2,3,0)
Allocation[P0] = (0,1,0)
Need[P0]       = (7,4,3)
```

Print DENIED. Note that P0's request **fit in Available**; it was refused because of the future, not the present. This is the central Banker idea.

**Request 4: P3 asks `(1,0,0)` → ERROR.**

- `Need[P3] = (0,1,1)`. `1 > 0` for A, so the request exceeds P3's remaining maximum claim.
- Print ERROR and return. Do not check `Available`; do not tentatively grant. Even though A has 2 free, granting would exceed P3's declared max, which is outside the model.

**One-line distinction.**

```text
WAIT   = valid, but not free now.
DENIED = valid and free now, but the resulting state is unsafe.
ERROR  = invalid; the request itself violates the process's contract.
```

**A useful what-if.** After request 1, P4 asks `(2,3,0)` instead of `(3,3,0)`. It fits exactly (`Available` becomes `(0,0,0)`), but no process can finish from `(0,0,0)`, so the answer is DENIED, not WAIT. Same process, same first impression, different reason. This is an excellent exam question because it forces you to separate availability from safety.

## Q6. What exactly is rolled back on DENIED, and what would happen without rollback?

**What changes on a tentative grant:**

```text
available[j]     -= req[j];
allocation[p][j] += req[j];
need[p][j]       -= req[j];
```

**What must be undone, in the reverse direction:**

```text
available[j]     += req[j];
allocation[p][j] -= req[j];
need[p][j]       += req[j];
```

All three arrays must be restored. Restoring only `Available` leaves the process with resources it never received and a reduced `Need`. Restoring only `Allocation` leaves `Available` short and `Need` wrong. The next request would then operate on a corrupted state, and the final `Available` would be wrong.

**Why the operations are exact inverses.** Addition and subtraction of the same nonnegative integer return the original value (no overflow at lab sizes). The order within each process does not matter because each resource type is independent.

**Alternative: check safety on copies.** A cleaner design computes tentative copies and only commits if safe:

```c
int trial_avail[R], trial_alloc[P][R], trial_need[P][R];
/* copy, modify trial, run is_safe on trial; commit on success */
```

The lab mutates the real arrays and rolls back. Both are correct; the copy version cannot leave a half-updated state if an error path returns early. For an exam, state which one you use and why.

**Why `is_safe` itself must not mutate `available`.** If `is_safe` used the real `available` and added allocations to it during the simulation, a failed check would leave the system with invented resources. The lab correctly uses a local `work` copy. This is the same “what-if must not commit” principle as rollback.

**State after the DENIED request 3.** It must be byte-for-byte the state after request 1. The final `Available = (2,3,0)` in the output proves the rollback at least for `Available`; a full trace of `Allocation`/`Need` proves the rest.

## Q7. Write `is_safe()` and prove it terminates with the right answer.

```c
bool is_safe(int seq[])
{
    int work[R];
    bool finish[P] = {false};

    for (int j = 0; j < R; ++j)
        work[j] = available[j];

    int count = 0;
    while (count < P) {
        bool found = false;
        for (int i = 0; i < P; ++i) {
            if (finish[i]) continue;

            int j;
            for (j = 0; j < R; ++j)
                if (need[i][j] > work[j]) break;

            if (j == R) {                 /* every resource fits */
                for (int k = 0; k < R; ++k)
                    work[k] += allocation[i][k];
                finish[i] = true;
                seq[count++] = i;
                found = true;
            }
        }
        if (!found) return false;         /* no remaining process fits */
    }
    return true;
}
```

**Termination.** Each successful inner iteration marks one process finished and increments `count`. `count` is bounded by `P`, so the outer loop runs at most `P` times. If a full pass makes no progress, the function returns false. There is no infinite loop.

**Correctness sketch.** If the function returns true, the order in `seq` is a valid completion order: when process `seq[k]` was chosen, its `Need` fit in the then-current `work`; it finishes, and its `Allocation` is returned. By induction, every process can finish. Conversely, if a safe order exists, the greedy scan will eventually find some process that fits (the first process in that order), finish it, and repeat; the algorithm cannot get stuck before all are finished. The greedy choice is safe because finishing a process only increases `work` and never hurts another process.

**Why `finish` is separate from `work`.** A process can fit but be finished already; `finish` prevents double-counting its allocation. A process that does not fit remains a candidate for a later pass.

**Why `seq` must have room for `P`.** On success it is filled completely. On failure its contents are unspecified; do not print it.

**Complexity.** At most `P` passes, each scanning `P` processes and `R` resources: `O(P^2 R)`. For 5×3 it is trivial. The lab's `P` and `R` are compile-time constants, so the arrays are fixed size.

**A common wrong version.** Using `if (need[i][j] <= work[j])` per resource and finishing a process as soon as one resource fits. Every resource must fit; the `break`/`j == R` pattern checks all of them.

## Q8. What does “unsafe” mean, and how is it different from “deadlocked” and “starvation”?

**Unsafe.** No completion order exists under the assumption that every process may request its full remaining `Need`. The system cannot **guarantee** avoiding deadlock for every possible future request. It may still make progress if processes request less.

**Deadlocked.** Processes are already blocked in a cycle (or blocked by a cycle member) and none can proceed. Deadlock is a subset of unsafe: every deadlocked state is unsafe, but an unsafe state need not be deadlocked yet.

**Starvation.** A process is runnable in principle but is repeatedly overtaken or denied. Banker can starve a process: a stream of smaller requests from others can keep the state safe while the large request is always DENIED. Safety is about the system, not fairness.

**Example.** The state after request 1 with P4 asking `(2,3,0)` is unsafe (no process fits from `(0,0,0)`), but no process is necessarily blocked in a cycle at that instant. If P4's request is refused and someone later releases resources, the system can continue. If P4 were granted, a future sequence of requests could deadlock.

**The Banker guarantee.** If every process declares its maximum in advance, never requests more than its `Need`, and the algorithm is followed, the system never enters an unsafe state. Therefore it never deadlocks. This is conditional: a process that lies about its max, or an allocation made outside the algorithm, voids the guarantee.

**Why “safe” is conservative.** Banker assumes the worst: each process may ask for all remaining `Need` at once. A real process may ask for one unit at a time, so an unsafe state can still run to completion. Banker trades some concurrency for a proof.

**Deadlock vs starvation in philosophers.** The bad `flock` version deadlocks (cycle). The fixed version is deadlock-free by ordering, but a philosopher could in principle be repeatedly unlucky and starve; `flock` does not guarantee FIFO wakeup. The lab has three meals and short runs, so all finish. Mention this if asked for a fairness proof.

## Q9. What if the four requests are issued in a different order, or a request is retried?

**Banker is stateful.** Each granted request changes `Available`, `Allocation`, and `Need`; each denied request is rolled back. The result therefore depends on the order. The lab fixes the order `P1, P4, P0, P3` to produce the documented output.

**Retry semantics.**

- A `WAIT` request can be retried unchanged after other processes release resources. If `Available` grows, it may be granted.
- A `DENIED` request can be retried later; the state may have changed. It may still be denied if the state remains unsafe. A smaller request may be granted.
- An `ERROR` request cannot become valid by waiting. The process's `Need` only decreases when it receives resources; its `Max` is fixed. Asking for more than `Need` is a permanent contract violation.

**What if request 4 came first?** P3 asks `(1,0,0)` with initial `Need (0,1,1)`. It is still an ERROR: `1 > 0`. The order does not help because the request exceeds the claim regardless of `Available`.

**What if request 2 came first?** P4 asks `(3,3,0)` with initial `Available (3,3,2)`. It fits; tentative `Available (0,0,2)`, P4 `Allocation (3,3,2)`, `Need (1,0,1)`. Safety from `(0,0,2)`: P0 no, P1 needs `(1,2,2)` A 1 > 0, P2 A 6 > 0, P3 needs `(0,1,1)` B 1 > 0, P4 needs `(1,0,1)` A 1 > 0. No process fits → DENIED. So P4's large request is refused at the start too. This is a good alternate trace.

**What if request 3 came first?** P0 asks `(0,2,0)` from initial `(3,3,2)`. The request fits `Need (7,4,3)` and `Available`. Tentative state: `Available (3,1,2)`, P0 `Allocation (0,3,0)`, `Need (7,2,3)`.

Safety with `Work = (3,1,2)`:

| Pass | Process | Need | Fits? | Work after |
|---|---|---|---|---|
| 1 | P0 | (7,2,3) | no, A 7 > 3 | (3,1,2) |
| 1 | P1 | (1,2,2) | no, B 2 > 1 | (3,1,2) |
| 1 | P2 | (6,0,0) | no, A 6 > 3 | (3,1,2) |
| 1 | P3 | (0,1,1) | yes | (5,2,3) |
| 1 | P4 | (4,3,1) | no, B 3 > 2 | (5,2,3) |
| 2 | P0 | (7,2,3) | no, A 7 > 5 | (5,2,3) |
| 2 | P1 | (1,2,2) | yes | (7,2,3) |
| 2 | P2 | (6,0,0) | yes | (10,2,5) |
| 2 | P4 | (4,3,1) | no, B 3 > 2 | (10,2,5) |
| 3 | P0 | (7,2,3) | yes | (10,5,5) |
| 3 | P4 | (4,3,1) | yes | (10,5,7) |

All five finish, so the request is **safe from the initial state**. One valid order with a continue-scanning implementation is **P3 P1 P2 P0 P4**; if the code restarts its scan at P0 after each finish, it finds **P3 P1 P0 P2 P4**. Both are valid; do not claim the program prints one exact order unless you run it.

**Order dependence.** After P1's grant, the same P0 request is **DENIED**: with `Available (2,3,0)`, the tentative state `(2,1,0)` lets no process finish. A request's verdict therefore depends on what was granted before it. Banker is stateful; there is no “safe request” independent of history.

**Starvation.** A repeated WAIT/DENIED stream can starve a large requester; Banker has no queue. A fair scheduler or aging is needed outside the algorithm.

**What if a process releases resources?** Not in the lab. A release would do `Available += rel; Allocation -= rel;` and `Need` stays `Max - Allocation` (so it increases). Then safety may improve. Do not subtract `Need` on release; that would be wrong.

## Q10. Explain the deadlock version of the philosophers program. Why is the deadlock deterministic?

**Bad lock order.** In `philosopher(id, 0)`:

```c
int left  = id;
int right = (id + 1) % N;
int first = left, second = right;   /* fixed == 0: no swap */
```

Each child opens and locks `first` (left), prints `P%d picked fork %d`, and only then tries `second` (right).

**Ring of holds and waits:**

```text
P0 holds fork 0, wants fork 1 (held by P1)
P1 holds fork 1, wants fork 2 (held by P2)
P2 holds fork 2, wants fork 3 (held by P3)
P3 holds fork 3, wants fork 4 (held by P4)
P4 holds fork 4, wants fork 0 (held by P0)
```

Every philosopher holds one fork and waits for the next; the last wait closes the cycle. No one can reach the unlock calls, so no one eats.

**Why the barrier makes it deterministic.** Without a barrier, the bad version often deadlocks, but not always: one philosopher might grab both forks and finish a meal before another picks up its left fork. The checked-in code forces the bad interleaving:

1. After locking the first fork on meal 1, each child writes one byte to `ready_pipe`.
2. The parent reads until it has 5 bytes, so it knows **all five** hold their left fork.
3. The parent writes 5 bytes to `start_pipe`.
4. Each child reads one byte and proceeds to request its right fork.

Now all five are guaranteed to hold one fork before any tries the second. The cycle is certain, not probabilistic. The barrier is used **only** in the bad mode; the fixed mode does not need it.

**Exact output shape:**

```text
P0 picked fork 0
P1 picked fork 1
P2 picked fork 2
P3 picked fork 3
P4 picked fork 4
Watchdog: 0 of 5 philosophers finished -> DEADLOCK
```

The order of the first five lines can vary. No `EATING` line appears because no one ever gets the second fork.

**Four Coffman conditions in this program:**

| Condition | Where |
|---|---|
| Mutual exclusion | `flock(LOCK_EX)` on each fork file; one holder. |
| Hold and wait | Holds left fork while blocking on right. |
| No preemption | A lock is released only by `LOCK_UN`, `close`, or process exit; no one can take it. |
| Circular wait | P0→P1→P2→P3→P4→P0. |

All four hold, so deadlock is possible; the barrier makes it certain.

**What if the sleeps are removed?** The window shrinks and the demo may not deadlock every run. The assignment says not to remove them; they model thinking/eating and widen the window. Removing them does not make the bad order correct; it only hides the bug.

## Q11. Explain the fixed version: lower-numbered fork first. Prove it cannot deadlock.

**The swap.**

```c
int left  = id;
int right = (id + 1) % N;
int first = left, second = right;
if (fixed && first > second) {
    int temp = first;
    first = second;
    second = temp;
}
```

**Acquisition order for five philosophers:**

| Philosopher | Left | Right | Fixed order |
|---|---:|---:|---|
| P0 | 0 | 1 | 0, then 1 |
| P1 | 1 | 2 | 1, then 2 |
| P2 | 2 | 3 | 2, then 3 |
| P3 | 3 | 4 | 3, then 4 |
| P4 | 4 | 0 | **0, then 4** |

P4 is the interesting case: its “left” is 4 and its “right” is 0, so the swap makes it take 0 first. Every philosopher now acquires forks in **strictly increasing numeric order**.

**Proof of no circular wait.** Suppose there is a cycle of philosophers each waiting for a fork held by the next. In a cycle, each holder `H` holds a fork with a lower number than the fork it is waiting for (because it acquired lower first and is now waiting for higher). Following the cycle, the held/wanted fork numbers would have to strictly increase all the way around and return to the start, which is impossible. Equivalently: all wait-for edges point from a lower-numbered fork to a higher-numbered fork; a directed cycle cannot be strictly increasing. Therefore no circular wait, so no deadlock (the other three conditions may hold, but circular wait is broken).

**Does it still allow two philosophers to eat?** Yes. The ordering does not serialize everyone; it only constrains acquisition order. For example, P0 can hold 0 and 1 while P2 holds 2 and 3; both eat. The maximum is still `floor(5/2) = 2` because there are five forks and each eater needs two.

**Does it prevent starvation?** Not strictly. `flock` does not guarantee FIFO wakeup; a philosopher can be repeatedly unlucky. The lab has three meals and short runs, and the fixed version finishes. For a fairness proof you need a queue/ticket or a fair lock. Say this if the question asks for bounded waiting.

**Why not just one global lock?** A single global lock around “pick up both forks” also prevents deadlock, but only one philosopher can eat at a time, reducing concurrency from two to one. The ordering solution keeps two eaters. This is a good comparison answer.

**What if a philosopher dies while holding a fork?** `flock` locks are released by the kernel when the process exits or is killed, so the remaining philosophers can continue. The lock **file** remains, but the lock does not. This is a major robustness advantage over a lock bit stored in a file or a semaphore that is not reset.

## Q12. Give the exact fixed-version trace and explain the output.

**One possible run (order varies):**

```text
P0 picked fork 0
P1 picked fork 1
P2 picked fork 2
P3 picked fork 3
P3 picked fork 4 -> EATING meal 1
P2 picked fork 3 -> EATING meal 1
P1 picked fork 2 -> EATING meal 1
...
P0 picked fork 1 -> EATING meal 3
P4 picked fork 4 -> EATING meal 3
All 5 philosophers ate 3 meals. No deadlock.
```

**How to read it.** A line `P3 picked fork 3` means P3 acquired its first (lower) fork. A line `P3 picked fork 4 -> EATING meal 1` means it acquired its second fork and is eating. It releases both after the meal, then thinks for 100 ms and repeats. Three meals per child, five children, so there are exactly **15** `EATING` lines and exactly **5** `EATING meal 3` lines.

**Why the order varies.** `flock` wakeup order and process scheduling are not deterministic. P3 may eat first; P0 may eat later. The important invariants are:

- every child eventually prints three `EATING` lines;
- no child prints an `EATING` line without holding both forks;
- at most two children are eating at once (with five forks);
- the program exits 0 with the final “All 5...” line.

**Counting check:**

```bash
./philosophers fix | tee /tmp/phil.out
grep -c 'EATING meal 3' /tmp/phil.out      # 5
grep -c 'EATING meal' /tmp/phil.out        # 15
```

**Why the watchdog does not fire.** The fixed run takes roughly 1.5–3 seconds plus lock waits, well under 8 seconds. If it fires in fixed mode, something is wrong: a lock was not released, a child crashed, or a stale lock is held by another process (for example, a previous bad run that was not killed). Check with `ps` and `/proc/locks`.

**The final message is printed by the parent, not a child.** `finished` counts reaped children with exit status 0; when it reaches 5, the loop breaks and prints the success line after the loop.

## Q13. Explain `flock`, the lock-file lifecycle, and the fork/open trap.

**Calls.**

```c
int fd = open("/tmp/fork0.lock", O_RDWR | O_CREAT, 0644);
if (fd == -1) perror("open");
if (flock(fd, LOCK_EX) == -1) perror("flock");   /* blocks until acquired */
/* critical section: the fork is "held" */
if (flock(fd, LOCK_UN) == -1) perror("flock");
close(fd);
```

`flock` is a **whole-file advisory lock**. `LOCK_EX` is exclusive; `LOCK_SH` is shared; `LOCK_UN` releases; `LOCK_NB` makes the call nonblocking and returns `EWOULDBLOCK` if the lock is held. The lock is associated with the **open file description**, not with the pathname or the process as a whole. `close` releases the lock when the last descriptor referring to that description is closed. Process exit (including `SIGKILL`) closes all descriptors, so the kernel releases the lock.

**Why the lock file can stay behind.** The file is just a rendezvous name. After every process exits, the file exists but no lock is held. The next run opens the same inode and locks it successfully. Do **not** delete the lock files while a run is active: a new `open` would create a **new inode**, and two processes could lock two different inodes with the same path, defeating mutual exclusion. Delete stale files only when no philosopher is running:

```bash
rm -f /tmp/fork0.lock /tmp/fork1.lock /tmp/fork2.lock /tmp/fork3.lock /tmp/fork4.lock
```

**The fork/open trap.** If the parent opens all five lock files **before** `fork`, every child inherits the same open file descriptions. `flock` locks belong to the description, so the children share the lock rather than excluding each other; two children can both “hold” fork 0. The checked-in code correctly opens the lock files **inside each child after fork**, so each child has its own description and the locks conflict as intended. This is a favorite viva question.

**Advisory, not mandatory.** `flock` does not stop a process that never calls `flock` from reading or writing the lock file. All cooperating philosophers must use the protocol. It also does not lock the actual data file; the fork is represented only by the lock file.

**`flock` vs `fcntl` locks.**

| Property | `flock` | `fcntl` (`F_SETLK`) |
|---|---|---|
| Granularity | Whole file | Byte range |
| Association | Open file description | Process (and inode) |
| Inherited across `fork` | Yes, via the shared description | No; child does not inherit |
| Released by closing any fd? | Only when all fds for the description close | Closing **any** fd for the file releases the process's locks |
| Standard | BSD, available on Linux | POSIX |
| Lab use | Lock files for forks | Not used |

**If `flock` returns `EINTR`.** A signal interrupted the wait. Retry:

```c
static void lock_fork(int fd, int op) {
    while (flock(fd, op) == -1) {
        if (errno != EINTR) { perror("flock"); exit(1); }
    }
}
```

The checked-in `lock_fork` does exactly this for both `LOCK_EX` and `LOCK_UN`.

**If the file cannot be opened.** `perror("open first fork")` and exit; the parent sees a nonzero child status and stops the others. A permission problem or a missing `/tmp` is a setup error, not a deadlock.

## Q14. Explain the watchdog and the parent's bookkeeping.

```c
int finished = 0, ready = 0;

for (int tick = 0; tick <= 80; tick++) {
    /* barrier handling (bad mode only) ... */

    int status;
    pid_t child;
    while ((child = waitpid(-1, &status, WNOHANG)) > 0) {
        for (int i = 0; i < N; i++)
            if (pid[i] == child) pid[i] = 0;
        if (!WIFEXITED(status) || WEXITSTATUS(status) != 0) {
            fprintf(stderr, "A philosopher failed; stopping remaining children.\n");
            stop_children(pid);
            return EXIT_FAILURE;
        }
        finished++;
    }
    if (finished == N) break;
    if (tick < 80) usleep(100000);
}

if (finished < N) {
    printf("Watchdog: %d of %d philosophers finished -> DEADLOCK\n", finished, N);
    stop_children(pid);
    ...
    return EXIT_FAILURE;
}
printf("All %d philosophers ate 3 meals. No deadlock.\n", N);
```

**Timing.** The loop runs `tick = 0..80`, sleeping 100 ms after each tick except the last: 80 × 100 ms = 8 s, plus the final check at the deadline. A child that finishes just before 8 s is still reaped on the last iteration.

**`waitpid(-1, &status, WNOHANG)`.** `-1` means “any child”; `WNOHANG` means “return immediately if none has exited.” It returns the child PID, `0` if children exist but none exited, or `-1` with `ECHILD` if there are no children. The `while` loop reaps every child that has exited since the last tick, not just one.

**Why check the exit status.** A child that crashes or exits nonzero is not a successful meal. The parent prints “A philosopher failed...” and kills the rest instead of counting it as finished. `WIFEXITED(status) && WEXITSTATUS(status) == 0` is the success condition. A child killed by a signal has `WIFSIGNALED(status)` true.

**Why set `pid[i] = 0` after reaping.** The PID may be reused by the OS; killing it later could kill an unrelated process. `stop_children` only signals entries `> 0`. This also avoids `kill(0, SIGKILL)`, which would signal the **entire process group**, including the parent and possibly the shell.

**`stop_children`.**

```c
for (int i = 0; i < N; i++)
    if (pid[i] > 0 && kill(pid[i], SIGKILL) == -1 && errno != ESRCH)
        perror("kill");
for (int i = 0; i < N; i++)
    if (pid[i] > 0)
        while (waitpid(pid[i], NULL, 0) == -1 && errno == EINTR) {}
```

`SIGKILL` cannot be caught or ignored, so the children terminate. `ESRCH` means the child already exited; ignore it. The second loop reaps the killed children so they do not become zombies. `waitpid` can return `EINTR`; retry. If a child was already reaped by the WNOHANG loop and its pid was zeroed, it is skipped.

**What the message really means.** The parent prints “DEADLOCK” when fewer than five children finished in 8 s. Strictly, that is a **timeout**, not a proof of deadlock: a child could be stuck in an infinite loop, sleeping, or crashed without exiting. In this lab the barrier makes the bad case a true deadlock. A precise answer says “the watchdog detects failure to finish; in this program that indicates the fork-cycle deadlock.”

**Why `SIGKILL` rather than `SIGTERM`.** `SIGTERM` can be caught, blocked, or ignored; a stuck child might not exit. `SIGKILL` is guaranteed (except for uninterruptible kernel sleep, not relevant here). `flock` locks are released by the kernel when the process dies, so no stale lock remains.

## Q15. What is the barrier, and why is it needed? What are its failure modes?

**Implementation.**

```c
static int ready_pipe[2], start_pipe[2];   /* created before fork, bad mode only */
```

- Each child, after locking its first fork on meal 1, writes one byte to `ready_pipe[1]`.
- The parent reads `ready_pipe[0]` in nonblocking mode; each byte increments `ready`.
- When `ready == N`, the parent writes five bytes to `start_pipe[1]` and closes it.
- Each child reads one byte from `start_pipe[0]`, closes it, and proceeds to the second fork.

**Why pipes?** A pipe is a simple one-way byte channel with a kernel buffer. The parent can count exactly five readiness bytes; the children can block on the start bytes. No shared memory or extra synchronization primitive is needed.

**Why nonblocking on the read end?** The parent polls alongside `waitpid`; a blocking `read` would prevent it from checking for child failures. `fcntl(ready_pipe[0], F_SETFL, flags | O_NONBLOCK)` makes `read` return `-1/EAGAIN` when no byte is available.

**Why the barrier is only in the bad mode.** The fixed version does not deadlock, so forcing all five to hold a first fork would only slow it down and reduce concurrency. It also has no need to demonstrate a cycle.

**Failure modes.**

| Failure | Effect |
|---|---|
| A child dies before writing `ready` | Parent never reaches 5; after 8 s it reports deadlock and kills the rest. It cannot distinguish a crash from a deadlock. |
| Parent writes fewer than 5 start bytes | Some children block forever in `read`; watchdog kills them. The checked-in code checks `write(...) != N`. |
| A child reads more than one start byte | Not possible here: each child reads exactly one byte. If a child read a block, it could steal another's byte. |
| `pipe`/`fcntl` fails | `fail()` prints and exits before forking. |
| `ready` is incremented twice for one child | Only if a child writes twice; the code writes once on meal 1. A stale byte from a previous run cannot exist because the pipe is created fresh. |
| Parent closes `start_pipe[1]` too early | Children that have not read get EOF (`read` returns 0), exit failure; parent sees nonzero status. |
| Child does not close unused pipe ends | The parent may not see EOF, but the parent does not rely on EOF for `ready`; it counts bytes. Still, closing unused ends is good hygiene. |

**Deadlock vs barrier deadlock.** The barrier itself can deadlock if a child never reports; the watchdog is the recovery. The **fork cycle** is the intended deadlock; the barrier only makes it deterministic.

**Alternative barrier.** A shared counter with a mutex and a condition variable, or a POSIX barrier (`pthread_barrier_t` with `PTHREAD_PROCESS_SHARED`), would also work. Pipes are simpler for processes and avoid initializing a process-shared barrier object.

## Q16. How do you test both exercises and prove the results?

**Build.**

```bash
cd lab11
gcc -std=gnu11 -Wall -Wextra -O2 -g philosophers.c -o philosophers
gcc -std=gnu11 -Wall -Wextra -O2 -g bankers_request.c -o bankers_request
```

**Clean stale lock files (only when nothing is running):**

```bash
pgrep -af philosophers        # expect nothing
rm -f /tmp/fork{0..4}.lock
```

**Bad version.**

```bash
timeout 15 ./philosophers
echo "exit status: $?"
# expect exit 1 and "Watchdog: 0 of 5 philosophers finished -> DEADLOCK"
```

`timeout` is a safety net; the program's own watchdog should fire at about 8 s. If `timeout` fires at 15 s, the watchdog is broken (for example, it is blocked in `waitpid` or `read`).

**Fixed version.**

```bash
timeout 15 ./philosophers fix
echo "exit status: $?"
# expect exit 0 and "All 5 philosophers ate 3 meals. No deadlock."
```

**Count meals.**

```bash
./philosophers fix > /tmp/phil.out
test "$(grep -c 'EATING meal 3' /tmp/phil.out)" -eq 5 && echo "all ate 3"
test "$(grep -c 'EATING meal' /tmp/phil.out)" -eq 15 && echo "15 meals"
```

**Repeat.** Run the bad version 3–5 times; with the barrier it should deadlock every time. Run the fixed version 10–20 times; it should finish every time. One success is not a proof, but repeated success plus the ordering argument is strong evidence.

**Banker.**

```bash
./bankers_request
# compare every line with the expected output in Q2
```

**Check the invariant after every run.** The program only prints final `Available`; add a debug print of totals if you want to verify. For the documented run, final `Available = (2,3,0)`; totals remain `(10,5,7)`.

**Check for zombies and leftover locks.**

```bash
ps -o pid,ppid,stat,cmd --ppid $$ | grep -E 'philosophers|defunct'
lslocks | grep fork || true
```

After a clean run, no `philosophers` children and no `FLOCK` entries for `/tmp/fork*.lock` should remain.

**What one run does not prove.** The bad version could, in principle, finish if the barrier were removed; the fixed version could hang if a lock leaked. Test the bad version's barrier and the fixed version's repeated completion, not just one output.

## Q17. Debug these Lab 11 symptoms.

| Symptom | Likely cause | Fix |
|---|---|---|
| Bad version prints success | Barrier missing/not working; one philosopher finished before the cycle | Restore barrier; check `ready` count and start bytes |
| Bad version hangs past 15 s | Watchdog blocked in `read`; `waitpid` not WNOHANG; `stop_children` not killing | Check `O_NONBLOCK`, `WNOHANG`, pid values |
| Fixed version deadlocks | Lock order not applied; `first`/`second` swap missing; P4 still takes 4 then 0 | Apply `if (first > second) swap`; print the order |
| Fixed version hangs on one fork | Another process holds the lock; stale run not killed | `ps`, `lslocks`, `/proc/locks`; kill stale process |
| `flock: Interrupted system call` | Signal during wait; wrapper does not retry | Retry on `EINTR` |
| `open first fork: Permission denied` | `/tmp` permissions or another user's file | Use a writable directory; remove stale files as the owner |
| Two philosophers enter with the same fork | Lock files opened before `fork`, sharing descriptions; or lock file unlinked and recreated | Open after fork; never unlink while running |
| All children become zombies | Parent never reaps | `waitpid` loop; `SIGCHLD` handling |
| Parent kills itself/shell | `kill(0, SIGKILL)` or negative PID | Only kill positive child PIDs; check `pid[i] > 0` |
| Watchdog reports deadlock but children are alive | They are blocked on a lock, not deadlocked in a cycle | Inspect `/proc/locks`, `lslocks`, `gdb` |
| Banker prints GRANTED but later state is corrupt | Tentative grant not rolled back or committed correctly | Inverse all three arrays; check totals |
| Banker prints DENIED for every request | `is_safe` one pass only; `Need` not initialized; `work` not updated | Re-scan until no progress; init `Need`; add Allocation to `work` |
| `ERROR` on a request that fits Available | `Need` check first and request exceeds remaining max | Correct the request; do not bypass the check |
| Final Available wrong | Arithmetic/rollback error; a request changed state after WAIT | Recompute totals; trace each step |

**Commands.**

```bash
lslocks | grep -E 'fork|COMMAND'
cat /proc/locks
flock -n /tmp/fork0.lock -c 'echo got it'   # fails if held
fuser -v /tmp/fork0.lock
strace -f -e trace=openat,flock,clone,wait4,kill ./philosophers
gdb -p $(pgrep -n philosophers)
# (gdb) info inferiors
# (gdb) thread apply all bt
```

**`/proc/locks` format.** The first column is the lock ID, then `FLOCK`/`POSIX`, `ADVISORY`/`MANDATORY`, read/write, PID, and the device:inode range. A line with `->` shows a blocked waiter. If you see a lock held by a PID you do not recognize, find it with `ps -p PID -o pid,cmd`.

**For Banker**, add a debug dump after every step:

```c
static void dump(void) {
    printf("Available: %d %d %d\n", available[0], available[1], available[2]);
    for (int i = 0; i < P; ++i)
        printf("P%d alloc %d %d %d need %d %d %d\n", i,
               allocation[i][0], allocation[i][1], allocation[i][2],
               need[i][0], need[i][1], need[i][2]);
}
```

Compare the dump after a DENIED request with the dump before it; every field must match.

## Q18. Compare the Lab 10 semaphore monitor with the Lab 11 `flock` solution.

| Aspect | Lab 10 monitor | Lab 11 `flock` |
|---|---|---|
| Shared state | `state[]` in `mmap(MAP_SHARED)`; per-philosopher semaphores | Lock files in `/tmp`; kernel lock state |
| Mutual exclusion | Global `mutex` around state transitions | One lock per fork |
| Deadlock | Monitor avoids it; at most 2 eat | Bad version deadlocks; fixed version orders locks |
| Max eaters | 2 of 5 | 2 of 5 |
| Waiting | `sem_wait` sleeps in kernel | `flock` blocks in kernel |
| Process death | State may stay `EATING`; no automatic repair | Kernel releases the lock automatically |
| Setup | `sem_init(..., 1, ...)` before fork; process-shared | `open` + `flock` in each child |
| Persistence | Anonymous mapping disappears when all exit; named semaphores need unlink | Lock files persist, locks do not |
| Fairness | Not guaranteed | Not guaranteed |
| Complexity | More code, central monitor | Less code, decentralized |
| Exam point | State machine + condition synchronization | Lock ordering + Coffman conditions |

**Which is “better”?** Neither universally. The monitor centralizes the decision and can enforce a policy; `flock` is simple and robust to process death but gives no fairness and depends on a filesystem. For a teaching lab, both demonstrate the same underlying problem: mutual exclusion alone is not enough; you also need an ordering or state invariant to prevent cycles.

**Why the monitor allows two eaters but `flock` also allows two.** In both, a philosopher needs both adjacent forks. Five forks, two per eater, gives an upper bound of two. The monitor enforces “both neighbors not eating”; the lock ordering enforces “no cycle.” The resource topology is the same.

## Q19. Code-reading traps and variants.

| Trap | Why it matters | Correct approach |
|---|---|---|
| `if (req[j] >= need[p][j])` instead of `>` | Rejects a request equal to Need, which is valid. | `>` only rejects exceeding. |
| `available[j] -= req[j]` before validation | Negative Available; corrupt state. | Validate all resources first. |
| Check Available before Need | Reports WAIT for an invalid claim; may grant beyond max. | Need first. |
| No rollback after unsafe | Leaks resources and reduces Need. | Inverse all three arrays. |
| Roll back only Available | Allocation/Need stay wrong. | Restore all three. |
| `is_safe` modifies `available` | Failed check corrupts state. | Use local `work`. |
| `is_safe` marks finish before checking all resources | Grants impossible order. | Check all `R`, then finish. |
| One pass only | False UNSAFE when an earlier process needs a later one to finish. | Outer while until no progress. |
| `seq` not filled on failure | Printing garbage on UNSAFE. | Print only on success. |
| `Need` initialized after first request | Garbage safety result. | Compute before any call. |
| `P4` requested as index 5 | Out-of-bounds/ERROR. | Arrays are 0-based; P4 = index 4. |
| Negative request treated as release | Increases Available; breaks invariant. | Reject negative. |
| `flock` opened before `fork` | Shared file description; no mutual exclusion. | Open in each child. |
| `unlink` lock file while running | New open creates a new inode; two locks on one path. | Unlink only when idle. |
| `close(fd)` before `LOCK_UN` | Close releases the lock anyway; explicit unlock is clearer. | Unlock then close. |
| `kill(0, SIGKILL)` | Kills the whole process group, including parent/shell. | Kill positive child PIDs only. |
| `SIGTERM` in watchdog | Child can catch/ignore it. | `SIGKILL`. |
| No `waitpid` after kill | Zombies. | Reap every killed child. |
| `exit()` in child after fork | Flushes inherited stdio, may duplicate output. | `_exit()` (the lab's unbuffered stdout makes `exit` safe here). |
| Remove `usleep` | Hides the race/deadlock window. | Keep the timing as required. |
| `LOCK_NB` without retry | A philosopher gives up and exits with an error. | Retry with backoff or use blocking `LOCK_EX`. |
| One global lock | Correct but only one eater. | Ordering or monitor for two. |

**Variant: try-lock with backoff.** A philosopher can use `LOCK_NB`; if the second fork is busy, release the first and retry after a random delay. This breaks hold-and-wait and avoids deadlock, but can livelock if all back off in lockstep. Randomization helps. It is a valid alternative to ordering; state its trade-off.

**Variant: acquire both or none under a global mutex.** A global mutex around the two `flock` calls makes the pair atomic, breaking hold-and-wait. It serializes acquisition, not eating; once both locks are held, the global mutex can be released. This is more complex than ordering but preserves two eaters.

**Variant: waiter counts / chandy-misra.** A distributed solution passes forks and state tokens; beyond the lab, but mention if asked for a starvation-free algorithm.

## Q20. Rapid fire.

| Question | Answer |
|---|---|
| `Need` formula? | `Max - Allocation`. |
| Total resources in Lab 11? | A 10, B 5, C 7. |
| Initial safe sequence? | P1 P3 P4 P0 P2 (one valid order). |
| Request 1? | P1 (1,0,2), GRANTED, sequence P1 P3 P4 P0 P2. |
| Request 2? | P4 (3,3,0), WAIT: A 3 > 2. |
| Request 3? | P0 (0,2,0), DENIED: tentative state unsafe; rolled back. |
| Request 4? | P3 (1,0,0), ERROR: A 1 > Need 0. |
| Final Available? | (2,3,0). |
| WAIT meaning? | Valid but not enough free now. |
| DENIED meaning? | Fits now, but grant would be unsafe. |
| ERROR meaning? | Exceeds remaining maximum claim. |
| Which check first? | `Need`, then `Available`, then safety. |
| Why local `Work`? | What-if check must not change real Available. |
| Why outer while in `is_safe`? | A later process may release resources that let an earlier one finish. |
| Safe sequence unique? | No. |
| Unsafe = deadlocked? | No; deadlocked is a subset. |
| Does Banker guarantee fairness? | No; it can starve a large requester. |
| Four Coffman conditions? | Mutual exclusion, hold and wait, no preemption, circular wait. |
| Bad philosophers lock order? | Left (`id`) then right (`(id+1)%5`). |
| Why deadlock? | All hold left, all wait right: cycle. |
| Role of barrier? | Ensures all five hold left before any tries right. |
| Fixed order? | Lower-numbered fork first. |
| P4 fixed order? | 0 then 4. |
| Why fixed works? | Global order prevents circular wait. |
| Max philosophers eating? | 2 of 5. |
| `flock` type? | Advisory whole-file lock. |
| `LOCK_EX`? | Exclusive; blocks until acquired. |
| `LOCK_UN`? | Release. |
| `LOCK_NB`? | Nonblocking; `EWOULDBLOCK` if held. |
| Lock lifetime? | Until `LOCK_UN`, last close, or process death. |
| Lock file after exit? | File remains, lock is gone. |
| Why not unlink while running? | New open creates a new inode; locks no longer conflict. |
| `flock` after fork? | Inherited via open file description; separate opens in children are needed for exclusion. |
| Watchdog duration? | 8 s (80 × 100 ms + final check). |
| `waitpid` flags? | `WNOHANG` to poll. |
| Watchdog signal? | `SIGKILL`; cannot be caught. |
| Why zero pid after reap? | Avoid killing a reused PID. |
| Why not `kill(0, ...)`? | Signals the whole process group. |
| Exit status bad version? | 1. |
| Exit status fixed version? | 0. |
| How many meal-3 lines? | 5. |
| How many EATING lines? | 15. |
| One run proves correctness? | No. |
| Best proof fixed version? | Global lock order ⇒ no circular wait. |

## Last-minute checklist

- [ ] Can I write `request_resources` with the checks in the right order?
- [ ] Can I produce the four-request output from memory?
- [ ] Can I trace request 1’s safety check with exact `Work` values?
- [ ] Can I explain WAIT vs DENIED vs ERROR in one line each?
- [ ] Can I write `is_safe` and explain why it needs multiple passes?
- [ ] Can I explain safe vs unsafe vs deadlocked vs starvation?
- [ ] Can I draw the bad philosophers cycle and the barrier’s role?
- [ ] Can I prove the lower-number-first order prevents circular wait?
- [ ] Can I explain `flock` lifetime, the fork trap, and why not to unlink lock files?
- [ ] Can I write the watchdog with `waitpid(WNOHANG)`, `SIGKILL`, and reaping?
- [ ] Can I name the tests and the exact expected outputs?
- [ ] Can I debug a stuck `flock` with `lslocks`/`/proc/locks`/`strace`?
