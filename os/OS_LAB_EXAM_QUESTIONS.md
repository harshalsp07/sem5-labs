# OS Lab Exam — 2-hour mock and solved question bank

[Back to the lab-by-lab README](README.md). These are practice questions based on your assignments, not predictions of the actual paper. The C snippets show the parts to write under time pressure; links point to complete programs where available.

## Sit this mock before reading the solutions

Allow 5 minutes to read the paper, 105 to solve it, and 10 to compile, test and review. Use a scratch directory and no copied code on the first attempt.

| Time | Marks | Question |
|---|---:|---|
| 30 min | 30 | **A. Banker:** Implement the safety and request functions. Run the four Lab 11 requests in order. Show `Available` after each and one safe sequence. See Q1. |
| 25 min | 25 | **B. File utility:** Write low-level `head5`. Then explain how you would turn it into `fileinfo` without losing a word across chunks. Test an empty file, a long line and an unterminated last line. See Q3–Q4. |
| 25 min | 25 | **C. IPC:** Build parent/child arithmetic with two pipes. Draw the FD table first, then show exact-size I/O, close and reap. See Q7. |
| 15 min | 12 | **D. Synchronization:** Give one lost-update schedule and counterexamples to versions A/B/C. Write Peterson's entry/exit and state its memory assumption. See Q13. |
| 10 min | 8 | **E. Short answers:** Why doesn't one `recv` equal one message? Why use `lstat` for a dangling symlink? What's the file link count through `mymv` if it starts at 2? See Q10, Q17–Q18. |

**Self-grade:** A: vector checks (6), safety pass and sequence (10), rollback/commit (8), trace (6). B: argument/FD/error handling (6), chunk and fifth-newline logic (10), `in_word` across chunks (5), edge tests (4). C: `pipe`/`fork` and ownership (10), fixed-size I/O and arithmetic (10), close/reap/test (5). D: four schedules (8), Peterson and memory assumption (4). E: stream (3), symlink (3), link count (2).

**Swap-in mock:** Replace B with Q17 (`myls`, 25 min), C with Q9 (persistent converter, 25 min), and D with Q16 (lock ordering/watchdog, 15 min). This gives you a second paper without duplicating the Banker work.

## Q1. Banker's resource request (Lab 11)

**Prompt:** Implement `is_safe(seq)` and `request_resources(p, req)`. Process requests in order, retaining successful grants. Why are WAIT and DENIED different?

Initial Available `(3,3,2)`:

| Process | Allocation | Max | Need |
|---|---|---|---|
| P0 | `(0,1,0)` | `(7,5,3)` | `(7,4,3)` |
| P1 | `(2,0,0)` | `(3,2,2)` | `(1,2,2)` |
| P2 | `(3,0,2)` | `(9,0,2)` | `(6,0,0)` |
| P3 | `(2,1,1)` | `(2,2,2)` | `(0,1,1)` |
| P4 | `(0,0,2)` | `(4,3,3)` | `(4,3,1)` |

**Solution core.** Uses fixed dimensions `P`, `R` and the arrays from [`bankers_request.c`](lab11/bankers_request.c). `leq` is componentwise, not a sum comparison.

```c
static int leq(const int a[R], const int b[R]) {
    for (int j = 0; j < R; ++j)
        if (a[j] > b[j]) return 0;
    return 1;
}

static int safe(int seq[P]) {
    int work[R], done[P] = {0}, n = 0;
    for (int j = 0; j < R; ++j) work[j] = available[j];
    while (n < P) {
        int before = n;
        for (int i = 0; i < P; ++i) {
            if (done[i] || !leq(need[i], work)) continue;
            for (int j = 0; j < R; ++j) work[j] += allocation[i][j];
            done[i] = 1;
            seq[n++] = i;
        }
        if (n == before) return 0;
    }
    return 1;
}

static const char *request(int p, const int q[R], int seq[P]) {
    if (p < 0 || p >= P || q == NULL) return "ERROR";
    for (int j = 0; j < R; ++j) if (q[j] < 0) return "ERROR";
    if (!leq(q, need[p])) return "ERROR";
    if (!leq(q, available)) return "WAIT";
    for (int j = 0; j < R; ++j) {
        available[j] -= q[j];
        allocation[p][j] += q[j];
        need[p][j] -= q[j];
    }
    if (safe(seq)) return "GRANTED";
    for (int j = 0; j < R; ++j) {
        available[j] += q[j];
        allocation[p][j] -= q[j];
        need[p][j] += q[j];
    }
    return "DENIED";
}
```

| Request | Result and why | Available afterward |
|---|---|---|
| P1 `(1,0,2)` | **GRANTED**. Tentative Work `(2,3,0)`; after P1, P3, P4, P0, P2 it becomes `(5,3,2) → (7,4,3) → (7,4,5) → (7,5,5) → (10,5,7)`. | `(2,3,0)` |
| P4 `(3,3,0)` | **WAIT**: only two A units are free. No tentative grant. | `(2,3,0)` |
| P0 `(0,2,0)` | **DENIED**: it fits, but tentative Work `(2,1,0)` cannot satisfy anyone's Need. Roll back. | `(2,3,0)` |
| P3 `(1,0,0)` | **ERROR**: P3 needs zero more A units. | `(2,3,0)` |

Work models a hypothetical future. It can rise to `(10,5,7)` in a trace without the real Available ever changing beyond the first grant. `Work += Allocation` is correct because the hypothetical grant of Need and its later return cancel.

## Q2. Lab 10 Banker variants — trace them without code

**One resource:** Max `(9,4,7)` and Allocation `(3,2,2)` for A/B/C, with 3 free. Initial Need is `(6,2,5)`: `B → C → A`, Work `3 → 5 → 7 → 10`. B asks 2: tentative Work is 1, B's Need is 0; `B → C → A` is still safe, so **grant**. If A has 4 and there are 2 free, B can finish but only raises Work to 4; A and C each need 5, making it **unsafe**. B asking 2 in that modified state is postponed: after granting, B could finish but A and C would still be stuck in the safety test. With original allocations, A asking 1 is also postponed: B can finish from Work 2, but then Work is 4 and both remaining Needs are 5. None of these unsafe results alone proves a current deadlock.

**Four resources (T/P/S/C):** Use the handout's data:

| Process | Has | Max | Need |
|---|---|---|---|
| A | `3011` | `4111` | `1100` |
| B | `0100` | `0212` | `0112` |
| C | `1110` | `4210` | `3100` |
| D | `1101` | `1111` | `0010` |
| E | `0000` | `2110` | `2110` |

Start with `1020`. `D E A B C` works. B asks `0010`: tentative Work `1010`; `D E A B C` still works, with Work after D `2111` and after A `5122`. **Grant B**, so committed Available is `1010`. Now E asks `0010`: tentative Work `1000`; D needs a scanner, A and C need a plotter, B needs a plotter and CD-ROMs, and E still needs tapes and a plotter. No first process is feasible. **Postpone E** and keep `1010`.

## Q3. Write `head5` and a robust copy loop (Lab 3)

**Prompt:** Use `open`, `read`, `write`, `close` only for data I/O. Do not read the whole file into memory.

**Solution:** Open input read-only. For each read, either emit the whole chunk or find the fifth newline and emit only through it. This core uses `read_retry` and `write_all` below; the caller checks arguments, opens/closes the FD, reports errors, and returns a nonzero status on failure.

```c
/* Headers: <unistd.h>, <errno.h>. */
static ssize_t read_retry(int fd, void *buf, size_t len) {
    ssize_t n;
    do { n = read(fd, buf, len); } while (n < 0 && errno == EINTR);
    return n;
}

static int write_all(int fd, const void *buf, size_t len) {
    const char *p = buf;
    while (len) {
        ssize_t n = write(fd, p, len);
        if (n < 0 && errno == EINTR) continue;
        if (n <= 0) {
            if (n == 0) errno = EIO;
            return -1;
        }
        p += n;
        len -= (size_t)n;
    }
    return 0;
}

static int head5(int fd) {
    char buf[1024];
    int lines = 0;
    for (;;) {
        ssize_t n = read_retry(fd, buf, sizeof buf);
        if (n <= 0) return n == 0 ? 0 : -1;
        size_t end = 0;
        while (end < (size_t)n && lines < 5)
            if (buf[end++] == '\n') ++lines;
        if (write_all(STDOUT_FILENO, buf, end) < 0) return -1;
        if (lines == 5) return 0;
    }
}
```

For `cp`, use the same read loop and `write_all(dst, buf, n)`; no newline scan. `open(src, O_RDONLY)`, then open/create the destination with mode `0644`. For same-file protection, open the destination **without** `O_TRUNC`, compare the two open FDs with `fstat` (`st_dev` and `st_ino`), then `ftruncate` a distinct regular destination before writing. Test byte equality using `cmp`, with an empty file and a binary file bigger than one chunk. [Full `head5`](lab-3/assignment/head5.c) · [Original `mycp`](lab-3/assignment/mycp.c).

## Q4. `fileinfo` / `wc`: count correctly across reads

**Prompt:** Report bytes, lines, words and read/write accessibility. What if a word crosses a buffer boundary?

```c
/* Inside the caller: byte/line/word counts and in_word start at zero.
   For each successful read of n bytes: */
bytes += n;
for (ssize_t i = 0; i < n; ++i) {
    unsigned char ch = (unsigned char)buf[i];
    if (ch == '\n') ++lines;
    if (isspace(ch)) in_word = 0;
    else if (!in_word) { ++words; in_word = 1; }
}
```

Keep `in_word` outside the loop over chunks. After EOF, print totals and `access(path,R_OK)==0` / `access(path,W_OK)==0`. For `"ab cd\nEF"`: 8 bytes, 3 words, **1** newline. If instructions count a final unterminated record as a line, add one when the file is nonempty and its final byte isn't `'\n'`. [Full source](lab-3/assignment/fileinfo.c).

## Q5. Write numbered `grep` without loading the file

**Prompt:** Print only matching lines including the final line with no newline. What about a 5000-byte line?

**Solution:** Keep `line_no=1`, `used=0`, and a resizable line buffer. On each byte, append it if not newline, growing the buffer when needed. At newline, append `'\0'`, search (use `strcasestr` with `_GNU_SOURCE` to match the PDF's case-insensitive example; `strstr` for case-sensitive), print if matching, increment `line_no`, reset `used`. On clean EOF flush a nonempty last line. On read failure don't treat an incomplete line as EOF; free memory and report the error. A fixed maximum is also defensible if the question allows it and you explicitly report oversized lines. The [original](lab-3/assignment/mygrep.c) truncates them. Test with `printf 'ok\nERROR one\nok\nerror two'` and expect lines 2 and 4.

## Q6. Mini Unix commands and syscall viva

- **Create without erasing:** `fd = open(path, O_WRONLY | O_CREAT, 0644)`; check and `close(fd)`. `O_TRUNC` would erase old contents. A complete `touch` also updates timestamps.
- **Append vs truncate:** `O_APPEND` writes at end; `O_TRUNC` resets a regular file to length zero when opening for writing.
- **Make/remove directory:** `mkdir(path,0755)` and `rmdir(path)`; the latter needs an empty directory. `unlink` removes a file name. `getcwd(buf,sizeof buf)` implements the core of `pwd`.
- **What does `perror` print?** Your label plus the error text for current `errno`; call it after a failed call, before unrelated calls change `errno`.

## Q7. Two-pipe arithmetic (Lab 5)

**Prompt:** Parent sends two integers; child returns sum, difference and product. Why can a program appear to hang after moving `waitpid` earlier?

**Solution:** Define two pipes `p2c`, `c2p` before forking; fix the payload sizes, e.g. `long long in[2], out[3]` for small input values. For an exact-size read, loop with `read_retry(fd, p + done, len - done)` until `done==len`; error or early EOF is a failed message. Use `write_all` from Q3.

```text
parent: close p2c[0], c2p[1]
        read two inputs; write_all(p2c[1], in, sizeof in); close p2c[1]
        read_exact(c2p[0], out, sizeof out); close c2p[0]
        waitpid(child, &status, 0); check status and display out
child:  close p2c[1], c2p[0]
        read_exact(p2c[0], in, sizeof in); close p2c[0]
        out = {in[0]+in[1], in[0]-in[1], in[0]*in[1]}
        write_all(c2p[1], out, sizeof out); close c2p[1]; _exit(status)
```

On invalid input the parent should close its request writer and reap the child; the child handles EOF instead of doing arithmetic on garbage. If the parent waits **before sending**, the child can wait forever for input. If it sends but waits **before draining** a large reply, the child can block on a full reply pipe. The three-value reply is small but the ordering should still be drain, then reap. Input `7 3` gives `(10,4,21)`. [Full lab program](lab-5/lab5_solutions/pipe.c).

## Q8. Shared-memory priority scheduler and bounded buffer

**Prompt A:** Use two executables and a 5-job segment. Predict order for `(ID, priority, burst)`: `(101,2,1) (102,9,1) (103,5,1) (104,9,1)`.

**Solution:** Share an identical struct definition. Creator calls `ftok` → `shmget(..., IPC_CREAT | permissions)` → `shmat`, validates 1–5 jobs, writes them, then detaches. Start scheduler after creator exits; it attaches using the same key. Repeatedly scan unfinished jobs and replace `best` only when `best==-1` or the candidate's priority is strictly higher. After simulating its burst mark it finished. Order **102, 104, 103, 101**. Detach and remove the segment after consuming it. Concurrent publication requires a ready semaphore or other synchronization. [Producer](lab-5/lab5_solutions/job_producer.c) · [Consumer](lab-5/lab5_solutions/job_consumer.c).

**Prompt B:** Implement a capacity-5 ring for two processes without polling. Explain why swapping producer waits can deadlock.

```text
shared state: int buf[5], in=0, out=0;
shared semaphores: empty=5, full=0, mutex=1; sem_init(..., 1, value)
producer: wait(empty); wait(mutex); buf[in]=item; in=(in+1)%5;
          post(mutex); post(full);
consumer: wait(full); wait(mutex); item=buf[out]; out=(out+1)%5;
          post(mutex); post(empty);
```

Wait on the capacity semaphore before entering the critical section. Otherwise a producer on a full ring can hold the mutex while waiting for space and a consumer can never get the mutex to make space. The dual mistake fails on an empty ring. Swapping two non-blocking `post` calls after the update can cause extra contention, not this deadlock. In real C handle `EINTR` in `sem_wait`, and destroy semaphores only after both workers are done. Agree on a fixed item count or an explicit end marker so the consumer knows when to stop.

## Q9. Complete the persistent unit converter (Lab 6)

**Prompt:** Implement port 8080 server/client behavior; run two conversions, a malformed command, then EXIT on one connection.

**Solution:** Server listens; each `accept` enters a session; the session reads complete newline-delimited requests and writes a newline-delimited response. A simple exam `read_line` may read one byte at a time into a bounded buffer; on overflow either drain to the next newline and report error, or close, rather than treat the remainder as a command. Client reads a line from stdin, sends it, reads exactly one response line, and repeats. Inside the session, strip `\r\n`, handle `EXIT` separately, then:

```c
/* Headers: <stdio.h>, <string.h>, <math.h>. */
char op[32], extra;
double x, y;
if (sscanf(line, "%31s %lf %c", op, &x, &extra) != 2 || !isfinite(x))
    return "ERR bad request";                 /* sketch: format/send a response */
if      (!strcmp(op, "CM_TO_M")) y = x / 100.0;
else if (!strcmp(op, "M_TO_KM")) y = x / 1000.0;
else if (!strcmp(op, "C_TO_F"))  y = x * 9.0 / 5.0 + 32.0;
else if (!strcmp(op, "KG_TO_G")) y = x * 1000.0;
else return "ERR unknown operation";
/* Check isfinite(y); snprintf response with units and trailing newline. */
```

Expected: `CM_TO_M 250` → `2.50 m`; `C_TO_F -40` → `-40.00 F`; `KG_TO_G nope` → error; `EXIT` ends the session but another client can connect. [Server](lab-6/task1/server_task1.c) · [Client](lab-6/task1/client_task1.c). Adapt the framing rather than copying the demo's single-read assumption.

## Q10. Persistent TCP file transfer and framing

**Prompt:** Define the message format and transfer a binary file larger than 4096 bytes. How do you distinguish the next command from file contents?

**Solution:** A TCP socket is an ordered byte stream. Use explicit framing: command and name length as big-endian 32-bit fields, then the name bytes. For upload, follow with a big-endian 64-bit file size and exactly that many bytes; receiver replies with status. For download, send status first; only success is followed by size and exactly that many bytes. Reject invalid sizes or names before using them. Read fixed fields with exact-length loops; no `strlen` on binary data.

```text
remaining = size declared in frame
while remaining > 0:
    k = min(remaining, sizeof buffer)
    read exactly k from input (file or socket), else fail transfer
    write all k to output (socket or file), else fail transfer
    remaining -= k
```

Missing download: status only; client must not wait for a length field. Mid-payload failure: don't resume parsing commands on an unknown boundary; close the connection and discard an incomplete output. For a local functional test use an empty file, a missing file, and a binary file larger than the buffer; check a downloaded copy with `cmp`. [Server](lab-6/task2/server_task2.c) · [Client](lab-6/task2/client_task2.c).

## Q11. Child-output capture (local practice)

**Prompt:** With a trusted local program, capture stdout and stderr using `fork`, `dup2`, `exec` and a pipe. Why read before waiting? How does this relate to Lab 6 Task 3?

**Solution:** Make a pipe. In the child close the read end, redirect fd `1` and `2` to the write end with `dup2`, close the original write FD, run a **fixed trusted** executable, and `_exit(127)` if exec fails. In the parent close the write end, drain the read end until EOF, close it, then `waitpid` and check `WIFEXITED` before `WEXITSTATUS`. For a concrete test use `/bin/echo` with fixed `"hello"` argument; expect `hello` and exit status 0. If the parent waits first, enough child output can fill the pipe and block the child before exit. The lab tests the same output-capture idea: compilation errors should reach the caller, a failed compile must not be treated as success, and returned bytes are **text output**, not an executable. Practise this locally rather than building a service that executes uploaded programs.

## Q12. Signal-controlled state machine

**Prompt:** Print PID and status every second. `USR1` pauses application activity, `USR2` resumes, `INT` warns, `TERM` exits cleanly.

```c
/* Headers: <signal.h>, <stdio.h>, <unistd.h>. */
static volatile sig_atomic_t paused, stopping;
static void handle(int sig) {
    if (sig == SIGUSR1) paused = 1;
    else if (sig == SIGUSR2) paused = 0;
    else if (sig == SIGTERM) stopping = 1;
    else if (sig == SIGINT) {
        static const char msg[] = "SIGINT: continuing\n";
        (void)write(STDERR_FILENO, msg, sizeof msg - 1);
    }
}
```

In `main`, install the handler for each signal with `signal` if the prompt requires it (check for `SIG_ERR`), or use `sigaction`. Print and flush `getpid()`; `while (!stopping) { puts(paused ? "PAUSED" : "RUNNING"); fflush(stdout); sleep(1); }`. In a real worker, only do application work when not paused. Exit outside the handler. Test using `kill -USR1 PID`, `kill -USR2 PID`, Ctrl+C, then `kill -TERM PID`. A handler can interrupt `sleep`, so ticks may come sooner around signals. `write` is async-signal-safe; `printf` is not. [Original source](lab-6/task4/signal_task4.c).

## Q13. Lost update, strict alternation, flag variants and Peterson (Lab 9)

**Prompt:** Two processes each increment a counter 100 times. Give the expected value, a race interleaving, three failure explanations, and the corrected entry predicate.

**Solution:** Expected **200**. From 10: A reads 10, B reads 10, A writes 11, B writes 11. One update vanishes. A correct observed 200 can be a lucky schedule.

| Version | Counterexample |
|---|---|
| Strict alternation | P0 exits, sets `turn=1`; P1 does unrelated work forever and P0 cannot re-enter an empty critical section. |
| Check then set | P0 checks `flag[1]==0`; P1 checks `flag[0]==0`; then both set own flags and enter. |
| Set then wait | P0 sets `flag[0]=1`; P1 sets `flag[1]=1`; both wait for the other to clear, but clearing happens only after entry. |

```text
other = 1 - me
flag[me] = 1
turn = other
while flag[other] && turn == other: spin
counter++               # critical section
flag[me] = 0
```

If both flags are set, the last assignment to `turn` selects which contender gets precedence and makes the last writer wait. Correctness assumes sequential consistency; `volatile` is not a portable lock. If asked to implement a reliable process-shared counter, use the mutex in Q14. See the [Lab 9 code map](README.md#lab-9--races-flawed-locks-and-peterson).

## Q14. Bakery, process-shared mutex and semaphore philosophers (Lab 10)

**Bakery question:** P2 and P4 both have ticket 7; who goes first? Write the wait conditions and explain `choosing`.

**Answer:** P2 by index. Set `choosing[i]=1`, take `1+max(number[])`, set `choosing[i]=0`. For `p != i`: wait while `choosing[p]`; then wait while `number[p]!=0 && (number[p]<number[i] || (number[p]==number[i] && p<i))`. Set `number[i]=0` on exit. If you skip `choosing`, one process can see 0 while another is still assigning a ticket and pass a contender that ends up with precedence. Expected counts: `3×10000=30000`, `5×10000=50000`, `8×10000=80000`, or `8×100=800` if retaining eight processes. [Code](lab10/LAB-10/bakery_processes.c).

**Mutex question:** Replace spinning with a process-shared blocking lock and explain timing.

```c
/* sh points to a shared mmap, before any fork. Check pthread return codes. */
pthread_mutexattr_t attr;
pthread_mutexattr_init(&attr);
pthread_mutexattr_setpshared(&attr, PTHREAD_PROCESS_SHARED);
pthread_mutex_init(&sh->mutex, &attr);
pthread_mutexattr_destroy(&attr);
/* In each worker: */
pthread_mutex_lock(&sh->mutex);
++sh->counter;
pthread_mutex_unlock(&sh->mutex);
/* Parent: after reaping every worker, destroy mutex and munmap. */
```

A contending process can block instead of continually spinning. If both workers run 1000 increments and each sleeps 1 ms while holding the lock, the serialized sleeps alone account for roughly two seconds of wall time; that isn't two seconds of user CPU time. [Code](lab10/LAB-10/mutex_processes.c).

**Dining question:** Fill `test`, `take_forks`, `put_forks`. Why not three current eaters?

**Answer:** Under the state mutex, `test(i)` checks `HUNGRY` and neither `(i+4)%5` nor `(i+1)%5` is `EATING`; on success mark `EATING` and post `s[i]`. `take`: lock mutex, mark `HUNGRY`, call `test(i)`, unlock mutex, wait on `s[i]`. `put`: lock mutex, mark `THINKING`, test both neighbors, unlock. Adjacent philosophers share a fork and cannot eat together; each eater needs two distinct forks, so `2*eaters ≤ 5`. `MEALS=20` means 100 completions if all finish. Don't infer a universal starvation guarantee from a finite run. [Code](lab10/LAB-10/dining_philosophers.c).

## Q15. Detection, recovery and a resource graph

**Prompt:** Replace safety's `Need` with current `Request` for deadlock detection. Trace the original and modified lab inputs. Which rows should be considered for recovery?

**Solution:** Start `Work=Available`, then repeatedly find unfinished `i` with `Request[i] <= Work`; simulate completion with `Work += Allocation[i]`. Stop on a full pass with no progress. In the lab's all-unfinished convention, remaining rows can include waiters blocked behind a deadlock. A textbook detection variant initially marks zero-allocation rows finished because they cannot hold up others.

| Case | Trace/result |
|---|---|
| `A=(2,1,0,0)`, P3 request `(2,1,0,0)` | P3 finishes and Work becomes `(2,2,2,0)`; P2 → `(4,2,2,1)`; P1 → `(4,2,3,1)`. |
| P3 asks for a scanner too: `(2,1,1,0)` | No one can go first. P1 lacks a CD-ROM; P2 and P3 lack a scanner. All three are stuck. |
| Recovery | P1 holds only one unit (the scanner); release it to real Available `(2,1,1,0)`, mark P1 removed, zero its rows. Now P2 then P3 can finish. |
| Seven-process handout graph | S is the only initially free resource; A, C and F can finish. Cycle: `D → T → E → V → G → U → D`. B waits for T held by E but holds nothing; it is blocked, not a member of the cycle. A victim from D/E/G can break the cycle; killing B returns nothing. |

Use `sum(Allocation[i][j])` to rank eligible victims; break ties by index if no tie rule is given. Return the victim's resources to the **real** Available, then restart detection with fresh Work. Don't count a killed row as a process that completed normally. See the [source/handout differences](README.md#lab-10--bakery-mutex-philosophers-and-deadlock).

## Q16. Process philosophers with `flock` (Lab 11)

**Prompt:** Show a reproducible deadlock, fix it without eliminating parallel eating, and recover through a watchdog.

**Solution:** Fork five children, each having separately opened fork descriptors. In left-first mode ensure all five have locked `i` (first-meal barrier); then release the barrier so each waits for `(i+1)%5`. No one releases the fork already held, so all four deadlock conditions hold. In fixed mode **omit the barrier** and take `min(i,(i+1)%5)` before `max(...)`; P4 takes 0 before 4. Following a wait cycle would require strictly increasing fork IDs back to the start, which is impossible. Unlock both after each of three meals.

Parent polls `waitpid(-1,&status,WNOHANG)` until all five successful exits or the eight-second deadline. Check exit statuses and clear each reaped PID from the live set. On deadline send `SIGKILL` only to tracked, positive, unreaped child PIDs; reap each. Expect `0 of 5 ... DEADLOCK` in the synchronized left-first demo, and all 15 meals in fixed mode. Don't signal a process group by passing `0` or `-1` accidentally. [Full source](lab11/philosophers.c).

## Q17. Write a miniature `ls -li` (Lab 12)

**Prompt:** Show inode, mode, link count, name owner/group, size, and symlink target for non-hidden entries. Should dangling links appear?

**Solution:** Yes. `opendir(argv[1] or ".")`, iterate over `readdir`, skip names whose first byte is `.`, join directory and name (check `snprintf` for truncation), `lstat` each joined path, and print metadata. Use the nine masks from `S_IRUSR` through `S_IXOTH` to fill `"rwxrwxrwx"` or `'-'` in each position; prepend type, append `'\0'`. If asked, add set-ID/sticky letters. Convert IDs via `getpwuid` and `getgrgid`; fall back to raw IDs. For `S_ISLNK(st.st_mode)`:

```c
char target[1024];
ssize_t len = readlink(path, target, sizeof target - 1);
if (len < 0) perror("readlink");
else {
    target[len] = '\0';
    printf(" -> %s", target);
    /* A full buffer can mean truncation; grow and retry if exact output is required. */
}
```

Add `st_size` and increment the count for each listed entry; call `closedir`. To distinguish `readdir` errors from EOF, clear `errno` immediately before each call and check it if `readdir` returns `NULL`. Tests: regular file, directory, dotfile, relative symlink, dangling symlink. A relative symlink target is interpreted relative to the link's parent when followed. Total bytes aren't `ls -l`'s block total and not recursive. [Full source](lab12/myls.c).

## Q18. Implement an inode-preserving move (Lab 12)

**Prompt:** Move a file without copying. Trace `st_nlink` if the source has two names already. What if the destination exists, or removal fails?

**Solution:** Validate two paths; stat a regular source for the before report. `link(src,dst)` adds a third name for the inode. If it fails, don't unlink the source: report `EEXIST`, `EXDEV`, or `EPERM` for a directory; otherwise `perror`. `unlink(src)` then reduces the count to two; stat the destination to compare inode and link count. Trace **2 → 3 → 2**, same inode throughout. If unlink fails, report failure and that both names may remain. The operations are not atomic as a pair; real same-filesystem moves normally use `rename`. Unlinking the last name doesn't immediately free an inode held open by a process. A symlink is a distinct inode containing a path, and can point across filesystems. [Full source](lab12/mymv.c).

## Q19. Extra drills from `notes/Practice question`

The [practice sheet](notes/Practice%20question) also has memory-management questions outside the requested lab scope. These are its first seven, which match the requested synchronization/deadlock material:

1. **Three resource types, five of each.** Allocations `121,201,221` leave `(0,1,2)`. Remaining requests `103,012,120`. P1 fits first → `(2,1,3)`; then P0 → `(3,3,4)`; then P2 → `(5,5,5)`. Safe if the request rows represent the full remaining needs, as the question states.
2. **Six drives, at most two per process.** Maximum guaranteed deadlock-free `n=5`. With five processes each holding one, one drive remains so one can get its second and finish. With six, each can hold one and wait forever. This assumes processes release on completion and no unrelated blocking.
3. **Swap waits or posts?** Producer `wait(mutex)` before `wait(free)` can deadlock at full buffer. Consumer swapping the two posts after removal doesn't cause this deadlock.
4. **Nine correct semaphore users plus P10 doing V instead of P.** Maximum **10** can be inside. While the nine that got permits are held inside by scheduling, P10 repeatedly posts and admits another one; finally let P10 enter and stop it inside too.
5. **Two locks `SX`, `SY`.** One answer: `L1=P(SX), L2=P(SY), L3=P(SX), L4=P(SY)`. Same acquisition order eliminates the cycle; different unlock order doesn't create this lock-order cycle. Consistently taking SY first would also work.
6. **Peterson's predicate:** `flag[j] && turn == j`.
7. **Reversed names in the sheet:** It defines `empty=0` as the **readable item count** and `full=N` as the **writable slot count**. So producer `P=full, Q=empty`; consumer `R=empty, S=full`. Follow meanings and initial values, not the names.

## Final review checklist

- Can I reconstruct every FD owner and close order before writing the code?
- Can I explain from a trace why a request is WAIT, DENIED, ERROR or GRANTED?
- Did I test a short read, no newline, empty input or other edge case relevant to my solution?
- Did I report actual outputs for concurrency instead of assuming expected totals?
- If the program blocks, am I waiting for a real event, or holding the lock the producer of that event needs?
