# Code library

For the expanded program list organized by exam prompt, including file transfer, scheduler, Bakery, and both philosopher implementations, use the [Coding Question Bank](13-coding-question-bank.md). This page walks through the original core set.

**All programs are in [`code/`](code/).** They are small, self-contained, and compiled by one `Makefile`. Use them as a starting point in the exam: copy the pattern, rename variables, change paths/ports, and keep the error handling.

```bash
cd exam-kit/code
make clean && make
```

The Makefile uses:

```make
CC      ?= gcc
CFLAGS  ?= -std=gnu11 -Wall -Wextra -O2 -g
```

`bounded_buffer` adds `-pthread`. The TCP programs include `net_helpers.h`; the file utilities include `io_helpers.h`.

> These are **exam-ready teaching versions**, not production code. Each section lists the assumptions and the original lab differences. If the question asks for a specific output format, follow the question over this library.

## At a glance

| Program | File | Lab | What it proves | Run |
|---|---|---|---|---|
| `head5` | [`head5.c`](code/head5.c) | 3 | Chunked read and stop exactly after the fifth newline | `./head5 file` |
| `mycp` | [`mycp.c`](code/mycp.c) | 3 | Short-write loop and same-inode guard | `./mycp src dst` |
| `mygrep` | [`mygrep.c`](code/mygrep.c) | 3 | Dynamic line buffer across reads; final line without `\n` | `./mygrep word file` |
| `fileinfo` | [`fileinfo.c`](code/fileinfo.c) | 3 | Bytes/lines/words across buffer boundaries | `./fileinfo file` |
| `pipe_arith` | [`pipe_arith.c`](code/pipe_arith.c) | 5 | Two pipes, exact-size structs, close order | `printf '7 3\n' \| ./pipe_arith` |
| `bounded_buffer` | [`bounded_buffer.c`](code/bounded_buffer.c) | 5 | Process-shared semaphores; `empty → mutex` order | `./bounded_buffer` |
| `tcp_unit_server` | [`tcp_unit_server.c`](code/tcp_unit_server.c) | 6 | Persistent newline-framed TCP converter | `./tcp_unit_server` |
| `tcp_unit_client` | [`tcp_unit_client.c`](code/tcp_unit_client.c) | 6 | Client for the same protocol | `./tcp_unit_client 127.0.0.1` |
| `signal_control` | [`signal_control.c`](code/signal_control.c) | 6 | Safe flags for pause/resume/terminate | `./signal_control &` |
| `bankers_request` | [`bankers_request.c`](code/bankers_request.c) | 11 | Full request checks, safety, rollback | `./bankers_request` |
| `myls` | [`myls.c`](code/myls.c) | 12 | Directory listing with inode/mode/link/symlink | `./myls [dir]` |
| `mymv` | [`mymv.c`](code/mymv.c) | 12 | `link` + `unlink`, same-inode proof | `./mymv src dst` |

Helpers:

| File | Contents |
|---|---|
| [`io_helpers.h`](code/io_helpers.h) | `read_retry`, `write_all`, `read_exact` |
| [`net_helpers.h`](code/net_helpers.h) | `send_all`, `send_line`, `recv_line` |

## 1. `head5.c` — first five lines

**Core idea.** Read a block, count newlines, and write only through the byte that completes the fifth line. If the fifth newline is in the middle of the buffer, do not write the tail.

```c
while (lines < LINES) {
    ssize_t n = read_retry(fd, buf, sizeof buf);
    if (n <= 0) break;

    size_t end = 0;
    while (end < (size_t)n && lines < LINES) {
        if (buf[end] == '\n') ++lines;
        ++end;
    }
    if (write_all(STDOUT_FILENO, buf, end) < 0) { /* error */ }
}
```

**Build/run:**

```bash
make head5
./head5 ../01-lab3-file-io.md | wc -l      # 5
printf 'a\nb\nc' | ./head5 /dev/stdin      # prints a, b, c (EOF before 5 lines)
```

**Test cases:** fewer than five lines; exactly five; fifth newline at the start/middle/end of a read; last line without a newline; empty file; unreadable file. `read` returning 0 is EOF, not an error. `read_retry` retries only `EINTR`; a short read is still handled by the loop.

**Checked-in difference:** the original writes one byte at a time; this version writes a block. Both are correct; the block version is faster.

## 2. `mycp.c` — copy with a same-inode guard

**Core idea.** Open the source, open the destination **without** `O_TRUNC`, compare `fstat` device/inode, reject the same file, then truncate and copy with a short-write loop.

```c
int in  = open(argv[1], O_RDONLY);
int out = open(argv[2], O_WRONLY | O_CREAT, 0644);   /* no O_TRUNC yet */

struct stat sa, sb;
fstat(in, &sa);
fstat(out, &sb);
if (sa.st_dev == sb.st_dev && sa.st_ino == sb.st_ino) {
    fprintf(stderr, "same file\n");
    return 1;
}
ftruncate(out, 0);
/* read/write loop with read_retry and write_all */
```

**Build/run:**

```bash
make mycp
echo hello > /tmp/a
./mycp /tmp/a /tmp/b
cmp /tmp/a /tmp/b && echo same
ln /tmp/a /tmp/a2
./mycp /tmp/a /tmp/a2        # rejects: same file
```

**Why not `O_TRUNC` first?** If source and destination are hard links to the same inode, `O_TRUNC` empties the file before the read; the copy is empty. The check must happen before truncation. Opening the destination with `O_CREAT` may create it; on the same-file path the program leaves an empty destination if it did not exist, which is acceptable for the lab but a production tool might unlink it.

**Missing pieces:** the library does not copy permissions/timestamps/ownership (use `fchmod`, `futimens`, `fchown` if asked), does not preserve holes, and does not fsync. It does close both fds and report `close` errors.

## 3. `mygrep.c` — dynamic line buffer

**Core idea.** Read blocks, append non-newline bytes to a growable line, and on `\n` test/print the line. Print a final unterminated line at EOF.

```c
for (;;) {
    ssize_t n = read_retry(fd, buf, sizeof buf);
    if (n <= 0) break;
    for (ssize_t i = 0; i < n; ++i) {
        if (buf[i] == '\n') {
            print_if_match(line ? line : "", len, needle, line_no);
            len = 0;
            ++line_no;
        } else {
            append_char(&line, &len, &cap, buf[i]);
        }
    }
}
if (len > 0) print_if_match(line, len, needle, line_no);
```

**Build/run:**

```bash
make mygrep
printf 'Alpha\nbeta\nalphabet\n' > /tmp/g.txt
./mygrep alpha /tmp/g.txt      # 1: Alpha, 3: alphabet (case-insensitive)
./mygrep BETA /tmp/g.txt       # 2: beta
```

**Matching.** The library uses `strcasestr` (GNU) to match the lab's case-insensitive intent. Use `strstr` for case-sensitive. `strcasestr` is declared with `_GNU_SOURCE`; it is not portable C. The needle is treated as a literal substring, not a regex.

**Checked-in difference:** the original uses a fixed 4096-byte buffer and silently truncates long lines. The dynamic version handles arbitrary lengths. It still prints a line number prefix; change the format if the question wants only matching text.

**Edge cases:** empty pattern matches every line; a line longer than memory fails with `realloc`; binary data with NUL bytes is copied and printed with `%s`, which stops at the first NUL — for binary search, use `fwrite` and a length-aware match.

## 4. `fileinfo.c` — bytes, lines, words

**Core idea.** Count across read boundaries; `in_word` carries state from one block to the next, so a word split between reads is counted once.

```c
for each byte:
    ++bytes;
    if (ch == '\n') ++lines;
    if (isspace(ch)) in_word = 0;
    else if (!in_word) { in_word = 1; ++words; }
```

**Build/run:**

```bash
make fileinfo
printf 'one two\nthree' > /tmp/f
./fileinfo /tmp/f
# Lines: 1, Words: 3, Bytes: 13
```

**Semantics.** Lines count newline characters, not “lines” in the `wc -l` sense? Actually `wc -l` also counts newlines. A final line without `\n` is not counted as a line here; `wc -l` behaves the same. State this assumption if the question expects “logical lines.” Words are maximal runs of non-whitespace; `isspace` includes space, tab, newline, carriage return, form feed, vertical tab. Cast to `unsigned char` before `isspace` to avoid undefined behavior for bytes ≥ 128.

**Readability/writability.** `access(path, R_OK/W_OK)` checks the **real** UID/GID, not the effective IDs; it is a snapshot and can race. It is fine for a lab report. For a real check, try `open` and inspect `errno`, or use `faccessat`.

**Checked-in difference:** the original may print different labels; follow the assignment's expected output.

## 5. `pipe_arith.c` — two-pipe arithmetic

**Protocol.** Parent writes a `Request { long long a, b; }` to `to_child`; child reads exactly `sizeof(Request)`, computes, writes a `Response { sum, difference, product; }` to `to_parent`; parent reads exactly `sizeof(Response)`.

**FD table at the moment both pipes exist, before fork:**

| Process | `to_child[0]` | `to_child[1]` | `to_parent[0]` | `to_parent[1]` |
|---|---|---|---|---|
| parent | read (keep? parent closes) | write | read | write (parent closes) |
| child | read | write (child closes) | read (child closes) | write |

After the roles are set:

| Process | `to_child[0]` | `to_child[1]` | `to_parent[0]` | `to_parent[1]` |
|---|---|---|---|---|
| parent | close | write request, close | read response, close | close |
| child | read request, close | close | close | write response, close |

**Build/run:**

```bash
make pipe_arith
printf '7 3\n' | ./pipe_arith
# sum = 10
# difference = 4
# product = 21
```

**Why exact-size reads?** A pipe is a byte stream; `read` can return part of the struct. `read_exact` loops until `sizeof` bytes arrive. Writing a struct is fine for **related processes on the same machine/compiler**; it is not a portable network format (padding, endianness, `long long` layout). For a socket, send fields in a defined byte order.

**Close order.** The parent closes `to_child[1]` after writing; otherwise the child's `read_exact` may wait for more bytes (it asks for exactly `sizeof`, so it would return after that many, but EOF semantics matter for error paths). The child closes `to_parent[1]` after writing so the parent sees EOF if it reads more. Close unused ends early to avoid descriptor leaks.

**Validation.** `sscanf("%lld %lld %c", ...) != 2` rejects missing values and trailing junk. Check `write_all`/`read_exact` errors. `wait_for` retries `waitpid` on `EINTR`.

**Checked-in difference:** the lab's original `pipe.c` may use `int` and a simpler protocol; the pattern is the same.

## 6. `bounded_buffer.c` — semaphores across processes

**Shared state.** `int buf[5]`, `in`, `out`, `sem_t empty` (5), `sem_t full` (0), `sem_t mutex` (1), all in `mmap(MAP_SHARED | MAP_ANONYMOUS)`, initialized **before** fork.

**Producer:**

```c
sem_wait(&empty);       /* reserve a slot before taking the lock */
sem_wait(&mutex);
buf[in] = item;
in = (in + 1) % N;
sem_post(&mutex);
sem_post(&full);        /* publish */
```

**Consumer:**

```c
sem_wait(&full);        /* wait for an item before taking the lock */
sem_wait(&mutex);
item = buf[out];
out = (out + 1) % N;
sem_post(&mutex);
sem_post(&empty);       /* publish a free slot */
total += item;
```

**Build/run:**

```bash
make bounded_buffer
./bounded_buffer
# consumer total = 210
```

**Why 210?** Items 1..20 sum to `20*21/2 = 210`. If the total is short, an item was overwritten (mutex not protecting indices), the semaphore counts are wrong, or a process died. If it hangs, check the order: waiting for `empty`/`full` while holding `mutex` deadlocks.

**Process-shared flag.** `sem_init(&s, 1, value)`: the second argument is `pshared`; 1 means processes sharing the semaphore in shared memory. For threads, use 0. `sem_destroy` after both children are reaped. `wait_sem` retries on `EINTR`; `sem_wait` can be interrupted.

**Checked-in difference:** the original may use a different capacity/items; the order is the exam point.

## 7. `tcp_unit_server.c` and `tcp_unit_client.c`

**Server skeleton.**

```c
socket(AF_INET, SOCK_STREAM, 0)
setsockopt(SO_REUSEADDR)
bind(INADDR_ANY, 8080)
listen(5)
for (;;) {
    accept()
    while (recv_line(client, line, sizeof line) == 1) {
        if (EXIT) { send_line("Session terminated"); break; }
        make_response(line, response, sizeof response);
        send_line(client, response);
    }
    close(client);
}
```

**Framing.** `recv_line` reads one byte at a time until `\n`, strips an optional `\r`, NUL-terminates, and returns `-2` for a line that is too long (after draining the rest). `send_line` sends the text plus `\n` with `send_all` (loops on short writes, uses `MSG_NOSIGNAL`). This handles requests split across packets and multiple requests in one packet.

**Parsing.** `sscanf(line, "%31s %lf %c", op, &x, &extra) == 2` accepts exactly an operation and a number; the `%c` rejects trailing junk. `isfinite(x)` rejects `nan`/`inf`. Unknown operations return `ERR unknown operation`; malformed lines return `ERR bad request`.

**Build/run:**

```bash
make tcp_unit_server tcp_unit_client
./tcp_unit_server &
printf 'CM_TO_M 250\nC_TO_F -40\nKG_TO_G 2.5\nBAD 1\nEXIT\n' | nc 127.0.0.1 8080
# 250 cm = 2.50 m
# -40 C = -40.00 F
# 2.5 kg = 2500.00 g
# ERR unknown operation
# Session terminated
kill %1
```

Or interactive: `./tcp_unit_client 127.0.0.1`.

**Expected values:** `250 cm = 2.50 m`; `1000 m = 1.00 km`; `-40 C = -40.00 F`; `0 C = 32.00 F`; `100 C = 212.00 F`; `1 kg = 1000.00 g`.

**Server behavior.** It handles one client at a time; a second client waits in the listen backlog. It stays in the inner loop until `EXIT`, EOF, or a send error. `accept` retries `EINTR`. `inet_ntop` is thread-safe (unlike `inet_ntoa`). `SIGPIPE` is suppressed per `send` with `MSG_NOSIGNAL`.

**Limitations.** No fork/thread/event loop; no read timeout; no authentication; no cap on total requests. For multiple clients, see the fork pattern in [Lab 6 Q10](03-lab6-sockets-signals.md).

**Checked-in difference:** the original reads once per request and assumes one read equals one request; the library's `recv_line` is the corrected framing.

## 8. `signal_control.c` — pause, resume, warn, terminate

**Handlers.** `SIGUSR1` sets `paused = 1`; `SIGUSR2` clears it; `SIGTERM` sets `stopping = 1`; `SIGINT` writes a static warning with `write` (async-signal-safe). The main loop prints `State: RUNNING/PAUSED` once per second and exits on `stopping`.

```c
static volatile sig_atomic_t paused, stopping;

static void handler(int sig) {
    if (sig == SIGUSR1) paused = 1;
    else if (sig == SIGUSR2) paused = 0;
    else if (sig == SIGTERM) stopping = 1;
    else if (sig == SIGINT)
        (void)write(STDERR_FILENO, "SIGINT: continuing\n", 19);
}
```

**Install with `sigaction`, `sa_flags = 0`.** Without `SA_RESTART`, `sleep` returns early on a signal, so the loop notices the flag promptly. The handler mask is empty; the signal being handled is blocked automatically.

**Build/run:**

```bash
make signal_control
./signal_control & pid=$!
sleep 1
kill -USR1 $pid; sleep 2
kill -USR2 $pid; sleep 2
kill -INT  $pid; sleep 1
kill -TERM $pid
wait $pid
```

**Expected sequence:** `RUNNING`, `PAUSED` after `SIGUSR1`, `RUNNING` after `SIGUSR2`, a `SIGINT: continuing` warning but still running, then `Terminating gracefully...` and `Program exited` after `SIGTERM`.

**Rules.** `printf`/`malloc`/`free`/`exit` are not async-signal-safe; do not call them in a handler. `volatile sig_atomic_t` is correct for a flag, not for a counter shared by threads. `SIGKILL` and `SIGSTOP` cannot be caught; `SIGTERM` is the catchable shutdown request.

**Checked-in difference:** the original prints inside handlers and uses `signal()`; this version moves printing to the main loop and uses `sigaction`. The flags and expected sequence are the same.

## 9. `bankers_request.c` — full Banker

**Data.** The Lab 11 matrices:

```c
available = {3,3,2};
max       = {{7,5,3},{3,2,2},{9,0,2},{2,2,2},{4,3,3}};
allocation= {{0,1,0},{2,0,0},{3,0,2},{2,1,1},{0,0,2}};
```

**Algorithm.**

1. Validate `p`, `req != NULL`, `req[j] >= 0`.
2. Reject `req[j] > need[p][j]` → ERROR.
3. Reject `req[j] > available[j]` → WAIT.
4. Tentatively grant.
5. `is_safe(seq)` → GRANTED, or roll back all three arrays → DENIED.

**Build/run:**

```bash
make bankers_request
./bankers_request
```

**Expected output:**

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

**`is_safe`.** `work` is a copy of `available`; `finish` starts all false. Scan repeatedly; finish any process whose entire `need` fits, adding its `allocation` to `work`. If a pass makes no progress, return false. If all finish, `seq` holds a valid order. Complexity `O(P²R)`.

**What to change for a different question.** Edit the matrices, `P`, `R`, and the four `r`/`request_resources` calls. Keep `need = max - allocation` initialization before any request. If the question gives process names A–E, note that the code uses `P0`–`P4`; map A→0, etc.

**Checked-in difference:** the Lab 11 original is essentially this program. Lab 10's `bankers_algorithm.c` is a simpler safety demo without the Need/Available validation; see [Lab 10 Q14–Q18](05-lab10-locks-philosophers-deadlock.md).

## 10. `myls.c` — directory listing

**Loop.**

```c
DIR *dp = opendir(dir);
while ((e = readdir(dp)) != NULL) {
    if (e->d_name[0] == '.') continue;
    snprintf(path, sizeof path, "%s/%s", dir, e->d_name);
    if (lstat(path, &st) < 0) { perror(path); continue; }
    mode_to_string(st.st_mode, perms);
    /* owner/group lookup, print columns */
    if (S_ISLNK(st.st_mode)) {
        ssize_t len = readlink(path, target, sizeof target - 1);
        if (len >= 0) { target[len] = '\0'; printf(" -> %s", target); }
    }
    ++count;
    total += st.st_size;
}
```

**Build/run:**

```bash
make myls
./myls ../../lab12/demo
# 10437606 -rw-r--r--  1 harshal  harshal         3 notes.txt
# 10437607 lrwxrwxrwx  1 harshal  harshal         9 link.txt -> notes.txt
# 10437608 drwxr-xr-x  1 harshal  harshal         0 sub
# 3 entries, 12 bytes in total
```

Inode numbers, owner/group, sizes, and directory sizes vary by machine and filesystem. The key checks: symlink has `l` and `->`; hard links share an inode; total is the sum of `st_size` of listed entries.

**`mode_to_string`.** Type character + 9 permission characters; setuid/setgid/sticky use `s`/`S`, `t`/`T`. See [Lab 12 Q4/Q13](07-lab12-filesystem.md).

**Robustness.** The library checks `snprintf` truncation, `readdir` errors (`errno`), `closedir`, `readlink` errors, and uses `long long` for the total. It still uses a fixed 4096-byte path/target and `getpwuid`/`getgrgid` (not thread-safe, but fine for a single-threaded lab).

**Checked-in difference:** the original uses `path[1024]`, does not check truncation or `readdir` errors, and prints `long` sizes. The structure is the same.

## 11. `mymv.c` — move by `link` + `unlink`

**Sequence.**

```c
stat(src, &before);
printf("Before: ... inode ... links ...");
if (link(src, dst) < 0) { /* EEXIST / EXDEV / EPERM / perror */ }
if (unlink(src) < 0) { perror("unlink"); /* both names may remain */ }
stat(dst, &after);
printf("After : ... inode ... links ...");
```

**Build/run:**

```bash
make mymv
tmp=$(mktemp -d)
echo data > "$tmp/a"
./mymv "$tmp/a" "$tmp/b"
# Before: .../a inode N links 1
# After : .../b inode N links 1
# Moved ... (same inode, no data copied)
rm -rf "$tmp"
```

**Errors:** destination exists → `EEXIST`; different filesystem → `EXDEV`; source directory → `EPERM`; otherwise `perror("link")`. If `unlink(src)` fails after a successful `link`, the library warns that both names may still exist; it does not roll back. A production version would `unlink(dst)` and/or use `rename`.

**Checked-in difference:** the original messages are slightly longer; the logic is the same. The original does not warn on unlink failure.

## 12. Helper headers

### `io_helpers.h`

```c
static inline ssize_t read_retry(int fd, void *buf, size_t len);
static inline int write_all(int fd, const void *buf, size_t len);
static inline int read_exact(int fd, void *buf, size_t len);
```

- `read_retry`: retries only `EINTR`; returns short counts and 0 normally.
- `write_all`: loops on short writes, retries `EINTR`, treats 0 as `EIO`.
- `read_exact`: loops until `len` bytes; early EOF is `EIO` (a framed message is incomplete).

### `net_helpers.h`

```c
static int send_all(int fd, const void *buf, size_t len);   /* MSG_NOSIGNAL */
static int send_line(int fd, const char *line);             /* text + '\n' */
static int recv_line(int fd, char *out, size_t cap);        /* 1/0/-1/-2 */
```

`recv_line` returns `1` for a line, `0` for clean EOF, `-1` for error/EOF mid-line, `-2` for too long (after draining). It strips `\r` before `\n`.

Both headers are `static`/`static inline`, so including them in one translation unit is fine. If you include them in multiple `.c` files linked together, each gets its own copy; that is acceptable but can produce unused-function warnings if a file includes a helper it does not use. `-Wall -Wextra` is clean in the current build.

## Build and test everything

```bash
cd exam-kit/code
make clean && make
```

Smoke tests:

```bash
# Lab 3
printf '1\n2\n3\n4\n5\n6\n' > /tmp/five
./head5 /tmp/five | wc -l                 # 5
echo hello > /tmp/a && ./mycp /tmp/a /tmp/b && cmp /tmp/a /tmp/b
printf 'Alpha\nbeta\n' > /tmp/g && ./mygrep alpha /tmp/g
printf 'one two\nthree' > /tmp/w && ./fileinfo /tmp/w

# Lab 5
printf '7 3\n' | ./pipe_arith              # 10 / 4 / 21
./bounded_buffer                           # consumer total = 210

# Lab 6
./tcp_unit_server & sleep 0.2
printf 'CM_TO_M 250\nEXIT\n' | nc 127.0.0.1 8080
kill %1

# Lab 11
./bankers_request

# Lab 12
./myls ../../lab12/demo
tmp=$(mktemp -d); echo x > "$tmp/a"; ./mymv "$tmp/a" "$tmp/b"; rm -rf "$tmp"
```

**Cleanup:** `make clean` removes the binaries but not the sources. The code directory is self-contained; running the programs writes only to `/tmp` or paths you pass, except `tcp_unit_server` which listens on port 8080 and `signal_control` which waits for signals.

## Adapting a program in the exam

| If the question says… | Change… |
|---|---|
| Different file names | `argv` usage and messages; keep the same loops |
| Different buffer size | `#define BUFSZ`; ensure the logic handles a newline at the boundary |
| Different port | `#define PORT`; use `htons`; check `EADDRINUSE` |
| Binary file transfer | Replace newline framing with a length prefix; use `send_all`/`recv_all`; open `"rb"/"wb"` |
| Multiple clients | Fork after `accept`, close the listener in the child, `_exit`, reap in the parent |
| Process-shared counter | `mmap(MAP_SHARED)` + process-shared mutex/atomic; initialize before fork |
| Different Banker matrices | `P`, `R`, `available`, `max`, `allocation`; recompute `need`; update request calls |
| Different directory | `myls` argument; no code change |
| Different move semantics | `rename` for atomic replace/directories; `link`+`unlink` to prove inode preservation |
| Error output required | Match the exact wording; still print the `errno` reason where useful |

## What not to copy blindly

- The TCP server handles **one client at a time**; a second client waits. Say so if the question asks for concurrency.
- `mycp` does not preserve metadata or sparse holes.
- `mygrep` uses GNU `strcasestr`; standard C needs a custom case-insensitive search.
- `myls` does not sort, quote names, recurse, or show hidden files.
- `mymv` is not atomic, does not overwrite, and does not handle directories or cross-filesystem moves.
- `bankers_request` assumes the matrices are valid; a negative/large request is rejected, but a corrupted `Need` is not repaired.
- `signal_control` only sets flags; it does not perform real work while paused.
- `bounded_buffer` assumes exactly one producer and one consumer; multiple producers need the same semaphores but the total/count logic changes.

## Original lab sources

| Lab | Source | Note |
|---|---|---|
| 3 | [`../lab-3/`](../lab-3/) (see [Lab 3 file](01-lab3-file-io.md)) | Original `head5.c`, `mycp.c`, `mygrep.c`, `fileinfo.c` |
| 5 | [`../lab-5/`](../lab-5/) | `pipe.c`, `shmemProducer.c`, `shmemConsumer.c`, priority scheduler |
| 6 | [`../lab-6/`](../lab-6/) | Task 1–4 servers/clients, tutorial examples |
| 9 | [`../lab9/`](../lab9/) | Race, versions A/B/C, Peterson variants |
| 10 | [`../lab10/LAB-10/`](../lab10/LAB-10/) | Bakery, mutex, dining, detection, Banker |
| 11 | [`../lab11/`](../lab11/) | `bankers_request.c`, `philosophers.c` |
| 12 | [`../lab12/`](../lab12/) | `myls.c`, `mymv.c`, demo |

The lab sources are the authority for the assignment's exact prompts and output; this library is a cleaned, tested version for exam practice.
