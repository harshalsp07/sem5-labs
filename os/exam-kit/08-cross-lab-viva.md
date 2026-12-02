# Cross-lab viva and comparisons

**Use this file for oral questions, short-answer sections, and the “why did you do that?” follow-ups after a coding question.** Each answer is deliberately short enough to say out loud. The topic files have the worked traces; this file is for recall and comparison.

## How to answer a viva question

Use four sentences:

1. **Name the mechanism.** “A pipe is an anonymous byte stream with a read end and a write end.”
2. **Name the state.** “After `fork`, both processes have a copy of the descriptor table; the pipe ends refer to the same kernel objects.”
3. **Name the rule.** “The parent must close the write end before reading, or it will never see EOF.”
4. **Name the failure.** “If it forgets, `read` blocks forever; `waitpid` would then deadlock if the child is also waiting.”

If the examiner asks “what happens if…”, answer with the **first observable symptom**, then the cause, then the fix. Example: “It hangs in `read`, because the write end is still open in the parent; close it before reading.”

## Section A — Processes, `fork`, `wait`, and IPC

### A1. What does `fork()` return?

- In the parent: the child's PID (> 0).
- In the child: 0.
- On failure: -1, no child, `errno` set.

The return value is how one code path knows which process it is. A common bug is `if (fork() == 0) { /* parent code */ }`, which reverses the roles.

### A2. Why does `printf` output appear twice after `fork()`?

`printf` writes into a stdio buffer in user space. `fork` copies that buffer into the child. If both processes later `exit`, each flushes its own copy, so the pre-fork text appears twice. Fix: `fflush(stdout)` before `fork`, or use `_exit` in the child (which does not flush stdio). The lab's philosophers call `setvbuf(stdout, NULL, _IONBF, 0)` before forking, so output is unbuffered.

### A3. Zombie vs orphan?

- **Zombie:** the child has exited, but the parent has not reaped it with `wait`/`waitpid`. The PID and exit status remain until reaped.
- **Orphan:** the parent died first; the child is reparented (to `init`/a subreaper) and eventually reaped.

Zombies consume process-table entries; too many cause `fork` to fail. `waitpid(-1, ..., WNOHANG)` in a loop, or `signal(SIGCHLD, SIG_IGN)`, prevents them.

### A4. `wait` vs `waitpid`; what is `WNOHANG`?

`wait(&status)` waits for **any** child. `waitpid(pid, &status, options)` waits for a specific child (or a group with a negative PID, or any with -1). `WNOHANG` returns 0 immediately if no child has exited, which lets a parent poll and do other work. `WIFEXITED(status)`/`WEXITSTATUS(status)` decode a normal exit; `WIFSIGNALED`/`WTERMSIG` decode a signal death.

### A5. Explain the pipe descriptor table and EOF.

`pipe(fd)` creates `fd[0]` (read) and `fd[1]` (write), both referring to the same kernel pipe buffer. `write` appends bytes; `read` consumes them. `read` returns 0 (EOF) only when **all** write ends are closed. If the parent keeps `fd[1]` open after forking a child that writes, the parent's `read` never sees EOF and hangs. Close unused ends in every process.

### A6. What is `PIPE_BUF`? Are pipe writes atomic?

`PIPE_BUF` is the maximum write size guaranteed to be atomic (at least 512, typically 4096 on Linux). Writes `<= PIPE_BUF` do not interleave with other writers; larger writes may be split. The pipe itself has a finite capacity (often 64 KiB); a writer blocks when full, and a reader blocks when empty. A pipe is a **byte stream**, not a message queue: one `read` can return part of a write or several writes.

### A7. Can an anonymous pipe connect unrelated processes?

No. It exists only through inherited descriptors. For unrelated processes use a **FIFO** (named pipe, `mkfifo`), a **Unix domain socket**, or a **TCP socket**. A FIFO has a name in the filesystem but the same byte-stream semantics.

### A8. What are the System V shared-memory calls and their order?

```text
shmget(key, size, IPC_CREAT | 0666)  -> id
shmat(id, NULL, 0)                   -> pointer
  ... use memory ...
shmdt(ptr)                           -> detach
shmctl(id, IPC_RMID, NULL)           -> remove
```

`shmget` creates/opens a segment; `shmat` maps it into the address space; `shmdt` unmaps; `shmctl(IPC_RMID)` marks it for deletion (it disappears when the last process detaches). Shared memory provides **no synchronization**; you still need a semaphore, mutex, or atomic.

### A9. POSIX vs System V IPC.

| Feature | System V | POSIX |
|---|---|---|
| Shared memory | `shmget`/`shmat`/`shmdt`/`shmctl` | `shm_open` + `mmap` + `munmap` + `shm_unlink` |
| Semaphores | `semget`/`semop`/`semctl`, arrays of values | `sem_init`/`sem_wait`/`sem_post` (memory) or `sem_open` (named) |
| Message queues | `msgget`/`msgsnd`/`msgrcv`/`msgctl` | `mq_open`/`mq_send`/`mq_receive`/`mq_close` |
| Naming | `ftok` keys | `/name` in a POSIX namespace |
| Portability | Older Unix, Linux | POSIX, Linux, macOS (some limits) |

Both are kernel-persistent until removed; a crash can leave a segment or queue behind (`ipcs`, `ipcrm`).

### A10. Shared memory vs message queue vs pipe.

| Mechanism | Data copy | Boundaries | Synchronization | Best for |
|---|---|---|---|---|
| Shared memory | No copy after mapping | None (raw bytes) | You provide it | Large/fast data, arrays |
| Message queue | Kernel copy | Message boundaries | Queue blocking | Small discrete messages |
| Pipe | Kernel copy | Byte stream | Blocking + protocol | Related processes, shell pipelines |
| Socket | Kernel copy | Byte stream (TCP) or datagrams (UDP) | Protocol + blocking | Network or unrelated processes |

Shared memory is fastest for large data but hardest to synchronize; a pipe is simplest but copies and has no message boundaries.

### A11. `mmap(MAP_SHARED)` vs `MAP_PRIVATE`; what happens after `fork`?

`MAP_SHARED` changes are visible to all mappings of the same object (and to the file, for a file-backed mapping). `MAP_PRIVATE` is copy-on-write: changes are private. A mapping created **before** `fork` is inherited; with `MAP_SHARED | MAP_ANONYMOUS`, parent and child share the pages. Ordinary variables and `malloc` memory are private after fork (COW). This is why Lab 9's counter must be in a shared mapping.

### A12. What is in a file descriptor table entry?

A pointer to an **open file description** (current offset, status flags, reference count) and a descriptor flags word (`FD_CLOEXEC`). The open file description points to the inode. `fork` and `dup` share the description (and thus the offset); separate `open` calls create separate descriptions with independent offsets.

### A13. What does `dup2(oldfd, newfd)` do?

It closes `newfd` if open and makes it a duplicate of `oldfd`, sharing the same open file description and offset. It is the standard way to redirect stdin/stdout/stderr before `exec` (`dup2(pipefd[1], STDOUT_FILENO)`). It does not close `oldfd`.

### A14. What survives `exec`?

- The PID, parent, process group, session, open fds **without** `FD_CLOEXEC`, current working directory, umask, resource limits, and signal mask.
- Handled signals are reset to default; ignored signals stay ignored.
- Memory, threads, and most variables are replaced.
- `atexit` handlers are not run by `exec` (the process image is replaced); stdio buffers are flushed? `exec` does not flush stdio; call `fflush` before `exec` if needed.

### A15. `system()` vs `fork`/`exec`/`wait`.

`system` runs `/bin/sh -c command`, waits, and returns an encoded status. It is convenient but invokes a shell, so untrusted text can inject commands, and it gives no easy access to the child's stdout/stderr without redirection. `fork` + `exec` + `pipe` gives control over arguments, environment, fds, and output capture; use it for Lab 6 Task 3 or any untrusted input. `posix_spawn` is a portable middle ground.

### A16. Process states?

New, ready, running, blocked/waiting, terminated (zombie). On Linux, `ps` states include `R` running/runnable, `S` interruptible sleep, `D` uninterruptible sleep, `T` stopped, `Z` zombie. A process moves ready → running on dispatch, running → ready on preemption, running → blocked on I/O or a wait, blocked → ready on wakeup.

### A17. What is a context switch?

Saving the CPU state (registers, PC, stack pointer, MMU state) of the current process and restoring another's, plus switching kernel structures (page tables, etc.). It costs time and cache/TLB pollution. A blocking mutex causes a context switch; a spinlock avoids it but burns CPU. This is why “sleeping” is better for long waits.

## Section B — File I/O

### B1. Buffered stdio vs raw syscalls.

`printf`/`fgets`/`fwrite` use a user-space `FILE` buffer; they call `read`/`write` only when the buffer fills or is flushed. Raw `read`/`write` go directly to the kernel. Buffered I/O is convenient and fewer syscalls; raw I/O gives control over partial reads/writes and errors. Mixing them on the same fd can reorder data unless you `fflush` or use `fileno` carefully.

### B2. `open` flags and mode.

`O_RDONLY`, `O_WRONLY`, `O_RDWR` (exactly one). `O_CREAT` needs a mode (`0666`); `umask` clears bits. `O_TRUNC` truncates an existing file; `O_APPEND` writes at the end atomically; `O_EXCL` with `O_CREAT` fails if it exists (atomic create); `O_NONBLOCK`, `O_CLOEXEC`, `O_SYNC` are other useful flags. `open` returns the lowest free fd, or -1 with `errno`.

### B3. Short read/write.

`read`/`write` may transfer fewer bytes than requested, especially on pipes, sockets, terminals, and signals. A correct loop advances the pointer and subtracts the count, retries on `EINTR`, and treats `read == 0` as EOF. `write` returning 0 for a nonzero count is unusual; treat it as an error. `fread`/`fwrite` may also return short counts; check them.

### B4. How do you detect EOF? Why is `while (!feof(f))` wrong?

`read` returns 0 at EOF; `fread` returns less than requested and `feof(f)` becomes true **after** the read attempts to go past the end. A loop that checks `feof` before reading can process the last buffer twice. Loop on the return value: `while ((n = read(fd, buf, sizeof buf)) > 0)`. `feof` is for **after** a failed read, to distinguish EOF from error.

### B5. Do `fork` and `dup` share the file offset?

Yes. They share the open file description, so a read in one process advances the offset seen by the other. Separate `open` calls create separate descriptions with independent offsets, even for the same file.

### B6. `lseek` and `O_APPEND`.

`lseek` changes the offset for the next read/write; it does not cause I/O. `lseek(fd, 0, SEEK_END)` gives the size for a regular file, but `fstat` is safer (works for pipes? no, `st_size` is 0 for pipes). `O_APPEND` makes each `write` atomically seek to the end before writing, which is safer than `lseek` + `write` under concurrency.

### B7. `stat` fields you should know.

`st_mode` (type + permissions), `st_ino`, `st_dev`, `st_nlink`, `st_uid`, `st_gid`, `st_size`, `st_blocks` (512-byte units), `st_atime`/`st_mtime`/`st_ctime`. `st_size` is apparent bytes; `st_blocks` is allocated storage. `st_ctime` is inode change time, not creation time.

### B8. `errno`, `perror`, `strerror`.

`errno` is set by a failing library/system call; it is thread-local. Save it immediately if you call another function that may change it. `perror(prefix)` prints `prefix: strerror(errno)` to stderr. `strerror` may return a static buffer; not thread-safe in all implementations. Do not test `errno` without a failure return; successful calls may leave it unchanged.

### B9. `EINTR` and `SA_RESTART`.

A signal can interrupt a blocking syscall; it returns -1 with `errno == EINTR`. Retry, adjusting counts for partial transfers. `sigaction` with `SA_RESTART` asks the kernel to restart certain calls automatically; not all calls are restartable (`poll`, `select`, `sem_wait` have their own behavior). For a responsive server, you may prefer no `SA_RESTART` and handle `EINTR`.

### B10. `fsync` vs `fdatasync`; does `close` flush to disk?

`fsync(fd)` flushes file data and metadata to stable storage; `fdatasync` flushes data and only the metadata needed to retrieve it (not timestamps). `close` flushes user-space buffers only if you use stdio (`fclose`); it does **not** guarantee the data is on stable storage. For durability, `fsync` before `rename`/`close` as appropriate.

### B11. What is a sparse file?

A file with holes: `lseek` past the end and write, or `ftruncate` larger, creates unallocated ranges that read as zeros. `st_size` is large; `st_blocks` is small. `cp` may or may not preserve holes; `cp --sparse=always` does. `du` reports allocated blocks, `ls -l` reports apparent size.

### B12. `O_CREAT | O_EXCL` and `mycp`'s same-inode bug.

`O_CREAT | O_EXCL` atomically creates a file only if it does not exist; useful for lock files and temp files. The checked-in `mycp` opens the destination with `O_TRUNC` before reading the source. If source and destination are the same inode (hard links or the same path), it truncates the data before copying, producing an empty file. The fix: `stat` both paths and reject if `st_dev`/`st_ino` match, or open the source first and compare `fstat` on both fds. The tested [`mycp`](code/mycp.c) does this.

### B13. `head5` edge cases.

Print the first five newline-terminated lines. If the fifth newline is in the middle of a read buffer, write only through that byte and stop; do not print the rest. If the file has fewer than five newlines, print the whole file. If the last line has no newline, print it. A one-byte-at-a-time implementation is simple but slow; a buffered implementation must track the count and the exact byte offset. `read` returning 0 is EOF, not an error.

### B14. `mygrep` line handling.

A line longer than the fixed buffer must be handled: either grow the buffer, or read and discard the remainder while remembering that the line matched. The checked-in `mygrep` uses a 4096-byte buffer and silently truncates; a long matching line can be missed or split. The tested version uses a dynamic line buffer. Also handle a final line without `\n`, and use `strcasestr` only if you have GNU (it is not standard C).

## Section C — Sockets and signals

### C1. TCP vs UDP.

TCP (`SOCK_STREAM`) is connection-oriented, reliable, ordered, and a byte stream. UDP (`SOCK_DGRAM`) is connectionless, unreliable, preserves message boundaries, and has no ordering guarantee. The lab uses TCP; file transfer needs reliability and ordering, so TCP is the natural choice.

### C2. Server call order.

`socket` → `setsockopt(SO_REUSEADDR)` → `bind` → `listen` → `accept` → `read`/`write` → `close(client)` → loop. The listening socket stays open; `accept` returns a **new** connected fd. The client does `socket` → `connect` → `read`/`write` → `close`.

### C3. `bind` vs `connect`; what port does the client use?

`bind` assigns a local address/port to a socket. The server binds a known port; the client usually does not bind, and the kernel assigns an ephemeral local port. `connect` specifies the server's address/port and initiates the handshake. Binding a client to a fixed port is possible but can conflict across runs.

### C4. What is the listen backlog?

The maximum length of the queue of completed connections waiting for `accept` (plus a separate SYN queue). It is a hint; the kernel may round or cap it. If the queue fills, new connections may be refused or SYN packets dropped. A single-threaded server that serves one client for a long time can fill the backlog.

### C5. Why is “one `read` equals one request” wrong?

TCP is a byte stream; it preserves byte order but not `send` boundaries. One `recv` can return part of a message, several messages, or one byte. The application must frame: newline-delimited text, fixed-size records, or a length prefix. Keep a buffer across reads and process every complete frame. The checked-in Task 1 server assumes one read per request and loses/merges requests when the client sends two in one write or splits one across writes.

### C6. `send`/`recv` return values.

`send` returns the number of bytes accepted (may be less than requested); loop. `recv` returns bytes read, 0 for orderly peer close, -1 for error (`EINTR`, `ECONNRESET`, etc.). A short read is normal. `send` returning 0 for a nonzero request is unusual; treat it as an error. `SIGPIPE` can kill the process on write to a closed peer; use `MSG_NOSIGNAL` or ignore `SIGPIPE`.

### C7. Why `htonl`/`htons`?

Network byte order is big-endian; host order may be little-endian. Use `htons`/`ntohs` for 16-bit values (ports), `htonl`/`ntohl` for 32-bit values (command, length), and `htobe64`/`be64toh` for 64-bit file sizes (glibc). Text protocols do not need these for the characters, but binary headers do. Forgetting them often works on two little-endian machines by accident and fails on a mixed-endian pair.

### C8. `SO_REUSEADDR` and `TIME_WAIT`.

`SO_REUSEADDR` lets a server rebind a port while old connections are in `TIME_WAIT` (the side that closed first waits to absorb delayed segments). It does **not** let two live listeners bind the same port (that is `SO_REUSEPORT`). Without it, restarting a server can fail with `EADDRINUSE`.

### C9. Blocking vs nonblocking; `select`/`poll`/`epoll`.

A blocking socket waits inside `read`/`accept`. A nonblocking socket returns `EAGAIN`/`EWOULDBLOCK`; the program must retry later. `select`/`poll`/`epoll` wait for readiness on many fds, enabling an event loop that handles many clients in one process. `epoll` scales better on Linux; `poll` is simpler and portable. A thread/process per client is easier but costs memory and context switches.

### C10. What may a signal handler safely call?

Only async-signal-safe functions: `write`, `read` (with care), `open`, `close`, `_exit`, `kill`, `sigaction`/`sigprocmask`, `alarm`, `sem_post` (POSIX semaphores). **Not** `printf`, `malloc`, `free`, `exit`, `strerror`, `getpwnam`, most stdio, or `pthread_mutex_lock` (unless it is a specific async-safe type). The safe pattern is to set a `volatile sig_atomic_t` flag and do the work in the main loop. `write` with a precomputed string is the usual exception for logging.

### C11. `signal` vs `sigaction`; `SA_RESTART`.

`signal` is the old, implementation-dependent interface (handler may reset, semantics vary). `sigaction` lets you choose the handler, the signal mask during the handler, and flags (`SA_RESTART`, `SA_SIGINFO`, `SA_NOCLDSTOP`). `SA_RESTART` restarts certain interrupted syscalls; without it they return `EINTR`. Use `sigaction` in new code.

### C12. `SIGKILL` and `SIGSTOP` vs `SIGTERM`/`SIGINT`/`SIGUSR1`.

`SIGKILL` (9) and `SIGSTOP` (19 on Linux x86-64) cannot be caught, blocked, or ignored. `SIGTERM` (15) and `SIGINT` (2, Ctrl+C) are catchable for cleanup; `SIGUSR1`/`SIGUSR2` are user-defined. `SIGSTOP` freezes the process in the kernel; the Lab 6 “pause” via `SIGUSR1` is cooperative (a flag), not a kernel stop. `SIGCONT` resumes a stopped process.

### C13. `SIGCHLD` and reaping.

The kernel sends `SIGCHLD` when a child exits or stops. The default action is ignore, but the child remains a zombie until reaped. Either install a handler that calls `waitpid(-1, ..., WNOHANG)` in a loop (careful: `waitpid` is async-signal-safe on Linux, but the loop must handle multiple children), or use `signal(SIGCHLD, SIG_IGN)` (explicitly allowed on Linux to auto-reap), or poll in the main loop. Do not call `wait` in a handler without `WNOHANG`; it can block.

### C14. Fork per client vs threads vs event loop.

| Model | Pros | Cons |
|---|---|---|
| Fork per client | Isolation, simple | Process overhead, IPC for shared state, reaping |
| Thread per client | Shared memory, cheaper | Races, locking, thread limits |
| Event loop (`poll`/`epoll`) | Many idle clients, one process | Nonblocking state machines, one slow handler blocks all |
| Pre-fork pool | Bounded concurrency | Load balancing, shared listener |

For a lab file server, fork-per-client is the smallest correct improvement. For hundreds of idle clients, an event loop is better.

### C15. Why is Lab 6 Task 3 dangerous?

It compiles and executes arbitrary C from the client with the server's privileges. It must run only on a trusted local machine or in a sandbox with CPU, memory, process, file-size, and wall-clock limits, no network, a read-only root, and a per-request temp directory. `fork` isolates the address space, not the filesystem, CPU, or network. `system("gcc ...")` adds shell-injection risk if any user text reaches the command.

## Section D — Synchronization

### D1. Race condition, critical section, and the three requirements.

A **race** is a result that depends on the interleaving of concurrent accesses, at least one a write. A **critical section** is code that accesses shared data and must not run concurrently with another critical section on the same data. A correct solution needs **mutual exclusion** (at most one inside), **progress** (if the CS is free and someone wants in, one enters; non-interested processes cannot block), and **bounded waiting** (a waiter cannot be overtaken forever).

### D2. Why is `counter++` not atomic?

It compiles to load, add, store. Two processes can both load the same old value, both add one, and both store the same new value; one update is lost. `volatile` forces actual loads/stores but does not make the sequence indivisible. Use `atomic_fetch_add` or a mutex around the whole read–modify–write.

### D3. What does `volatile` guarantee?

It tells the compiler the object may change outside the current flow, so it must not cache it in a register; each access should happen. It does **not** provide atomicity, mutual exclusion, happens-before, CPU memory barriers, or protection against two processes loading the same value. It is appropriate for a `volatile sig_atomic_t` flag shared with a signal handler, not for a shared counter.

### D4. Mutex vs semaphore.

A **mutex** provides ownership: the locker must unlock it; it is usually binary and has priority inheritance/robustness options. A **semaphore** is a counter with `wait` (decrement, block at 0) and `post` (increment, wake); no ownership, any process can post. A binary semaphore can act as a lock, but it lacks ownership semantics. A counting semaphore models N resources. A condition variable is not a lock; it waits for a predicate under a mutex.

### D5. Condition variable rules.

Always wait in a `while (!predicate)` loop, not an `if`: spurious wakeups and lost signals are real. Hold the mutex while checking the predicate and while calling `wait`; `wait` atomically releases the mutex and sleeps. The signaller should hold the mutex (or at least ensure the predicate is visible) and call `signal`/`broadcast`. A signal with no waiter is lost; a semaphore post is remembered.

### D6. `sem_wait`/`sem_post` and initial values.

`sem_wait` decrements; if the value is 0, it blocks. `sem_post` increments and wakes a waiter. For a binary lock, `sem_init(&s, pshared, 1)`. For a producer–consumer “items available” semaphore, start at 0; “spaces available” starts at capacity. The `pshared` argument is 1 for processes sharing the semaphore in shared memory, 0 for threads. Compile with `-pthread`.

### D7. Bounded buffer: why wait for `empty` before `mutex`?

The producer must wait for a free slot **before** acquiring the mutex; otherwise it holds the mutex while sleeping, and the consumer cannot acquire the mutex to remove an item and post `empty`. That is a deadlock. The correct order is:

```text
producer: sem_wait(empty); sem_wait(mutex); put; sem_post(mutex); sem_post(full);
consumer: sem_wait(full);  sem_wait(mutex); get; sem_post(mutex); sem_post(empty);
```

The same rule applies to `full` in the consumer. The mutex protects the buffer indices, not the counting.

### D8. Spinlock vs blocking mutex.

A spinlock busy-waits; it is useful only for very short critical sections on multicore systems where the wait is expected to be shorter than a context switch. It burns CPU and can priority-invert. A blocking mutex sleeps in the kernel (futex) and is better for long waits or a single CPU. The lab's mutex comments emphasize “a waiting process sleeps, it does not spin.”

### D9. Peterson and Bakery.

Peterson is a two-process software solution: `flag[me]=1; turn=other; while (flag[other] && turn==other);` then CS; `flag[me]=0`. It satisfies ME, progress, and bounded waiting under sequential consistency. Bakery generalizes to N processes with tickets: choose `1+max(number[])` in a doorway guarded by `choosing[]`, then wait until no one is choosing and no one has a smaller `(number, index)` pair. It is fair (FCFS by ticket) but assumes no process dies in the doorway/CS. Both need atomics or barriers for a portable memory model; `volatile` is not enough.

### D10. Why is strict alternation (Version A) wrong?

It satisfies mutual exclusion but violates progress: if `turn` belongs to a process that is not interested, the other spins forever even though the CS is free. A correct solution lets an interested process enter when the other is not.

### D11. Version B and C failures.

- **B (check-then-set):** both check the other's flag before setting their own, see 0, and both enter → mutual exclusion fails.
- **C (set-then-wait):** both set their flags, then both wait for the other → deadlock. It has ME but no progress.
- **Peterson** adds `turn` to break the symmetry.

### D12. Memory ordering and atomics.

`volatile` is not a memory barrier. On weakly ordered CPUs (ARM, POWER), stores can become visible out of order, and the compiler can reorder non-volatile accesses. Use C11 `_Atomic` with `memory_order_seq_cst` (simplest) or acquire/release pairs, or explicit fences (`atomic_thread_fence`, `__sync_synchronize`). A data race is undefined behavior in C11, even if it “works” on x86.

### D13. Deadlock’s four conditions.

Mutual exclusion, hold and wait, no preemption, circular wait. All four must hold. Break one: request all resources at once (no hold-and-wait), allow preemption/rollback, or impose a global lock order (no circular wait). Banker avoids by keeping the state safe; detection finds cycles after the fact.

### D14. Priority inversion, livelock, starvation.

**Priority inversion:** a low-priority holder blocks a high-priority waiter while a medium-priority process runs. Fix: priority inheritance or priority ceiling. **Livelock:** processes keep changing state in response to each other but make no progress (e.g., both back off and retry in lockstep). **Starvation:** a process is indefinitely overtaken or denied; fairness/aging is needed. Deadlock is a cycle where none can proceed; starvation can occur without a cycle.

### D15. Process-shared mutex setup.

```c
pthread_mutex_t *m = /* in mmap(MAP_SHARED) */;
pthread_mutexattr_t a;
pthread_mutexattr_init(&a);
pthread_mutexattr_setpshared(&a, PTHREAD_PROCESS_SHARED);
pthread_mutex_init(m, &a);     /* before fork */
```

The mutex object must be in shared memory; the attribute must be set before init; compile/link with `-pthread`. A normal mutex used across processes is undefined and may appear to work with low contention. If a process dies holding it, others may block forever; a robust mutex can return `EOWNERDEAD`.

### D16. Why is `sched_yield` not a synchronization primitive?

It is a hint to the scheduler to run another process; it does not guarantee the other process runs, and the caller remains runnable. It reduces CPU burn in a spin loop but does not provide mutual exclusion or ordering. Use a mutex/semaphore/atomic.

## Section E — Deadlock, Banker, and the philosophers

### E1. Detection vs avoidance vs prevention.

- **Prevention:** design so one Coffman condition cannot hold (e.g., global lock order).
- **Avoidance:** before granting, check whether the resulting state is safe (Banker).
- **Detection:** let it happen, then find processes that cannot finish (resource-allocation graph / `Work` simulation).
- **Recovery:** kill, preempt, or roll back a victim.

### E2. Safe vs unsafe vs deadlocked vs starved.

Safe: some completion order exists for all. Unsafe: no guaranteed order; may still run. Deadlocked: already stuck in a cycle (or blocked by one). Starved: runnable in principle but repeatedly denied/overtaken. Deadlock ⊆ unsafe; unsafe ≠ deadlocked.

### E3. `Need` vs `Request`.

`Need = Max - Allocation` is the remaining maximum claim; Banker's safety check uses it (worst case). `Request` is what the process asks for **now**; detection uses it. Using `Request` in Banker is too optimistic; using `Need` in detection reports deadlock for processes not currently asking.

### E4. Banker check order.

1. Negative/invalid → ERROR.
2. `req > Need` → ERROR (exceeds maximum claim).
3. `req > Available` → WAIT (not enough now).
4. Tentative grant (`Available -= req`, `Allocation += req`, `Need -= req`).
5. `is_safe`? yes → GRANTED; no → roll back all three arrays, DENIED.

### E5. `Work` and `Finish`.

`Work` is a **copy** of `Available` for the what-if simulation. `Finish[i]` means the simulation has completed process i. Repeatedly find an unfinished process with `Need[i] <= Work`; add its `Allocation` to `Work`; mark it finished. If all finish, safe; if a full pass makes no progress, unsafe. Do not modify the real `Available`.

### E6. Cycle vs deadlock.

With **one instance** per resource, a cycle in the resource-allocation graph is necessary and sufficient for deadlock. With **multiple instances**, a cycle is necessary but not sufficient; another instance may satisfy a process and break the wait. The `Work` simulation is more accurate than a pure cycle search. A process can be blocked by a cycle without being in it (B in the seven-process graph).

### E7. Recovery policies and victim selection.

Kill all deadlocked processes (simple, costly); kill one at a time until the cycle breaks; preempt resources and roll back; restart. Choose a victim by minimum held resources (the lab), minimum work lost, avoiding repeated victims, or targeting a cycle member. The lab's “fewest held” may kill a non-cycle process (B holds nothing) and delay breaking the cycle.

### E8. Philosophers deadlock and fix.

Bad: each locks left (`id`), then right (`(id+1)%N`); all hold left, wait right; cycle. Fixed: lock the lower-numbered fork first, then the higher. All wait-for edges point from lower to higher, so no cycle. The barrier in the bad version makes all five hold left before any tries right, so the deadlock is deterministic. `flock` locks are released on process death, so `SIGKILL` cleanup is safe.

### E9. `flock` lifetime and fork trap.

`flock` is a whole-file advisory lock associated with the **open file description**. It is released by `LOCK_UN`, by closing the last fd for that description, or by process exit (including `SIGKILL`). Opening the lock files **before** `fork` makes all children share the same description, so they do not exclude each other; open them inside each child. The lock file can remain; the lock does not.

### E10. Banker and starvation.

Banker guarantees safety, not fairness. A large request can be repeatedly DENIED while smaller requests keep the state safe. Add aging or a fair queue if starvation matters. Also, Banker assumes every process declares its maximum and never exceeds it; a lying process voids the guarantee.

## Section F — Filesystem and inodes

### F1. Inode vs directory entry vs fd.

Inode: metadata + block pointers, no name. Directory entry: `(name → inode)`. FD: process handle → open file description (offset/flags) → inode. Hard links are multiple directory entries for one inode; an open fd keeps the inode alive after the last name is removed.

### F2. Hard link vs symlink.

Hard link: same inode, increments `nlink`, cannot cross filesystems, cannot link directories. Symlink: its own inode containing a target path, can cross filesystems, can dangle, resolved during lookup. `stat` follows; `lstat` does not; `readlink` reads the target string without a NUL.

### F3. Link count.

`st_nlink` counts directory entries. A regular file with two names has `nlink=2`; after `unlink` one, 1. A directory has `nlink = 2 + immediate subdirectories` (parent entry + `.` + each child's `..`). `nlink=0` with an open fd means the data is still alive but nameless.

### F4. `unlink` an open file.

The name disappears and `nlink` decreases; the inode/data remain until the last fd closes. `lsof +L1` shows such files. This is why deleting a busy log file may not free disk space.

### F5. `stat`/`lstat`/`fstat`/`readlink`.

`stat(path)` follows symlinks; `lstat(path)` does not; `fstat(fd)` describes the open inode; `readlink(path, buf, size)` copies the target without NUL, truncates silently if the buffer is too small, and returns `EINVAL` for a non-link. Use `st_size+1` or a retry loop.

### F6. Directory permissions.

`r` lists names, `x` traverses/accesses entries, `w` creates/removes/renames entries (subject to the sticky bit). `myls` needs `r` + `x`; with `r` but no `x`, it can read names but `lstat` fails. A file's own read permission is not needed to `lstat` or `readlink`, only search permission on the path components.

### F7. `myls` total vs `ls -l` vs `du`.

`myls` sums `st_size` of listed entries (apparent bytes), skips dotfiles, does not recurse. `ls -l` sums allocated blocks (`st_blocks`) and usually shows 1K units. `du` reports disk usage recursively, counts hard links once, and rounds to blocks. Sparse files, symlinks, directories, and hard links make the numbers differ.

### F8. `mymv` errors.

`EEXIST`: destination exists; `mymv` refuses. `EXDEV`: different filesystems; hard links cannot cross. `EPERM`: source is a directory; hard links to directories are forbidden. Other errors (`ENOENT`, `EACCES`, `EMLINK`, `ENOSPC`, `EROFS`) go to `perror`. A successful move preserves the inode; `nlink` is 1 before, 2 between `link` and `unlink`, 1 after.

### F9. `link`+`unlink` vs `rename`.

`link`+`unlink` is two operations, not atomic; a crash leaves both names. `rename` atomically updates directory entries within one filesystem, can replace a destination, and works for directories. Across filesystems, `rename` returns `EXDEV`; `mv` falls back to copy+unlink. The lab uses link+unlink to prove no data is copied.

### F10. Mounts and `EXDEV`.

Each mounted filesystem has its own inode table; a directory entry stores an inode number, not a `(device, inode)` pair. A hard link across mounts would point into the wrong table, so `link` returns `EXDEV`. `findmnt -T path`/`df -T path` show the filesystem. Bind mounts can make one filesystem appear at multiple paths; `EXDEV` depends on the underlying superblock.

### F11. Filesystem structures.

Boot block, superblock (geometry, free lists, root inode), inode table, data blocks. Directories are files containing `(name, inode)` entries. Ext4 uses extents and a journal; ext2/3 use direct/indirect block pointers. The VFS provides superblock/inode/dentry/file objects and dispatches operations to the filesystem. `df` asks the superblock; `du` walks the tree.

### F12. Journaling.

A journal records metadata (and optionally data) transactions before committing them to their final locations, so a crash can replay or discard incomplete transactions. `data=ordered` writes data before metadata commits; `data=journal` journals data too; `data=writeback` does not order. Journaling improves crash consistency but is not a backup and does not prevent all corruption.

## Section G — Code-reading: what is wrong?

### G1.

```c
printf("hello\n");
if (fork() == 0) {
    printf("child\n");
} else {
    printf("parent\n");
}
```

**Possible duplication** of `hello` if stdout is buffered (e.g., redirected to a file): the child inherits the buffer and flushes it again. Fix: `fflush(stdout)` before `fork` or `_exit` in the child. On a terminal, stdout is line-buffered and `hello\n` flushes, so it may look fine.

### G2.

```c
int fd[2];
pipe(fd);
if (fork() == 0) {
    close(fd[0]);
    write(fd[1], "hi", 2);
    exit(0);
}
close(fd[0]);
char buf[3];
int n = read(fd[1], buf, 2);
```

**Two bugs:** the parent reads from `fd[1]` (the write end), so `read` fails `EBADF`; it also never closes `fd[1]`, so even after switching to `fd[0]` the read would block waiting for EOF. Fix: parent closes `fd[1]`, reads `fd[0]`; child closes `fd[0]`, writes `fd[1]`. Check `pipe`/`fork` returns.

### G3.

```c
if (fork() == 0) {
    execlp("ls", "ls", NULL);
}
wait(NULL);
pipe(p);
read(p[0], buf, sizeof buf);
```

**Deadlock/ordering:** `pipe` is created after `fork`, so the child does not have it; `wait` before reading means a child that writes more than the pipe capacity blocks forever while the parent waits. Create the pipe before `fork`, redirect the child's stdout with `dup2`, close the unused ends, read until EOF, **then** `waitpid`.

### G4.

```c
pthread_mutex_t m;
pthread_mutex_init(&m, NULL);
pid_t p = fork();
if (p == 0) { pthread_mutex_lock(&m); counter++; pthread_mutex_unlock(&m); }
```

**The mutex is not process-shared and is in private memory.** After fork, each process has its own copy, so both can enter. Put the mutex in `mmap(MAP_SHARED)`, set `PTHREAD_PROCESS_SHARED` before init, and initialize before fork. Also, `fork` in a multithreaded process can inherit a locked mutex with no owner; avoid it.

### G5.

```c
sem_wait(&mutex);
sem_wait(&empty);
buffer[in] = item;
in = (in + 1) % N;
sem_post(&full);
sem_post(&mutex);
```

**Lock order deadlock:** the producer holds `mutex` while waiting for `empty`; the consumer cannot acquire `mutex` to remove an item and post `empty`. Wait for `empty` first, then `mutex`; post `mutex` before `full` (or the conventional order shown in D7).

### G6.

```c
volatile int counter;
void *worker(void *arg) {
    for (int i = 0; i < 1000; i++) counter++;
    return NULL;
}
```

**Not atomic.** `counter++` is load/add/store; two threads can lose updates. `volatile` does not help. Use `atomic_fetch_add` or a mutex. For processes, the counter must also be in shared memory.

### G7.

```c
char buf[1024];
int n = read(client, buf, sizeof buf);
buf[n] = '\0';
if (strncmp(buf, "CM_TO_M", 7) == 0) { ... }
```

**One read is not one request; `n` can be -1; the buffer can lack a NUL; two requests can be coalesced.** Check `n > 0`, reserve space for NUL, frame by newline/length, and loop. Also `strncmp` with 7 accepts `CM_TO_Mfoo`; parse the whole token.

### G8.

```c
void handler(int sig) {
    printf("got %d\n", sig);
    free(global_ptr);
}
```

**Not async-signal-safe.** `printf` and `free` can deadlock or corrupt state if the signal interrupts them. Set a `volatile sig_atomic_t` flag and do the work in `main`; at most use `write` with a static string. `errno` may be clobbered; save/restore it if needed.

### G9.

```c
int in = open(src, O_RDONLY);
int out = open(dst, O_WRONLY | O_CREAT | O_TRUNC, 0644);
while ((n = read(in, buf, sizeof buf)) > 0)
    write(out, buf, n);
```

**Three bugs:** `write` may be short (loop); `open`/`read`/`write` errors are ignored; if `src` and `dst` are the same inode, `O_TRUNC` destroys the data before reading. `stat` both paths and reject the same `(st_dev, st_ino)`, or open the source first and compare `fstat`. The tested `mycp` fixes these.

### G10.

```c
while (!feof(fp)) {
    n = fread(buf, 1, sizeof buf, fp);
    fwrite(buf, 1, n, fp_out);
}
```

**`feof` is true only after a read hits EOF; the loop may process a stale buffer one extra time.** Loop on `fread`'s return: `while ((n = fread(...)) > 0)`. Check `ferror` after a short read.

### G11.

```c
if (req[j] > available[j]) { printf("WAIT\n"); return false; }
if (req[j] > need[p][j])  { printf("ERROR\n"); return false; }
```

**Check order is wrong.** A request beyond `Need` but within `Available` gets WAIT instead of ERROR; if you then grant it, `Need` goes negative. Check `Need` first, then `Available`, then safety. Also validate negative requests.

### G12.

```c
for (int i = 0; i < N; i++) {
    pid[i] = fork();
    if (pid[i] == 0) philosopher(i, fixed);
}
/* parent later */
for (int i = 0; i < N; i++)
    if (pid[i] > 0) kill(pid[i], SIGKILL);
```

**Missing reaping and child exit.** The parent must `waitpid` to avoid zombies; after `waitpid`, set `pid[i]=0` so a later kill does not hit a reused PID. Children should `_exit` after their work (or use unbuffered stdout) to avoid flushing inherited buffers. Check `fork` failure and stop already-started children.

### G13.

```c
char target[256];
ssize_t n = readlink(path, target, sizeof target);
printf("%s\n", target);
```

**No NUL termination; truncation is silent.** `readlink` does not append `'\0'` and returns `size` if truncated. Use `sizeof target - 1`, check `n`, set `target[n]='\0'`, and retry with a larger buffer if `n == sizeof target - 1`.

### G14.

```c
DIR *dp = opendir(dir);
struct dirent *e;
while ((e = readdir(dp)) != NULL) {
    if (e->d_name[0] == '.') continue;
    /* use e->d_name after another readdir? */
}
```

**The `dirent` pointer is valid only until the next `readdir`.** Copy the name before storing it. Also check `opendir` for NULL, `readdir` errors (`errno`), and `closedir`. The dot-skip also hides hidden files, which may or may not be intended.

## Section H — Comparison tables

### H1. IPC mechanisms.

| Mechanism | Related processes? | Message boundaries? | Data copy? | Typical use |
|---|---|---|---|---|
| Anonymous pipe | Yes (fork) | No | Kernel | Shell pipelines, parent/child |
| FIFO | Any | No | Kernel | Named pipe between unrelated processes |
| Unix domain socket | Any | Stream or datagram | Kernel | Local IPC, fd passing |
| TCP socket | Any (network) | No (stream) | Kernel | Network protocols |
| UDP socket | Any (network) | Yes (datagram) | Kernel | Loss-tolerant messages |
| Shared memory | Any (with naming) | No | No (after map) | Large/fast shared data |
| Message queue | Any | Yes | Kernel | Discrete messages with priorities |
| Signal | Any | Yes (signal number) | None | Notification, not data bulk |

### H2. Synchronization primitives.

| Primitive | Ownership? | Counts? | Blocks? | Typical use |
|---|---|---|---|---|
| Mutex | Yes | Binary | Yes | Protect a critical section |
| Binary semaphore | No | 0/1 | Yes | Lock or signal |
| Counting semaphore | No | N | Yes | Resource pool, bounded buffer |
| Condition variable | No (uses mutex) | No | Yes | Wait for a predicate |
| Spinlock | Yes | Binary | No (spins) | Very short CS, multicore |
| Atomic | N/A | Varies | No | Single indivisible update |
| `flock` | File description | Whole file | Yes | Cross-process file lock |

### H3. `fork` vs thread vs event loop.

Covered in C14. The short version: fork = isolation + IPC cost; thread = shared memory + races; event loop = scalability + nonblocking complexity.

### H4. `signal` vs `sigaction`.

| Feature | `signal` | `sigaction` |
|---|---|---|
| Standard | Old, semantics vary | POSIX, well-defined |
| Handler reset | May reset (SysV) or persist (BSD/glibc) | Persists unless changed |
| Mask during handler | Limited control | `sa_mask` |
| Flags | None | `SA_RESTART`, `SA_SIGINFO`, etc. |
| Recommendation | Legacy/simple demos | New code |

### H5. `stat` vs `lstat` vs `fstat`.

| Call | Argument | Follows symlink? | Use |
|---|---|---|---|
| `stat` | path | Yes | Target metadata |
| `lstat` | path | No | Link's own metadata |
| `fstat` | fd | N/A (fd's inode) | Open file metadata |
| `fstatat` | dirfd + path + flags | Controlled by `AT_SYMLINK_NOFOLLOW` | Race-safe relative lookup |

### H6. Hard link vs symlink.

Covered in F2. Same inode vs own inode; `nlink` vs path string; no cross-fs vs cross-fs; no directories vs directories allowed.

### H7. `link`+`unlink` vs `rename`.

| Property | `link`+`unlink` | `rename` |
|---|---|---|
| Atomic | No | Yes, within one filesystem |
| Replaces destination | No (`EEXIST`) | Yes |
| Works for directories | No | Yes |
| Cross-filesystem | `EXDEV` | `EXDEV` (caller copies) |
| Inode preserved | Yes | Yes, within filesystem |
| Crash between steps | Both names remain | Old or new state, not both |

### H8. Banker vs detection.

| Question | Banker (avoidance) | Detection |
|---|---|---|
| Uses | `Need = Max - Allocation` | `Request` (current) |
| When | Before granting | Periodically/on hang |
| Result | Safe/unsafe | Deadlocked/not |
| Action | Deny/rollback | Kill/preempt/rollback |
| Guarantee | Avoids deadlock if model holds | Finds existing deadlock |

## Section I — Rapid-fire one-liners

| Question | Answer |
|---|---|
| `fork` return in child? | 0. |
| `fork` return in parent? | Child PID. |
| Zombie? | Exited, not reaped. |
| Orphan? | Parent died; reparented. |
| `waitpid` nonblocking flag? | `WNOHANG`. |
| Pipe EOF? | All write ends closed. |
| Pipe atomic write limit? | `PIPE_BUF`. |
| Anonymous pipe across unrelated processes? | No; use FIFO/socket. |
| Shared memory synchronization? | You provide it. |
| `shmdt` vs `shmctl(IPC_RMID)`? | Detach vs mark for deletion. |
| `mmap` shared after fork? | Visible to both. |
| `mmap` private after fork? | COW, not visible. |
| FD shared by fork? | Yes, same open file description/offset. |
| `dup2` use? | Redirect an fd before exec. |
| `exec` keeps PID? | Yes. |
| `exec` keeps handled signals? | No; reset to default. |
| `system` risk? | Shell injection. |
| Stdio vs syscall? | User buffer vs direct kernel. |
| Short write? | Loop. |
| EOF from `read`? | 0. |
| `while (!feof)`? | Wrong; may process last buffer twice. |
| `O_TRUNC` danger? | Same source/destination truncates data. |
| `O_EXCL` use? | Atomic create-if-not-exists. |
| `fsync`? | Flush data+metadata to disk. |
| `errno` after success? | Meaningless; check return first. |
| `EINTR`? | Interrupted syscall; retry. |
| `SA_RESTART`? | Restart certain syscalls. |
| Server call order? | socket, bind, listen, accept. |
| `accept` returns? | New connected fd. |
| TCP boundaries? | None; byte stream. |
| `recv` 0? | Peer closed. |
| `send` short? | Loop. |
| `SIGPIPE`? | Write to closed peer; default kills. |
| `MSG_NOSIGNAL`? | Suppress SIGPIPE per send. |
| `htonl` for? | 32-bit network order. |
| `htons` for? | 16-bit port. |
| `SO_REUSEADDR`? | Rebind TIME_WAIT; not two live listeners. |
| `TIME_WAIT`? | Closing side waits 2×MSL. |
| `listen` backlog? | Pending connection queue hint. |
| Event loop calls? | `poll`/`select`/`epoll`. |
| Signal-safe output? | `write`, not `printf`. |
| Signal flag type? | `volatile sig_atomic_t`. |
| Uncatchable signals? | `SIGKILL`, `SIGSTOP`. |
| Ctrl+C? | `SIGINT`. |
| Ctrl+Z? | `SIGTSTP` (catchable stop). |
| Ctrl+\? | `SIGQUIT` (core). |
| `SIGTERM`? | Polite terminate; catchable. |
| `SIGCHLD`? | Child state change. |
| Race condition? | Timing-dependent result. |
| Critical section? | Shared-data code needing exclusion. |
| Three properties? | ME, progress, bounded waiting. |
| `volatile` atomic? | No. |
| Atomic counter? | `atomic_fetch_add`. |
| Mutex ownership? | Yes. |
| Semaphore ownership? | No. |
| Condition wait? | `while (!predicate)`. |
| Lost wakeup? | Signal with no waiter; semaphore post is remembered. |
| Spinlock use? | Very short CS, multicore. |
| Blocking mutex benefit? | Sleeps, no CPU burn. |
| Priority inversion fix? | Priority inheritance/ceiling. |
| Deadlock conditions? | ME, hold-and-wait, no preemption, circular wait. |
| Banker uses? | `Need`. |
| Detection uses? | `Request`. |
| Safe vs unsafe? | Guaranteed order vs no guarantee. |
| Unsafe = deadlocked? | No. |
| Single-instance cycle? | Necessary and sufficient. |
| Multi-instance cycle? | Necessary, not sufficient. |
| Banker check first? | `Need` (ERROR). |
| Banker WAIT? | Not enough Available now. |
| Banker DENIED? | Grant would be unsafe; rollback. |
| Banker rollback? | Restore Available, Allocation, Need. |
| `is_safe` `Work`? | Local copy of Available. |
| `is_safe` `Finish`? | Simulation completion flag. |
| Bakery doorway? | `choosing=1`, ticket, `choosing=0`. |
| Bakery tie-break? | Lower index. |
| Philosophers bad order? | Left then right. |
| Philosophers fix? | Lower-numbered fork first. |
| Max eaters? | 2 of 5. |
| `flock` type? | Advisory whole-file. |
| `flock` lifetime? | Until unlock/last close/exit. |
| Lock file after exit? | Remains; lock gone. |
| Why not unlink lock file? | New inode defeats exclusion. |
| Watchdog? | 8 s, `waitpid(WNOHANG)`, `SIGKILL`, reap. |
| Inode contains name? | No. |
| Directory entry? | Name → inode. |
| Hard link inode? | Same. |
| Symlink inode? | Different. |
| Hard link across fs? | `EXDEV`. |
| Hard link directory? | `EPERM`. |
| `stat` vs `lstat`? | Follows vs not. |
| `readlink` NUL? | No. |
| `readlink` small buffer? | Truncates silently. |
| Directory `nlink`? | `2 + subdirs`. |
| `unlink` open file? | Data until last fd closes. |
| `myls` skips? | Leading-dot names. |
| `myls` total? | Sum `st_size`. |
| `ls -l` total? | Allocated blocks. |
| `du`? | Disk usage, recursive. |
| `mymv` success inode? | Unchanged. |
| `mymv` link count after? | 1. |
| `rename` atomic? | Yes, within one filesystem. |
| `rename` cross-fs? | `EXDEV`. |
| Directory `r`? | List names. |
| Directory `x`? | Traverse/access. |
| Directory `w`? | Create/remove/rename. |
| setuid? | Run as owner. |
| sticky? | Restrict deletion in shared dir. |
| `getpwuid` NULL? | Unknown UID; print number. |

## Section J — Whiteboard prompts

1. **Draw the FD table for a two-pipe arithmetic program.** Label parent/child, read/write ends, close order, and where each process blocks.
2. **Draw the lost-update interleaving for `counter++`.** Show both loads before either store; state the final value.
3. **Draw the bad philosophers cycle.** Mark each fork holder and waiter; then redraw with the lower-number-first order and show why no cycle exists.
4. **Trace Banker's four requests.** Write `Need`, the tentative grant, `Work` after each finish, the decision, and the rollback.
5. **Draw the inode/name/fd graph for a hard link and a symlink.** Include `nlink`, data blocks, and what happens after `rm` of the target.
6. **Show the `mymv` link-count timeline.** 1 → 2 → 1, with the inode unchanged; mark the non-atomic window.
7. **Show the `myls` output for a directory with a hard link, a symlink, a subdirectory, and a hidden file.** Which lines appear, and what is the total?
8. **Draw the TCP client/server state machine.** Include `socket`, `bind`, `listen`, `accept`, `connect`, `read`, `write`, `close`, and where a partial read can split a request.
9. **Show the `fork`/`exec`/`pipe` capture in Lab 6 Task 3.** Mark every close, `dup2`, read loop, and `waitpid`.
10. **Show the detection trace for the seven-process graph.** Mark Work, finished processes, the cycle D→T→E→V→G→U→D, and why B is reported.

## Last-minute viva checklist

- [ ] Can I explain any lab program in four sentences: mechanism, state, order, failure?
- [ ] Can I draw the FD table for pipes and sockets?
- [ ] Can I draw the inode/name/fd graph for links?
- [ ] Can I state the three critical-section properties and which flawed version violates each?
- [ ] Can I state the four Coffman conditions and one way to break each?
- [ ] Can I distinguish detection (`Request`) from avoidance (`Need`)?
- [ ] Can I explain why `flock` locks are released on `SIGKILL` but lock files remain?
- [ ] Can I explain why `rename` is atomic but `link`+`unlink` is not?
- [ ] Can I name the async-signal-safe functions and the unsafe ones?
- [ ] Can I give the exact Lab 11 four-request output?
- [ ] Can I explain why `myls` uses `lstat` and `mymv` uses `link`?
- [ ] Can I answer “what happens if…” with symptom → cause → fix?
