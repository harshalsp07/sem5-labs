# Lab 10 — Bakery, mutexes, philosophers and deadlock detection

**Sources:** [Lab 10 handout](../lab10/LAB-10.pdf), [`bakery_processes.c`](../lab10/LAB-10/bakery_processes.c), [`mutex_processes.c`](../lab10/LAB-10/mutex_processes.c), [`dining_philosophers.c`](../lab10/LAB-10/dining_philosophers.c), [`deadlock_detection.c`](../lab10/LAB-10/deadlock_detection.c), [`deadlock_detection_1.c`](../lab10/LAB-10/deadlock_detection_1.c), [`bankers_algorithm.c`](../lab10/LAB-10/bankers_algorithm.c), and [`bankers_algorithm_multi.c`](../lab10/LAB-10/bankers_algorithm_multi.c).

**What this lab is really testing:** can you explain why a lock works, measure what a blocked process costs, and distinguish **detection** (what is blocked now) from **avoidance** (will every process still be able to finish)? The Banker traces and the seven-process graph are the highest-yield parts.

## Concept map

```text
N processes, shared counter
        │
        ├── Bakery: tickets + choosing[] doorway + tie-break by index
        ├── Mutex: kernel blocks the waiter (sleeps, no spin)
        └── Semaphores + state[]: dining philosophers monitor
                │
                └── deadlock: cycle of waits
                        ├── detection: current Request, Work += Allocation
                        ├── avoidance: Banker, Need = Max - Allocation
                        └── recovery: kill/preempt a process
```

| Idea | What to remember |
|---|---|
| Bakery doorway | `choosing[i]=1`; take `1 + max(number[])`; `choosing[i]=0`. |
| Bakery wait | Wait for every `choosing[p]`, then while `(number[p], p) < (number[i], i)`. |
| Tie-break | Smaller process index wins when ticket numbers are equal. |
| Mutex | Ownership; waiter sleeps in the kernel; `PTHREAD_PROCESS_SHARED` for processes. |
| Semaphore | Counter; `wait` decrements, `post` increments; no ownership. |
| Safe state | Some order exists in which every process can get its remaining **Need** and finish. |
| Unsafe | No such order; not necessarily deadlocked right now. |
| Detection | Uses current **Request**; asks who can finish now. |
| Avoidance | Uses **Need** (maximum future claim); asks whether a safe order exists. |
| Recovery | Kill, preempt, or roll back; must actually break the wait cycle. |

## Question map

| Questions | Topic |
|---|---|
| Q1–Q4 | Bakery algorithm, choosing[], removal experiment, NPROC/ITERATIONS |
| Q5–Q6 | Process-shared mutex, timing, sleeping vs spinning |
| Q7–Q9 | Dining philosophers, state monitor, max two eating |
| Q10–Q13 | Deadlock detection, recovery, seven-process graph, cycles |
| Q14–Q18 | Single/multi-resource Banker, safety traces, unsafe vs deadlocked |
| Q19–Q22 | Code traps, tests, debugging, rapid fire |

## Q1. Write the bakery algorithm and explain each part.

**Answer.** The bakery algorithm gives every process a ticket and lets the smallest ticket enter. Ties are broken by process index.

```c
#define NPROC 3
#define ITERATIONS 10000

typedef struct {
    volatile int counter;
    volatile int choosing[NPROC];
    volatile int number[NPROC];
} SharedData;

static void lock(SharedData *sh, int i)
{
    /* Doorway: take a ticket one bigger than the largest visible ticket. */
    sh->choosing[i] = 1;
    __sync_synchronize();
    int max = 0;
    for (int j = 0; j < NPROC; ++j)
        if (sh->number[j] > max)
            max = sh->number[j];
    sh->number[i] = max + 1;
    sh->choosing[i] = 0;
    __sync_synchronize();

    /* Wait for every process that is still choosing, then compare tickets. */
    for (int p = 0; p < NPROC; ++p) {
        while (sh->choosing[p])
            sched_yield();
        while (sh->number[p] != 0 &&
               (sh->number[p] < sh->number[i] ||
                (sh->number[p] == sh->number[i] && p < i)))
            sched_yield();
    }
}

static void unlock(SharedData *sh, int i)
{
    sh->number[i] = 0;   /* not interested / done */
}
```

**Critical section:** `sh->counter++` between `lock` and `unlock`.

**Why `choosing[]`?** A process can be interrupted in the middle of computing its ticket. `choosing[i]` tells everyone “my `number[i]` is not final yet.” Another process must wait for `choosing[i]` to become 0 before comparing tickets. Without this doorway flag, a process could compare against a stale `number[i] == 0` and enter while the chooser is still in the doorway.

**Why `number[p] != 0`?** A process with ticket 0 is not interested (or has finished). It should not block anyone.

**Why the index tie-break?** Two processes can read the same maximum and choose the same ticket. `(number[p], p) < (number[i], i)` makes the lower index win, so exactly one enters.

**Why the barriers?** `__sync_synchronize()` is a full memory barrier. It keeps the doorway writes ordered relative to the ticket reads/writes. The original code uses `volatile`, which is not a portable ordering primitive; the barriers make the intent explicit. For a fully portable version use C11 atomics with `memory_order_seq_cst`.

**Initialization.** `mmap(MAP_SHARED | MAP_ANONYMOUS)` zeroes the struct, so `choosing` and `number` start at 0. Still initialize explicitly for clarity. Fork after the mapping; each child gets its own `me` index.

**Expected result.** `NPROC * ITERATIONS`. With 3 and 10000, `30000`. With 5, `50000`; with 8, `80000`; with `ITERATIONS=100`, `NPROC*100`.

**Checked-in output.** The report's run prints `Expected counter: 30000` and `Observed counter: 30000`. A correct total is necessary but not sufficient; the algorithm's proof is the real evidence.

## Q2. Why can two processes get the same ticket, and how does the program decide who enters?

**Answer.** The doorway is not atomic:

```text
P0: choosing[0]=1
P1: choosing[1]=1
P0: max = 0
P1: max = 0
P0: number[0] = 1
P1: number[1] = 1        <- same ticket
```

Both read the same maximum before either writes. That is allowed. The wait condition compares the pair `(number, index)`, not just the number:

```text
(1, 0) < (1, 1)  -> P0 has the smaller pair, so P0 enters first
```

The lower index wins. This is a total order, so one process is always first. If the numbers differ, the smaller number wins; the index is only a tie-break.

**Why `choosing[]` is still needed with the tie-break.** The tie-break works only if both tickets are final. Consider P0 (lower index) in the doorway, paused before writing `number[0]`:

```text
P0: choosing[0]=1, reads max=0, pauses
P1: choosing[1]=1, reads max=0, writes number[1]=1, choosing[1]=0
P1: sees number[0]=0 -> enters CS
P0: writes number[0]=1, choosing[0]=0
P0: compares (1,1) < (1,0)? false -> enters CS   <- overlap!
```

P1 entered because it saw P0’s stale ticket 0. P0 then gets the same ticket and wins the tie-break, entering while P1 is inside. Mutual exclusion is broken. The `while (choosing[p])` loop prevents this: P1 must wait until P0 finishes the doorway before it compares. Then both tickets are 1, P1 sees `(1,0) < (1,1)` and waits, and P0 enters alone.

**Exam sentence:** “The tie-break handles equal tickets; `choosing[]` makes the doorway atomic with respect to ticket comparison.”

**Does duplicate ticket alone break mutual exclusion?** No. The pair order still chooses one. The dangerous case is a **stale** ticket read while another process is choosing, which the `choosing[]` wait prevents.

## Q3. What happens if you delete the `while (sh->choosing[p])` loop?

**Answer.** The handout asks you to delete it and run several times. The program may still print the expected total (`30000`) because the bad interleaving is narrow and the critical section is tiny. That does not make the deletion correct.

**What can go wrong.**

1. **Stale ticket / overlap.** The sequence in Q2: P1 sees P0’s `number[0] == 0` while P0 is still choosing, enters, then P0 writes the same ticket and wins the tie-break. Both are in the CS. The counter can lose updates.
2. **Bounded waiting/fairness.** A process that has been in the doorway longer can be overtaken by a later process that reads a stale 0 and takes a smaller ticket. The “first come, first served” property is lost; a process can starve.
3. **Memory-ordering exposure.** Without the doorway synchronization, the compiler/CPU may make the ticket write visible before the `choosing` clear (or vice versa). The barriers in the checked-in code reduce this, but the algorithm’s proof relies on the doorway being respected.

**Observed result.** The lab table may show `30000` with and without the loop. Report it honestly and explain why output alone is not proof. To expose the bug, add a delay between `choosing[i]=1` and `number[i]=...`, or between the max scan and the ticket write; then run many times. Add an `inside` counter to detect overlap, not just the final total.

**What `choosing[]` does not fix.** It does not make the ticket operations atomic; it is a protocol between cooperating processes. A process that dies while `choosing[i]=1` leaves everyone waiting forever. A robust implementation needs timeouts or a different primitive.

## Q4. Trace the bakery for three processes and explain the NPROC/ITERATIONS changes.

**Trace.** Suppose P0, P1, P2 all start together:

```text
P0: choosing0=1, max=0, number0=1, choosing0=0
P1: choosing1=1, max=1, number1=2, choosing1=0
P2: choosing2=1, max=2, number2=3, choosing2=0
```

All three then compare:

- P0 sees `(1,0)` as the smallest; no one has a smaller pair; enters.
- P1 waits for P0 because `(1,0) < (2,1)`.
- P2 waits for P0 and P1.

When P0 exits, `number0=0`; P1 enters. When P1 exits, P2 enters. Total 3 CS entries per round.

**Different interleaving.** P1 and P2 can both read max=1 and get ticket 2; the index tie-break gives P1 priority. P0 may finish and take a new ticket 4 while P1/P2 wait; P0 does not jump ahead because 4 is larger than 2. Tickets increase monotonically until reset to 0.

**`NPROC` change.** Changing `NPROC` changes the array sizes, the loop bounds, the number of forked children, and the expected total. If you change the constant but forget to recompile all processes, or only some children use the new size, the shared struct layout and loops disagree. Always recompile both the parent and every child from the same source.

| NPROC | ITERATIONS | Expected |
|---:|---:|---:|
| 3 | 10000 | 30000 |
| 5 | 10000 | 50000 |
| 8 | 10000 | 80000 |
| 3 | 100 | 300 |
| 5 | 100 | 500 |

**`ITERATIONS` change.** More iterations mean more contention and a longer run; the expected total scales linearly. If the total is short, a child died, a wait loop is stuck, or the counter overflowed (not at these sizes). Check child exit statuses; the checked-in `while (wait(NULL) > 0)` ignores them.

**Why `sched_yield`?** It gives the CPU to another runnable process instead of burning a full time slice. It is a hint, not a guarantee; the spin loop still rechecks. On a single CPU, without preemption/yield, a spinner could starve the process it waits for. Linux preempts eventually, but yielding is polite and reduces latency.

**Why `__sync_synchronize` twice?** One barrier after setting `choosing[i]=1` (so others see the doorway flag before the ticket), and one after clearing `choosing[i]` (so the ticket is visible before the flag clears). The exact placement is a memory-ordering choice; the important exam point is that `volatile` alone is not enough for a portable proof.

## Q5. Implement and explain the process-shared mutex.

**Code.**

```c
#define ITERATIONS 1000
#define CS_DELAY_US 1000

typedef struct {
    volatile int counter;
    pthread_mutex_t mutex;
} SharedData;

SharedData *sh = mmap(NULL, sizeof *sh, PROT_READ | PROT_WRITE,
                      MAP_SHARED | MAP_ANONYMOUS, -1, 0);

pthread_mutexattr_t attr;
pthread_mutexattr_init(&attr);
pthread_mutexattr_setpshared(&attr, PTHREAD_PROCESS_SHARED);
pthread_mutex_init(&sh->mutex, &attr);

if (fork() == 0) {
    worker(sh);
    _exit(0);
}
worker(sh);
wait(NULL);
```

**Worker.**

```c
for (int i = 0; i < ITERATIONS; ++i) {
    pthread_mutex_lock(&sh->mutex);
    int temp = sh->counter;
    usleep(CS_DELAY_US);
    sh->counter = temp + 1;
    pthread_mutex_unlock(&sh->mutex);
}
```

Compile with `-pthread`.

**Why `PTHREAD_PROCESS_SHARED`?** A normal `pthread_mutex_t` is designed for threads in one address space. A process-shared mutex stores its state in the shared mapping and uses kernel-assisted waiting that works across processes. Set the attribute **before** `pthread_mutex_init`; changing it afterward does not reconfigure the mutex. The mutex object itself must be in memory shared by all processes (the `mmap(MAP_SHARED)` struct), not in each process’s private stack.

**What the kernel does.** On contention, `pthread_mutex_lock` tries a fast path; if the mutex is held, it may spin briefly and then sleep in a futex wait. The waiter consumes no CPU while blocked. When the holder unlocks, it wakes a waiter.

**Critical section includes the delay.** The `usleep` is inside the lock on purpose: it models a slow disk read and makes the serialization visible in `time`. If the delay were outside the lock, both processes could sleep concurrently and the wall time would be shorter, but the counter update itself would still be protected.

**Expected result.** `2 * 1000 = 2000`. The total is deterministic if every lock/unlock succeeds. Check `pthread_mutex_lock`/`unlock` return values in production code; in the lab they are ignored, which is acceptable for a demo but not for a robust answer.

**Failure modes.**

- Mutex not process-shared: undefined behavior; may appear to work on one CPU or with low contention.
- Mutex initialized after `fork`: each process has its own mutex, so both can enter.
- Mutex in private memory: same problem.
- A process dies while holding the mutex: others block forever. A robust mutex (`PTHREAD_MUTEX_ROBUST`) can report `EOWNERDEAD`, but repair is application-specific.
- `fork` while another thread holds a mutex: the child may inherit a locked mutex with no owner thread. Avoid forking in a multithreaded program, or use `pthread_atfork` handlers.

## Q6. Why is real time much larger than user time for the long critical section?

**Answer.** `time ./mutex` reports three numbers:

- **real**: wall-clock time from start to finish.
- **user**: CPU time spent in user mode.
- **sys**: CPU time spent in the kernel.

With `ITERATIONS=1000` and `CS_DELAY_US=1000`, there are 2000 critical sections, each sleeping about 1 ms while holding the mutex. The mutex serializes them, so the wall time is roughly:

```text
2000 * 1 ms = 2 seconds
```

During `usleep`, the process is asleep, not consuming CPU. The other process is blocked in `pthread_mutex_lock`, also not consuming CPU. So `user` time is only the small amount of work around the lock (loop, function calls, memory updates), perhaps a few milliseconds. `real` is about 2 seconds; `user` is much smaller. `sys` includes futex waits/wakeups, still small.

**With a short critical section** (`CS_DELAY_US=0`), each CS is a few instructions. The wall time is much smaller, and `user` is a larger fraction of `real` because the process is actually computing rather than sleeping. If two processes run on two cores, the short CS may overlap with thinking/work outside the lock; the lock itself still serializes only the CS.

**What the other process does.** It blocks in the kernel (futex) and consumes no CPU. This is the key contrast with a spinlock: a spinner burns a core while waiting. For a long CS, sleeping is far more efficient. For a very short CS on a multicore machine, spinning can avoid the cost of a context switch, which is why some mutexes spin briefly before sleeping (adaptive mutex).

**Priority inversion.** If the holder is low priority and the waiter is high priority, a medium-priority runnable process can preempt the holder and delay the high-priority waiter. Sleeping does not solve that; priority inheritance or a priority ceiling does. Mention this if the question asks about real-time behavior.

**Measurement tip.** Run `time` several times; the first run may include page faults and dynamic linking. Use `/usr/bin/time -v` for maximum RSS, context switches, and voluntary/involuntary waits. `perf stat` gives cycles and instructions. Do not compare real times across machines without stating the CPU count.

## Q7. Write the dining-philosophers monitor and explain the three functions.

**Code.**

```c
#define N 5
#define MEALS 20

enum { THINKING, HUNGRY, EATING };

typedef struct {
    int state[N];
    int meals;
    int eating_now;
    sem_t mutex;    /* protects state[], starts at 1 */
    sem_t s[N];     /* one per philosopher, starts at 0 */
} SharedData;

static void test(SharedData *sh, int i)
{
    if (sh->state[i] == HUNGRY &&
        sh->state[LEFT(i)] != EATING &&
        sh->state[RIGHT(i)] != EATING) {
        sh->state[i] = EATING;
        sem_post(&sh->s[i]);   /* wake i */
    }
}

static void take_forks(SharedData *sh, int i)
{
    sem_wait(&sh->mutex);
    sh->state[i] = HUNGRY;
    test(sh, i);
    sem_post(&sh->mutex);
    sem_wait(&sh->s[i]);       /* block until test() says EATING */
}

static void put_forks(SharedData *sh, int i)
{
    sem_wait(&sh->mutex);
    sh->state[i] = THINKING;
    test(sh, LEFT(i));
    test(sh, RIGHT(i));
    sem_post(&sh->mutex);
}
```

**Philosopher loop.**

```c
for (int m = 0; m < MEALS; ++m) {
    usleep(1000);                 /* think */
    take_forks(sh, i);
    int now = __sync_add_and_fetch(&sh->eating_now, 1);
    printf("Philosopher %d eats, eating now: %d\n", i + 1, now);
    usleep(1000);                 /* eat */
    __sync_sub_and_fetch(&sh->eating_now, 1);
    __sync_add_and_fetch(&sh->meals, 1);
    put_forks(sh, i);
}
```

**How it works.**

- `mutex` is the monitor lock. Only one process can inspect or change `state[]` at a time.
- A hungry philosopher sets `state[i]=HUNGRY` and calls `test(i)`. If both neighbors are not `EATING`, it becomes `EATING` and posts its private semaphore `s[i]`.
- `take_forks` releases `mutex` **before** waiting on `s[i]`. If it waited while holding `mutex`, no neighbor could finish and call `test`, so the system would deadlock.
- When a philosopher finishes, `put_forks` sets it `THINKING` and tests both neighbors. A neighbor that was `HUNGRY` and now has both neighbors not eating is marked `EATING` and posted.
- The private semaphore is a “permission to eat” flag. `test` posts it only when the state is set to `EATING`; `take_forks` consumes it. A post before the wait is remembered, so there is no lost wakeup.

**Why not just two fork semaphores?** The naive solution (each philosopher waits for left, then right) deadlocks: all five hold their left fork and wait for the right. The monitor avoids hold-and-wait on the actual forks by making the **state** decision global and atomic. A philosopher is allowed to eat only when both neighbors are not eating.

**Initialization.** `mmap` zeroes `state[]`, so every philosopher starts `THINKING`. `sem_init(&mutex, 1, 1)` (process-shared, unlocked); `sem_init(&s[i], 1, 0)` for each i. Do this before forking.

**Expected result.** `N * MEALS = 5 * 20 = 100` meals. With `MEALS=3`, 15. The order and the “eating now” values vary, but `eating now` never exceeds 2.

**Compile:** `gcc dining_philosophers.c -o dining -pthread`.

## Q8. Why can at most two of the five philosophers eat at once?

**Answer.** A philosopher eats only if both immediate neighbors are not eating. In a ring of five, the largest set of vertices with no two adjacent is 2 (for example, philosophers 1 and 3, or 1 and 4). Three eaters would require two of them to be adjacent, and an adjacent philosopher would see an `EATING` neighbor and `test` would refuse to mark it `EATING`.

```text
        P0
      /    \
    P4      P1
    |        |
    P3 ---- P2

Eat set {P0, P2}: not adjacent, allowed (2)
Eat set {P0, P1}: adjacent, impossible
Eat set {P0, P2, P4}: P4 adjacent P0, impossible
```

**Why this matters.** The maximum of 2 is a consequence of the resource topology, not a semaphore count. Each philosopher needs two shared forks; five forks and two per eater give an upper bound of `floor(5/2) = 2`, but the adjacency rule is what enforces it. With N philosophers, the maximum is `floor(N/2)` for even N and `floor(N/2)` for odd N as well (maximum independent set of a cycle `C_N` is `floor(N/2)`).

**Do not confuse “2 eating” with “2 forks.”** A philosopher holds two forks while eating. Two eaters hold four forks; the fifth is idle. The monitor does not explicitly count forks; it uses neighbor states, which is equivalent for this topology.

**Observed `eating_now`.** The atomic increment prints the current count. You should see 1s and 2s, never 3. If you see 3, the state check or the mutex is broken (for example, `test` called without the monitor lock, or `state` not shared).

## Q9. Prove the monitor is deadlock-free. Does it prevent starvation?

**Deadlock freedom.** Suppose there is a deadlock. At least one philosopher is hungry and waiting on `s[i]`, and no one is eating (otherwise the eater could finish and call `put_forks`). Consider a hungry philosopher i. If both neighbors are not eating, `test(i)` would set it `EATING` and post; contradiction. So at least one neighbor is eating, contradicting “no one is eating.” More carefully: if the system is stuck, every hungry philosopher has at least one eating neighbor. Follow the chain of “eating neighbor” relationships around the finite ring; it must cycle, but eating is a finite activity with a `put_forks` that tests neighbors. The standard monitor proof: a philosopher only waits when a neighbor is eating; that neighbor will eventually finish (assuming it is not blocked), then `put_forks` tests the waiter and lets it eat. The only way to block forever is if the neighbor never finishes, which would require the neighbor to be blocked, leading to a cycle of “waiting for an eating neighbor”; but an eating philosopher is not waiting, so the cycle cannot consist entirely of waiters. Hence no deadlock.

**Starvation.** The simple monitor is deadlock-free but does not guarantee bounded waiting/starvation freedom under adversarial scheduling. A philosopher could be repeatedly unlucky: whenever it becomes hungry, a neighbor is eating; when that neighbor finishes, the other neighbor enters first. The state machine has no queue or age counter. In the lab with finite meals and symmetric delays, all philosophers finish; but “it finished in my run” is not a fairness proof. If the exam asks for starvation freedom, add a queue/ticket per philosopher or a fair lock.

**Priority inversion.** If a low-priority philosopher holds the monitor mutex and is preempted, high-priority philosophers wait. The critical sections are short (only state checks and posts), so the window is small, but the issue exists. Do not sleep while holding `mutex`.

**What if `sem_wait(&s[i])` were inside the mutex?** Then a philosopher marked `EATING` would hold the monitor mutex while waiting for its own permission semaphore, which was already posted, so it would return; but if not posted, it would sleep holding the global lock and block everyone. The code avoids this by releasing `mutex` first. This is a favorite viva question.

**What if a philosopher dies?** Its `state` may remain `EATING`; neighbors wait forever. The lab has no recovery. A robust solution needs a watchdog, timeouts, or process-shared robust primitives.

## Q10. Trace the deadlock detector on the original three-process data.

**Data (handout original).** Resources: tape drives, plotters, scanners, CD-ROMs. `A = {2,1,0,0}`.

| Process | C (holds) | R (requests) |
|---|---|---|
| P1 | 0 0 1 0 | 2 0 0 1 |
| P2 | 2 0 0 1 | 1 0 1 0 |
| P3 | 0 1 2 0 | **2 1 0 0** |

**Algorithm.** `Work = A`; repeatedly find an unfinished process with `R[i] <= Work`; add `C[i]` to `Work`; mark it finished. If no process fits, the rest are deadlocked.

**Trace.**

```text
Work = 2 1 0 0
P1: needs 2 0 0 1 -> CD 1 > 0, no
P2: needs 1 0 1 0 -> scanner 1 > 0, no
P3: needs 2 1 0 0 -> fits
    Work += C3 = 0 1 2 0  ->  2 2 2 0
P2: needs 1 0 1 0 -> fits
    Work += C2 = 2 0 0 1  ->  4 2 2 1
P1: needs 2 0 0 1 -> fits
    Work += C1 = 0 0 1 0  ->  4 2 3 1
```

**Result:** no deadlock; finish order **P3, P2, P1**. This is the original handout data. The checked-in [`deadlock_detection.c`](../lab10/LAB-10/deadlock_detection.c) actually has P3 request `2 1 1 0`, which is the modified case in Q11. Always read the array, not the comment.

**Why P3 first?** Its request fits in the available vector. It can run to completion, and its allocation is returned to `Work`. That unlocks P2 and then P1. The order is determined by the scan and the fit, not by process number.

## Q11. Trace the modified data and the recovery step.

**Modified P3 request:** `R[3] = {2,1,1,0}` (scanner 1 instead of 0).

**First detect.**

```text
Work = 2 1 0 0
P1: needs 2 0 0 1 -> CD 1 > 0, no
P2: needs 1 0 1 0 -> scanner 1 > 0, no
P3: needs 2 1 1 0 -> scanner 1 > 0, no
No progress -> deadlock P1 P2 P3
```

**Recovery policy in the code.** While deadlocked, choose the deadlocked process with the fewest held resources (sum of `C[i]`), add its `C` row to `A`, zero its `C` and `R` rows, and run `detect` again.

| Process | Held resources (sum C) |
|---|---:|
| P1 | 1 |
| P2 | 3 |
| P3 | 3 |

P1 has the fewest, so kill P1. `A += C1 = {0,0,1,0}`:

```text
A = 2 1 1 0
C1 = 0 0 0 0
R1 = 0 0 0 0
```

**Second detect.**

```text
Work = 2 1 1 0
P1: no request -> finishes, Work += 0 -> 2 1 1 0
P2: needs 1 0 1 0 -> fits
    Work += C2 = 2 0 0 1 -> 4 1 1 1
P3: needs 2 1 1 0 -> fits
    Work += C3 = 0 1 2 0 -> 4 2 3 1
No deadlock
```

**Program output.**

```text
DEADLOCK, deadlocked processes: P1 P2 P3
Recovery:
Killed: P1
P1 finishes, A = 2 1 1 0
P2 finishes, A = 4 1 1 1
P3 finishes, A = 4 2 3 1

No deadlock !!
```

**Why does P1 “finish” after being killed?** The recovery sets `C1` and `R1` to zero, so the next `detect` treats P1 as a process with no request and no allocation; it “finishes” and contributes nothing. Conceptually it is dead, not finished. This is a quirk of the implementation, not a claim that a killed process ran. Mention it if the question asks to mark where a process finishes.

**Where are resources returned?** During normal detection, to the local `work` vector; the global `A` is not updated. During recovery, the killed process’s `C` is added to global `A`. That is why the printed `A` after a kill is the new global availability, while a normal finish only changes `work`. If the question asks “where does a process return resources?”, point to `work[j] += C[i][j]` in `detect` and `A[i] += C[target][i]` in recovery.

## Q12. Encode the seven-process graph. Which processes are reported, and why is B reported if it is not in the cycle?

**Graph.** Processes A–G, resources R,S,T,U,V,W, one unit each.

- Holds: A holds R; D holds U; E holds T; F holds W; G holds V.
- Wants: A wants S; B wants T; C wants S; D wants S and T; E wants V; F wants S; G wants U.

**Mapping.** `NPROC=7`, `NRES=6`; resources in order R,S,T,U,V,W = indices 0..5. Processes A–G = P1–P7.

**`A` (available).** Every resource has one unit. The held resources are R,U,T,W,V; S is not held by anyone, so one unit of S is available:

```c
int A[6] = {0,1,0,0,0,0};   /* S is free */
```

**`C` (holds).**

| Process | R | S | T | U | V | W |
|---|---:|---:|---:|---:|---:|---:|
| A (P1) | 1 | 0 | 0 | 0 | 0 | 0 |
| B (P2) | 0 | 0 | 0 | 0 | 0 | 0 |
| C (P3) | 0 | 0 | 0 | 0 | 0 | 0 |
| D (P4) | 0 | 0 | 0 | 1 | 0 | 0 |
| E (P5) | 0 | 0 | 1 | 0 | 0 | 0 |
| F (P6) | 0 | 0 | 0 | 0 | 0 | 1 |
| G (P7) | 0 | 0 | 0 | 0 | 1 | 0 |

**`R` (wants).**

| Process | R | S | T | U | V | W |
|---|---:|---:|---:|---:|---:|---:|
| A (P1) | 0 | 1 | 0 | 0 | 0 | 0 |
| B (P2) | 0 | 0 | 1 | 0 | 0 | 0 |
| C (P3) | 0 | 1 | 0 | 0 | 0 | 0 |
| D (P4) | 0 | 1 | 1 | 0 | 0 | 0 |
| E (P5) | 0 | 0 | 0 | 0 | 1 | 0 |
| F (P6) | 0 | 1 | 0 | 0 | 0 | 0 |
| G (P7) | 0 | 0 | 0 | 1 | 0 | 0 |

**Detection trace.**

```text
Work = 0 1 0 0 0 0
P1 A: wants S=1 -> fits; Work += C1 R=1 -> 1 1 0 0 0 0
P2 B: wants T=1 -> T=0, no
P3 C: wants S=1 -> fits; Work += 0 -> 1 1 0 0 0 0
P4 D: wants S=1 and T=1 -> T=0, no
P5 E: wants V=1 -> V=0, no
P6 F: wants S=1 -> fits; Work += C6 W=1 -> 1 1 0 0 0 1
P7 G: wants U=1 -> U=0, no
```

No further process fits. **Reported deadlocked: P2 (B), P4 (D), P5 (E), P7 (G).**

**The cycle.** D holds U and wants T; E holds T and wants V; G holds V and wants U. In alternating process/resource form:

```text
D → T → E → V → G → U → D
```

D is waiting for T (held by E); E is waiting for V (held by G); G is waiting for U (held by D). This is a cycle, so with one instance of each resource it is a deadlock.

**Why B is reported even though it is not in the cycle.** B holds nothing and wants T. T is held by E. E is in the cycle and will never release T, so B can never get T and can never finish. The detector reports **all processes that cannot finish**, not just the vertices of a cycle. B is a leaf blocked by a deadlocked process; it is “deadlocked” in the broad “indefinitely blocked” sense, even though no cycle passes through B. Some definitions reserve “deadlocked” for cycle members; the algorithm’s output is the larger un-finishable set. Say this explicitly to avoid losing marks.

**Recovery on this graph.** The code chooses the deadlocked process with the fewest held resources:

- B holds 0 -> killed first. This does not break the cycle because B holds nothing; it only removes B from the reported set.
- D, E, G each hold 1; the tie-break picks D (lowest index) -> kill D, freeing U.
- G can now get U, finish, and release V; E can get V, finish, and release T.

This shows a weakness of “kill the process with the fewest resources”: it may kill a process that is not in the cycle and delay the real recovery. A smarter policy kills a cycle member or chooses the process whose removal breaks the most waits. A good exam answer can point this out.

**Where to put the data.** Replace the arrays in [`deadlock_detection_1.c`](../lab10/LAB-10/deadlock_detection_1.c) with these rows, set `NPROC=7`, `NRES=6`, and rebuild. Read the output order; the exact `A` prints depend on the scan and recovery choices.

## Q13. Compare deadlock detection, avoidance and prevention. What does a cycle mean?

| Approach | Question | Data | When |
|---|---|---|---|
| Prevention | Make one of the four conditions impossible | Design | Before runtime |
| Avoidance | Is the next state safe? | Max/Need/Allocation/Available | Before granting a request |
| Detection | Who is blocked now? | Current Request/Allocation/Available | Periodically or on a hang |
| Recovery | How do we break it? | Victim selection | After detection |

**Four Coffman conditions:** mutual exclusion, hold and wait, no preemption, circular wait. All four must hold for deadlock. Prevention breaks one: request all resources at once (no hold-and-wait), allow preemption, or impose a global lock order (no circular wait). Avoidance uses Banker to stay in safe states. Detection lets deadlock happen and then finds it.

**Cycle vs deadlock.**

- If every resource has **one instance**, a cycle in the resource-allocation graph is **necessary and sufficient** for deadlock.
- If resources have **multiple instances**, a cycle is necessary but **not sufficient**; there may be another instance that can satisfy a process and break the wait.
- A process can be blocked without being in a cycle (B in Q12); it is not the cause, but it cannot finish.
- A cycle can exist without a deadlock in the multi-instance case; the detector’s `Work` simulation is more accurate than a pure cycle search.

**Detection vs avoidance.** Detection uses the **current request** `R[i]`; it asks “can this request be satisfied now?” Avoidance uses **Need = Max - Allocation**; it asks “if this process eventually asks for everything it may still need, can it finish?” A state can be safe but a current request can still be denied (if granting makes it unsafe); a state can be unsafe but not deadlocked. This distinction is the most common exam trap in Lab 10/11.

**Recovery choices.** Kill all deadlocked processes; kill one at a time until the cycle breaks; preempt resources and roll back a process; restart processes. Victim selection can minimize held resources (the lab), minimize work lost, avoid killing the same process repeatedly, or target cycle members. The lab’s “fewest held” is simple but not always effective (Q12).

## Q14. Trace the single-resource Banker.

**Data.**

```c
Max   = { {9}, {4}, {7} };   /* A, B, C */
Alloc = { {3}, {2}, {2} };
Avail = { 3 };
```

**Need = Max - Alloc:** A 6, B 2, C 5. Total resources = 3 + 3 + 2 + 2 = 10.

**Initial safety.**

```text
Work = 3
A: Need 6 > 3, no
B: Need 2 <= 3 -> finish B, Work += Alloc B 2 = 5
C: Need 5 <= 5 -> finish C, Work += Alloc C 2 = 7
A: Need 6 <= 7 -> finish A, Work += Alloc A 3 = 10
```

Safe sequence: **B, C, A**. The program prints `Current state, finish order: B C A -> SAFE`.

**Request by A for 1.** Tentative: `Avail = 2`, `Alloc A = 4`, `Need A = 5`.

```text
Work = 2
A: Need 5 > 2, no
B: Need 2 <= 2 -> finish B, Work += 2 = 4
C: Need 5 > 4, no
A: Need 5 > 4, no
```

Only B finishes; no safe sequence for all. The request is **UNSAFE**, so it is postponed and the state is rolled back. Program output:

```text
Current state, finish order: B C A  -> SAFE
After A's request, finish order: B  -> UNSAFE, request POSTPONED
```

**Stale comments in the checked-in source.** [`lab10/LAB-10/bankers_algorithm.c`](../lab10/LAB-10/bankers_algorithm.c) has `who = 0` and `Request = {1}`, but its comment says “B asks for 2.” The arrays mean **A asks for 1**. The alternate copy [`lab10/OS-LAB10/bankers_algorithm.c`](../lab10/OS-LAB10/bankers_algorithm.c) has `who = 1` and `Request = {2}`, which matches the comment. In an exam, follow the arrays in the question; if a comment contradicts the data, say so.

**If B asks for 2 (OS-LAB10 copy).** Tentative: Avail 1, B Alloc 4, B Need 0.

```text
Work = 1
B: Need 0 -> finish B, Work += 4 = 5
C: Need 5 -> finish C, Work += 2 = 7
A: Need 6 -> finish A, Work += 3 = 10
```

Safe, order B C A, **GRANTED**. This is a useful contrast: the same initial state can grant one request and postpone another depending on the request.

## Q15. Is an unsafe state the same as a deadlocked state? Use the “A has 4, free 2” case.

**Answer.** No. A **safe** state guarantees that some order exists in which every process can finish. An **unsafe** state means no such order is guaranteed; the system cannot promise to avoid deadlock for every possible future request. A **deadlocked** state is one where processes are already waiting in a cycle and none can proceed. Deadlock is a subset of unsafe, not the same thing.

**The “A has 4, free 2” state:**

```text
Max   = {9,4,7}
Alloc = {4,2,2}
Avail = {2}
Need  = {5,2,5}
```

Safety check:

```text
Work = 2
A: Need 5 > 2, no
B: Need 2 <= 2 -> finish B, Work += 2 = 4
A: Need 5 > 4, no
C: Need 5 > 4, no
```

No safe sequence -> **unsafe**. But is it deadlocked right now? B can still finish. A and C are not necessarily waiting; they may be computing and not requesting anything. If B finishes and releases 2, `Work = 4`; A and C still need 5 each, so neither can finish unless one requests less and waits. The state is unsafe because an unlucky sequence of requests can lead to deadlock, but it is not a deadlock at this instant.

**A concrete deadlock from this state.** Suppose A requests 4 (allowed: Need 5, Avail 2? No, 4 > 2, so A must wait). C requests 2 (allowed, Avail 2 -> 0, C Alloc 4, Need 3). Now A waits for 4, C has 4 and needs 3, B has 2 and needs 2, free 0. B can't finish (needs 2), C can't finish (needs 3), A can't get 4. Deadlock. The state was unsafe before the requests; the requests turned it into a deadlock. That is the point of avoidance: refuse an unsafe grant before the deadlock forms.

**Exam sentence:** “Unsafe means ‘no guaranteed safe sequence’; deadlocked means ‘already stuck.’ Every deadlocked state is unsafe, but not every unsafe state is deadlocked.”

**Why Banker is conservative.** It assumes each process may request its entire remaining Need at once. If processes request less, an unsafe state may still run fine. Banker trades concurrency for a guarantee.

## Q16. Trace the multi-resource Banker example.

**Data (T=tape, P=plotter, S=scanner, C=CD-ROM).**

| Process | Has (Allocation) | Max | Need = Max - Has |
|---|---|---|---|
| A | 3 0 1 1 | 4 1 1 1 | 1 1 0 0 |
| B | 0 1 0 0 | 0 2 1 2 | 0 1 1 2 |
| C | 1 1 1 0 | 4 2 1 0 | 3 1 0 0 |
| D | 1 1 0 1 | 1 1 1 1 | 0 0 1 0 |
| E | 0 0 0 0 | 2 1 1 0 | 2 1 1 0 |

`Free = {1,0,2,0}`.

**Initial safety (program order D E A B C).**

```text
Work = 1 0 2 0
A: need 1 1 0 0 -> plotter 1 > 0, no
B: need 0 1 1 2 -> plotter 1 > 0, no
C: need 3 1 0 0 -> tape 3 > 1, no
D: need 0 0 1 0 -> fits
   Work += D Has 1 1 0 1 -> 2 1 2 1
E: need 2 1 1 0 -> fits (E has 0)
   Work += 0 -> 2 1 2 1
A: need 1 1 0 0 -> fits
   Work += A 3 0 1 1 -> 5 1 3 2
B: need 0 1 1 2 -> fits
   Work += B 0 1 0 0 -> 5 2 3 2
C: need 3 1 0 0 -> fits
   Work += C 1 1 1 0 -> 6 3 4 2
```

Safe sequence **D, E, A, B, C**. Other safe sequences exist, for example D, A, B, C, E; the algorithm’s scan order determines which one it prints. A safe sequence is not unique.

**B asks for (0,0,1,0).**

- Check Need: B needs scanner 1, request 1 -> okay.
- Check Free: scanner 2 >= 1 -> okay.
- Tentative: Free = `1 0 1 0`; B Has = `0 1 1 0`; B Need = `0 1 0 2`.

Safety:

```text
Work = 1 0 1 0
A: need 1 1 0 0 -> plotter no
B: need 0 1 0 2 -> plotter no
C: need 3 1 0 0 -> no
D: need 0 0 1 0 -> fits; Work += D 1 1 0 1 -> 2 1 1 1
E: need 2 1 1 0 -> fits; Work += 0 -> 2 1 1 1
A: fits -> Work += A 3 0 1 1 -> 5 1 2 2
B: need 0 1 0 2 -> fits; Work += B 0 1 1 0 -> 5 2 3 2
C: fits -> Work += C 1 1 1 0 -> 6 3 4 2
```

Safe, so **GRANTED**. Program output: `After B's request, finish order: D E A B C -> SAFE, request GRANTED`.

**Then E asks for (0,0,1,0).** This is after the B grant; Free is `1 0 1 0`.

- E Need scanner 1, request 1 -> okay.
- Free scanner 1 >= 1 -> okay.
- Tentative: Free = `1 0 0 0`; E Has = `0 0 1 0`; E Need = `2 1 0 0`.

Safety:

```text
Work = 1 0 0 0
A: need 1 1 0 0 -> plotter no
B: need 0 1 0 2 -> plotter no
C: need 3 1 0 0 -> tape no
D: need 0 0 1 0 -> scanner 1 > 0, no
E: need 2 1 0 0 -> tape 2 > 1, no
```

No process fits -> **UNSAFE**, request postponed/rolled back. Program output: `After E's request, finish order:  -> UNSAFE, request POSTPONED`.

**Why E’s request is unsafe.** It takes the last free scanner. D needs a scanner to finish, and with no scanner free, D cannot release its tape/plotter resources; E also needs tape. The system is stuck in the simulation. Granting would risk deadlock, so Banker refuses even though the request is within E’s Need and within current Free.

**Important nuance.** The code checks only safety, not `req > Need` or `req > Avail`; the example requests are valid. In a full implementation (Lab 11), check those first. The multi-resource source also does not roll back B’s grant before E’s request; it intentionally accumulates the state to demonstrate the second request. Read the code’s loop and state updates carefully.

## Q17. Write the safety algorithm and explain `Work` and `Finish`.

```c
bool is_safe(int seq[])
{
    int work[R];
    bool finish[P] = {false};
    for (int j = 0; j < R; ++j) work[j] = available[j];

    int count = 0;
    while (count < P) {
        bool found = false;
        for (int i = 0; i < P; ++i) {
            if (finish[i]) continue;
            int j;
            for (j = 0; j < R; ++j)
                if (need[i][j] > work[j]) break;
            if (j == R) {
                for (int k = 0; k < R; ++k)
                    work[k] += allocation[i][k];
                finish[i] = true;
                seq[count++] = i;
                found = true;
            }
        }
        if (!found) return false;   /* remaining processes cannot finish */
    }
    return true;
}
```

**Meaning.** `work` is a **copy** of Available used for the what-if simulation. It is not the real Available. When a process “finishes,” its Allocation is returned to `work`. `finish[i]` records that the simulation has completed i. If a full pass finds no process whose Need fits, the remaining processes cannot finish in this order; the state is unsafe. If all finish, `seq` contains a safe order.

**Why a copy?** The check must not change the real state. If it used `available` directly, a failed check would leave the system corrupted. In the request algorithm, the tentative grant changes the real state, then `is_safe` uses a copy, and a failed check rolls back the real state.

**Why `Need`, not `Request`?** Safety is a worst-case claim: each process may eventually request all of its remaining maximum. Detection asks about current requests only. Using `Request` in Banker would be too optimistic; using `Need` in detection would report deadlock for processes that are not currently asking for anything.

**Complexity.** O(P²R) for the simple loop. The outer `while` runs at most P times; each pass scans P processes and R resources. Fine for lab sizes.

**Safe sequence is not unique.** Any order that satisfies the fit condition is valid. The program’s scan order (0..P-1, repeated) determines which one it prints; a hand trace may find a different valid order. Do not mark a different safe order wrong.

**Unsafe is not a proof of deadlock.** It means no order exists under the worst-case Need assumption. The current state may still make progress if processes request less.

## Q18. What is the difference between the Lab 10 Banker and the Lab 11 request algorithm?

| Feature | Lab 10 `bankers_algorithm*.c` | Lab 11 `bankers_request.c` |
|---|---|---|
| Input | Fixed Max/Alloc/Avail, one or two requests | Fixed state plus four requests |
| Request validation | None; blindly subtracts | Checks `req > Need`, `req > Available`, negative |
| Tentative grant | Yes | Yes |
| Safety check | Yes | Yes |
| Rollback | Only on unsafe | On unsafe; also on invalid? Invalid returns before changing |
| Output | SAFE/UNSAFE, finish order | GRANTED/WAIT/DENIED/ERROR, sequence |
| Full algorithm? | No; a safety demo | Yes; the exam-ready request algorithm |

**Lab 11 order of checks matters.** First `req[j] > Need[p][j]` -> `ERROR` (the process exceeded its maximum claim). Then `req[j] > Available[j]` -> `WAIT` (not enough free now). Only then tentatively grant and check safety. If you check Available first, a request that exceeds Need but happens to fit in Available would be reported as WAIT/GRANTED instead of ERROR. The expected output depends on this order:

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

See [Lab 11](06-lab11-banker-flock.md) for the full trace.

**Checked-in Lab 10 single-resource code also doesn’t compute Need explicitly.** It uses `Max[i][j] - Alloc[i][j]` on the fly. That is correct, but it means a request that exceeds Need is not detected; the demo assumes the caller supplied a valid request. If the exam asks for the full algorithm, use the Lab 11 structure.

## Q19. Code-reading traps in Lab 10.

| Trap | Why it matters |
|---|---|
| `choosing` wait removed | Stale ticket can cause overlap; see Q2–Q3. |
| `number[p] == number[i] && p < i` reversed | Wrong process wins the tie; may break ME/fairness. |
| `number[p] != 0` omitted | A process with ticket 0 (not interested) blocks everyone. |
| `unlock` does not reset `number[i]` | The process keeps its old ticket and blocks others forever. |
| `choosing[i]=1` but never cleared on an error path | Everyone waits forever. |
| `sched_yield` omitted | Spinners can starve on a single CPU; correctness may still hold but progress suffers. |
| Mutex not `PTHREAD_PROCESS_SHARED` | Two processes can enter; undefined behavior. |
| Mutex initialized after fork | Each process has a private mutex. |
| `sem_wait(mutex)` held while `sem_wait(s[i])` | Global lock held while sleeping; deadlock. |
| `sem_init(&s[i], 1, 0)` wrong initial value | `1` would let a philosopher eat without permission; `0` is correct. |
| `state` not zeroed | `mmap` zeroes it; `THINKING` must be 0 for this to work. If you change the enum order, initialize explicitly. |
| `test` called without `mutex` | Race on `state[]`; two philosophers can both think they can eat. |
| `put_forks` tests only one neighbor | A blocked neighbor may never be woken. |
| `eating_now` non-atomic | Two processes can lose an increment; print wrong max. |
| `wait(NULL)` ignoring status | A crashed child looks like a finished one. |
| Recovery picks a non-cycle process | It may not break the deadlock (B in Q12). |
| Recovery zeroes C/R but not `finished` | `detect` resets `finished` each call, so it is fine; if you cache it, reset it. |
| `INT_MAX` min with negative/overflowing counts | Not an issue here, but use a clear initialization. |
| `detect` uses `R` but prints “A” | The printed A is `work`, not global Available; explain. |

**A subtle `test` bug.** If `test` sets `state[i]=EATING` and posts `s[i]`, but the philosopher is not currently waiting (because it has not reached `sem_wait`), the post is remembered by the semaphore. That is correct: the subsequent `sem_wait` returns immediately. A condition variable would need a predicate loop because a signal with no waiter is lost; a semaphore has memory.

**A subtle recovery bug.** The code chooses the victim among `!finished[i]`, including processes that were already killed and zeroed. After a kill, the next `detect` marks the zeroed process as finished (it has no request), so it is not a candidate again. That is why P1 is not killed twice. If you zero only `C` but leave `R` nonzero, the killed process would still be reported; zero both.

## Q20. Build the observation tables and test plan.

**Bakery.**

| Run | NPROC | ITERATIONS | Expected | Observed |
|---|---:|---:|---:|---:|
| 1 | 3 | 10000 | 30000 | 30000 |
| 2 | 5 | 10000 | 50000 | 50000 |
| 3 | 8 | 10000 | 80000 | 80000 |
| 4 | 3 | 100 | 300 | 300 |
| 5 (no choosing wait) | 3 | 10000 | 30000 | may be 30000; not proof |

**Mutex.**

| Version | N/process | CS delay | Expected | Real time | User time | Notes |
|---|---:|---:|---:|---:|---:|---|
| Short CS | 1000 | 0 µs | 2000 | small | comparable | CPU-bound |
| Long CS | 1000 | 1000 µs | 2000 | ~2 s | small | Sleeps while holding lock |

**Dining.**

| Version | Meals | Expected meals | Max eating now |
|---|---:|---:|---:|
| Semaphore monitor | 20 | 100 | 2 |
| Semaphore monitor | 3 | 15 | 2 |

**Detection.**

| Case | A at start | Finish order | Deadlocked | Killed |
|---|---|---|---|---|
| Original (P3 R 2 1 0 0) | 2 1 0 0 | P3 P2 P1 | none | none |
| P3 wants scanner too (2 1 1 0) | 2 1 0 0 | — | P1 P2 P3 | P1 |
| With recovery | 2 1 0 0 | P1 P2 P3 after kill | initially P1 P2 P3 | P1 |
| Seven-process graph | 0 1 0 0 0 0 | P1 P3 P6, then after kills P4/P5/P7 | B D E G | B, then D |

**Banker single.**

| Case | Safe? | Finish order | Request | Decision |
|---|---|---|---|---|
| Initial | Yes | B C A | — | — |
| A has 4, free 2 | No | B | — | — |
| A asks 1 | No | B | 1 | Postponed |
| B asks 2 (alternate copy) | Yes | B C A | 2 | Granted |

**Banker multi.**

| Case | Safe? | Finish order | Request | Decision |
|---|---|---|---|---|
| Initial | Yes | D E A B C | — | — |
| B asks (0,0,1,0) | Yes | D E A B C | scanner | Granted |
| Then E asks (0,0,1,0) | No | — | scanner | Postponed |

**Test commands.**

```bash
gcc bakery_processes.c -o bakery
./bakery
for i in $(seq 1 20); do ./bakery | tail -1; done

gcc mutex_processes.c -o mutex -pthread
time ./mutex

gcc dining_philosophers.c -o dining -pthread
./dining | tail -3

gcc deadlock_detection.c -o detect
./detect

gcc bankers_algorithm_multi.c -o bankm
./bankm
```

**Why output alone is not proof.** A bakery run can print 30000 even with a broken doorway; a mutex run can print 2000 with a mutex that is not process-shared if contention is low; a dining run can finish without ever testing the deadlock window. The algorithm/proof and targeted fault injection are the evidence.

## Q21. Debug these Lab 10 symptoms.

| Symptom | Likely cause | Fix |
|---|---|---|
| Bakery total short | Removed/incorrect choosing wait; child died; counter not shared | Restore doorway; check child status; verify `MAP_SHARED` |
| Bakery hangs | A process died with `choosing[i]=1` or `number[i]` held; spin never exits | Kill stale children; add timeout; inspect flags with gdb |
| Bakery prints 30000 but overlap detector shows >1 | Doorway race; memory ordering | Restore `choosing` wait and barriers/atomics; add delay to expose |
| Mutex total short | Mutex not process-shared; lock not covering whole RMW | Set attr; move delay inside lock |
| Mutex hangs | Process died holding lock; lock order cycle | Robust mutex/timeout; inspect owner; avoid nested locks |
| `pthread_mutex_lock` returns `EINVAL` | Mutex not initialized or wrong attr | Init before use; check return |
| Dining hangs | `sem_wait(s[i])` inside mutex; state not updated; wrong initial sem | Release mutex before wait; check `test`; init s[i]=0 |
| Dining `eating_now` 3 | `test` called without mutex; state race | Lock around all state transitions |
| Detection reports no deadlock but system hangs | Detector uses stale data; process blocked outside modeled resources | Refresh R/C/A; check actual waits (`/proc`, gdb) |
| Detection reports a process not in a cycle | It cannot finish because a cycle member holds its resource | Explain “un-finishable” vs “cycle member” |
| Recovery loops forever | Killed process not zeroed; cycle not broken; victim selection repeats | Zero C and R; choose a cycle member; track killed set |
| Banker says safe but later deadlocks | Requests exceed Max/Need, or state not updated/rolled back correctly | Enforce `req <= Need`, update all three arrays, check after each grant |
| Banker says unsafe for a valid request | Used Request instead of Need; arithmetic error; state already changed | Use Need; trace Work; roll back failed grants |
| Different safe order than expected | Safe sequences are not unique | Check the fit condition; any valid order is correct |
| `sem_init` fails | `-pthread` missing; invalid pshared value | Compile/link with `-pthread`; use 1 for shared |
| `mmap` returns `MAP_FAILED` | Wrong flags/size; resource limit | Check `perror`, `sizeof(*sh)`, `MAP_SHARED` |

**Debug commands.**

```bash
ps -ef | grep -E 'bakery|dining|mutex'
gdb -p PID
# (gdb) info threads
# (gdb) thread apply all bt
# (gdb) p sh->choosing
# (gdb) p sh->number

strace -f -e trace=clone,futex,wait4 ./bakery
strace -f -e trace=clone,futex,semop ./dining
cat /proc/PID/status | grep -E 'State|Threads'
cat /proc/PID/wchan
```

**For a hung philosopher**, inspect `state[]`, each `s[i]` value (via `/dev/shm` or gdb), and who holds `mutex`. A semaphore value of 0 with a HUNGRY philosopher means it is waiting for a neighbor; a value >0 with no waiter means a lost wakeup or wrong post.

**For a hung bakery**, print `choosing[]`, `number[]`, and each process’s `me`. A nonzero `choosing` with no live owner is a crash; a nonzero `number` held by a dead process is a leak. The algorithm assumes processes do not die in the doorway or CS.

## Q22. Rapid fire.

| Question | Answer |
|---|---|
| Bakery doorway steps? | `choosing=1`; `number=1+max`; `choosing=0`. |
| Bakery wait condition? | Wait for `choosing[p]`, then `(number[p],p) < (number[i],i)`. |
| Tie-break? | Lower process index. |
| Why `choosing[]`? | Prevents comparing against a stale ticket during the doorway. |
| Bakery expected for 3×10000? | 30000. |
| Bakery expected for 8×10000? | 80000. |
| Bakery starvation? | No, with the full doorway; bounded waiting. |
| What if choosing wait removed? | Stale-ticket overlap/fairness loss; output may still be correct. |
| Mutex attr for processes? | `PTHREAD_PROCESS_SHARED`. |
| Where must the mutex live? | In shared memory, initialized before fork. |
| Waiter behavior? | Sleeps in kernel (futex); no CPU burn. |
| Real vs user time with long CS? | Real ~ sum of CS delays; user small. |
| Dining states? | THINKING, HUNGRY, EATING. |
| Semaphore initial values? | `mutex=1`, `s[i]=0`. |
| Why release mutex before `sem_wait(s[i])`? | Otherwise no one can change state; deadlock. |
| Max philosophers eating? | 2 of 5 (`floor(N/2)`). |
| Dining deadlock-free? | Yes (monitor); starvation not strictly guaranteed. |
| Detection uses? | Current Request. |
| Banker uses? | Need = Max - Allocation. |
| Detection algorithm? | `Work=A`; finish any `R[i] <= Work`; add `C[i]`; repeat. |
| Cycle with one instance? | Necessary and sufficient for deadlock. |
| Cycle with multiple instances? | Necessary, not sufficient. |
| Why B reported in seven-process graph? | It cannot finish because a cycle member holds T; detector reports all un-finishable. |
| Recovery in lab? | Kill deadlocked process with fewest held resources; add C to A; zero C/R. |
| Weakness of that policy? | May kill a non-cycle process (B) and not break the cycle immediately. |
| Safe vs unsafe? | Safe: some finish order for all; unsafe: none guaranteed. |
| Unsafe vs deadlocked? | Deadlocked is a subset; unsafe may still make progress. |
| Banker initial single-resource order? | B C A. |
| After A asks 1? | Unsafe; only B can finish; postponed. |
| Multi-resource initial order? | D E A B C (one valid order). |
| B asks scanner? | Granted; safe. |
| E asks scanner after? | Unsafe; postponed. |
| Full request algorithm order? | ERROR (Need) -> WAIT (Available) -> tentative -> safe -> GRANTED/DENIED + rollback. |
| `is_safe` returns? | True if all processes can finish; fills `seq`. |
| `Work` vs `Available`? | `Work` is a local copy for the what-if check. |
| `Finish`? | Marks a process the simulation has completed. |
| Safe sequence unique? | No. |
| One correct run proves? | No. |

## Last-minute checklist

- [ ] Can I write the bakery lock/unlock with the doorway and tie-break?
- [ ] Can I explain the stale-ticket counterexample without `choosing[]`?
- [ ] Can I set up a process-shared mutex and explain why it sleeps?
- [ ] Can I write the dining monitor and explain why mutex is released before `s[i]`?
- [ ] Can I prove at most 2 of 5 eat?
- [ ] Can I trace detection on both 3-process datasets and the 7-process graph?
- [ ] Can I explain why B is reported though not in the cycle?
- [ ] Can I write `is_safe` and trace `Work` / `Finish`?
- [ ] Can I compute Need and find a safe sequence for the multi-resource table?
- [ ] Can I explain safe vs unsafe vs deadlocked with the A=4/free=2 example?
- [ ] Can I list the recovery policy and its weakness?
- [ ] Can I distinguish detection (Request) from avoidance (Need)?
