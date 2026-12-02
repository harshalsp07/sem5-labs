# Operating Systems (CSL301) — Labs & Exam Prep

## Repository layout

| Folder | What it contains |
| :--- | :--- |
| [`lab-3/`](./lab-3) | File descriptors and low-level I/O (`head`, `cp`, `grep`, `fileinfo`) |
| [`lab-5/`](./lab-5) | Pipes, shared memory, bounded buffers, and producer/consumer problems |
| [`lab-6/`](./lab-6) | TCP sockets, signals, and client/server exercises |
| [`lab9/`](./lab9) | Race conditions, flawed locks, and Peterson's algorithm |
| [`lab10/`](./lab10) | Mutexes, semaphores, dining philosophers, banker's algorithm, deadlock detection |
| [`lab11/`](./lab11) | Philosophers and banker's-algorithm request handling |
| [`lab12/`](./lab12) | File-system commands (`myls`, `mymv`) and directory traversal |
| [`labs-not-in-exam/`](./labs-not-in-exam) | Earlier labs kept for reference (boot, shell, scheduling, page replacement) |
| [`simplified_labs/`](./simplified_labs) | Beginner-friendly standalone rewrites of Labs 1–6, with build instructions |
| [`xv6/`](./xv6) | xv6-riscv source tree with course modifications |
| [`notes/`](./notes) | Class notes and end-semester theory revision |
| [`exam-kit/`](./exam-kit) | Lab-wise notes, code library, debugging commands, cheat sheet, mock papers, and coding question bank |

**Practical exam: [Start with the code-only question bank](exam-kit/13-coding-question-bank.md)** for full C solutions, runnable tests, and coding-only mocks.

**Scope:** Labs 3, 5, 6, 9, 10, 11 and 12. Start here for the concepts and a map to your C files. Then use the [2-hour mock exam and solved question bank](OS_LAB_EXAM_QUESTIONS.md).

**Studying for the written end-sem?** Use the [class lecture study guide](notes/END_SEM_EXAM_NOTES.md) for virtual memory, page replacement, TLB calculations, filesystem theory, and pen-and-paper code.

## If you have two hours to revise tonight

| Time | What to do without looking at the solution |
|---|---|
| 0–30 min | Write Banker's request checks and rollback; hand-trace all four Lab 11 requests. Then explain `Request` vs `Need` in Lab 10. |
| 30–55 min | Draw the two-pipe FD table. Trace lost updates, all three flawed lock versions and Peterson. Write the bounded-buffer semaphore order. |
| 55–80 min | Write `head` or `cp` and the `readdir`/`lstat` loop. Explain what happens to the inode in `link` → `unlink`. |
| 80–105 min | Sketch a persistent TCP connection, a length-prefixed transfer and the four signal handlers. |
| 105–120 min | Close the notes. Do the mock's short questions and check your mistakes. If you have another two hours, sit the full mock. |

**What to memorize:** the order of operations, what data is shared, which state ends a loop, and how cleanup works. Those transfer to renamed assignments; hard-coded filenames and print statements do not.

**New to synchronization?** Start at [Lab 9](#lab-9--races-flawed-locks-and-peterson) and follow the counter example before trying Banker's algorithm. Each section from Lab 9 onward introduces the idea before walking through the code.

## Build and debug

Run from this `os` directory. Put practice binaries and test data outside your working sources:

```bash
build=$(mktemp -d /tmp/os-lab.XXXXXX)
gcc -std=gnu11 -Wall -Wextra -g lab-3/assignment/head5.c -o "$build/head5"
"$build/head5" lab-3/sample.txt
gcc -std=gnu11 -Wall -Wextra -g -pthread lab10/LAB-10/mutex_processes.c -o "$build/mutex"
time "$build/mutex"
```

Use `-pthread` for the process-shared mutex and semaphore exercises. `-std=gnu11` fits the GNU/Linux examples (`strcasestr`, `MAP_ANONYMOUS`, `usleep`). Test the happy path **and** one failure case. For concurrency, write down expected/observed values for every run; a correct result once does not prove synchronization.

## Lab 3 — File descriptors and low-level I/O

[Assignment](lab-3/assignment/OS_Lab_Assignment_3.pdf) · [Tutorial](lab-3/18.08.2026_tutorial.pdf)

| Code | What to reproduce |
|---|---|
| [`head5.c`](lab-3/assignment/head5.c) | Read chunks; count `'\n'` across chunks; stop output immediately after the fifth newline. A shorter file is printed in full. |
| [`mycp.c`](lab-3/assignment/mycp.c) | Open source read-only; create/truncate destination; loop over chunks, then loop over short writes within each chunk. Test with `cmp`. |
| [`mygrep.c`](lab-3/assignment/mygrep.c) | Read chunks, accumulate one text line at a time, search and print its 1-based number. The example is case-insensitive, so the source uses GNU `strcasestr`. It checks the final unterminated line but silently truncates long lines. |
| [`fileinfo.c`](lab-3/assignment/fileinfo.c) | Add actual bytes read; count newlines and transitions from whitespace to non-whitespace; report access using `R_OK` and `W_OK`. |
| Tutorial extras | [`demo1.c`](lab-3/demo1.c): create/write/reopen/read; [`wc.c`](lab-3/wc.c), [`grep.c`](lab-3/grep.c), [`pwd.c`](lab-3/pwd.c), [`rmdir.c`](lab-3/rmdir.c), [`touch.c`](lab-3/touch.c). |

- `open()` returns an FD or `-1`. `read()` returns a signed `ssize_t`: positive bytes, `0` for EOF (for a nonzero request), `-1` for error. A read is not a string and does not append `'\0'`. Write exactly the bytes read, not the entire buffer. Retry interrupted I/O on `EINTR`; close FDs on failure as well as success.
- FD `0` is stdin, `1` stdout, `2` stderr. With `O_CREAT` give a mode such as `0644`; the creation mode is restricted by the process's `umask`. `O_TRUNC` deletes existing contents; `O_APPEND` sends each write to the end. For a safe copy, check source/destination device and inode **before** truncating. The checked-in `mycp` does not guard against copying onto the same inode.
- `in_word` persists across chunks. Cast input to `unsigned char` before `isspace`. For `wc -l` semantics count newlines, not visual lines. `access()` normally checks using real IDs; its success is not a guarantee that a later `open()` will succeed.
- Mini-command calls: `mkdir(path, 0755)`, `rmdir(path)` for an empty directory, `getcwd(buf, size)`, `unlink(path)` for a file name. The checked-in `touch.c` uses `O_TRUNC`; **omit it** to preserve file contents. Updating timestamps on an existing file is a separate step (`utimensat`).

## Lab 5 — Pipes, shared memory and bounded buffers

[Assignment](lab-5/LAB_5.pdf) · [Source folder](lab-5/lab5_solutions/)

**Two pipes for arithmetic.** In [`pipe.c`](lab-5/lab5_solutions/pipe.c), create both pipes **before** `fork()`. Parent sends two numbers, child sends `{sum, difference, product}`. `fork()` returns `0` in the child, child's PID in the parent, `-1` on failure.

| Process | Parent → child | Child → parent |
|---|---|---|
| Parent | Close `[0]`, write `[1]` | Close `[1]`, read `[0]` |
| Child | Close `[1]`, read `[0]` | Close `[0]`, write `[1]` |

After use close the remaining ends; parent reaps the child with `waitpid`. EOF only arrives when **all** copies of the write end close. A pipe is a byte stream; assemble fixed-size messages by byte count. Test `7 3 → 10, 4, 21`. [`pipe_basic.c`](lab-5/pipe_basic.c) is the simpler one-direction example.

**Shared-memory priority jobs.** [`job_producer.c`](lab-5/lab5_solutions/job_producer.c) and [`job_consumer.c`](lab-5/lab5_solutions/job_consumer.c) use the same `SharedJobs {count, jobs[5]}` layout (field is `job_count`). `ftok("shmfile", 65)` requires the same existing key file; run both from the same directory. `shmget` finds/creates the segment; `shmat` maps it (`(void *)-1` on failure); `shmdt` detaches; `shmctl(id, IPC_RMID, NULL)` marks it for removal. Run producer to completion first, then scheduler: pick highest **numeric** priority among unfinished jobs, run non-preemptively, use input order for ties. `sleep(burst)` simulates work; it is not CPU usage. If both processes update concurrently, add synchronization, not more sleeps.

**Bounded buffer.** [`shmemProducer.c`](lab-5/shmemProducer.c) / [`shmemConsumer.c`](lab-5/shmemConsumer.c) demo System V sharing. [`shmemProducerBB.c`](lab-5/shmemProducerBB.c) / [`shmemConsumerBB.c`](lab-5/shmemConsumerBB.c) use `shm_open` → `ftruncate` (creator) → `mmap(MAP_SHARED)` → `munmap`/`close`, then `shm_unlink` by the consumer. They poll ring indices: empty `in == out`; full `(in + 1) % N == out`, so an array of 5 has only 4 usable slots in that version. For a proper **N-slot** solution use `empty=N, full=0, mutex=1`. Producer `wait(empty) → wait(mutex) → insert → post(mutex) → post(full)`; consumer swaps `empty` and `full`. Store process-shared semaphores in shared memory and use `sem_init(&sem, 1, initial_value)`.

**Other checked-in practice variants (not the two PDF problems):** [event generator/monitor](lab-5/lab5_solutions/problem1/) uses a shared event buffer; [barber/customer](lab-5/lab5_solutions/problem2/) uses shared waiting-room state; [message service](lab-5/lab5_solutions/problem3/message_service.c) passes messages both ways; [job system](lab-5/lab5_solutions/problem4/job_system.c) sends a job struct to a worker and receives a result struct. Use them to recognize patterns, not as proof that polling or shared fields alone provide exclusion.

## Lab 6 — TCP and signals

[Assignment](lab-6/OS_LAB6_final.pdf) · [Tutorial examples](lab-6/tutorial/)

**TCP setup:** server `socket(AF_INET, SOCK_STREAM, 0)` → `bind` → `listen` → outer `accept` loop → inner request loop on the accepted FD. Client uses `socket` → `inet_pton` → `connect`. Close the **accepted** FD at session end, not the listener. Use `htons` for the port, `htonl`/`ntohl` for 32-bit wire integers. Practise on `127.0.0.1`; the checked-in servers use port 8080, so don't start two on that port. Keep classroom demos off public interfaces.

| Task | Code and the important detail |
|---|---|
| 1. Unit converter | [Server](lab-6/task1/server_task1.c) / [Client](lab-6/task1/client_task1.c). `CM_TO_M` divide by 100; `M_TO_KM` divide by 1000; `C_TO_F` multiply by 9/5 in floating point then add 32; `KG_TO_G` multiply by 1000. `EXIT` closes only the client session. The demo assumes one `read` is one request; a correct protocol reads complete newline-delimited frames. |
| 2. File transfer | [Server](lab-6/task2/server_task2.c) / [Client](lab-6/task2/client_task2.c). `send_all`/`recv_all` loop for short I/O. Commands `1/2/3` are upload/download/exit. Upload: name length, name, 64-bit size, bytes, then status from server. Download: name length and name, then status, and on success size and bytes. Big-endian fields; chunks of up to 4096 bytes. |
| 3. Compile/execute concept | Know the handout flow: fully receive source, separate compilation diagnostics from execution output, return text rather than an executable and clean up. For practice, use the [local, trusted child-output exercise](OS_LAB_EXAM_QUESTIONS.md#q11-child-output-capture-local-practice). Do not expose the coursework remote-runner to untrusted users; executing uploaded code gives it the worker's permissions. |
| 4. Signal control | [`signal_task4.c`](lab-6/task4/signal_task4.c): print PID; `SIGUSR1` pauses activity, `SIGUSR2` resumes, `SIGINT` warns without exit, `SIGTERM` initiates graceful cleanup. `PAUSED` here is application state, not `SIGSTOP`: the status loop still runs. |

TCP does not preserve `send()` boundaries. One receive can contain half a request or multiple requests. For a file on a persistent connection, stop after the declared bytes, **not** EOF. If a transfer fails mid-frame, close or resynchronize before reading the next command. For a safe file-service design, use a dedicated directory and don't fall back to arbitrary caller-supplied paths.

Signal handlers should set `volatile sig_atomic_t` flags (or use an async-signal-safe call); print and clean up in `main`. The checked-in Task 4 uses `printf`/`fflush` inside handlers; don't copy that pattern. Prefer `sigaction` unless the question explicitly asks for `signal`. `SIGKILL` and `SIGSTOP` cannot be caught.

## Lab 9 — Races, flawed locks and Peterson

[Assignment](lab9/LAB-9.pdf) · [Lab-specific notes](lab9/explanation.md)

### Start here: how can two additions give only one?

Imagine the parent and child both add 1 to the **same** counter. They can take turns running even on one CPU: the OS can pause one process between reading and writing the value. An increment is not one indivisible (**atomic**) action just because it looks like `counter++` in C. It has a read, a calculation, and a write.

| Step | Parent (P0) | Child (P1) | Shared counter |
|---|---|---|---:|
| Start | — | — | 10 |
| 1 | Reads 10 into its own `temp` | — | 10 |
| 2 | Paused | Reads 10 into its own `temp` | 10 |
| 3 | — | Writes `temp + 1` | 11 |
| 4 | Writes `temp + 1` using its old copy | — | 11 |

Expected after two increments: **12**. Actual in this schedule: **11**. That's a **lost update**. A **race condition** means the result can depend on the order these steps happen in. A correct total in one run only means that run didn't expose the bug.

### Read `race_condition.c` in this order

1. **[`main`](lab9/race_condition.c#L23): create the shared object.** An ordinary variable after `fork()` is logically a separate copy in each process. `mmap` with `MAP_SHARED` makes `sh->counter` visible to both; `MAP_ANONYMOUS` means there is no backing file to open. `PROT_READ | PROT_WRITE` allows both reads and writes. Check `MAP_FAILED` and set the counter to zero **before** forking.
2. **Follow the fork.** `fork()` returns `0` in the child and the child's PID in the parent. Each process calls `increment_without_lock(sh)` once. The child's `_exit()` is important: otherwise it would continue into the parent code below the `if`. Each call has a private `temp`, but both calls access the same shared `sh->counter`.
3. **[`increment_without_lock`](lab9/race_condition.c#L15): look at the gap.** `int temp = sh->counter;` saves the old value, `usleep(DELAY_US)` makes a switch more likely, and `sh->counter = temp + 1;` stores the answer calculated from that old value. Deleting the sleep narrows the gap but doesn't protect it. Compare [`race_100.c`](lab9/race_100.c) and [`race_no_delay.c`](lab9/race_no_delay.c).
4. **Wait, compare, clean up.** The parent does its increments, then `waitpid(pid, NULL, 0)` waits for the child to exit. That makes the final comparison meaningful but does **not** prevent overlapping increments earlier. Expected total is `2 × ITERATIONS` (2000 in the baseline); observed is the value left in shared memory. `munmap` releases each process's mapping.

### What is the lock trying to protect?

The read **and** write together are the **critical section**: the part that must not overlap with another update to this counter. Code before it is the **entry section** (decide whether to go in); code after it is the **exit section** (let another process in). An empty `while (condition) {}` is **busy waiting**: keep checking until the condition becomes false.

A good solution needs **mutual exclusion** (never two inside), **progress** (an uninterested process must not block the only one who wants in), and **bounded waiting** (a requester cannot keep getting overtaken indefinitely).

| Code | Walk through the entry and exit | Why it fails |
|---|---|---|
| [`version_a.c`](lab9/version_a.c#L16) | Wait on `while (turn != me)`. After the update, give the turn to `other`. | It forces P0 → P1 → P0 even if P1 has no work. P0 gives up its turn and then cannot go again, although the critical section is empty. Exclusion without progress. |
| [`version_b.c`](lab9/version_b.c#L16) | Check that `flag[other]` is clear, **then** set `flag[me]=1`. Clear your flag on exit. | Both can pass the check before either sets a flag. Both then enter. The check and the assignment are two separate steps. |
| [`version_c.c`](lab9/version_c.c#L16) | Set `flag[me]=1` **first**, then wait while `flag[other]` is set. Clear your flag on exit. | Both can raise their flags before either checks. Each waits for the other to clear its flag, but both need to enter and exit before clearing. That's **deadlock** in that schedule. |

### Peterson: flags say who wants in; `turn` breaks a tie

Here is the inner loop from [`peterson.c`](lab9/peterson.c#L16). The parent calls `worker(sh, 0)`, the child calls `worker(sh, 1)`, and `other = 1 - me` computes the other index. Both flags start at zero.

```c
sh->flag[me] = 1;                              // I want to enter
sh->turn = other;                              // If we both want in, I yield
while (sh->flag[other] && sh->turn == other) {}  // Wait only if BOTH are true

int t = sh->cnt;                               // Critical section begins
sh->cnt = t + 1;                               // Keep read and write together

sh->flag[me] = 0;                              // Exit: I no longer need it
```

- **Only P0 wants in:** `flag[1]` is 0. P0 enters even though it just set `turn=1`. `turn` is a tie-breaker, not a schedule that forces alternation.
- **Both want in, and P1 writes `turn=0` last:** P1 waits (`flag[0]=1` and `turn=0`). P0 enters (`turn` is not 1). Once P0 clears its flag, P1's condition becomes false. **The last writer yields.**
- **Remove the `while`:** setting flags and writing a turn don't stop either process from entering; that's [`peterson_no_wait.c`](lab9/peterson_no_wait.c). [`peterson_100.c`](lab9/peterson_100.c) changes N to 100; [`peterson_processes.c`](lab9/peterson_processes.c) is a more heavily commented version.

The classic explanation assumes shared operations appear in a single order consistent with each process's program order (**sequential consistency**). The lab uses `volatile`, but it does not make increments atomic or provide the required memory ordering. Treat the source as an algorithm demonstration; for reliable shared-process locking, use the mutex in Lab 10.

**Try it:** Compile the two programs into a scratch directory and compare their outputs. One test run gave `1000/2000` for the race and `2000/2000` for Peterson (observed/expected); exact results aren't a correctness proof.

```bash
build=$(mktemp -d /tmp/os-lab9.XXXXXX)
gcc -std=gnu11 lab9/race_condition.c -o "$build/race"
gcc -std=gnu11 lab9/peterson.c -o "$build/peterson"
for i in 1 2 3; do "$build/race"; done
timeout 5s "$build/peterson"
```

**Check yourself:** Why would moving `waitpid` *before* the parent's increments appear to fix the race? It would serialize the two workers. The lab asks you to allow concurrency and protect only the critical section, not run the entire workers one after the other.

## Lab 10 — Bakery, mutex, philosophers and deadlock

[Assignment](lab10/LAB-10.pdf) · [Completed lab report](lab10/LAB-10/LAB-10.pdf) · [Main source folder](lab10/LAB-10/) · [Alternate copies](lab10/OS-LAB10/)

### Bakery and mutex: two ways to protect the counter

**Bakery** generalizes the two-process idea to N processes. Imagine taking a number at a shop. Here several people can take a number at the same time, so if P2 and P4 both get ticket 7, `(7,2)` goes before `(7,4)`. Ticket `0` means “not waiting or using the counter.”

1. In [`bakery_processes.c`](lab10/LAB-10/bakery_processes.c), `main` creates zeroed shared memory and forks N workers. Each worker keeps its own index `me` and follows `lock → counter++ → unlock`.
2. `lock` sets `choosing[i]=1`, scans for the greatest ticket, publishes `number[i]=max+1`, then clears `choosing[i]`. Another process must wait while you're choosing, or it might mistake your old zero for “not competing.”
3. The second loop waits on any smaller **nonzero** `(ticket,index)` pair. `unlock` resets only your ticket to zero. Expected result: `NPROC × ITERATIONS`. `sched_yield()` gives the scheduler a chance to run something else, but the loop still repeatedly checks; it isn't a blocking mutex.

**Mutex** is like a key: only one process can hold it, and a contender can sleep instead of constantly checking. In [`mutex_processes.c`](lab10/LAB-10/mutex_processes.c), `main` puts `pthread_mutex_t` **in shared memory**, sets the `PTHREAD_PROCESS_SHARED` attribute, and initializes it before `fork`. In `worker`, `pthread_mutex_lock` comes before the read, and `pthread_mutex_unlock` comes after the write; the demo's `usleep` is also inside that lock. Locking only the write would still allow two workers to read the same old value. Both workers run 1000 updates, so expect 2000. The 1000 µs sleep per update adds roughly two seconds of serialized wall time, not two seconds of user CPU time. Compile with `-pthread`.

### Dining philosophers: reserve both forks before eating

Now the problem isn't a single counter. Five people sit in a circle, and each needs **two** forks shared with neighbors. If everyone takes one fork and waits for the next, no one can eat or release their fork. Lab 10 avoids holding one fork while waiting for the other: its state logic reserves both together.

In [`dining_philosophers.c`](lab10/LAB-10/dining_philosophers.c) there are two kinds of semaphores. `mutex`, initially 1, protects the shared `state[]` updates. Each philosopher's own `s[i]`, initially 0, is their permission to eat: `sem_wait` consumes a permit or blocks; `sem_post` makes a permit available. A post before the wait is fine—the permit is saved. They're process-shared (`sem_init(..., 1, initial_value)`).

| Function | What the code is doing |
|---|---|
| `take_forks(i)` | Lock `mutex`, set yourself `HUNGRY`, call `test(i)`, **release `mutex`**, then wait on `s[i]`. If you waited while holding `mutex`, a neighbor couldn't update the shared state to let you eat. |
| `test(i)` | Under `mutex`, check whether `i` is hungry and both neighbors are not eating. If so, set `EATING` to reserve both forks, then post `s[i]`. |
| `put_forks(i)` | Under `mutex`, mark yourself `THINKING` to release both forks, then test each neighbor because either might now be able to eat. |

An eater needs two disjoint forks; five forks allow at most two eaters at once. `MEALS=20` per philosopher means 100 meals in total if all finish. A clean run is not proof that no philosopher can starve.

### Deadlock detection: can anyone finish with what is free right now?

Think of two programs and two printers: P0 holds printer A but needs B; P1 holds B but needs A. Neither can finish first, so neither returns anything. The same idea works with arrays of resources such as tapes, plotters, scanners and CD-ROMs. `A[j]` counts what's free; `C[i][j]` counts what process `i` already holds; `R[i][j]` counts what it's waiting for **now**.

In [`deadlock_detection.c`](lab10/LAB-10/deadlock_detection.c), `detect` copies `A` into `work` so the test won't change the real state. For each not-yet-finished process it compares **every column** of `R[i]` with `work`. If each requested amount fits, pretend the process finishes, mark it `finished`, and add `C[i]` to `work`. Why add only `C[i]`? You could subtract the requested units to let it finish and add them back on exit, but those two amounts cancel. Make more passes because a process skipped earlier might fit after another finishes.

**Trace with one resource type:** free=1; P0 holds 2 and wants 2; P1 holds 1 and wants 1. P0 doesn't fit, but P1 fits and returns its held unit, making Work=2. On the next pass P0 fits. If both wanted 2 with only 1 free, there's no first process. In the recovery code, `main` chooses the unfinished process with the smallest held total, returns its resources to real `A`, clears its rows, and calls `detect` again. [`deadlock_detection_1.c`](lab10/LAB-10/deadlock_detection_1.c) is the seven-process graph variant.

### Banker's safety test: could a new grant cause problems later?

Detection uses **today's requests**. Banker instead asks whether each process could still reach its declared maximum **in some finish order**. `Need = Max − Allocation`. If a process holds 2 units and could use at most 5, its Need is 3 even if it's asking for only 1 right now.

In [`bankers_algorithm.c`](lab10/LAB-10/bankers_algorithm.c), `is_safe()` compares `Max[i][j] - Alloc[i][j]` against each `work[j]`, then adds `Alloc[i]` for a simulated finish. `main` tries a grant, calls `is_safe()` again and reverses the changes if unsafe. The single-resource file already tests **A asks 1** despite stale comments; the [alternate copy](lab10/OS-LAB10/bankers_algorithm.c) tests **B asks 2**. [`bankers_algorithm_multi.c`](lab10/LAB-10/bankers_algorithm_multi.c) uses the same logic across four resource types. Don't use these simplified `main` functions as the full request algorithm; Lab 11 adds the upfront checks.

**Watch for edited inputs:** both checked-in three-process detection copies already have P3 requesting `(2,1,1,0)`. The handout's “before scanner” case is `(2,1,0,0)`. In the seven-process example G requests **U**. Follow the data the exam actually gives. The current detector starts all processes unfinished, so it reports B, which is **blocked by** the cycle, not holding a resource in it. When choosing a victim, distinguish a cycle participant from a zero-allocation waiter; killing the latter releases nothing. The original recovery code also prints a cleared victim as “finishes” on the next pass; the [coding-bank solution](exam-kit/code/deadlock_recovery.c) tracks killed rows separately.

**Reading the report:** The long mutex run recorded about 2.32 s real vs 0.017 s user time. That's an observation, not a required output. The report also records incorrect totals after removing the Bakery choosing wait, even though some runs still got the expected total.

## Lab 11 — File locks and the full Banker request algorithm

[Assignment](lab11/Operating%20Systems%20Lab%2011.pdf) · [`philosophers.c`](lab11/philosophers.c) · [`bankers_request.c`](lab11/bankers_request.c)

### `philosophers.c`: same problem, actual fork locks

Unlike Lab 10's `state[]` solution, this program models each fork with a separate lock file. Child `i` opens descriptors for forks `i` and `(i+1)%5`. `flock(fd, LOCK_EX)` takes an exclusive lock or blocks; `LOCK_UN` releases it. Pay attention to the word **fork**: the system call `fork()` makes a child process, while a *table fork* is a resource the child locks.

1. **Default mode:** each child takes its left fork. It signals the parent through `ready_pipe`, then waits on `start_pipe`. When all five are ready, the parent releases them to attempt their right forks. Now P0 holds 0 and wants 1, P1 holds 1 and wants 2, and so on; P4 holds 4 and wants 0. This sequence can't finish. The pipes make the setup reproducible rather than hoping the timing works out.
2. **`fix` mode:** inside `philosopher`, swap `first` and `second` if `first > second`; P4 now takes 0 before 4. Every child holding its first lock can wait only for a *higher* number. A cycle would have to keep increasing and eventually return to its starting number—impossible. Don't use the left-first barrier here. Five children with three meals each should finish 15 meals.
3. **Watchdog in `main`:** `waitpid(-1, &status, WNOHANG)` checks children without blocking. A positive result is the PID of a reaped child, `0` means no child ready, and `-1` means error or no children. After about eight seconds, `stop_children` signals the tracked, unreaped children and waits for them. A timeout alone isn't proof of deadlock; the waiting cycle above is.

Put names to the four necessary conditions in the default mode: each fork is **exclusive**; each child **holds** one while waiting for another; no child normally has its lock forcibly taken (**no preemption**); the chain wraps around into a **circular wait**. The fix breaks the last condition.

### `bankers_request.c`: reject, wait, grant, or undo

`main` initializes `need[p][j] = max[p][j] - allocation[p][j]` and submits four requests. A resource vector like `(2,3,0)` means two units of resource A, three of B, and none of C. You can't substitute a unit of B when a process needs A, so compare columns individually, not by total.

| Step in `request_resources` | Why it matters |
|---|---|
| Validate the process and nonnegative request; check every component against `need[p]`. | Asking for more than the declared maximum is an **ERROR**, even if the resources happen to be free. |
| Check every component against `available`. | If it doesn't fit now, **WAIT**. No arrays have changed yet. |
| Tentatively grant: `available -= req`, `allocation[p] += req`, `need[p] -= req`. | We want to test the **new** state, not the old one. The process holds more and therefore needs less. |
| Call `is_safe(seq)`. | It works on a local `work` copy and records a possible finish order. `work += allocation[i]` for each simulated finish. |
| If safe, keep the grant; otherwise undo all three updates. | **GRANTED** affects the next request. **DENIED** means the request fits now, but has no safe finish order after the trial; leave the real state unchanged. |

**Follow the first request in the actual program:** Available starts at `(3,3,2)`. P1 holds `(2,0,0)` and needs `(1,2,2)`. It requests `(1,0,2)`, so the trial leaves Available `(2,3,0)`, P1's Allocation `(3,0,2)` and P1's Need `(0,2,0)`. P1 can now finish in the *simulation* and raise Work to `(5,3,2)`, making room for others. The actual Available stays at `(2,3,0)` after the grant; simulated completion hasn't returned real resources.

From there P4 asks for 3 A units but only 2 are free (**WAIT**). P0 asks for 2 B units; they are free, but after the trial no one could finish first (**DENIED**, roll back). P3 asks for an A unit despite needing zero more A (**ERROR**). Final Available is still `(2,3,0)`. See the [full table and safe sequence](OS_LAB_EXAM_QUESTIONS.md#q1-bankers-resource-request-lab-11). An unsafe state means you can't promise completion for all maximum claims, not that everyone is already deadlocked.

## Lab 12 — Directories, inode metadata and links

[Assignment](lab12/LAB-12_assign.pdf) · [`myls.c`](lab12/myls.c) · [`mymv.c`](lab12/mymv.c)

### First separate the name from the file

A directory maps **names to inode numbers**. Think of the **inode** as the file's record: it holds metadata such as permissions, owner, size and link count, and tells the filesystem where the file data is. A hard link is another name for the same inode. A symbolic link is a separate object that stores a **path** to another name.

```text
notes.txt ──┐
            ├──► inode 42 (the actual file; two hard-link names)
backup.txt ─┘
latest.txt ────► separate symlink inode storing "notes.txt"
```

If you remove `notes.txt`, `backup.txt` still works and inode 42's link count drops to 1. `latest.txt` still exists but the stored path no longer resolves. In that situation `lstat("latest.txt")` succeeds and `stat("latest.txt")` fails. `readlink("latest.txt",...)` can still read the target text.

### `myls.c`: turn directory entries into rows

1. **Get names.** `main` defaults to `"."`, opens the directory with `opendir`, and asks for one `struct dirent` at a time with `readdir`. Skip any `e->d_name[0]=='.'`. `e->d_name` only gives the entry's name, so construct `dir/name` to look it up in the right place.
2. **Get details.** `lstat(path,&st)` gets metadata for the entry itself. `mode_to_string` fills the first character with the file type (`-`, `d`, `l`, etc.), then checks owner/group/other permission bits for three groups of `rwx`. For example `-rw-r--r--` means regular file, owner read/write, everyone else read-only. The code uses `getpwuid`/`getgrgid` to turn IDs into names, with numeric fallback.
3. **Print and count.** The row contains `st_ino`, mode string, `st_nlink`, owner, group, `st_size`, and name. If `S_ISLNK(st.st_mode)`, `readlink(path, target, sizeof(target)-1)` copies the target text. On success add `target[n]='\0'` yourself before printing `-> target`. Add that entry's `st_size` and count it; `closedir` when finished. The byte total isn't a recursive sum or disk-block usage. Directory size, inode values and listing order can differ between runs or machines.

### `mymv.c`: change the name without copying bytes

For a regular file with one name, `stat(src,&st)` first reports e.g. inode 42 and one link. `link(src,dst)` creates the destination name for inode 42, so it temporarily has **two** names. Then `unlink(src)` removes the old name and the count returns to **one**. `stat(dst,&dst_st)` proves the inode is still 42. If it started with two names, the count goes `2 → 3 → 2`.

Handle a failed `link` **before** touching the source: `EEXIST` means destination name already exists, `EXDEV` means different filesystems, and `EPERM` can occur for a directory hard link (the program checks the source type). Other errors use `perror`. If `link` succeeds but `unlink` fails, both names may remain. This is why the exercise isn't an atomic `rename()` or a complete `mv` implementation. Use a regular file for the lab's inode comparison; use `lstat` if you need metadata about a symlink itself.

## Last five-minute recall

1. **Read count, not buffer size.** Check `-1` separately from `0`.
2. **Close unused pipe ends.** EOF requires all writers gone.
3. **Shared memory does not imply synchronization.** Wait for capacity/items before grabbing the buffer mutex.
4. **TCP is a stream.** Finish one frame before parsing the next.
5. **Peterson waits on `flag[other] && turn == other`.** Bakery compares `(ticket,index)`.
6. **Detection uses pending `Request`; safety uses max remaining `Need`.** Both add back `Allocation`.
7. **`lstat` + `readlink` for symlinks; `link` before `unlink` for the lab move.**
