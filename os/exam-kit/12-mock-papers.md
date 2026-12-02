# Mock papers

**Two 90-minute papers and a 20-minute rapid viva.** Each paper is 70 marks. Do a paper closed-book first, then mark it with the pointers. The pointers are deliberately compact; the full reasoning is in the topic files.

**Suggested timing:**

| Section | Paper A | Paper B | Target time |
|---|---|---|---|
| A — Short answers | 6 × 3 = 18 | 6 × 3 = 18 | 20 min |
| B — Traces | 4 × 6 = 24 | 4 × 6 = 24 | 25 min |
| C — Code | 3 × 6 = 18 | 3 × 6 = 18 | 35 min |
| D — Debug | 2 × 5 = 10 | 5 × 2 = 10 | 10 min |
| **Total** | **70** | **70** | **90 min** |

If you run out of time, finish the code skeletons and write the trace tables; those earn more than polished prose.

---

# Paper A

**CSL301 Operating Systems — Lab Exam**
**Time: 90 minutes · Maximum marks: 70**
**Answer all questions. Assume Linux/POSIX and a single filesystem unless stated otherwise.**

## Section A — Short answers (6 × 3 = 18)

**A1.** Why does `read` return 0, and why is `while (!feof(f))` the wrong way to read a file? What should the loop condition be?

**A2.** A program creates two pipes, `to_child` and `to_parent`, then calls `fork`. Draw the FD table immediately after `fork`, and the table after each process closes the ends it does not need. State which process reads and writes which end.

**A3.** What does `SO_REUSEADDR` do? What does it **not** do? Give one symptom that it fixes.

**A4.** State the three requirements for a correct critical-section solution. Which Lab 9 version violates **progress**, and which violates **mutual exclusion**?

**A5.** `mymv` prints the source inode and link count before the move, and the destination inode and link count after. Explain why the link count is 1 both times even though `link` makes it 2.

**A6.** In Banker's algorithm, distinguish `WAIT`, `DENIED`, and `ERROR`. Which one changes state before rolling back?

## Section B — Traces (4 × 6 = 24)

**B7.** A file contains exactly:

```text
ab
cd
ef
gh
ij
kl
```

The bytes are `"ab\ncd\nef\ngh\nij\nkl\n"`. A `head5` implementation reads with `read(fd, buf, 4)`, so each call returns 4 bytes. Show each buffer, what is written, and the final output. How many bytes are written?

**B8.** A shared counter starts at 0. Two processes, P0 and P1, each perform **two** increments. Give one interleaving that ends with the counter at 2 instead of 4, and explain which updates are lost.

**B9.** Use the Lab 11 Banker matrices:

```text
Available = (3,3,2)
Max       = P0(7,5,3)  P1(3,2,2)  P2(9,0,2)  P3(2,2,2)  P4(4,3,3)
Allocation= P0(0,1,0)  P1(2,0,0)  P2(3,0,2)  P3(2,1,1)  P4(0,0,2)
```

P1 requests `(1,0,2)`. Show the checks, the tentative state, the safety trace with `Work`, and one safe sequence. What is the final `Available` if the request is granted?

**B10.** In a directory, `f` and `g` are hard links to inode 100 (size 3), `s` is a symlink to `f` (target string length 1), and `f` is removed. Fill in the inode and link count for each name before and after `rm f`. What happens to `s`? What happens to the data blocks?

## Section C — Code (3 × 6 = 18)

**C11.** Write `head5.c`: print the first five newline-terminated lines of the file named in `argv[1]`, using `open`/`read`/`write`. If the fifth newline is in the middle of a read buffer, do not print the bytes after it. If the file has fewer than five lines, print all of it, including a final line without `\n`. Check errors and close the fd.

**C12.** Write `mycp.c`: copy `argv[1]` to `argv[2]`. It must reject the case where source and destination are the same inode, handle short `write`s, and report errors. Do not destroy the source if the destination is a hard link to it.

**C13.** Write the producer and consumer loops for a bounded buffer of capacity `N` using POSIX semaphores shared between two processes. State the initial semaphore values and the wait order. Explain why the capacity wait must come before the mutex wait.

## Section D — Debug (2 × 5 = 10)

**D14.** Find the bugs in this pipe program and give the fixes:

```c
int fd[2];
pipe(fd);
if (fork() == 0) {
    write(fd[1], "42", 2);
    exit(0);
}
char buf[8];
int n = read(fd[1], buf, sizeof buf);
printf("%d\n", n);
```

**D15.** Find the bugs in this TCP server fragment and give the fixes:

```c
char buf[1024];
int n = read(client, buf, sizeof buf);
buf[n] = '\0';
if (strncmp(buf, "CM_TO_M", 7) == 0) {
    /* parse the number and reply */
}
```

---

# Paper B

**CSL301 Operating Systems — Lab Exam**
**Time: 90 minutes · Maximum marks: 70**
**Answer all questions. Assume Linux/POSIX unless stated otherwise.**

## Section A — Short answers (6 × 3 = 18)

**A1.** Compare `stat`, `lstat`, and `fstat`. Which one would `myls` use for an entry, and why?

**A2.** What does `volatile` guarantee, and what does it not guarantee? What should be used for a shared counter in C11?

**A3.** Compare a mutex and a counting semaphore. Which has ownership, and why does that matter if the holder dies?

**A4.** Compare `SIGKILL` and `SIGTERM`. Why may a handler not call `printf` or `free`?

**A5.** Compare `link` + `unlink` with `rename` for a move within one filesystem. Which is atomic, and what happens after a crash between the two calls?

**A6.** TCP or UDP for transferring a file? Give two reasons, and state one thing TCP does **not** preserve.

## Section B — Traces (4 × 6 = 24)

**B7.** For the Lab 11 matrices in Paper A B9, compute `Need` for every process and run the initial safety check. Show `Work` after every finish and give one safe sequence.

**B8.** Five philosophers sit around a table with forks 0–4. In the bad `flock` version, each locks left (`id`) then right (`(id+1)%5`). In the fixed version, each locks the lower-numbered fork first. Make a table of each philosopher's first and second fork in both versions. Show the wait-for cycle in the bad version and explain why the fixed version has none. What is the maximum number eating at once?

**B9.** A client sends `"CM_TO_M 250\nC_TO_F -40\n"` in **one** `write`. A server does **one** `read(client, buf, 1024)`. What does a naive server see and reply? What does a correct newline-framed server do? What if the first read returns only `"CM_TO"`?

**B10.** `myls` lists a directory containing:

| Name | Inode | Size | Type / notes |
|---|---:|---:|---|
| `notes.txt` | 100 | 3 | regular, mode 0644, nlink 1 |
| `hard.txt` | 100 | 3 | regular, hard link to `notes.txt`, nlink 2 |
| `link.txt` | 101 | 9 | symlink to `notes.txt` |
| `sub` | 102 | 0 | directory, nlink 2 |
| `.hidden` | 103 | 5 | regular |

Which lines does `myls` print? What are the entry count and total? Why is `hard.txt` counted twice, and how would `du` differ?

## Section C — Code (3 × 6 = 18)

**C11.** Write the core loop of `myls`: `opendir`, `readdir`, skip names beginning with `.`, build the path, `lstat`, print the inode, mode string, link count, owner, group, size, and name, and append ` -> target` for a symlink. Handle `opendir` failure and a failed `lstat`.

**C12.** Write `mymv.c`: move `argv[1]` to `argv[2]` using `link` and `unlink`, printing the inode and link count before and after. Handle `EEXIST`, `EXDEV`, and `EPERM` for a directory. Explain why a successful move keeps the inode number.

**C13.** Write a program that installs handlers with `sigaction`: `SIGUSR1` pauses work, `SIGUSR2` resumes, and `SIGTERM` exits cleanly. Use only `volatile sig_atomic_t` flags in the handlers. Show the main loop and explain what happens to a blocking `sleep` when a signal arrives.

## Section D — Debug (5 × 2 = 10)

For each symptom, give the most likely cause and the fix in one or two lines.

**D14.** `myls` prints `-rw-r--r--` for a symbolic link and omits a dangling symlink entirely.

**D15.** `mymv a b` succeeds, but `stat a`/`stat b` before and after show different inode numbers.

**D16.** `readlink` output contains garbage after the target, or the program crashes while printing it.

**D17.** A client sends two requests in one `write`; the server replies only to the first. When the same request is sent in two writes, the server replies to neither.

**D18.** `mymv` returns `EXDEV` although `df` reports the same filesystem for both paths.

---

# Rapid viva

**20 minutes · 45 questions · one line each.** Cover the answer, then say the reason in one sentence.

| # | Question | Answer |
|---:|---|---|
| 1 | `fork` return in the child? | 0 |
| 2 | `fork` return in the parent? | Child PID |
| 3 | Zombie? | Exited child not yet reaped |
| 4 | `waitpid` with `WNOHANG` and no exited child? | Returns 0 |
| 5 | Pipe EOF? | All write ends closed |
| 6 | Atomic pipe write limit? | `PIPE_BUF` (≥512, usually 4096) |
| 7 | Synchronization in shared memory? | None; you provide it |
| 8 | `mmap(MAP_SHARED)` across `fork`? | Changes visible to both |
| 9 | File offset after `fork`? | Shared (same open file description) |
| 10 | `dup2` use? | Redirect an fd before `exec` |
| 11 | `exec` keeps the PID? | Yes |
| 12 | Short write? | Loop until all bytes are written |
| 13 | `read` returns 0? | EOF |
| 14 | `while (!feof(f))`? | Wrong; may process the last buffer twice |
| 15 | `O_TRUNC` on the source's other name? | Destroys data; same inode |
| 16 | `O_CREAT \| O_EXCL`? | Atomic create-if-not-exists |
| 17 | Server call order? | `socket`, `bind`, `listen`, `accept` |
| 18 | `accept` returns? | A new connected fd |
| 19 | TCP message boundaries? | None; it is a byte stream |
| 20 | `recv` returns 0? | Peer closed |
| 21 | `SIGPIPE`? | Write to a closed peer; default kills |
| 22 | `htons` for? | 16-bit port/network order |
| 23 | `SO_REUSEADDR`? | Rebind during `TIME_WAIT`; not two live listeners |
| 24 | Async-signal-safe output? | `write`, not `printf` |
| 25 | Uncatchable signals? | `SIGKILL`, `SIGSTOP` |
| 26 | Race condition? | Result depends on interleaving |
| 27 | Critical section? | Shared-data code needing exclusion |
| 28 | Three CS requirements? | Mutual exclusion, progress, bounded waiting |
| 29 | `volatile` makes a counter atomic? | No |
| 30 | Mutex ownership? | Yes; locker must unlock |
| 31 | Semaphore ownership? | No; any process can post |
| 32 | Condition-variable wait? | `while (!predicate)` |
| 33 | Four deadlock conditions? | ME, hold-and-wait, no preemption, circular wait |
| 34 | Banker uses? | `Need = Max - Allocation` |
| 35 | Detection uses? | Current `Request` |
| 36 | Safe vs unsafe? | Some completion order vs none guaranteed |
| 37 | Single-instance cycle? | Necessary and sufficient for deadlock |
| 38 | Multi-instance cycle? | Necessary, not sufficient |
| 39 | Inode contains the name? | No |
| 40 | Hard link inode? | Same as target |
| 41 | Symlink inode? | Its own; contains a path |
| 42 | `readlink` NUL-terminates? | No; caller must add `\0` |
| 43 | Directory link count? | `2 + immediate subdirectories` |
| 44 | `mymv` link count? | 1 before, 2 between, 1 after |
| 45 | `rename` across filesystems? | `EXDEV`; caller copies |

---

# Answer pointers — Paper A

## Section A

**A1.** `read` returns 0 at EOF: no more bytes, and for a pipe, all write ends are closed. `feof(f)` becomes true only **after** a read attempts to go past the end, so checking it before a read can process a stale buffer one extra time. Loop on the return value: `while ((n = read(fd, buf, sizeof buf)) > 0)`; after a short `fread`, use `feof`/`ferror` only to distinguish EOF from error. See [Lab 3 Q1/Q5](01-lab3-file-io.md).

**A2.** Immediately after `fork`, both processes have all four descriptors:

| Process | `to_child[0]` | `to_child[1]` | `to_parent[0]` | `to_parent[1]` |
|---|---|---|---|---|
| parent | read | write | read | write |
| child | read | write | read | write |

After the role split:

| Process | `to_child[0]` | `to_child[1]` | `to_parent[0]` | `to_parent[1]` |
|---|---|---|---|---|
| parent | close | write request, then close | read response, then close | close |
| child | read request, then close | close | close | write response, then close |

The child reads `to_child[0]` and writes `to_parent[1]`; the parent writes `to_child[1]` and reads `to_parent[0]`. Close unused ends in **both** processes, or the reader never sees EOF. See [Lab 5 Q1–Q2](02-lab5-ipc.md).

**A3.** `SO_REUSEADDR` lets a server `bind` a local port while old connections are in `TIME_WAIT` (the side that closed first waits 2×MSL). It does **not** let two live listeners bind the same port; that is `SO_REUSEPORT`. It fixes `EADDRINUSE` after restarting a server. See [Lab 6 Q6](03-lab6-sockets-signals.md).

**A4.** Mutual exclusion, progress, bounded waiting. **Version A** (strict alternation) violates progress: if `turn` belongs to a process that is not interested, the other spins even though the CS is free. **Version B** (check-then-set) violates mutual exclusion: both see the other's flag as 0 and enter. Version C has ME but deadlocks (no progress). See [Lab 9 Q5–Q7](04-lab9-synchronization.md).

**A5.** `link(src, dst)` creates a second name: `nlink = 2`. `unlink(src)` removes one name: `nlink = 1`. The program prints before the `link` and after the `unlink`, so both samples are 1; the intermediate 2 is real but not printed. The inode number is unchanged, proving no data was copied. See [Lab 12 Q7](07-lab12-filesystem.md).

**A6.** `WAIT`: the request is valid but `Available` is too small **now**; no state change, retry later. `DENIED`: the tentative grant would leave an unsafe state; the program changes `Available`/`Allocation`/`Need`, runs safety, then **rolls all three back**. `ERROR`: invalid or `req > Need` (exceeds the maximum claim); no state change and waiting cannot fix it. DENIED is the one that tentatively changes state. See [Lab 11 Q2–Q4](06-lab11-banker-flock.md).

## Section B

**B7.** File bytes: `a b \n c | d \n e f | \n g h \n | i j \n k | l \n`.

| Read | Buffer | Newlines seen | Written |
|---|---|---|---|
| 1 | `ab\nc` | line 1 | `ab\nc` |
| 2 | `d\nef` | line 2 | `d\nef` |
| 3 | `\ngh\n` | lines 3 and 4 | `\ngh\n` |
| 4 | `ij\nk` | line 5 | `ij\n` only |

After the newline at `ij\n`, `lines == 5`, so the scan stops before `k`; `end` points just past the newline. Final output is exactly five lines, `"ab\ncd\nef\ngh\nij\n"` = **15 bytes**. `kl\n` is never read. The key is writing only through the fifth newline, not the whole buffer. See [Lab 3 Q2](01-lab3-file-io.md).

**B8.** One schedule:

```text
P0 load 0
P1 load 0
P0 add -> 1, store 1
P1 add -> 1, store 1        (P0's first update lost)
P0 load 1
P1 load 1
P0 add -> 2, store 2
P1 add -> 2, store 2        (P0's second update lost)
```

Final counter **2**, expected 4. The load–add–store is not atomic; both processes read the same old value and both store the same new value, so one increment disappears in each pair. `volatile` would not fix it; use `atomic_fetch_add` or a mutex covering the whole read–modify–write. See [Lab 9 Q1](04-lab9-synchronization.md).

**B9.** `Need = Max - Allocation`:

```text
P0 (7,4,3)   P1 (1,2,2)   P2 (6,0,0)   P3 (0,1,1)   P4 (4,3,1)
```

P1 asks `(1,0,2)`:

1. `(1,0,2) <= Need P1 (1,2,2)` → valid.
2. `(1,0,2) <= Available (3,3,2)` → fits.
3. Tentative: `Available = (2,3,0)`, `Alloc P1 = (3,0,2)`, `Need P1 = (0,2,0)`.

Safety with `Work = (2,3,0)`:

| Finish | Need | Work after adding its Allocation |
|---|---|---|
| P1 | (0,2,0) | (5,3,2) |
| P3 | (0,1,1) | (7,4,3) |
| P4 | (4,3,1) | (7,4,5) |
| P0 | (7,4,3) | (7,5,5) |
| P2 | (6,0,0) | (10,5,7) |

All finish → safe → **GRANTED**, sequence **P1 P3 P4 P0 P2**. Final `Available = (2,3,0)`. This is exactly request 1 in [Lab 11 Q3](06-lab11-banker-flock.md).

**B10.**

| Time | `f` | `g` | `s` | Data blocks |
|---|---|---|---|---|
| before `rm f` | inode 100, nlink 2 | inode 100, nlink 2 | inode 101, nlink 1, target `f` | one set, shared by `f`/`g` |
| after `rm f` | gone | inode 100, nlink 1 | inode 101, nlink 1, dangling | still allocated through `g` |

`s` still contains the string `f`; `lstat("s")` succeeds and shows the link, but `stat("s")`/`cat s` fails `ENOENT`. The data blocks survive because `g` still names inode 100. If `g` is also removed, `nlink` becomes 0 and the blocks are freed when no fd is open. See [Lab 12 Q3](07-lab12-filesystem.md).

## Section C

**C11.** Required pieces:

```c
int fd = open(argv[1], O_RDONLY);
if (fd < 0) { perror(argv[1]); return 1; }

char buf[4096];
int lines = 0;
while (lines < 5) {
    ssize_t n = read(fd, buf, sizeof buf);
    if (n < 0) { perror("read"); close(fd); return 1; }
    if (n == 0) break;

    size_t end = 0;
    while (end < (size_t)n && lines < 5) {
        if (buf[end] == '\n') ++lines;
        ++end;
    }
    if (write_all(STDOUT_FILENO, buf, end) < 0) {
        perror("write");
        close(fd);
        return 1;
    }
}
close(fd);
```

`write_all` is just a loop over `write` that retries `EINTR` and short writes; inline it if the exam does not allow helpers.

Marks: open/read loop (2), stop exactly after the fifth newline and handle fewer than five (2), final line without `\n` (1), error/close handling (1). Do not use `fgets` if the question says raw syscalls; do not write the rest of the buffer after line 5. See [`code/head5.c`](code/head5.c) and [Lab 3 Q2](01-lab3-file-io.md).

**C12.** Required pieces:

```c
int in = open(argv[1], O_RDONLY);
int out = open(argv[2], O_WRONLY | O_CREAT, 0644);   /* no O_TRUNC yet */
if (in < 0 || out < 0) { perror("open"); return 1; }

struct stat sa, sb;
if (fstat(in, &sa) < 0 || fstat(out, &sb) < 0) { perror("fstat"); return 1; }
if (sa.st_dev == sb.st_dev && sa.st_ino == sb.st_ino) {
    fprintf(stderr, "source and destination are the same file\n");
    return 1;
}
if (ftruncate(out, 0) < 0) { perror("ftruncate"); return 1; }

char buf[4096];
ssize_t n;
while ((n = read(in, buf, sizeof buf)) > 0) {
    if (write_all(out, buf, (size_t)n) < 0) { perror("write"); return 1; }
}
if (n < 0) perror("read");
```

Marks: no `O_TRUNC` before the check (1), compare `st_dev`+`st_ino` (2), short-write loop (2), errors/close (1). Opening the destination without `O_TRUNC` is essential; otherwise a hard-linked source is emptied before the read. See [`code/mycp.c`](code/mycp.c) and [Lab 3 Q3](01-lab3-file-io.md).

**C13.** Shared `struct` in `mmap(MAP_SHARED|MAP_ANONYMOUS)`, initialized **before** `fork`:

```c
sem_init(&empty, 1, N);
sem_init(&full,  1, 0);
sem_init(&mutex, 1, 1);

/* producer */
sem_wait(&empty);
sem_wait(&mutex);
buf[in] = item;
in = (in + 1) % N;
sem_post(&mutex);
sem_post(&full);

/* consumer */
sem_wait(&full);
sem_wait(&mutex);
item = buf[out];
out = (out + 1) % N;
sem_post(&mutex);
sem_post(&empty);
```

Marks: shared mapping + correct initial values (2), producer order (2), consumer order (2). The capacity wait (`empty`/`full`) **must** precede `mutex`; otherwise a producer sleeps holding the mutex waiting for a free slot, and the consumer cannot acquire the mutex to free one. Post `mutex` before `full`/`empty` to publish the data/slot. See [`code/bounded_buffer.c`](code/bounded_buffer.c) and [Lab 5 Q9](02-lab5-ipc.md).

## Section D

**D14.** Bugs:

1. Parent reads `fd[1]`, the **write** end → `EBADF` (or undefined behavior); it must read `fd[0]`.
2. Parent never closes `fd[1]`, so even after fixing the read end, `read` would block waiting for EOF because a write end remains open in the parent.
3. Child does not close `fd[0]` (a descriptor leak; less serious here).
4. No `waitpid`, so the child may become a zombie; no error checks on `pipe`/`fork`/`read`.

Fix: child closes `fd[0]`, writes `fd[1]`, closes it, `_exit(0)`; parent closes `fd[1]`, reads `fd[0]` until it has 2 bytes or EOF, closes, then `waitpid`. See [Lab 5 Q2](02-lab5-ipc.md).

**D15.** Bugs:

1. **One `read` is not one request.** TCP is a byte stream; `read` can return both requests, half a request, or one byte.
2. `n` may be -1; `buf[n]` then writes before the buffer (undefined behavior).
3. No room reserved for the NUL if `n == sizeof buf`; `buf[n]` is out of bounds.
4. `strncmp(buf, "CM_TO_M", 7)` accepts `CM_TO_Mfoo`; it matches a prefix, not a complete token.
5. No loop to process multiple lines or carry a partial line.

Fix: read into a persistent buffer, append, extract complete `\n`-terminated lines, parse the operation and number with `sscanf`/tokenization, reply per line, and keep the remainder. Use `recv_line` from [`code/net_helpers.h`](code/net_helpers.h). See [Lab 6 Q3](03-lab6-sockets-signals.md).

---

# Answer pointers — Paper B

## Section A

**A1.** `stat(path)` follows symlinks and describes the target; `lstat(path)` does not follow and describes the link itself; `fstat(fd)` describes the inode behind an open fd. `myls` uses `lstat` so a symlink is shown as `lrwxrwxrwx ... name -> target` with its own inode/size, and a dangling link still appears. Using `stat` would show the target's metadata and drop dangling links. See [Lab 12 Q12](07-lab12-filesystem.md).

**A2.** `volatile` tells the compiler the object may change outside the current flow, so each access is emitted; it gives **no** atomicity, mutual exclusion, happens-before, or CPU memory barrier. A shared counter needs C11 `_Atomic` with `memory_order_seq_cst` (or a mutex/`atomic_fetch_add`), and the counter must be in shared memory across processes. See [Lab 9 Q10](04-lab9-synchronization.md).

**A3.** A mutex is a binary lock with **ownership**: only the locker unlocks; it may support priority inheritance/robustness. A semaphore is a counter with `wait`/`post` and **no ownership**: any process can post. If a mutex holder dies, waiters may block forever unless the mutex is robust (`EOWNERDEAD`); a semaphore has no owner, so another process can post to recover, but the protected state may be inconsistent. See [Cross-lab D4](08-cross-lab-viva.md).

**A4.** `SIGKILL` (9) cannot be caught, blocked, or ignored; it terminates immediately. `SIGTERM` (15) is catchable and is the polite shutdown request. A handler may only call async-signal-safe functions: `printf`, `malloc`, `free`, `exit`, and most stdio are unsafe because they may hold locks or corrupt state if the signal interrupts them. Set a `volatile sig_atomic_t` flag and do the work in `main`; at most use `write` with a static string. See [Lab 6 Q8–Q12](03-lab6-sockets-signals.md).

**A5.** `link` + `unlink` preserves the inode but is **not atomic**: a crash between the calls leaves both names, and `unlink` can fail after `link` succeeded. `rename` is atomic within one filesystem: a concurrent observer sees the old name, the new name, or both across the instant of the call, never a half-state; it can replace an existing destination and works for directories. Across filesystems, `rename` returns `EXDEV`; `mv` falls back to copy+unlink, which is not atomic. See [Lab 12 Q9](07-lab12-filesystem.md).

**A6.** TCP (`SOCK_STREAM`): reliable, ordered, and retransmits lost data; a file must arrive intact. UDP is unreliable and unordered, so the application would need its own acknowledgements, retransmission, and ordering. TCP does **not** preserve message boundaries; it is a byte stream, so frame with a length prefix or delimiter. See [Lab 6 Q1–Q3](03-lab6-sockets-signals.md).

## Section B

**B7.** `Need`:

```text
P0 (7,4,3)   P1 (1,2,2)   P2 (6,0,0)   P3 (0,1,1)   P4 (4,3,1)
```

Safety with `Work = (3,3,2)`:

| Finish | Need | Work after adding its Allocation |
|---|---|---|
| P1 | (1,2,2) | (5,3,2) |
| P3 | (0,1,1) | (7,4,3) |
| P4 | (4,3,1) | (7,4,5) |
| P0 | (7,4,3) | (7,5,5) |
| P2 | (6,0,0) | (10,5,7) |

All finish → **safe**, sequence **P1 P3 P4 P0 P2**. `Work` starts as a copy of `Available`; add the **Allocation** of each finished process (not its `Need`, not its `Max`). A full pass with no progress would mean unsafe. See [Lab 11 Q5](06-lab11-banker-flock.md).

**B8.**

| Philosopher | Bad: first, second | Fixed: first, second |
|---|---|---|
| P0 | 0, 1 | 0, 1 |
| P1 | 1, 2 | 1, 2 |
| P2 | 2, 3 | 2, 3 |
| P3 | 3, 4 | 3, 4 |
| P4 | 4, 0 | 0, 4 |

Bad version: all five hold their first fork and wait for the second, forming the cycle **P0→P1→P2→P3→P4→P0** (each waits for the fork held by the next). The lab's first-meal barrier makes all five take their first fork before any tries the second, so the deadlock is deterministic. Fixed version: every philosopher acquires the lower-numbered fork first; all wait-for edges point from a higher fork to a lower one (P4 holds 0 and waits for 4), so no cycle. At most **2 of 5** can eat at once (no two adjacent). See [Lab 11 Q10–Q11](06-lab11-banker-flock.md).

**B9.** Naive server: one `read` returns both lines in one buffer. `strncmp` matches `CM_TO_M` at the start, so it parses `250` and replies once; the `C_TO_F -40` request is silently ignored (or the parser sees trailing junk). If the read splits as `"CM_TO"` then `"M 250\n"`, the first read does not match `CM_TO_M`; the second starts mid-token, so neither is handled correctly. A correct server keeps a buffer and extracts complete `\n`-terminated lines: it replies `250 cm = 2.50 m` then `-40 C = -40.00 F`, and carries any partial line to the next read. See [Lab 6 Q3](03-lab6-sockets-signals.md) and [`code/net_helpers.h`](code/net_helpers.h).

**B10.** `myls` skips every name starting with `.`, so `.hidden` is omitted. It prints four entries:

```text
     100 -rw-r--r--  1 owner group        3 notes.txt
     100 -rw-r--r--  2 owner group        3 hard.txt
     101 lrwxrwxrwx  1 owner group        9 link.txt -> notes.txt
     102 drwxr-xr-x  2 owner group        0 sub
4 entries, 15 bytes in total
```

The total is `3 + 3 + 9 + 0 = 15` bytes (assuming `sub` has `st_size` 0; on ext4 it is often 4096, giving 4111). `hard.txt` is counted twice because `myls` sums `st_size` per **name**, not per inode. `du` normally counts a hard-linked inode once and reports allocated blocks, so it will be smaller/different. `ls -l`'s total also uses allocated `st_blocks`, not apparent sizes. See [Lab 12 Q6](07-lab12-filesystem.md).

## Section C

**C11.** Checklist:

```c
DIR *dp = opendir(dir);
if (!dp) { perror(dir); return 1; }

struct dirent *e;
while ((e = readdir(dp)) != NULL) {
    if (e->d_name[0] == '.') continue;

    char path[PATH_MAX], perms[11], target[PATH_MAX];
    int n = snprintf(path, sizeof path, "%s/%s", dir, e->d_name);
    if (n < 0 || (size_t)n >= sizeof path) { /* too long */ continue; }

    struct stat st;
    if (lstat(path, &st) < 0) { perror(path); continue; }

    mode_to_string(st.st_mode, perms);
    printf("%8lu %s %2lu %-8s %-8s %8ld %s",
           (unsigned long)st.st_ino, perms,
           (unsigned long)st.st_nlink, owner, group,
           (long)st.st_size, e->d_name);

    if (S_ISLNK(st.st_mode)) {
        ssize_t len = readlink(path, target, sizeof target - 1);
        if (len >= 0) { target[len] = '\0'; printf(" -> %s", target); }
    }
    putchar('\n');
}
closedir(dp);
```

Marks: `opendir`/`readdir` loop and dot-skip (2), `lstat` + path + error skip (2), mode/columns (1), symlink `readlink` + NUL (1). Do not use `stat`; do not print `e->d_name` after the next `readdir` without copying. See [Lab 12 Q4–Q5](07-lab12-filesystem.md).

**C12.** Checklist:

```c
struct stat st;
if (stat(argv[1], &st) < 0) { perror(argv[1]); return 1; }
printf("Before: %s inode %lu links %lu\n", argv[1],
       (unsigned long)st.st_ino, (unsigned long)st.st_nlink);

if (link(argv[1], argv[2]) < 0) {
    if (errno == EEXIST)      fprintf(stderr, "destination exists\n");
    else if (errno == EXDEV)  fprintf(stderr, "different file systems\n");
    else if (errno == EPERM && S_ISDIR(st.st_mode))
        fprintf(stderr, "hard links to directories are not allowed\n");
    else perror("link");
    return 1;
}
if (unlink(argv[1]) < 0) { perror("unlink"); return 1; }

struct stat after;
if (stat(argv[2], &after) < 0) { perror(argv[2]); return 1; }
printf("After : %s inode %lu links %lu\n", argv[2],
       (unsigned long)after.st_ino, (unsigned long)after.st_nlink);
```

Marks: `stat`/before print (1), `link` + three errors (2), `unlink` (1), after `stat` + same inode/1 link explanation (2). The inode is preserved because `link` only adds a directory entry; no data is copied. If `unlink` fails, both names remain; a production version would roll back or use `rename`. See [Lab 12 Q7–Q9](07-lab12-filesystem.md).

**C13.** Checklist:

```c
static volatile sig_atomic_t paused, stopping;

static void on_signal(int sig)
{
    if (sig == SIGUSR1) paused = 1;
    else if (sig == SIGUSR2) paused = 0;
    else if (sig == SIGTERM) stopping = 1;
}

int main(void)
{
    struct sigaction sa;
    memset(&sa, 0, sizeof sa);
    sa.sa_handler = on_signal;
    sigemptyset(&sa.sa_mask);
    sa.sa_flags = 0;                 /* no SA_RESTART: notice flags promptly */
    sigaction(SIGUSR1, &sa, NULL);
    sigaction(SIGUSR2, &sa, NULL);
    sigaction(SIGTERM, &sa, NULL);

    while (!stopping) {
        if (!paused) { /* do one unit of work */ }
        sleep(1);
    }
    /* cleanup */
}
```

Marks: three `sigaction` installs (2), only flag writes in handler (2), main loop honors flags (1), explanation of `sleep`/`EINTR`/`SA_RESTART` (1). Without `SA_RESTART`, `sleep` returns early on a signal, so the loop reacts quickly; with `SA_RESTART`, some calls restart and the pause may be delayed. Never `printf` in the handler. See [Lab 6 Q8–Q11](03-lab6-sockets-signals.md).

## Section D

**D14.** Cause: `myls` uses `stat` instead of `lstat`. `stat` follows the link, so it prints the target's mode/inode and a dangling link fails `ENOENT` and is skipped. Fix: `lstat` for the entry; print `S_ISLNK` mode and use `readlink` for `-> target`. See [Lab 12 Q12/Q17](07-lab12-filesystem.md).

**D15.** Cause: the “move” copied the data (`cp` + `rm`, or opened/wrote a new file) instead of `link` + `unlink`/`rename`, so the destination has a new inode. Fix: use `link(src, dst); unlink(src);` or `rename` within one filesystem; compare `st_dev`/`st_ino` to prove it. See [Lab 12 Q7/Q9](07-lab12-filesystem.md).

**D16.** Cause: `readlink` does not append a NUL; the buffer is printed as a C string and runs past the returned length. Also, a buffer of exactly `size` truncates silently. Fix: `char target[PATH_MAX]; ssize_t n = readlink(path, target, sizeof target - 1); if (n >= 0) { target[n] = '\0'; ... }`, and grow/retry if `n == sizeof target - 1`. See [Lab 12 Q12](07-lab12-filesystem.md).

**D17.** Cause: the server assumes one `read` equals one request. TCP coalesces the two requests into one read (only the first is parsed) and can split one request across reads (neither matches). Fix: newline-delimited, fixed-size, or length-prefixed framing with a persistent buffer; process every complete frame in a loop and keep the partial tail. See [Lab 6 Q3](03-lab6-sockets-signals.md).

**D18.** Cause: the paths are on different mounts/superblocks even if `df` looks similar — a bind mount, overlayfs, `/dev/shm`, or a symlink into another filesystem. `link`/`rename` compare the underlying filesystem, not the path string. Fix: `findmnt -T src` and `findmnt -T dst` to see the mount and source; use copy+unlink/`mv` across filesystems. See [Lab 12 Q9/Q17](07-lab12-filesystem.md).

---

# Self-marking rubric

| Band | What it looks like |
|---|---|
| **Full marks** | Correct result, all checks in the right order, edge case named, errors handled, short justification. |
| **Most marks** | Correct core, one missing check (e.g., no `EINTR`, no same-inode guard, no NUL after `readlink`), result still right for the sample. |
| **Half marks** | Right idea, wrong order (mutex before capacity, `Available` before `Need`), or a trace with one wrong `Work` update. |
| **Low marks** | Code compiles conceptually but assumes one read = one message, ignores partial writes, or treats unsafe as deadlocked. |
| **Zero** | Copies a lab listing that solves a different question without adapting names, matrices, or protocol. |

**Deductions to watch for:**

- `head5` writes the whole buffer containing the fifth newline → trailing bytes.
- `mycp` opens the destination with `O_TRUNC` before comparing inodes.
- `pipe_arith` leaves a write end open in the parent and then waits.
- TCP server equates one `read` with one request.
- Signal handler calls `printf`/`malloc`/`free`.
- Critical-section code uses `volatile` as if it were atomic.
- Banker checks `Available` before `Need`; uses `Request` in the safety check; does not roll back a denied request.
- `myls` uses `stat`; `readlink` without a NUL; total uses `st_blocks` but the question asks for `st_size`.
- `mymv` uses `cp` + `rm`, or claims `link`+`unlink` is atomic.

**If a trace goes wrong,** redo it with a table: `Work`, `Finish`, and the process chosen in each pass. Do not try to fix arithmetic in prose.

---

# Last-minute advice

- **Read the question's output format.** A correct algorithm with the wrong column order or missing `GRANTED`/`WAIT` label loses marks.
- **State assumptions before code.** Buffer size, line definition, single client, frame format, and whether a final newline is required.
- **Write the FD table first** for any pipe/socket question. Most “why does it hang?” answers fall out of an unclosed end.
- **For synchronization, write the initial values and the wait order** before the code. Most deadlocks are an order mistake, not a missing semaphore.
- **For Banker, write `Need` first.** Then check `Need`, then `Available`, then safety. Roll back all three arrays on DENIED.
- **For filesystems, draw name → inode → data.** Then mark `nlink` and whether an fd is open.
- **Leave one edge case untested?** Say so. “I tested empty input and a missing final newline; I did not test cross-filesystem because `/dev/shm` was unavailable” is a stronger answer than silence.
