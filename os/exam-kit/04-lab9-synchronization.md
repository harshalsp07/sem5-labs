# Lab 9 — Race conditions, critical sections and Peterson

**Sources:** [Lab 9 assignment](../lab9/LAB-9.pdf), [`race_condition.c`](../lab9/race_condition.c), [`version_a.c`](../lab9/version_a.c), [`version_b.c`](../lab9/version_b.c), [`version_c.c`](../lab9/version_c.c), [`peterson.c`](../lab9/peterson.c), [`peterson_no_wait.c`](../lab9/peterson_no_wait.c), [`peterson_processes.c`](../lab9/peterson_processes.c), and the [student report](../lab9/B24CS016_report.md).

**What this lab is really testing:** a shared counter is not protected just because it is in shared memory, and a program that prints the right total once is not proven correct. You must be able to draw the bad interleaving, name which critical-section property each broken version violates, and explain why `volatile` is not a lock.

## Concept map

```text
shared memory (mmap MAP_SHARED)
        │
        ├── counter++ is three steps: load, add, store
        │        two processes can interleave between any two steps
        │
        ├── critical section: the code that touches the shared data
        │
        └── entry/exit protocol: flags, turn, mutex, semaphore, atomics
```

| Term | Meaning |
|---|---|
| Race condition | The result depends on the timing/interleaving of concurrent accesses. |
| Critical section (CS) | Code that accesses a shared resource and must not be executed by two processes at once. |
| Mutual exclusion | At most one process in the CS at a time. |
| Progress | If the CS is free and someone wants in, one of the interested processes must eventually get in. |
| Bounded waiting | A process cannot be overtaken forever; there is a bound on how many others enter before it. |
| Lost update | Two processes read the same old value and both write the same new value; one update disappears. |
| Busy waiting | Spinning in a loop instead of blocking; burns CPU. |
| Atomic | Indivisible with respect to other operations; no interleaving in the middle. |

## Question map

| Questions | Topic |
|---|---|
| Q1–Q4 | Race program, lost update, `volatile`, shared vs private `mmap` |
| Q5–Q7 | Critical-section requirements, versions A/B/C |
| Q8–Q11 | Peterson code, proof, memory ordering, no-wait variant |
| Q12–Q14 | Comparison table, evidence, busy waiting |
| Q15–Q17 | Mutex/atomic alternatives, iteration counts, report tables |
| Q18–Q20 | Debugging, code variants, rapid fire |

## Q1. Run the race-condition program. What is expected, what is observed, and why?

**Prompt.** [`race_condition.c`](../lab9/race_condition.c) maps a shared `volatile int counter`, forks one child, and both parent and child call `increment_without_lock()` 1000 times.

```c
for (int i = 0; i < ITERATIONS; ++i) {
    int temp = sh->counter;   /* load */
    usleep(DELAY_US);         /* widen the window */
    sh->counter = temp + 1;   /* store */
}
```

**Expected:** `2 * 1000 = 2000`. **Observed on this machine / in the checked-in report:** values such as `1000`, `1002`, `1000`; the report also records `101` for 100 iterations and `2000` for the no-delay copy. The exact values depend on scheduling, CPU count, compiler, and system load.

| Run | Iterations/process | Expected | Observed (example) |
|---|---:|---:|---:|
| 1 | 1000 | 2000 | 1000 |
| 2 | 1000 | 2000 | 1002 |
| 3 | 1000 | 2000 | 1000 |
| ITERATIONS = 100 | 100 | 200 | 101 |
| No delay | 1000 | 2000 | 2000 |

**Why it happens.** `counter++` is not one machine instruction at the C level. It is:

```text
load  counter -> register
add   1
store register -> counter
```

`usleep` sits between the load and the store, so both processes can load the same value, both add one, and both store the same result.

```text
time   P0                         P1                         counter
 |     temp = counter (0)                                   0
 |                                temp = counter (0)         0
 |     counter = 0 + 1                                      1
 |                                counter = 0 + 1            1   <- P0's update lost
```

The final value can be far below 2000. It can even be as low as 1 in a pathological schedule, although with 1000 iterations and the delays you usually see hundreds or thousands. `1000` is a severe case where roughly half the updates are lost.

**Do not report only the worst run.** The lab explicitly asks for the expected value and **every** observed value. A table with `1000, 1002, 1000` is stronger evidence than “it printed 1000 once.” State that the value is nondeterministic.

## Q2. Draw a complete bad interleaving for one increment. What is a lost update?

**Answer.** For two processes P0 and P1, both incrementing a shared `counter` initially 5:

```text
P0: load counter -> 5
P1: load counter -> 5
P0: add 1 -> 6
P1: add 1 -> 6
P0: store 6 -> counter = 6
P1: store 6 -> counter = 6
```

Two increments happened, but the counter rose from 5 to 6, not 7. P0’s update was overwritten by P1’s store. That is a **lost update**.

A correct interleaving would be:

```text
P0: load 5, add 1, store 6
P1: load 6, add 1, store 7
```

or the reverse. The bad schedule is legal because there is no synchronization forcing the load–add–store to be indivisible.

**Why `usleep` makes it worse.** The delay is inside the critical section, between the load and the store. It gives the other process time to load the same old value. Removing the delay reduces the probability but does not remove the race: a context switch, an interrupt, or a compiler choice can still separate the steps. The code is wrong regardless of whether a particular run shows it.

**Exam sentence:** “The counter is a read–modify–write. Mutual exclusion must cover the whole read–modify–write, not just the store.”

## Q3. Does `volatile` make the counter thread-safe or process-safe? What does it actually guarantee?

**Answer.** No. `volatile` tells the compiler that the object may change outside the current flow of control, so it must not cache the value in a register across accesses; each read and write should actually happen. It does **not** provide:

- atomicity of `counter++`,
- mutual exclusion,
- a happens-before relation between processes,
- a CPU memory barrier,
- protection against two processes loading the same value.

```c
volatile int counter;
counter++;   /* still load, add, store; still interruptible */
```

In C11 terms, a data race is two conflicting accesses (at least one write) not ordered by synchronization. That is undefined behavior. `volatile` is not a synchronization operation and does not create the required ordering. The compiler may still reorder non-volatile accesses around volatile ones, and the CPU may reorder memory operations.

**Where `volatile` is appropriate:** a flag shared with a **signal handler** and typed `volatile sig_atomic_t`; a hardware register; a busy-wait flag where you only need the compiler to re-read it and you have separate barriers/atomics for ordering. It is not a substitute for a mutex or `_Atomic`.

**Correct fixes.**

```c
/* 1. Atomic counter: only works for a simple counter, not a general CS. */
#include <stdatomic.h>
atomic_int counter;
atomic_fetch_add_explicit(&counter, 1, memory_order_relaxed);

/* 2. Process-shared mutex: general critical section. */
pthread_mutex_t m;
pthread_mutexattr_t a;
pthread_mutexattr_init(&a);
pthread_mutexattr_setpshared(&a, PTHREAD_PROCESS_SHARED);
pthread_mutex_init(&m, &a);
pthread_mutex_lock(&m);
counter++;
pthread_mutex_unlock(&m);

/* 3. Process-shared binary semaphore. */
sem_t s;
sem_init(&s, 1, 1);
sem_wait(&s);
counter++;
sem_post(&s);
```

**Exam trap:** “I added `volatile`, so the compiler will not optimize the loop” is true but irrelevant. The bug is not caching; it is the interleaving.

## Q4. Why `mmap(MAP_SHARED | MAP_ANONYMOUS)`? What changes with `MAP_PRIVATE`, `malloc`, or mapping after `fork`?

**Answer.** `fork()` gives the child a copy-on-write view of the parent’s address space. Ordinary variables and `malloc` memory are **private** after fork: a write in the child causes a COW copy, so the parent does not see it. To share, the mapping must be created with `MAP_SHARED` **before** fork.

```c
SharedData *sh = mmap(NULL, sizeof *sh, PROT_READ | PROT_WRITE,
                      MAP_SHARED | MAP_ANONYMOUS, -1, 0);
if (sh == MAP_FAILED) { perror("mmap"); }
sh->counter = 0;
pid_t pid = fork();
```

| Setup | Child and parent see the same counter? | Typical observed total |
|---|---|---|
| `mmap(MAP_SHARED | MAP_ANONYMOUS)` before fork | Yes | Racy: ≤ 2000, often less |
| `mmap(MAP_PRIVATE | MAP_ANONYMOUS)` before fork | No; COW copies | Parent prints its own 1000; expected 2000 |
| `malloc` before fork | No; COW copies | Parent prints its own 1000 |
| Global/static variable | No; COW copies | Parent prints its own 1000 |
| `mmap` only in the child after fork | No; parent has no mapping | Child updates its own; parent’s value unchanged |
| `shmget`/`shmat` or POSIX `shm_open` + `mmap(MAP_SHARED)` | Yes | Shared, still racy without a lock |

**Why `MAP_ANONYMOUS`?** It creates a private anonymous mapping not backed by a file. With `MAP_SHARED`, the pages are shared across fork. It is the simplest way to get shared memory for related processes. For unrelated processes, use a named POSIX shared-memory object or System V shared memory.

**`mmap` error check.** `mmap` returns `MAP_FAILED` (`(void *)-1`), not `NULL`. `shmat` also returns `(void *)-1`; `malloc` returns `NULL`. Mixing these up is a common exam trap.

**`volatile` in the struct.** The checked-in struct uses `volatile int counter`. That forces actual loads/stores but does not make them atomic. The `volatile` on `flag`/`turn` similarly ensures the spin loop re-reads them; it does not provide ordering. Peterson needs barriers/atomics for a portable proof.

## Q5. State the three requirements for a critical-section solution. Which does strict alternation violate?

**Answer.** A correct solution must satisfy:

1. **Mutual exclusion:** if Pi is in its CS, no other process is in its CS.
2. **Progress:** if no process is in the CS and some want to enter, only the interested processes participate in the decision, and one of them must eventually enter; the decision cannot be postponed indefinitely.
3. **Bounded waiting:** after a process requests entry, there is a bound on the number of times other processes can enter before it.

**Strict alternation (Version A).**

```c
while (sh->turn != me) { }   /* entry */
int t = sh->cnt;
sh->cnt = t + 1;             /* critical section */
sh->turn = other;            /* exit */
```

- Mutual exclusion: **yes**. `turn` has one value, so only one process can be in the CS.
- Progress: **no**. If `turn == 0` and P0 stays in its remainder section forever, P1 spins forever even though the CS is free. The protocol forces alternation whether or not the other process wants to enter.
- Bounded waiting: **yes**, in the counting sense. Once P1 is waiting, P0 can enter at most once before `turn` becomes 1; then P1 enters. The problem is not starvation by repeated overtaking; it is being blocked by a non-participating process.

**Exam phrasing:** “Strict alternation satisfies mutual exclusion and bounded waiting but violates progress, because a process may be blocked by a turn value belonging to a process that is not interested.”

**Version A’s observed total.** The checked-in report shows `2000` for 1000 iterations. That is expected: with two processes both looping and the initial turn 0, they alternate, so every increment is protected. A correct total does not mean the algorithm is acceptable; it still fails progress. If one process did fewer iterations or stopped early, the other could hang.

## Q6. Version B (check-then-set): show the interleaving that breaks mutual exclusion.

**Version B.**

```c
while (sh->flag[other]) { }   /* entry: wait while other is interested */
sh->flag[me] = 1;             /* then declare interest */
int t = sh->cnt;
sh->cnt = t + 1;              /* critical section */
sh->flag[me] = 0;             /* exit */
```

**Bad interleaving.** Both flags start 0.

```text
P0: while (flag[1]) -> false
P1: while (flag[0]) -> false
P0: flag[0] = 1
P1: flag[1] = 1
P0: enter CS
P1: enter CS          <- both in the critical section
```

Each process checks the other’s flag **before** setting its own. Both can see 0 and then both set 1. The flag is set too late; it announces interest only after the decision to enter. This violates **mutual exclusion**. It does not necessarily deadlock, and it may still produce 2000 in a short run because the window is narrow. In the checked-in report, Version B printed 2000; that is not proof.

**Does it satisfy progress?** Usually yes: if the other flag is 0, a process enters; if the other flag is 1, it waits until the other leaves. There is no permanent block unless a process dies while its flag is set. **Bounded waiting?** Not guaranteed; one process can repeatedly win the check/set race and the other can starve.

**How to expose it in a test.** Add a delay between the check and the set in a copy:

```c
while (sh->flag[other]) { }
usleep(1000);              /* widen the window */
sh->flag[me] = 1;
```

Then both processes see 0, sleep, set their flags, and enter together. The counter total may still look plausible if the CS is tiny, so also print inside the CS with a shared “inside” counter to observe overlap.

**Fix.** Set the flag **before** checking, and add a tie-break (`turn`) so both cannot wait forever. That is Peterson.

## Q7. Version C (set-then-wait): show the deadlock.

**Version C.**

```c
sh->flag[me] = 1;             /* declare interest first */
while (sh->flag[other]) { }   /* then wait for the other */
int t = sh->cnt;
sh->cnt = t + 1;
sh->flag[me] = 0;
```

**Deadlock interleaving.**

```text
P0: flag[0] = 1
P1: flag[1] = 1
P0: while (flag[1]) -> true, spin
P1: while (flag[0]) -> true, spin
```

Both have declared interest and both wait for the other to clear. Neither can reach the exit section to clear its flag. This is a **deadlock** (both blocked forever); the program hangs. It satisfies mutual exclusion (if both set before checking, neither enters; if one enters before the other sets, the other waits) but violates **progress** and cannot satisfy bounded waiting in the deadlocked run.

**Testing.** Use `timeout` so the lab machine does not hang:

```bash
timeout 5 ./version_c
echo "exit status: $?"    # 124 means timeout
```

**Fix.** Add `turn`: each process sets its flag, then gives the turn to the other, and waits only if the other is interested **and** holds the turn. Peterson’s `while (flag[other] && turn == other)` breaks the symmetry.

**Exam trap:** Version C may print 2000 if one process finishes all its iterations before the other sets its flag. That is exactly why a single successful run is not proof. The checked-in report shows 2000 for Version C; the deadlock is still possible. Force it with a `usleep` after `flag[me] = 1` and before the while loop.

## Q8. Write Peterson’s algorithm and label its sections.

**Answer.** For two processes, `me` is 0 or 1, `other = 1 - me`.

```c
/* Entry section */
sh->flag[me] = 1;          /* I want to enter */
sh->turn = other;          /* but you get priority if we both want it */
while (sh->flag[other] && sh->turn == other) {
    /* busy wait */
}

/* Critical section */
int t = sh->cnt;
sh->cnt = t + 1;

/* Exit section */
sh->flag[me] = 0;          /* I am done */
```

**Shared state.**

```c
typedef struct {
    volatile int cnt;
    volatile int flag[2];
    volatile int turn;
} shared_t;
```

Initialize `cnt = 0`, `flag[0] = flag[1] = 0`, `turn = 0` **before** `fork()`. The mapping must be `MAP_SHARED | MAP_ANONYMOUS`.

**A concrete trace.** P0 enters first, P1 wants to enter while P0 is in the CS:

```text
P0: flag[0]=1, turn=1, checks flag[1] (0) -> enters CS
P1: flag[1]=1, turn=0, checks flag[0]=1 and turn==0 -> waits
P0: finishes, flag[0]=0
P1: rechecks flag[0]=0 -> enters CS
```

Both want to enter at the same time:

```text
P0: flag[0]=1, turn=1
P1: flag[1]=1, turn=0
P0: checks flag[1]=1 and turn==1 -> waits
P1: checks flag[0]=1 and turn==0? turn is 0, so it does NOT wait -> enters
```

The last writer of `turn` gives the other process priority; one of them enters, so no deadlock.

**Why both flags can be 1 without both entering.** The `turn` test is the tie-break. If both flags are 1, exactly one sees `turn == other` and waits; the one that sees `turn != other` enters.

## Q9. Prove Peterson satisfies mutual exclusion, progress and bounded waiting.

**Mutual exclusion.** Suppose P0 and P1 are both in the CS. Then both `flag[0]` and `flag[1]` are 1. Consider the last write to `turn`.

- If the last write is P0’s `turn = 1`, then P0’s check after that write sees `flag[1] == 1` and `turn == 1`, so P0 waits; it cannot enter after that write. P1 may enter. For P0 to be in the CS, it must have entered before P0’s last write, which is impossible because the write is in P0’s entry section before its CS. Contradiction.
- If the last write is P1’s `turn = 0`, the symmetric argument shows P1 cannot enter after it.

Therefore both cannot be in the CS. (Equivalently: the process that wrote `turn` last is the one that will wait if the other is interested.)

**Progress.** If the other process is not interested (`flag[other] == 0`), a process sets its flag, sets turn, sees `flag[other] == 0`, and enters immediately. If both are interested, the last write to `turn` makes one of them see `turn != other`; that one enters. The decision is not postponed indefinitely: at least one of the interested processes enters.

**Bounded waiting.** Suppose P1 wants to enter. After P1 sets `flag[1] = 1`, P0 can enter at most once before P1 enters. When P0 exits, it sets `flag[0] = 0`, so P1’s condition becomes false and P1 enters. If P0 tries to re-enter before P1, P0 sets `turn = 1`; then P1 sees `turn == 1` (its own turn? Let P1’s `other` is 0; P1 waits while `flag[0] && turn == 0`. P0 sets turn=1, so P1’s condition is false) and P1 enters. Thus P1 is not overtaken forever.

**Scope.** Peterson is for **two** processes. For N processes, use the bakery algorithm (Lab 10), a mutex, or a semaphore. Peterson also assumes sequentially consistent memory or appropriate atomics/fences; see Q10.

**Exam answer structure:** state the algorithm, prove ME by contradiction using the last `turn` write, prove progress by cases (other not interested / both interested), prove bounded waiting by “at most one entry by the other after my flag is set.”

## Q10. Is Peterson correct with plain `volatile`? What memory ordering does it need?

**Answer.** The C standard does not guarantee it. Peterson’s proof assumes that the flag and turn operations become visible to the other process in program order, and that the compiler does not reorder them. `volatile` only prevents some compiler optimizations; it does not provide inter-thread/process happens-before, and the CPU may reorder loads and stores. On x86 with a strongly ordered memory model it often works in practice, which is why the lab program prints 2000. On a weakly ordered CPU (ARM, POWER), or after aggressive compiler optimization, it can fail.

**Portable C11 version.** Use `_Atomic int` for `flag` and `turn` and `memory_order_seq_cst` for the simplest correct ordering.

```c
#include <stdatomic.h>

typedef struct {
    atomic_int counter;
    atomic_int flag[2];
    atomic_int turn;
} shared_t;

static void worker(shared_t *sh, int me)
{
    int other = 1 - me;
    for (int i = 0; i < N; ++i) {
        atomic_store_explicit(&sh->flag[me], 1, memory_order_seq_cst);
        atomic_store_explicit(&sh->turn, other, memory_order_seq_cst);

        while (atomic_load_explicit(&sh->flag[other], memory_order_seq_cst) &&
               atomic_load_explicit(&sh->turn, memory_order_seq_cst) == other) {
            /* spin */
        }

        atomic_fetch_add_explicit(&sh->counter, 1, memory_order_relaxed);

        atomic_store_explicit(&sh->flag[me], 0, memory_order_seq_cst);
    }
}
```

All `flag`/`turn` operations are `seq_cst`; the counter can be relaxed because it is protected by the CS. In practice, `_Atomic int` is lock-free on mainstream platforms; check `atomic_is_lock_free` if the answer needs to be portable. If the atomic type is not lock-free, it may use a lock, which is still correct but may not be async-signal-safe.

**A simpler correct answer for the exam:** “Use a process-shared `pthread_mutex` or a binary semaphore. Peterson is a teaching algorithm; `volatile` is not a substitute for atomics or a lock.” If asked specifically about memory ordering, mention acquire/release or seq_cst and the fact that `volatile` is not a barrier.

**What can go wrong without ordering.** The store `flag[me] = 1` might become visible after the store `turn = other`; the other process could see `turn` but not `flag`, or vice versa, and both could pass the while loop. The compiler could also keep `flag[other]` in a register and never re-read it; `volatile` prevents that particular optimization but not CPU reordering. A full fence (`__sync_synchronize`, `atomic_thread_fence(memory_order_seq_cst)`) around the entry can help, but using atomics is cleaner.

## Q11. What happens in `peterson_no_wait.c`? Why is it not a solution?

**Answer.** [`peterson_no_wait.c`](../lab9/peterson_no_wait.c) keeps the entry writes but removes the `while` loop:

```c
sh->flag[me] = 1;
sh->turn = other;
/* no wait */
int t = sh->cnt;
sh->cnt = t + 1;
sh->flag[me] = 0;
```

The flags and turn are set but never consulted. There is no mutual exclusion: both processes can be in the CS at the same time. It is equivalent to the original race with two extra stores.

**Observed total.** The report records 2000 for one run. That is not surprising: with no delay and a tiny CS, one process may finish before the other starts, or the scheduler may not interleave the load/store. It does not prove correctness. Add a delay between the load and store, or run under load, and the total drops. The algorithm has no mechanism to prevent overlap, so it cannot be correct regardless of the observed number.

**Exam point:** “Removing the wait removes the only thing that enforces mutual exclusion. The flags are now decoration.” This variant is useful to show that setting flags is not enough; the wait and the turn condition are the protocol.

## Q12. Compare the race program and all four synchronization attempts.

| Version | Entry | Exit | ME? | Progress? | Bounded waiting? | Typical observed |
|---|---|---|---|---|---|---|
| Race | none | none | No | — | — | 1000, 1002, 1000 |
| A: strict alternation | `while (turn != me);` | `turn = other;` | Yes | **No** | Yes | 2000 |
| B: check-then-set | `while (flag[other]); flag[me]=1;` | `flag[me]=0;` | **No** | Usually | Not guaranteed | 2000 (window narrow) |
| C: set-then-wait | `flag[me]=1; while (flag[other]);` | `flag[me]=0;` | Yes | **No (deadlock)** | No in deadlock | 2000 or hang |
| Peterson | `flag[me]=1; turn=other; while (flag[other] && turn==other);` | `flag[me]=0;` | Yes | Yes | Yes | 2000 |
| Peterson no wait | flags/turn set, no loop | `flag[me]=0;` | **No** | — | — | 2000 (not proof) |

**How to read the table.** A “Yes” in ME does not mean the algorithm is acceptable: A and C both have ME but fail progress. B has progress but no ME. Peterson is the first one that satisfies all three. The observed total is not a correctness column; it is evidence from one schedule.

**Why A and C can print 2000.** A alternates correctly when both processes are active; C may avoid the both-flags-set window if one process runs to completion first. A correct total from a flawed algorithm is the central lesson of the lab.

## Q13. Why is one correct run not a proof? How would you test a synchronization program properly?

**Answer.** A concurrent program has many possible interleavings. One run samples one schedule. A bug that requires a rare interleaving can stay hidden for thousands of runs, then appear under load, on a different CPU count, or with a different compiler optimization. The absence of an observed failure is not a proof of mutual exclusion.

**Testing strategy.**

1. **Run many times.** At least 20–100 runs; record every result, not just the failures.
2. **Force interleaving.** Pin both processes to one CPU (`taskset -c 0`) so they compete for time slices. Add `usleep`/`sched_yield` at critical points in a copy to widen windows. Compile both `-O0` and `-O2`.
3. **Vary the workload.** 100, 1000, 10000 iterations; vary the CS delay.
4. **Use a detector.** Add a shared `inside` counter: increment on entry, decrement on exit, and assert it never exceeds 1. This directly tests ME instead of inferring it from the final total. A lost update can be masked by a compensating schedule; an overlap counter is harder to fool.
5. **Check progress/liveness.** Use `timeout` to catch deadlock (Version C, wrong lock order). A hung process is a failure.
6. **Use a reference.** Compare against a known-correct mutex/atomic version with the same workload. If the counter differs, the candidate is wrong.
7. **Use tools.** ThreadSanitizer (`-fsanitize=thread`) finds data races in **threads**, but it does not see races between **processes** sharing `mmap`; do not claim TSan validated the process program. Helgrind has the same limitation. `strace -f` shows scheduling/syscalls but not memory races. A formal argument (ME/progress/bounded waiting) is still required.
8. **Inspect the code.** A proof of the algorithm is stronger than any finite test run. State the invariant and the three properties.

**A good lab answer:** “A single run only shows that this schedule did not lose an update. To gain confidence I would run many schedules, add an overlap detector, force a single CPU, and still rely on the algorithm’s proof for correctness.”

**What can mask a bug.** The final counter may be correct even if two processes overlapped, because the increments happened to serialize at the memory bus. Conversely, a lost update can occur with no visible overlap in the source. Test the property (ME), not just the output.

## Q14. Why is busy waiting a problem? What is `sched_yield` for? What is priority inversion?

**Answer.** A busy-wait loop repeatedly reads a shared variable and burns CPU cycles while it could be sleeping. On a single-core system, a spinner can consume its whole time slice; if the process it waits for has lower priority, the spinner may prevent it from running (priority inversion). On a multicore system, the spinner occupies a core that another process could use.

`sched_yield()` asks the scheduler to run another runnable process. It reduces the harm but does not eliminate it: the spinner is still runnable and will be scheduled again, and frequent yields add system-call overhead. It is not a synchronization primitive.

**Priority inversion.** A low-priority process L holds a lock needed by high-priority H. A medium-priority process M becomes runnable and preempts L. H waits for L, but L cannot run because M keeps running. H is effectively blocked by M, which is lower priority. Solutions: **priority inheritance** (L temporarily inherits H’s priority), **priority ceiling**, or avoiding long critical sections. This is a real-time systems topic; the lab’s mutex blocks in the kernel and does not spin, which avoids the CPU burn but not priority inversion.

**Peterson vs mutex.** Peterson spins; a mutex blocks the waiter in the kernel (futex on Linux). For a long CS, mutex is far better. For a very short CS on a multicore machine, a spinlock can be cheaper than sleeping, but only if the wait is expected to be brief and the critical section is short. The lab’s `mutex_processes.c` comment says it explicitly: “A waiting process SLEEPS, it does not spin.”

**Starvation vs deadlock.** A spinner can starve if the other process never releases; a deadlock is a cycle where none can proceed. Bounded waiting is the property that rules out starvation.

## Q15. Implement the same counter with a process-shared mutex and with atomics. Which is correct for a general critical section?

**Process-shared mutex.**

```c
typedef struct {
    int counter;
    pthread_mutex_t mutex;
} SharedData;

SharedData *sh = mmap(NULL, sizeof *sh, PROT_READ | PROT_WRITE,
                      MAP_SHARED | MAP_ANONYMOUS, -1, 0);

pthread_mutexattr_t attr;
pthread_mutexattr_init(&attr);
pthread_mutexattr_setpshared(&attr, PTHREAD_PROCESS_SHARED);
pthread_mutex_init(&sh->mutex, &attr);
/* attr can be destroyed after init */

/* in each process */
pthread_mutex_lock(&sh->mutex);
sh->counter++;
pthread_mutex_unlock(&sh->mutex);
```

Compile with `-pthread`. The mutex object lives in the shared mapping, and `PTHREAD_PROCESS_SHARED` must be set **before** `pthread_mutex_init`. Without it, the mutex is only valid between threads of one process; using it across processes is undefined and may appear to work.

**Atomics.**

```c
#include <stdatomic.h>
typedef struct { atomic_int counter; } SharedData;
atomic_fetch_add_explicit(&sh->counter, 1, memory_order_relaxed);
```

This is correct for a counter because the operation is a single atomic read–modify–write. It is **not** a general critical-section solution: if the CS updates two fields that must change together, two atomic increments do not make the pair atomic. Use a mutex for the invariant.

**Binary semaphore.**

```c
sem_t s;
sem_init(&s, 1, 1);   /* 1 = process-shared, initial 1 */
sem_wait(&s);
sh->counter++;
sem_post(&s);
```

A semaphore has no ownership: any process can `sem_post`, even one that never waited. A mutex is owned by the locker and (by default) must be unlocked by the same thread/process. For mutual exclusion, either works; for “only the owner unlocks,” a mutex is the better model.

**Which to use in the exam?** “A process-shared mutex for a general critical section; an atomic for a single counter; a semaphore when I need to count resources or signal between processes.” Mention `-pthread` and the attribute.

**Robustness.** If a process dies while holding a mutex, other processes may block forever. A robust mutex (`PTHREAD_MUTEX_ROBUST`) can return `EOWNERDEAD` to the next locker so it can repair state. This is beyond the lab but a good viva point.

## Q16. What changes when you set `ITERATIONS` to 100 or remove the delay?

**Answer.** Fewer iterations mean fewer chances to hit the bad window, but the race is still present. The checked-in report records `101` for 100 iterations (expected 200), which is a clear loss. Removing `usleep` narrows the window and may produce 2000 on a lightly loaded machine, but it does not make the load–add–store atomic. A context switch can still occur between the load and the store; the compiler can still emit separate instructions.

| Change | Effect on observed total | Effect on correctness |
|---|---|---|
| `ITERATIONS = 100` | Closer to expected, but still can lose | None; race remains |
| Remove `usleep` | Often 2000; fewer visible losses | None; race remains |
| `-O2` | May change timing and code generation | None; race remains, and compiler reordering may make it worse |
| Single CPU (`taskset`) | Different interleaving; may hide or expose | None |
| Add delay inside CS | More losses | Worsens the symptom, not the cause |
| `volatile` | Forces loads/stores | Does not make `++` atomic |

**Exam sentence:** “Reducing the window changes the probability, not the correctness. A race is a property of the code, not of the observed schedule.”

**Why 100 iterations can still lose.** The scheduler may preempt exactly between the load and the store; with a 10 µs delay, the other process has plenty of time. Even without an explicit delay, an interrupt or a time slice can separate the instructions. The probability is lower, not zero.

## Q17. Build the observation tables the lab asks for.

**Hands-on 1.**

| Run | Iterations/process | Expected total | Observed total |
|---|---:|---:|---:|
| 1 | 1000 | 2000 | 1000 |
| 2 | 1000 | 2000 | 1002 |
| 3 | 1000 | 2000 | 1000 |
| 4 | 100 | 200 | 101 |
| 5 (no delay) | 1000 | 2000 | 2000 |

**Hands-on 2 and 3.**

| Version | N per process | Expected | Observed | Notes |
|---|---:|---:|---:|---|
| Race, run 1 | 1000 | 2000 | 1000 | Delay widens the window |
| Strict alternation | 1000 | 2000 | 2000 | ME holds; progress fails |
| Check-then-set | 1000 | 2000 | 2000 | ME can fail; window narrow |
| Set-then-wait | 1000 | 2000 | 2000 or hang | Deadlock possible |
| Peterson | 1000 | 2000 | 2000 | ME/progress/bounded waiting |
| Peterson, 100 | 100 | 200 | 200 | Same algorithm |
| Peterson no wait | 1000 | 2000 | 2000 | No ME; observed value not proof |

**How to present it.** Include the compiler command, CPU count (`nproc`), and whether you pinned the processes. State that observed values vary. A table with only “2000” for every correct-looking version is suspicious if it omits the race's bad runs; the lab explicitly wants every observed value, including the uninteresting ones.

**A stronger table.** Add an `overlap` column: increment a shared `inside` counter on entry, decrement on exit, and record the maximum. Peterson should show max 1; Version B should eventually show 2 with a widened window; Version C should show 0 and hang (or 1 then hang). This directly tests mutual exclusion rather than inferring it from the final total.

## Q18. Debug these synchronization symptoms.

| Symptom | Likely cause | Fix |
|---|---|---|
| Counter is always 2000 but the algorithm is flawed | Bad interleaving not exercised; narrow window | Add delays, pin to one CPU, use an overlap counter, reason about the code |
| Counter is less than expected | Lost update; CS not protected | Mutex/atomic; check entry/exit paths |
| Program hangs immediately | Version C both flags set; lock-order deadlock; a process died holding a lock | `timeout`, `gdb -p`, inspect flags/lock owner; fix protocol |
| Program hangs after one process exits | Other spins on a flag never cleared; `turn` never changes | Ensure exit clears flags; bounded waiting |
| `mmap` returns `MAP_FAILED` | Wrong size/protection/flags; resource limit | Check `perror`, size, `MAP_SHARED` |
| Child sees a different counter | `MAP_PRIVATE`, `malloc`, or mapping after `fork` | Use `MAP_SHARED` before fork |
| `pthread_mutex_lock` hangs across processes | Mutex not `PTHREAD_PROCESS_SHARED`, or attr not initialized | Set pshared before init; verify mapping |
| `sem_wait` hangs | Wrong initial value, missing post, process died | Check init (`1` for shared), ensure every wait has a post |
| Total is higher than expected | Multiple increments per iteration; loop bound wrong; shared state not reset between runs | Check `N`, initialization, and output |
| Different totals on repeated runs | Race is real | This is expected; fix the code, do not chase a stable number |
| `volatile` loop never exits | Flag not actually updated, or wrong address | Print addresses/flags; use `volatile sig_atomic_t` for signals |
| Compiler warns “volatile qualifier has no effect” | Casting away volatile or passing by value | Keep the shared object volatile/atomic; do not copy it |

**Debugging commands.**

```bash
timeout 5 ./version_c; echo $?
taskset -c 0 ./race_condition
for i in $(seq 1 50); do ./peterson | tail -1; done | sort | uniq -c
gcc -O0 -g -fsanitize=address,undefined race_condition.c -o race_asan
gdb -p $(pgrep -n peterson)    # then: thread apply all bt, info threads
strace -f -e trace=clone,futex,mmap,munmap ./peterson
```

**`-fsanitize=thread` caveat.** TSan instruments threads in one process. The lab uses `fork` and shared `mmap`; TSan does not track cross-process memory races. Do not claim “TSan says it is clean” for the process version. For a thread version of Peterson, TSan is useful.

## Q19. Code-reading traps and variants.

**Trap 1: missing braces or a stray semicolon.**

```c
while (sh->flag[other] && sh->turn == other);  /* empty body: correct for a spin */
```

A semicolon after `while` is intentional here, but a semicolon after `if` is usually a bug. Always put the empty body on its own line or use `{ }` to make the intent clear.

**Trap 2: `if` instead of `while` in a wait.** A condition can change; `if` checks once and may enter too early. Spin/wait with `while`.

**Trap 3: initializing after `fork`.** If each process sets `turn = me` after fork, they can disagree; initialize shared state before fork.

**Trap 4: `flag` size.** `flag[2]` for two processes. Indexing with `me` where `me` is 0/1; `other = 1 - me`.

**Trap 5: `turn` semantics.** In Peterson, `turn` is set to `other`, not `me`. Setting it to `me` changes the algorithm and can break progress/ME.

**Trap 6: using `counter++` under Peterson but reading it outside.** All accesses to the shared counter must be inside the CS, including debug prints that read it.

**Trap 7: `fork` in a loop.** For N processes, the parent must not call `worker` after the loop unless intended; each child should run its own worker and `_exit`. The bakery lab forks N children and the parent only waits.

**Trap 8: `wait` vs `waitpid`.** `wait(NULL)` reaps any child; in a program with multiple children and per-child results, use `waitpid(pid, ...)`.

**Trap 9: `exit` in a child.** `exit` flushes inherited stdio buffers and runs `atexit` handlers; use `_exit` after fork in a child that should not duplicate output.

**Trap 10: `volatile` on a struct pointer.** `volatile shared_t *sh` makes the pointed-to struct volatile; `shared_t *volatile sh` makes the pointer volatile. The checked-in code uses `volatile` fields, which is the right intent, but still not atomic.

**Trap 11: `usleep` return value.** `usleep` can return early on a signal; do not use it as a synchronization primitive. `nanosleep` with `EINTR` handling is better.

**Trap 12: printing inside the CS.** `printf` is slow and can change timing; it also may be interrupted. For a clean measurement, count overlaps and print after the loop.

**Trap 13: expected total overflow.** `int` is fine for 2000/30000, but for large N use `long long` and an atomic type. The bakery’s `counter` is `volatile int`; 8×10000 is fine.

**Trap 14: `mmap` length.** Use `sizeof(*sh)`, not `sizeof(sh)` (pointer size). `mmap` length 8 would map only part of the struct and the rest would fault or corrupt.

## Q20. Rapid fire.

| Question | Answer |
|---|---|
| What is a race condition? | Result depends on interleaving of concurrent accesses. |
| What is a critical section? | Code that accesses shared data and must be mutually exclusive. |
| Three requirements? | Mutual exclusion, progress, bounded waiting. |
| Does strict alternation satisfy progress? | No; a non-interested process can block the other. |
| Does check-then-set satisfy ME? | No; both can check before setting. |
| Does set-then-wait deadlock? | Yes, if both set before checking. |
| Peterson for how many processes? | Two. |
| Peterson entry writes? | `flag[me]=1; turn=other;`. |
| Peterson wait condition? | `while (flag[other] && turn == other)`. |
| Peterson exit? | `flag[me]=0;`. |
| Why does Peterson avoid deadlock? | `turn` breaks the symmetry; one sees `turn != other`. |
| Why does Peterson avoid starvation? | After I signal interest, the other can enter at most once before me. |
| Is `volatile` a lock? | No. |
| What does `volatile` do? | Forces actual loads/stores; no atomicity/ordering. |
| Correct counter primitive? | `atomic_fetch_add` or a mutex. |
| Process-shared mutex attribute? | `PTHREAD_PROCESS_SHARED`. |
| Semaphore init for shared binary lock? | `sem_init(&s, 1, 1)`. |
| `mmap` flags for related processes? | `MAP_SHARED | MAP_ANONYMOUS` before `fork`. |
| `MAP_PRIVATE` effect? | COW; child changes are not visible to parent. |
| `mmap` error value? | `MAP_FAILED`. |
| `shmat` error value? | `(void *)-1`. |
| Lost update? | Two read same old value, both write same new value. |
| Why remove `usleep` not a fix? | Narrows window; race remains. |
| Why one run not proof? | It samples one schedule; bug may be rare. |
| Busy waiting cost? | Burns CPU; can starve/priority-invert. |
| `sched_yield`? | Hint to run another process; not synchronization. |
| Priority inversion? | Low-priority holder blocks high-priority waiter; medium-priority runs. |
| Deadlock vs starvation? | Deadlock: cycle, none progresses. Starvation: someone is indefinitely overtaken. |
| Atomic counter vs mutex? | Atomic for one indivisible update; mutex for a multi-field invariant/CS. |
| `counter++` atomic? | No. |
| `-pthread` needed for? | POSIX threads/mutex/semaphore APIs. |
| Where is the shared struct? | In `mmap(MAP_SHARED)`; not on each process’s private stack. |

## Last-minute checklist

- [ ] Can I draw the lost-update schedule in five lines?
- [ ] Can I explain why `volatile` is not enough?
- [ ] Can I name the property each of A/B/C violates?
- [ ] Can I write Peterson and label entry/CS/exit?
- [ ] Can I prove ME using the last `turn` write?
- [ ] Can I explain progress and bounded waiting in one sentence each?
- [ ] Can I set up a process-shared mutex and a binary semaphore?
- [ ] Can I explain why one run is not proof and what I would test instead?
- [ ] Can I describe `MAP_SHARED` vs `MAP_PRIVATE` after `fork`?
- [ ] Can I debug a hang with `timeout`, `gdb`, and `strace`?
