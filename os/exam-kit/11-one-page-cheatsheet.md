# One-page cheat sheet

**Read this last.** If you remember only the boxes here, you can reconstruct most answers.

## 1. File I/O — Lab 3

```c
int fd = open(path, O_RDONLY);                  /* -1 + errno */
ssize_t n = read(fd, buf, sizeof buf);          /* 0 = EOF, <0 = error */
while (n > 0) { write_all(out, buf, n); n = read(fd, buf, sizeof buf); }
close(fd);
```

| Thing | Rule |
|---|---|
| Short read/write | May transfer less than requested; loop, update pointer/count. |
| `EINTR` | Retry; some bytes may already have moved. |
| EOF | `read` returns 0. `feof` is true only after a read hits the end. |
| `head5` | Count `\n`; write only through the 5th; if fewer, write all; final line without `\n` still counts. |
| `mycp` | Open source first; open destination **without** `O_TRUNC`; compare `fstat` `st_dev`+`st_ino`; reject same; then truncate and copy. |
| `mygrep` | Dynamic line buffer; final unterminated line; case-insensitive uses GNU `strcasestr`. |
| `fileinfo` | Carry `in_word` across reads; count newlines, not “logical lines.” |
| `stat` | `st_size` apparent bytes; `st_blocks` allocated 512-byte units. |

**Open flags:** `O_RDONLY`/`O_WRONLY`/`O_RDWR`, `O_CREAT` (needs mode), `O_TRUNC`, `O_APPEND`, `O_EXCL`, `O_CLOEXEC`, `O_NONBLOCK`.

## 2. Pipes and IPC — Lab 5

**Two-pipe arithmetic FD table (after fork):**

| Process | `to_child[0]` | `to_child[1]` | `to_parent[0]` | `to_parent[1]` |
|---|---|---|---|---|
| parent | close | write request → close | read response → close | close |
| child | read request → close | close | close | write response → close |

`printf '7 3\n' | ./pipe_arith` → **sum 10, difference 4, product 21**.

**Rules:**

- Reader sees EOF only when **all** write ends are closed.
- A pipe is a byte stream; one `read` ≠ one message. Use `read_exact` for a fixed struct.
- `PIPE_BUF` (≥512, usually 4096) is the atomic write limit; larger writes may interleave.
- A full pipe blocks the writer; a parent that waits before draining can deadlock.
- Shared memory: `shmget → shmat → use → shmdt → shmctl(IPC_RMID)`; no built-in synchronization.
- `mmap(MAP_SHARED|MAP_ANONYMOUS)` before `fork` shares pages; `MAP_PRIVATE`/`malloc` are COW-private.
- Priority scheduler sample order: **102, 104, 103, 101**; ties keep input order (strict `>` selection).
- Bounded buffer: `empty` (N), `full` (0), `mutex` (1). Producer: `wait(empty) → wait(mutex) → put → post(mutex) → post(full)`. Consumer: `wait(full) → wait(mutex) → get → post(mutex) → post(empty)`. **Capacity before mutex.**

## 3. TCP and signals — Lab 6

**Server:** `socket → setsockopt(SO_REUSEADDR) → bind → listen → accept → serve → close(client)`. Listening socket stays open; `accept` returns a **new** connected fd.
**Client:** `socket → connect → send/recv → close`.

| Thing | Rule |
|---|---|
| TCP | Ordered **byte stream**, no message boundaries. Frame with newline, fixed size, or length prefix. |
| `send` | May be short; loop. `0` for nonzero request = error. |
| `recv` | `0` = orderly peer close (EOF); `<0` = error; short read normal. |
| `SIGPIPE` | Write to closed peer; default kills. Use `MSG_NOSIGNAL` or ignore. |
| Endianness | `htons` 16-bit port, `htonl` 32-bit, `htobe64` 64-bit file size. |
| `EADDRINUSE` | Old server or `TIME_WAIT`; `ss -ltnp`, `lsof -i :8080`, `SO_REUSEADDR`. |
| `ECONNREFUSED` | No listener; wrong IP/port. |
| Task 2 protocol | `cmd (htonl)`, `name_len (htonl)`, name bytes, `size (htobe64)`, data; status on every path. |
| Task 3 | `pipe`; `fork`; child `dup2(write, STDOUT/STDERR)`, close ends, `execl`; parent closes write, reads until EOF, `waitpid`; cleanup. |
| Task 3 bug | Parent waits before draining → child fills pipe → deadlock; fixed 32 KiB buffer can stop reading. |

**Signals:**

```c
static volatile sig_atomic_t flag;
static void handler(int sig) { flag = 1; }   /* only a flag */
struct sigaction sa = { .sa_handler = handler };
sigemptyset(&sa.sa_mask);
sa.sa_flags = 0;                              /* or SA_RESTART */
sigaction(SIGTERM, &sa, NULL);
```

- Safe in a handler: `write`, `read`, `open`, `close`, `_exit`, `kill`, `sigaction`, `sigprocmask`, `alarm`, `sem_post`.
- Unsafe: `printf`, `malloc`, `free`, `exit`, `strerror`, most stdio, ordinary mutexes.
- `SIGKILL` (9) and `SIGSTOP` (19) cannot be caught/blocked/ignored.
- `SIGTERM`/`SIGINT` catchable; `SIGUSR1`/`SIGUSR2` user-defined; `SIGCHLD` child change; `SIGCONT` resume.
- `EINTR`: retry. `SA_RESTART`: restart certain calls.
- Task 4 sequence: `RUNNING → PAUSED → RUNNING → SIGINT warning → SIGTERM exit`.

## 4. Races and Peterson — Lab 9

**Lost update:**

```text
P0: load 5
P1: load 5
P0: store 6
P1: store 6      <- one increment lost
```

`counter++` = load/add/store; not atomic. `volatile` forces loads/stores but gives no atomicity/ordering.

| Version | Entry | ME? | Progress? | Bounded? | Typical |
|---|---|---|---|---|---|
| Race | none | No | — | — | 1000, 1002, 1000 |
| A strict alternation | `while (turn != me);` | Yes | **No** | Yes | 2000 |
| B check-then-set | `while (flag[other]); flag[me]=1;` | **No** | Usually | Not guaranteed | 2000 |
| C set-then-wait | `flag[me]=1; while (flag[other]);` | Yes | **No (deadlock)** | No | 2000 or hang |
| Peterson | `flag[me]=1; turn=other; while (flag[other] && turn==other);` | Yes | Yes | Yes | 2000 |
| No-wait | flags set, no loop | **No** | — | — | 2000 (not proof) |

**Peterson exit:** `flag[me] = 0;`. Proof of ME: consider the last write to `turn`; that writer waits if the other is interested. Bounded waiting: after I set my flag, the other can enter at most once. Two processes only. For N, use bakery/mutex/semaphore. `volatile` is not enough for a portable memory model; use `_Atomic`/fences.

**Process-shared mutex:**

```c
pthread_mutex_t *m = /* in mmap(MAP_SHARED) */;
pthread_mutexattr_t a;
pthread_mutexattr_init(&a);
pthread_mutexattr_setpshared(&a, PTHREAD_PROCESS_SHARED);
pthread_mutex_init(m, &a);        /* before fork */
```

Semaphore for shared binary lock: `sem_init(&s, 1, 1)`; counter: `sem_init` at 0; `-pthread`. A mutex waiter sleeps (futex); a spinlock burns CPU.

## 5. Bakery, dining, detection — Lab 10

**Bakery:**

```c
choosing[i] = 1;
number[i] = 1 + max(number[0..N-1]);
choosing[i] = 0;
for (p = 0; p < N; p++) {
    while (choosing[p]) sched_yield();
    while (number[p] != 0 &&
           (number[p] < number[i] ||
            (number[p] == number[i] && p < i))) sched_yield();
}
/* CS */
number[i] = 0;
```

`NPROC=3`, `ITERATIONS=10000` → **30000**; 5 → 50000; 8 → 80000. Ties: lower index. `choosing[]` prevents comparing against a stale ticket during the doorway. Removing it may still print 30000 — not proof.

**Dining philosophers (monitor):** states `THINKING, HUNGRY, EATING`; `mutex=1`, `s[i]=0`. `test(i)` sets EATING and posts `s[i]` only if both neighbors are not EATING. Release `mutex` **before** `sem_wait(&s[i])`. At most **2 of 5** eat. Expected meals `5*20=100` (or `5*MEALS`). Deadlock-free; starvation not strictly guaranteed.

**Detection:** `Work = A`; repeatedly finish any `R[i] <= Work`, `Work += C[i]`; no progress → deadlocked.

| Case | A | Result |
|---|---|---|
| Original P3 request `(2,1,0,0)` | `(2,1,0,0)` | safe; finish **P3 P2 P1** |
| Modified P3 `(2,1,1,0)` | `(2,1,0,0)` | deadlock P1 P2 P3; kill P1; then P1 P2 P3 finish |
| Seven-process graph | `(0,1,0,0,0,0)` | deadlocked **B D E G**; kill B, then D |

Seven-process cycle: **D→T→E→V→G→U→D**. B is reported though not in the cycle: it waits for T held by E, and E never releases.

**Single-resource Banker:** `Max {9,4,7}`, `Alloc {3,2,2}`, `Avail 3`; Need A6, B2, C5. Initial safe order **B C A**. A asks 1 → unsafe (only B finishes) → **POSTPONED**. Alternate copy: B asks 2 → safe **B C A** → GRANTED.

**Multi-resource Banker:** initial safe order **D E A B C**. B asks `(0,0,1,0)` → **GRANTED**; then E asks `(0,0,1,0)` → **UNSAFE, POSTPONED**.

**Safe vs unsafe vs deadlocked:** safe = some order finishes all; unsafe = no guaranteed order; deadlocked = already stuck. Deadlock ⊆ unsafe; unsafe ≠ deadlock. Banker uses **Need**; detection uses **Request**.

## 6. Lab 11 — exact answers

**Need:** P0 `7 4 3`, P1 `1 2 2`, P2 `6 0 0`, P3 `0 1 1`, P4 `4 3 1`. Totals A10 B5 C7.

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

**Check order:** negative/invalid → ERROR; `req > Need` → ERROR; `req > Available` → WAIT; tentative grant; `is_safe` yes → GRANTED, no → rollback all three arrays → DENIED. `Work` is a copy; `Finish` marks simulation completion; outer `while` re-scans.

**Philosophers:** bad: left `id`, right `(id+1)%5`; all hold left, wait right → cycle. Fixed: lower-numbered fork first; P4 order **0 then 4**; all waits increase, no cycle. Barrier: each child writes ready after first lock; parent waits for 5, releases 5; makes bad deadlock deterministic. Watchdog: 8 s, `waitpid(-1,...,WNOHANG)`, `SIGKILL`, reap, zero pid. `flock` released on death; lock file remains. Do not unlink while running (new inode defeats lock).

## 7. Filesystem — Lab 12

**Inode vs name vs fd:**

```text
name (directory entry) → inode (metadata + blocks)
fd → open file description (offset/flags) → inode
hard link: two names → same inode
symlink: own inode → target path string
```

| Thing | Rule |
|---|---|
| Hard link | Same inode, `nlink++`, no cross-fs (`EXDEV`), no dirs (`EPERM`). |
| Symlink | Own inode, target string, can cross fs and dangle. |
| `stat`/`lstat` | Follow / do not follow symlink. |
| `readlink` | Copies target, **no NUL**, silent truncation if buffer small. |
| `unlink` open file | Name gone; data alive until last fd closes. |
| Directory `nlink` | `2 + immediate subdirectories`. |
| `myls` | Skip leading `.`; `lstat`; mode string; owner/group; symlink `->`; total sum `st_size`. |
| `mymv` | `stat` → `link` → `unlink` → `stat`; inode unchanged; nlink **1 → 2 → 1**. |
| `mymv` errors | `EEXIST` exists, `EXDEV` cross-fs, `EPERM` directory, else `perror`. |
| `rename` | Atomic within one filesystem, replaces destination, works for dirs; `EXDEV` across. |

**Mode string:** type (`- d l c b p s`) + owner/group/other `rwx`; setuid/setgid `s`/`S`, sticky `t`/`T`. Directory `r` list, `x` traverse, `w` create/remove.

`myls` format: `"%8lu %s %2lu %-8s %-8s %8ld %s"`, then ` -> target`, then `N entries, X bytes in total`.

`ls -l` total = allocated blocks; `du` = disk usage; `myls` total = apparent `st_size` of listed entries.

## 8. Syscall return conventions

| Call | Success | Failure | EOF/close |
|---|---|---|---|
| `open` | fd ≥ 0 | -1, `errno` | — |
| `read` | bytes > 0 | -1, `errno` | 0 = EOF |
| `write` | bytes ≥ 0 (may be short) | -1, `errno` | 0 for nonzero req = error |
| `close` | 0 | -1, `errno` | — |
| `fork` | child PID (parent), 0 (child) | -1 | — |
| `waitpid` | child PID | -1 (`ECHILD`, `EINTR`) | 0 with `WNOHANG` = none ready |
| `pipe` | 0 | -1 | — |
| `mmap` | pointer | `MAP_FAILED` (`(void*)-1`) | — |
| `shmat` | pointer | `(void*)-1` | — |
| `malloc` | pointer | `NULL` | — |
| `socket`/`accept` | fd | -1 | — |
| `recv` | bytes > 0 | -1 | 0 = peer close |
| `sem_wait` | 0 | -1 (`EINTR`) | — |
| `pthread_mutex_lock` | 0 | error number (not `errno`) | — |
| `flock` | 0 | -1, `errno` | — |

## 9. Compile and debug

```bash
gcc -std=gnu11 -Wall -Wextra -O2 -g -pthread prog.c -o prog
gcc -fsanitize=address,undefined -g prog.c -o prog_asan
timeout 5 ./prog; echo $?
gdb -p PID  # then: thread apply all bt
strace -f -s 200 -e trace=network,read,write ./prog
ss -ltnp; lsof -i :8080
lslocks; cat /proc/locks
ls -li; stat file; namei -l path; lsof +L1
ipcs -m/-s/-q; ipcrm -m/-s/-q ID
```

## 10. If you are stuck in the exam

1. **Write the objects and state.** Processes? Shared/private? FDs? Locks? Inode/name?
2. **Write the order.** What must happen before what? Close unused ends; capacity before mutex; lock order; drain before `waitpid`.
3. **Write the failure.** Which call can return short/EOF/`EINTR`/error? What does the protocol expect next?
4. **Write the smallest correct core.** Skip menus and fancy output; get the algorithm right.
5. **Add one edge case.** Empty input, fifth newline, short write, malformed request, timeout, same inode.
6. **State assumptions.** Frame count, line definition, max line, buffer size, endianness, single client.

**Sentence starters that earn marks:**

- “TCP preserves byte order, not message boundaries.”
- “The counter is a read–modify–write; mutual exclusion must cover all three steps.”
- “A safe state has some completion order; an unsafe state has none guaranteed; a deadlocked state is already stuck.”
- “Banker uses `Need`; detection uses the current `Request`.”
- “The parent must close the write end, or `read` never sees EOF.”
- “`flock` locks the open file description; opening before `fork` shares the lock.”
- “`link` + `unlink` preserves the inode but is not atomic; `rename` is atomic within one filesystem.”
- “`lstat` describes the link; `stat` follows it.”
