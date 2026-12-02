# Lab 5 — Pipes, shared memory and bounded buffers

**Sources:** [Lab 5 assignment](../lab-5/LAB_5.pdf), [`pipe.c`](../lab-5/lab5_solutions/pipe.c), [`job_producer.c`](../lab-5/lab5_solutions/job_producer.c), [`job_consumer.c`](../lab-5/lab5_solutions/job_consumer.c), [bounded-buffer demos](../lab-5/), and the extra practice programs in [`lab5_solutions/problem1`](../lab-5/lab5_solutions/problem1/) through [`problem4`](../lab-5/lab5_solutions/problem4/).

**What this lab is really testing:** IPC is not just “share bytes”. You must know who owns each descriptor, when EOF happens, what is synchronized, and which side can block.

## Concept map

```text
pipe:          process A ──write fd──► kernel buffer ──read fd──► process B
               one direction per pipe; two pipes for a conversation

shared memory: process A ──► same physical pages ◄── process B
               fast, but no mutual exclusion by itself

semaphore:     counter + wait/post; used to reserve slots/items or protect a section
```

| Primitive | Good for | Main trap |
|---|---|---|
| Pipe | Related processes, byte stream, one direction | Forgetting to close unused ends; one read is not one message |
| Shared memory | Large structured data, zero-copy sharing | Data races; no built-in synchronization |
| Semaphore | Counting slots/items; process-shared locking | Wrong initial value or wait order; `EINTR` |
| `waitpid` | Reaping children and getting exit status | Waiting before draining a full pipe can deadlock |

## Question map

| Questions | Topic |
|---|---|
| Q1–Q5 | Two-pipe arithmetic, FD tables, EOF, blocking, message boundaries |
| Q6–Q10 | Priority scheduler, shared-memory lifecycle, POSIX vs SysV, bounded buffer |
| Q11–Q15 | Ring-buffer details, races, termination, barber/event patterns, job structs |
| Q16–Q19 | Testing, `waitpid`, common errors, rapid fire |

## Q1. Implement the two-pipe arithmetic program and draw its descriptor table.

**Prompt.** Parent reads two integers, sends them to the child through a pipe, child computes sum/difference/product, sends the results back through a second pipe, parent prints them.

**Answer.** Create both pipes **before** `fork()`, so the child inherits all four descriptors. Then each process closes the ends it does not need.

| Process | `p2c[0]` (read request) | `p2c[1]` (write request) | `c2p[0]` (read reply) | `c2p[1]` (write reply) |
|---|---|---|---|---|
| Parent | close | **keep / write** | **keep / read** | close |
| Child | **keep / read** | close | close | **keep / write** |

```text
parent:  close(p2c[0]); close(c2p[1]);
         write_all(p2c[1], &request, sizeof request);
         close(p2c[1]);
         read_exact(c2p[0], &response, sizeof response);
         close(c2p[0]);
         waitpid(child, ...);

child:   close(p2c[1]); close(c2p[0]);
         read_exact(p2c[0], &request, sizeof request);
         close(p2c[0]);
         response = compute(request);
         write_all(c2p[1], &response, sizeof response);
         close(c2p[1]);
         _exit(status);
```

**Why fixed-size structs?** A pipe is a byte stream. If the parent writes `sizeof(Request)` bytes and the child reads exactly that many, the boundary is preserved. A single `read` might return part of the struct, so use `read_exact` (loop). A single `write` might be partial, so use `write_all`.

**Example.** `7 3` gives `sum = 10`, `difference = 4`, `product = 21`.

**Do not use `scanf` inside the child.** The child should read the binary message, not compete for the terminal input. The parent reads user input and serializes it.

The complete version is [`code/pipe_arith.c`](code/pipe_arith.c); the checked-in version is [`lab-5/lab5_solutions/pipe.c`](../lab-5/lab5_solutions/pipe.c).

## Q2. Why must you close the unused pipe ends? How does EOF actually happen?

**Answer.** A pipe has one read end and one write end. `read` returns `0` (EOF) only when **all** open descriptors that refer to the write end are closed. After `fork`, both processes have copies of both ends. If the child keeps `p2c[1]` open, the parent’s read on `p2c[0]` will never see EOF, even after the parent closes its own writer.

```text
parent: p2c[1] ─┐
child:  p2c[1] ─┴──► same pipe; EOF waits for both to close
```

The same rule applies to the reply pipe. Close every unused end as soon as possible.

**Consequences.**
- If the parent waits for the child before reading a large reply, the child may block writing once the pipe fills. The parent is waiting for the child, and the child is waiting for the parent: deadlock.
- If the parent does not close `p2c[1]` before waiting for EOF on `p2c[0]`, it waits forever on its own open writer.
- `close` in one process does not close the other process’s copy.

**Exam sentence:** “EOF is a property of the pipe, not of one descriptor: it occurs when the last write-end descriptor is closed.”

## Q3. What are the guarantees of `read`/`write` on a pipe?

**Answer.**

- A pipe is an ordered byte stream. Bytes arrive in the order written.
- `read(fd, buf, n)` returns up to `n` bytes. It can return fewer; it blocks if the pipe is empty and at least one writer is open.
- `write(fd, buf, n)` can block if the pipe is full. Writes up to `PIPE_BUF` bytes are atomic in the sense that their bytes are not interleaved with another writer’s bytes; larger writes may be split.
- `read` returns 0 only at EOF, when all write ends are closed.
- If all read ends are closed, `write` raises `SIGPIPE` and returns `-1` with `EPIPE` (unless `SIGPIPE` is ignored/blocked).
- `lseek` on a pipe fails with `ESPIPE`; pipes are not seekable.
- The capacity is finite (often 64 KiB on Linux, but do not hard-code it). A program that writes a huge message before reading can deadlock.

**Exam trap:** “A pipe preserves message boundaries” is false. It preserves **byte order**, not `write` boundaries.

## Q4. How do you send a struct with strings through a pipe?

**Answer.** Send a fixed-size struct only if both sides use the same definition and the struct contains no pointers. For strings, either:

1. Use fixed-size `char` arrays inside the struct, or
2. Send a length field followed by exactly that many bytes, then the next field.

```c
typedef struct {
    int id;
    size_t len;
    /* followed by len bytes of text */
} Header;
```

Do not send a pointer: the address is meaningless in the other process. Do not use `strlen` on binary data. If the struct has padding, both processes must compile the same layout; for a portable protocol, serialize each field explicitly.

The extra [`problem4/job_system.c`](../lab-5/lab5_solutions/problem4/job_system.c) sends a `JobRequest` and receives a `JobResponse` with fixed arrays. It works because both sides use the same struct definition; it is not a cross-language or cross-architecture wire format.

## Q5. Why can `waitpid` before draining a pipe hang? What is the correct order?

**Answer.** The child writes a reply into a pipe. If the reply is larger than the pipe’s free capacity, the child blocks in `write`. If the parent calls `waitpid` before reading, it waits for the child to exit; the child cannot exit until the parent reads. Deadlock.

**Correct order:** close unused ends, **drain the pipe until EOF**, close the read end, then `waitpid` and check the status. For a fixed-size reply, `read_exact` is enough; you do not need to wait for EOF. For a variable-size reply, read until EOF or until the declared length is consumed.

**Exception:** if the reply is guaranteed to fit in the pipe and the child does not need the parent to consume it before exiting, waiting first may work. Do not rely on an unspecified pipe capacity. “It worked on my machine” is not a protocol.

**Related:** the same rule applies to `fork` + `exec` output capture in Lab 6. Drain first, then reap.

## Q6. Implement the shared-memory priority scheduler and give the exact order for the sample jobs.

**Prompt.** A generator stores at most five jobs `(job_id, priority, burst)` in shared memory. The scheduler runs the highest numeric priority first, non-preemptively. For `(101,2,1), (102,9,1), (103,5,1), (104,9,1)`, what is the order?

**Answer.** Select the unfinished job with the highest priority. If priorities tie, choose the first in input order (the checked-in code uses a strict `>` comparison, so it does not replace an equal-priority best). Simulate its burst by sleeping/marking it finished.

```c
int best = -1;
for (int i = 0; i < count; ++i) {
    if (jobs[i].burst > 0 &&
        (best == -1 || jobs[i].priority > jobs[best].priority))
        best = i;
}
/* run jobs[best], then set its burst to 0 */
```

Order: **102 (priority 9), 104 (9), 103 (5), 101 (2)**. The tie between 102 and 104 is resolved by input order.

**Shared layout.**

```c
#define MAX_JOBS 5
typedef struct {
    int job_id;
    int priority;
    int cpu_burst_time;
} Job;

typedef struct {
    int job_count;
    Job jobs[MAX_JOBS];
} SharedJobs;
```

**Validation.** `job_count` must be 1–5; each burst must be positive. The scheduler should validate the count it reads, not trust a random segment. The producer writes all fields, then detaches. The scheduler attaches, runs, detaches, and removes the segment with `shmctl(..., IPC_RMID, ...)`.

**Concurrency caveat:** the lab runs the producer to completion before the scheduler. If both run at the same time, there is a race on `job_count` and the job array. Add a process-shared semaphore or a ready flag with a proper wait; a plain `int` flag polled by the consumer is not enough unless the writes are ordered and the flag is atomic.

## Q7. Explain the System V shared-memory lifecycle and the calls.

| Step | Call | Meaning |
|---|---|---|
| Key | `key_t key = ftok(path, id)` | Derives a key from an existing file’s inode and a project id. The file must exist and both programs must use the same path/id. |
| Create/find | `shmget(key, size, 0666 | IPC_CREAT)` | Creates or finds a segment of at least `size`. |
| Attach | `shmat(id, NULL, 0)` | Maps the segment into the process address space. Returns `(void *)-1` on error. |
| Use | ordinary loads/stores | No automatic locking. |
| Detach | `shmdt(addr)` | Unmaps this process’s view. Does not destroy the segment. |
| Remove | `shmctl(id, IPC_RMID, NULL)` | Marks the segment for removal; it disappears after all current attaches detach. |
| Inspect | `ipcs -m` | Shows existing segments, keys, sizes, attach counts. |
| Clean up | `ipcrm -m shmid` | Removes a stale segment by id. |

**Common errors.**
- `ftok` fails because the key file does not exist or is not accessible.
- `shmget` with `IPC_CREAT` creates a segment even if one already exists; use `IPC_EXCL` if you need “must not exist”.
- `shmat` fails; check for `(void *)-1`, not `NULL`.
- The segment is removed by `shmctl`, but a process still attached keeps it alive until `shmdt`.
- `ipcs` shows old segments from previous runs; `ipcrm` them before testing.

**Exam trap:** `shmdt` is not `shmctl(IPC_RMID)`. Detach is per-process; removal is system-wide.

## Q8. Compare System V shared memory with POSIX shared memory.

| | System V | POSIX |
|---|---|---|
| Identify | `ftok` key, `shmget` | Name such as `/my_shm`, `shm_open` |
| Create | `shmget(..., IPC_CREAT)` | `shm_open(name, O_CREAT | O_RDWR, 0666)` |
| Size | set at `shmget` | `ftruncate(fd, size)` |
| Map | `shmat` | `mmap(..., MAP_SHARED, fd, 0)` |
| Detach | `shmdt` | `munmap` |
| Remove | `shmctl(IPC_RMID)` | `shm_unlink(name)` |
| Inspect | `ipcs -m` | `ls /dev/shm`, `fuser` |
| Error signal | `-1`; `shmat` returns `(void *)-1` | `-1`; `mmap` returns `MAP_FAILED` |

**POSIX setup pattern.**

```c
int fd = shm_open("/my_shm", O_CREAT | O_RDWR, 0600);
ftruncate(fd, sizeof(Shared));
Shared *sh = mmap(NULL, sizeof *sh, PROT_READ | PROT_WRITE,
                  MAP_SHARED, fd, 0);
/* ... use sh ... */
munmap(sh, sizeof *sh);
close(fd);
shm_unlink("/my_shm");   /* one process, when appropriate */
```

`shm_unlink` removes the name; existing mappings remain valid until unmapped. For an unnamed mapping used only by `fork` relatives, `mmap(..., MAP_SHARED | MAP_ANONYMOUS, -1, 0)` is simpler.

## Q9. Write the bounded-buffer solution with semaphores. Why is the wait order critical?

**Answer.** For an `N`-slot ring:

```text
shared: int buf[N], in=0, out=0;
        sem_t empty;   /* free slots, initial N */
        sem_t full;    /* ready items, initial 0 */
        sem_t mutex;   /* protects in/out and the array, initial 1 */

producer(item):
    wait(empty);          /* reserve a free slot BEFORE the lock */
    wait(mutex);
    buf[in] = item;
    in = (in + 1) % N;
    post(mutex);
    post(full);           /* publish one item */

consumer():
    wait(full);           /* wait for an item BEFORE the lock */
    wait(mutex);
    item = buf[out];
    out = (out + 1) % N;
    post(mutex);
    post(empty);          /* publish one free slot */
    return item;
```

**Why the order matters.** If the producer takes `mutex` first and then waits on `empty` when the buffer is full, it holds the mutex while waiting. The consumer cannot acquire the mutex to remove an item and post `empty`. Deadlock. The consumer has the dual bug on an empty buffer: holding `mutex` while waiting for `full` prevents the producer from inserting and posting `full`.

**Why `mutex` is still needed.** The `empty`/`full` semaphores correctly reserve capacity/items, but `in` and `out` are ordinary integers. With multiple producers or consumers, two updates can race. With exactly one producer and one consumer, a single-slot update may appear safe, but the mutex makes the invariant explicit and supports the general case.

**Initial values.**
- `empty = N`: all slots are free.
- `full = 0`: no items are ready.
- `mutex = 1`: unlocked.
- `sem_init(&sem, 1, value)` for processes; the second argument `1` means process-shared.
- Destroy semaphores only after all users have finished.

**Complete tested program:** [`code/bounded_buffer.c`](code/bounded_buffer.c). It produces 20 items and checks the consumer total `210`.

**If the question swaps the waits.** `wait(mutex); wait(empty);` is wrong. If `post` calls are swapped after the update, both posts are nonblocking and do not cause this deadlock; they may only change the order in which waiting workers wake.

## Q10. What is the difference between a semaphore and a condition variable for producer–consumer?

**Answer.** A semaphore carries a **count** (permits or items), so a `post` before a corresponding `wait` is remembered. A condition variable has no memory of a signal sent while nobody is waiting; it must be paired with a predicate and a mutex.

```text
semaphore: wait(empty) / post(empty)      count = free slots
condition: lock(m); while (count == 0) wait(cv, m); ... unlock(m);
```

**Condition-variable pattern (single buffer/queue):**

```c
pthread_mutex_lock(&m);
while (count == N)
    pthread_cond_wait(&not_full, &m);
buf[in] = item;
in = (in + 1) % N;
++count;
pthread_cond_signal(&not_empty);
pthread_mutex_unlock(&m);
```

**Key rules.**
- Always wait in a `while` loop, not an `if`; spurious wakeups and other consumers can change the predicate.
- Hold the mutex while checking the predicate and while waiting (the wait atomically releases it).
- Signal after changing the predicate; you may signal while holding the mutex, but waking a waiter that immediately blocks on the mutex is common.
- A condition variable is normally used with threads sharing memory, not separate processes (unless the CV is process-shared).

The lab’s semaphore solution is simpler for a fixed-size ring and directly expresses “N slots” and “N items”.

## Q11. Why does a ring buffer with `in == out` need care? Why does one implementation waste a slot?

**Answer.** With only `in` and `out`, `in == out` can mean either empty or full. Two common fixes:

1. Keep a separate `count` (0..N), or
2. Leave one slot unused: empty when `in == out`; full when `(in + 1) % N == out`.

The checked-in [`shmemProducerBB.c`](../lab-5/shmemProducerBB.c) / [`shmemConsumerBB.c`](../lab-5/shmemConsumerBB.c) use the one-slot-wasted convention, so an array of 5 holds only 4 items. If the question asks for **N usable slots**, use a count or the semaphore solution (`empty=N`, `full=0`).

**Polling version:**

```text
producer: while ((in + 1) % N == out) ;  /* full */
consumer: while (in == out) ;            /* empty */
```

Polling burns CPU and has no memory-ordering guarantees in portable C. The semaphore version blocks and is preferable for an exam answer unless the question explicitly asks for a spin/poll implementation.

## Q12. Shared memory is mapped into both processes. Why can the result still be wrong?

**Answer.** Mapping the same pages only makes the bytes **visible**; it does not make a read–modify–write atomic. Two processes can both read `counter == 0`, both compute `1`, and both write `1`. The final value is 1 instead of 2. This is the same lost update as Lab 9, but with shared memory instead of `mmap`’d anonymous memory.

```text
P0: temp = counter;      // 0
P1: temp = counter;      // 0
P0: counter = temp + 1;  // 1
P1: counter = temp + 1;  // 1
```

**Fixes.**
- Process-shared mutex: `pthread_mutexattr_setpshared(PTHREAD_PROCESS_SHARED)`.
- Process-shared semaphore as a binary lock: `sem_init(&s, 1, 1)`, `wait`/`post`.
- Atomic operations (`atomic_fetch_add`) if the data is a simple integer and the platform supports lock-free atomics.
- A single writer/reader with strict handoff can avoid a lock, but the handoff itself must be synchronized.

**Exam sentence:** “Shared memory provides communication, not mutual exclusion.”

## Q13. How does the consumer know when to stop? How do you avoid a lost final item?

**Answer.** Use one of:

1. **Fixed count:** both sides agree on `N` items; the consumer loops exactly `N` times.
2. **Poison pill/end marker:** producer sends a distinguished value after the last item; consumer stops when it sees it.
3. **Shared `done` flag plus a final synchronization:** producer sets `done` only after all items are published; consumer checks it only when the queue is empty. The flag must be synchronized (semaphore/mutex/atomic), not a plain `int` polled concurrently.

**Bad pattern:** producer sets `done = 1` before the last item is actually in the buffer; consumer sees `done` and exits, losing the item. Or consumer checks `done` while the producer is between writing the item and updating `full`. Use the item semaphore as the authority for “there is something to read”; use `done` only after the producer has finished all posts.

**Example with semaphores:** producer sends `ITEMS` items and exits; consumer waits `ITEMS` times. No `done` flag is needed. If the number is dynamic, send a final count or a poison item.

## Q14. Analyze the event-monitor and barber-shop practice programs.

**Event monitor** ([`problem1`](../lab-5/lab5_solutions/problem1/)):

- `has_event` is a shared flag. The generator writes the event fields, then sets `has_event = 1`. The monitor polls, reads the fields, and sets `has_event = 0`.
- The generator waits while `has_event == 1` before overwriting. This is a one-slot handoff.
- The fields and flag are ordinary memory; there is no semaphore. On a weakly ordered machine, the monitor could see `has_event` before the data writes. On a single-core teaching machine it usually works, but it is not a correct portable synchronization protocol.
- Polling with `usleep` wastes CPU and adds latency. A process-shared semaphore (or a condition variable) is the proper fix.
- `terminated` is checked with `has_event`; it must be set only after the last event is consumed. The generator waits for `has_event == 0` before setting it.

**Barber shop** ([`problem2`](../lab-5/lab5_solutions/problem2/)):

- A spinlock (`__sync_lock_test_and_set`) protects the queue and barber state.
- The barber releases the lock **before** sleeping for the haircut; otherwise customers could not enter. It reacquires the lock to update state.
- The customer takes the lock, either wakes the sleeping barber or enqueues, then releases.
- If the queue is full, the customer leaves. That is the classic finite-waiting-room model.
- `stop_generator` is set under the lock; the barber exits only when there is no current customer and no waiting customer.
- The spinlock is acceptable for very short critical sections but burns CPU under contention. A process-shared mutex/semaphore is better for a long haircut; the lock must not be held during `sleep`.

**Exam lesson:** A lock protects **state transitions**, not the entire activity. Release it before a long blocking operation, and re-check the state afterward.

## Q15. Design the message structs for a parent–child job service. What must be validated?

**Answer.** A good request/response pair is fixed-size and self-describing:

```c
typedef struct {
    int job_id;
    int operation;        /* enum, not a raw string if possible */
    long long input;
} JobRequest;

typedef struct {
    int job_id;
    int status;           /* 0 = OK, nonzero = error */
    long long result;
    char message[64];
} JobResponse;
```

**Validate:**
- `read_exact` returned a full struct; early EOF is an error.
- `job_id` is in range; `operation` is known.
- Input is valid for the operation (negative factorial, division by zero, overflow).
- Strings are NUL-terminated and within bounds; if the struct is sent over a network, do not trust a length field.
- `write_all` succeeded; close the pipe.
- Parent reaps the child and checks `WIFEXITED`/`WEXITSTATUS`.

**Why fixed-size structs are easy:** both sides know the message length, so `read_exact` preserves the boundary. **Why they are limited:** padding and integer sizes are compiler/architecture dependent. For a network protocol, send fields explicitly in a documented byte order.

The extra [`problem4/job_system.c`](../lab-5/lab5_solutions/problem4/job_system.c) demonstrates this pattern with `square`, `cube`, `double`, and `factorial`. Its factorial check rejects values above 20 to avoid `long long` overflow; that is a good exam detail to mention.

## Q16. What test plan proves the pipe and shared-memory programs work?

| Program | Tests |
|---|---|
| Two-pipe arithmetic | `7 3`; negative numbers; zero; large values near `long long` limits (discuss overflow); invalid input; child killed; parent exits without reading |
| Priority scheduler | 0 jobs (reject); 1 job; 5 jobs; equal priorities (input order); all priorities distinct; burst 0/negative (reject); scheduler before producer (should fail cleanly) |
| Shared memory | Producer then consumer; `ipcs -m` before/after; run twice without removing the segment; stale key file; wrong size |
| Bounded buffer | Producer and consumer counts equal; sum check; full buffer; empty buffer; one producer/one consumer; multiple producers/consumers; kill one side |
| Event/barber | Generator stops with an unread event; queue full; barber sleeping; SIGINT cleanup; stale segment |

**Commands.**

```bash
printf '7 3\n' | ./pipe_arith
./bounded_buffer
ipcs -m
./job_producer
./job_consumer
ipcs -m
```

For a concurrency test, run it several times and record both expected and observed values. One correct run is not proof.

## Q17. How do you check a child’s exit status correctly?

**Answer.**

```c
int status;
pid_t r = waitpid(pid, &status, 0);
if (r < 0) { perror("waitpid"); }
else if (WIFEXITED(status)) {
    printf("exit code %d\n", WEXITSTATUS(status));
} else if (WIFSIGNALED(status)) {
    printf("killed by signal %d\n", WTERMSIG(status));
}
```

- `waitpid` returns the child PID, `0` with `WNOHANG` if no child is ready, or `-1` on error.
- `WIFEXITED` is true only for a normal `exit`/`_exit`/return. `WEXITSTATUS` is valid only then.
- `WIFSIGNALED` + `WTERMSIG` describe a signal death.
- Retry `waitpid` on `EINTR` if you use a blocking wait and signals are enabled.
- Reap all children; otherwise they become zombies. `while (wait(NULL) > 0) {}` is a common pattern when you do not need individual statuses.
- `system()` returns an encoded status, not the raw exit code; use `WIFEXITED`/`WEXITSTATUS` on its return value.

**Exam trap:** `waitpid(-1, ...)` waits for any child. In a program with a watchdog and multiple children, track which PIDs are still alive; do not assume a positive return identifies a specific philosopher.

## Q18. Debug these IPC symptoms.

| Symptom | Likely cause | Fix |
|---|---|---|
| `read` blocks forever | A writer still has the write end open; or no data and no EOF. | Close every unused write end; check the writer actually writes. |
| `read` returns 0 immediately | All write ends were closed before data was sent. | Check close order; keep the writer open until after the write. |
| Parent hangs after child exits | Parent waits before draining a full pipe; or reads a pipe whose writer is still open. | Drain, then `waitpid`; close unused ends. |
| `write` gets `SIGPIPE` | All read ends are closed. | Handle `SIGPIPE`/`EPIPE`; check the reader is alive. |
| `shmget` says “No such file or directory” | Scheduler started before creator; no segment exists. | Run producer first or create with `IPC_CREAT` in the owner. |
| `shmget` attaches the wrong size | Existing segment is smaller/larger; `shmget` with a smaller size may succeed. | Remove stale segments; use a versioned key/size check. |
| Shared counter loses updates | No synchronization. | Add a process-shared mutex/semaphore or atomics. |
| Program hangs at `sem_wait` forever | Wrong initial value; a `post` was lost; a holder died while holding the lock. | Check `empty=N`, `full=0`, `mutex=1`; ensure every successful wait has a post on every path. |
| Ring buffer loses one slot | `(in+1)%N == out` full convention. | Use a count or semaphores for N usable slots. |
| `ipcs` shows old segments | Previous run was killed before `IPC_RMID`. | `ipcrm -m <shmid>`; add cleanup on signals. |

## Q19. Rapid fire.

| Question | Answer |
|---|---|
| Pipe direction? | One-way byte stream. Use two pipes for two-way. |
| Does a pipe preserve `write` boundaries? | No. Use fixed-size reads or a length prefix. |
| When is EOF delivered? | When all write-end descriptors are closed. |
| Can you `lseek` a pipe? | No, `ESPIPE`. |
| What is `PIPE_BUF`? | The maximum write size guaranteed atomic against interleaving (typically 4096 on Linux). |
| Does shared memory synchronize? | No. It only shares pages. |
| `shmat` error value? | `(void *)-1`. |
| `mmap` error value? | `MAP_FAILED`. |
| `sem_init` second argument? | `pshared`: nonzero for use between processes. |
| Semaphore initial values for N slots? | `empty=N`, `full=0`, `mutex=1`. |
| Producer wait order? | `wait(empty)` then `wait(mutex)`. |
| Consumer wait order? | `wait(full)` then `wait(mutex)`. |
| What if producer takes mutex first on a full buffer? | Deadlock: consumer cannot enter to free a slot. |
| Why `waitpid` after draining? | Avoid child blocking on a full pipe while parent waits for it to exit. |
| What does `IPC_RMID` do? | Marks a System V segment for removal after current attaches detach. |
| What does `shmdt` do? | Detaches this process; does not remove the segment. |
| How to see segments? | `ipcs -m`; remove with `ipcrm -m`. |
| What does `WEXITSTATUS` require? | `WIFEXITED(status)` must be true. |
| One correct run proves correctness? | No. Race conditions are schedule-dependent. |

## Last-minute checklist

- [ ] Can I draw the four pipe descriptors and close order?
- [ ] Can I write `read_exact`/`write_all` without looking?
- [ ] Can I explain EOF and the “all writers closed” rule?
- [ ] Can I write the priority selection loop and the sample order?
- [ ] Can I explain `ftok` → `shmget` → `shmat` → `shmdt` → `shmctl`?
- [ ] Can I write the bounded-buffer semaphore order and explain the deadlock if swapped?
- [ ] Can I say why shared memory needs its own lock?
- [ ] Can I check a child’s exit status and avoid zombies?
