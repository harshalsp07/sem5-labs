# Lab 3 — File descriptors and low-level I/O

**Sources:** [Lab 3 assignment](../lab-3/assignment/OS_Lab_Assignment_3.pdf), [checked-in `head5.c`](../lab-3/assignment/head5.c), [`mycp.c`](../lab-3/assignment/mycp.c), [`mygrep.c`](../lab-3/assignment/mygrep.c), [`fileinfo.c`](../lab-3/assignment/fileinfo.c).

**What this lab is really testing:** can you treat a file as a stream of bytes, use the five basic system calls correctly, and handle the fact that `read` and `write` do **not** promise to move the whole buffer in one call?

## Concept map

```text
path ──open()──► file descriptor ──read()/write()──► bytes + file offset
                        │
                        ├── close() releases the descriptor
                        ├── fstat() gets metadata for the open object
                        └── dup()/fork() can share the same open file description
```

| Idea | What to remember |
|---|---|
| File descriptor | Small nonnegative integer. `0` stdin, `1` stdout, `2` stderr. `open` returns the lowest available descriptor or `-1`. |
| `read` | Returns **bytes read** on success, `0` at EOF, `-1` on error. It does not append `'\0'`. |
| `write` | Returns **bytes written**, possibly fewer than requested, or `-1`. Loop until all bytes are written. |
| File offset | The position for the next read/write. It advances by the number of bytes transferred. |
| `close` | Releases the descriptor. It does not mean “delete the file”. |
| `EINTR` | A signal interrupted the call. Retrying is usually correct for `read`/`write`. |

## Question map

| Questions | Topic |
|---|---|
| Q1–Q5 | Core implementations: descriptor trace, `head5`, `mycp`, `mygrep`, `fileinfo` |
| Q6–Q10 | Short I/O, flags, offsets, metadata, errors |
| Q11–Q14 | stdin/stdout, counting rules, binary data, `fork`/`exec` inheritance |
| Q15–Q20 | Testing, debugging, `cat`, checked-in bugs, edge-case rapid fire |

## Q1. What is a file descriptor, and what does one `read` actually return?

**Answer.** A file descriptor is a process-local index into the kernel’s open-file table. `open` returns the lowest unused descriptor. The descriptor identifies an **open file description**, which contains the current offset and status flags. `read(fd, buf, n)` returns a signed `ssize_t`: positive means that many bytes were copied into `buf`, `0` means EOF for a nonzero request, and `-1` means error with `errno` set.

`read` does **not** add a NUL byte. The data in `buf` is not automatically a C string.

**Trace.** File contains `abcdef`; `open(..., O_RDONLY)` returns `3`:

```text
read(3, buf, 4) -> 4, buf[0..3] = 'a','b','c','d', offset = 4
read(3, buf, 4) -> 2, buf[0..1] = 'e','f',       offset = 6
read(3, buf, 4) -> 0, EOF
```

If you print `buf` as a string after the first read, you must add `buf[4] = '\0'` yourself.

**Exam tip:** A “short read” is not an error. It only means fewer bytes than requested were available. Loop when you need a fixed number of bytes.

## Q2. Implement `head5`: print only the first five lines using low-level I/O.

**Prompt.** `./head5 file`; read with `read()`, write with `write()`, stop after the fifth newline. Do not load the whole file.

**Core solution.** The key is to scan each chunk, write the part up to and including the fifth newline, and never write the remainder of that chunk.

```c
/* Assumes read_retry() and write_all() from Q6. */
static int head5(int fd)
{
    char buf[4096];
    int lines = 0;

    while (lines < 5) {
        ssize_t n = read_retry(fd, buf, sizeof buf);
        if (n < 0) return -1;
        if (n == 0) break;             /* file ended before five lines */

        size_t end = 0;
        while (end < (size_t)n && lines < 5) {
            if (buf[end] == '\n') ++lines;
            ++end;
        }
        if (write_all(STDOUT_FILENO, buf, end) < 0) return -1;
    }
    return 0;
}
```

The caller opens the file read-only, checks `argc`, calls `head5`, closes the FD, and reports errors.

**Why it is correct.**
- If the fifth newline is at byte 100 of a 4096-byte chunk, `end` becomes 101 and only 101 bytes are written.
- If the chunk has fewer than five newlines, `end == n`, so the whole chunk is valid output and the loop reads again.
- If EOF arrives after four newlines, the partial file is printed in full.
- If the file has no fifth newline, it is printed in full.
- The next iteration is skipped once `lines == 5`.

**Edge cases to test.**

| Input | Expected |
|---|---|
| Empty file | No output, exit 0 |
| 3 lines, newline at end | All 3 lines |
| Exactly 5 lines | All 5 lines, including the fifth newline |
| 10 lines | First 5 lines only |
| 4 lines plus unterminated text | All text |
| Fifth newline is the last byte of a chunk | Exactly through that newline, then stop |

**Checked-in version.** [`head5.c`](../lab-3/assignment/head5.c) uses the same scan, but writes **one byte per `write` call** and does not retry `read` on `EINTR`. It is logically close; the version above is safer and much faster.

## Q3. Implement `mycp` safely, including short writes and the same-file case.

**Prompt.** Copy all bytes from source to destination with `open`, `read`, `write`, `close`.

**Core solution.**

```c
int in = open(src, O_RDONLY);
int out = open(dst, O_WRONLY | O_CREAT, 0644);  /* no O_TRUNC yet */
if (in < 0 || out < 0) { perror("open"); /* close what opened */ }

struct stat a, b;
if (fstat(in, &a) < 0 || fstat(out, &b) < 0) { perror("fstat"); }
if (a.st_dev == b.st_dev && a.st_ino == b.st_ino) {
    fprintf(stderr, "source and destination are the same file\n");
    /* close both, return failure */
}

if (ftruncate(out, 0) < 0) { perror("ftruncate"); }

char buf[4096];
for (;;) {
    ssize_t n = read_retry(in, buf, sizeof buf);
    if (n < 0) { perror("read"); /* close, fail */ }
    if (n == 0) break;
    if (write_all(out, buf, (size_t)n) < 0) { perror("write"); /* close, fail */ }
}
/* close both, checking errors */
```

**Why not simply `O_TRUNC`?** `O_TRUNC` truncates the destination **when it is opened**. If `source` and `destination` are the same file (same path, a hard link, or a symlink to it), the source is destroyed before any byte is copied. Opening without `O_TRUNC`, comparing `st_dev` and `st_ino`, and only then truncating avoids that. The assignment explicitly lists `O_TRUNC`; in an exam answer, say that you open without it for the same-file check and call `ftruncate` after the check. That is a stronger answer than blindly following the flag list.

**Why `fstat` rather than `stat`?** It checks the objects that are actually open, so a path replacement between `stat` and `open` cannot fool you as easily. `stat` before opening is also a time-of-check/time-of-use gap.

**Why the write loop?** A regular file may accept fewer bytes than requested, especially on a full disk or after a signal. `write_all` continues from `buf + written`.

**Tests.**
- `cmp src dst` for a text file, an empty file, and a binary file larger than 4096 bytes.
- `./mycp f f` must fail without changing `f`.
- `ln f hard; ./mycp f hard` must also fail.
- Destination in a directory with no write permission: `open`/`ftruncate` fails; report it and leave the source alone.
- Short-write path: not easy to force on a normal file; explain the loop in the answer.

The checked-in [`mycp.c`](../lab-3/assignment/mycp.c) uses `O_TRUNC` immediately and has no same-file guard. Its write loop is otherwise correct. See [`code/mycp.c`](code/mycp.c) for a complete tested version.

## Q4. Implement `mygrep`: line numbers, matching lines, arbitrary line length.

**Prompt.** `./mygrep error log.txt` prints every matching line with its 1-based number. Use `read()` and do not load the whole file at once.

**Solution idea.** Accumulate one line at a time in a growable buffer, then search it. The buffer must persist across `read` chunks; the line number increments on each newline.

```c
char *line = NULL;
size_t len = 0, cap = 0;
int line_no = 1;

while ((n = read_retry(fd, buf, sizeof buf)) > 0) {
    for (ssize_t i = 0; i < n; ++i) {
        if (buf[i] == '\n') {
            line[len] = '\0';
            if (strcasestr(line, word)) printf("%d: %s\n", line_no, line);
            len = 0;
            ++line_no;
        } else {
            if (len + 1 >= cap) { grow line with realloc; }
            line[len++] = buf[i];
        }
    }
}
if (len > 0) {                 /* final line without newline */
    line[len] = '\0';
    if (strcasestr(line, word)) printf("%d: %s\n", line_no, line);
}
```

**Important details.**
- `strcasestr` is case-insensitive and GNU-specific; define `_GNU_SOURCE` or use `strstr` for case-sensitive matching. The assignment example uses “Error”, while the search word is “error”; the checked-in code uses `strcasestr`, so state your choice.
- A line that is exactly `\n` is an empty line. The code above handles it because `line[0] = '\0'` and `strcasestr("", word)` is false for a nonempty word.
- At EOF, flush only if `len > 0`. A file ending in `\n` should not produce an extra empty line.
- If `realloc` fails, report it; do not silently truncate. A fixed 4096 buffer is acceptable only if the question allows it and you report lines that exceed it.
- `read` may return `-1` after some data; do not treat that as EOF.

**Test.** `printf 'ok\nERROR one\nok\nerror two' > t; ./mygrep error t` should print lines 2 and 4. Add a 5000-byte line containing the word; the dynamic version must still print it. The checked-in [`mygrep.c`](../lab-3/assignment/mygrep.c) uses a 4096-byte fixed buffer and silently drops the rest of longer lines.

## Q5. Implement `fileinfo`: lines, words, bytes, readability and writability.

**Core solution.**

```c
long long bytes = 0, lines = 0, words = 0;
int in_word = 0;

while ((n = read_retry(fd, buf, sizeof buf)) > 0) {
    bytes += n;
    for (ssize_t i = 0; i < n; ++i) {
        unsigned char ch = (unsigned char)buf[i];
        if (ch == '\n') ++lines;
        if (isspace(ch)) {
            in_word = 0;
        } else if (!in_word) {
            in_word = 1;
            ++words;
        }
    }
}
printf("Readable: %s\n", access(path, R_OK) == 0 ? "Yes" : "No");
printf("Writable: %s\n", access(path, W_OK) == 0 ? "Yes" : "No");
```

**Why `in_word` is outside the chunk loop.** A word can straddle two reads: `"hel"` at the end of one chunk and `"lo"` at the start of the next. If `in_word` reset each chunk, that would count as two words. Keeping it outside preserves the transition state.

**Counting rules.**
- `bytes` is the total returned by `read`, not `strlen(buf)`.
- `lines` is the number of `'\n'` bytes. `wc -l` uses the same convention. If the exam says “count the final unterminated record as a line”, add one when the file is nonempty and its last byte is not `'\n'`.
- `words` counts transitions from whitespace to non-whitespace. `isspace` includes space, tab, newline, carriage return, form feed and vertical tab.
- Example `"ab cd\nEF"` is **8 bytes, 3 words, 1 newline**. If the final record counts as a line, report 2 lines and say why.
- Empty file: 0 bytes, 0 lines, 0 words.

**Why cast to `unsigned char`?** Passing a negative `char` to `isspace` is undefined unless it is `EOF`. Cast first.

**`access` caveat.** It checks the real user/group IDs and is only a snapshot. A later `open` can still fail because of a race or ACLs. In an exam answer, it is fine for the requested “Readable/Writable” report; mention that successful `open`/`write` is stronger evidence.

## Q6. Why do we need `read_retry` and `write_all`? Show both.

**Answer.** `read` and `write` can return `-1` with `errno == EINTR` when a signal arrives. They can also transfer fewer bytes than requested. Treating every non-full transfer as fatal is wrong, and treating `-1` as EOF is wrong.

```c
static ssize_t read_retry(int fd, void *buf, size_t len)
{
    ssize_t n;
    do {
        n = read(fd, buf, len);
    } while (n < 0 && errno == EINTR);
    return n;
}

static int write_all(int fd, const void *buf, size_t len)
{
    const char *p = buf;
    while (len > 0) {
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
```

**Fixed-size message reading.**

```c
static int read_exact(int fd, void *buf, size_t len)
{
    char *p = buf;
    size_t done = 0;
    while (done < len) {
        ssize_t n = read_retry(fd, p + done, len - done);
        if (n < 0) return -1;
        if (n == 0) { errno = EIO; return -1; }  /* early EOF */
        done += (size_t)n;
    }
    return 0;
}
```

**Exam tip:** For a regular file, a short read is legal. For a pipe or socket, it is the normal case. Never assume one call equals one message.

## Q7. Explain `O_RDONLY`, `O_WRONLY`, `O_RDWR`, `O_CREAT`, `O_TRUNC`, `O_APPEND`, `O_EXCL`.

| Flag | Effect | Common exam trap |
|---|---|---|
| `O_RDONLY` | Open for reading. | Not the same as “read-only file”; it is the access mode for this descriptor. |
| `O_WRONLY` | Open for writing. | `read` on it fails `EBADF`. |
| `O_RDWR` | Both read and write. | Offset is shared between both operations. |
| `O_CREAT` | Create if it does not exist. Requires a mode argument. | Mode is modified by `umask`: `open(..., 0666)` with `umask 027` creates `0640`. |
| `O_TRUNC` | If the file exists and is opened for writing, set length to 0. | It destroys contents immediately; do not use it before a same-file check. |
| `O_APPEND` | Each write goes to the current end of the file. | It does not mean “seek to end once”. The offset is updated after each write. |
| `O_EXCL` | With `O_CREAT`, fail if the path already exists. | Useful for lock files and “create only if absent”; not a general replacement for `link` atomicity. |

**Mini-command answers.**
- `touch`-like create without erasing: `open(path, O_WRONLY | O_CREAT, 0644)`. Do **not** include `O_TRUNC`. Updating timestamps on an existing file is a separate operation (`utimensat`).
- Append: add `O_APPEND`.
- Create-or-fail: `open(path, O_WRONLY | O_CREAT | O_EXCL, 0644)`.
- The checked-in [`touch.c`](../lab-3/touch.c) uses `O_TRUNC`; it is really a “create/empty” demo, not `touch`.

## Q8. What is the file offset? How do `dup`, `fork`, and separate `open` calls differ?

**Answer.** The offset is part of the **open file description**, not the descriptor number and not the inode. It records where the next read/write starts.

```text
fd 3 ─┐
      ├──► one open file description: offset = 2
fd 4 ─┘        (dup(3) or inherited across fork)
```

- `dup(fd)` returns a new descriptor that refers to the **same** open file description, so it shares the offset.
- A child created by `fork()` inherits copies of the parent’s descriptors; they refer to the same open file descriptions and share offsets.
- Two separate `open("a", O_RDONLY)` calls normally create **independent** open file descriptions with independent offsets, even for the same inode.
- `lseek(fd, 0, SEEK_SET)` changes the offset for that open file description. `lseek` is not meaningful on a pipe or socket; it fails `ESPIPE`.
- `O_APPEND` makes each write use the current end, so the visible offset after a write is the new end.

**Trace.** `fd = open("a"); d = dup(fd); read(fd, buf, 2); read(d, buf, 2);` on `abcdef` reads `ab` then `cd`. A fresh `open("a")` would read `ab` again.

## Q9. Compare `stat`, `fstat`, `lstat`, `access`, and “same file” checks.

| Call | Operates on | Follows symlink? | Use |
|---|---|---|---|
| `stat(path, &st)` | Path | Yes | Metadata of the target. |
| `lstat(path, &st)` | Path | No | Metadata of the link itself; needed for `ls -l` on a symlink. |
| `fstat(fd, &st)` | Open descriptor | Already resolved | Metadata of the actual open object; best for same-file checks. |
| `access(path, mode)` | Path | Yes | Snapshot of real-ID permission check; not a guarantee for a later `open`. |

**Same file:** compare both `st_dev` **and** `st_ino`. Inode numbers are only unique within a filesystem. A path can be a hard link, a symlink, or a bind mount; the device+inode pair is the identity test.

**TOCTOU warning:** `stat` then `open` has a window in which the path can change. For a copy, open first and `fstat` the descriptors. For a directory scan, `lstat` each joined path; that is the lab’s approach.

**`unlink`:** removes a directory entry (a name), not necessarily the data. If another name exists, the inode remains reachable. If a process still has the file open, the data remains allocated until the last descriptor is closed. The link count in `st_nlink` counts directory entries, not open descriptors.

## Q10. How should you handle errors with `perror` and `errno`?

**Answer.** Check the return value first. On `-1`, use `errno` immediately. `perror(label)` prints `label: <strerror(errno)>` to stderr. `errno` is not reset to zero by a successful call, so do not test it without a failed call.

```c
int fd = open(path, O_RDONLY);
if (fd < 0) {
    perror(path);
    return 1;
}
```

**Rules.**
- Do not call `printf`, `close`, or another library function between the failure and reading `errno` if that function might change it. If you need to save it, copy to an `int`.
- `close` can fail too; report it, especially after writing (it may reveal a delayed write error).
- `perror` uses the current `errno`; `strerror(errno)` returns a string but may not be thread-safe.
- For a failed `read`, distinguish `-1` from `0`. `0` is EOF, not an error.
- `open` on a directory with `O_RDONLY` may succeed; `read` then fails with `EISDIR`. Check the type with `fstat` if the question expects a regular file.

## Q11. System calls versus stdio: why does the assignment forbid `fopen` and `fgets`?

**Answer.** `fopen`/`fgets`/`fread` are C library wrappers with their own userspace buffer. The assignment wants you to see the actual `open`/`read`/`write`/`close` interface: descriptors, return counts, EOF, partial I/O, and `errno`.

| Low-level | stdio |
|---|---|
| `open` → `int fd` | `fopen` → `FILE *` |
| `read`/`write` with byte counts | `fread`/`fwrite` with element counts |
| `close` | `fclose` |
| No formatting | `fprintf`, `fscanf` |
| You manage buffers | Library manages a buffer |
| `read` returns exactly the bytes copied | `fread` may buffer ahead |

**Mixing them:** If you write with `printf` and then `write` to `STDOUT_FILENO`, the order can be surprising because stdio buffers. `fflush(stdout)` before raw writes, or use one interface consistently.

**In an exam:** The question may allow `printf` for output (Lab 3 Q3 does). The restriction is usually on reading the file with high-level functions, not on formatting output. State which interface you used and why.

## Q12. How should `fileinfo` count lines and words? What are the off-by-one traps?

**Answer.** Count `'\n'` bytes for the usual `wc -l` meaning. Do not count “visual lines” or `'\0'` bytes. Keep the whitespace state across chunk boundaries.

| Input | Bytes | Newlines | Words | If final record counts as a line |
|---|---:|---:|---:|---:|
| `""` | 0 | 0 | 0 | 0 |
| `"a"` | 1 | 0 | 1 | 1 |
| `"a\n"` | 2 | 1 | 1 | 1 |
| `"a\nb"` | 3 | 1 | 2 | 2 |
| `"  a  b  "` | 8 | 0 | 2 | 1? (no newline; depends on the rule) |
| `"ab cd\nEF"` | 8 | 1 | 3 | 2 |

The last row is the one to watch: the assignment's sample output does not specify whether the final unterminated record is a line. State your convention. `wc -l` counts only newline characters, so it reports 1.

**Word trap:** A run of spaces then a letter is one transition, not one word per space. Two words separated by a newline are two transitions.

## Q13. How do you copy and search binary data without corrupting it?

**Answer.** Treat everything as `unsigned char` and use explicit lengths. Never use `strlen`, `strcpy`, `printf("%s")`, or `strcasestr` on arbitrary binary data; an embedded `'\0'` will stop them early.

- Copy: `read` into `buf`, `write_all(out, buf, n)`. This is binary-safe.
- Search: if the task is text-line grep, binary data with NULs is outside the intended input. If you must search bytes, use `memmem` (GNU) or a manual byte matcher, and print with `write` rather than `%s`.
- `head`: newline bytes are still meaningful in a binary file, but the concept of “five lines” is text-oriented. State that the tool treats `'\n'` as the line separator.
- Test with a file containing `0x00`, `0xFF`, and no trailing newline; `cmp` the copy.

## Q14. What happens to file descriptors across `fork` and `exec`?

**Answer.** `fork()` copies the descriptor table into the child. Both descriptors refer to the **same open file descriptions**, so they share offsets and status flags. `exec()` replaces the program image but keeps open descriptors unless they have `FD_CLOEXEC` set.

```text
parent fd 3 ─┐
             ├──► open file description (shared offset)
child fd 3 ──┘
```

- `dup2(old, new)` makes `new` refer to the same description as `old`; if `new` was open, it is closed first.
- `fcntl(fd, F_SETFD, FD_CLOEXEC)` marks a descriptor close-on-exec. `O_CLOEXEC` does it at `open` time.
- Pipes rely on this: after `fork`, each process must close the ends it does not use. EOF occurs only when **all** write-end descriptors are closed.
- `close` in one process does not close the other process’s copy.

**Exam trap:** Saying “the child gets a copy of the file” is imprecise. The child gets a copy of the descriptor; the open file description and its offset are shared.

## Q15. What test cases should you run for the four Lab 3 programs?

| Program | Must-test cases |
|---|---|
| `head5` | Empty; fewer than 5 lines; exactly 5; more than 5; fifth newline at a chunk boundary; no trailing newline; a line longer than the buffer |
| `mycp` | Text; empty; binary; file larger than 4096; source missing; destination directory; same path; hard link to source; read-only destination directory |
| `mygrep` | Match on first/middle/last line; no match; multiple matches; final line without newline; empty line; 5000-byte line; case difference; empty search word |
| `fileinfo` | Empty; one word; final line without newline; tabs/multiple spaces; binary-ish data; unreadable/unwritable file; directory argument |

**Useful shell checks.**

```bash
printf 'l1\nl2\nl3\nl4\nl5\nl6\n' > six.txt
./head5 six.txt | wc -l                 # 5
head -n 5 six.txt > expected.txt
./head5 six.txt | cmp - expected.txt    # no output means equal

: > empty
./mycp empty empty.copy && cmp empty empty.copy

printf 'ok\nERROR one\nok\nerror two' > grep.txt
./mygrep error grep.txt

./mycp data data                          # must fail, data unchanged
```

For a same-file test, capture a checksum before and after; a program can return failure after truncating, which is still a bug.

## Q16. Debug these symptoms.

| Symptom | Likely cause | Fix |
|---|---|---|
| Output has garbage after the bytes | Printed `buf` as a string without NUL-terminating it, or wrote `sizeof buf` instead of `n`. | Set `buf[n] = '\0'` for string use; write exactly `n` bytes. |
| File is truncated at 4096 bytes | Wrote one buffer once, or used `strlen` on binary data. | Loop until `read` returns 0; use byte counts. |
| `head5` prints the whole file | Forgot to stop after the fifth newline, or wrote the whole chunk after finding it. | Track `end` and stop the outer loop when `lines == 5`. |
| Last line of `grep` is missing | Only processed on `'\n'`; did not flush `len > 0` at EOF. | Process the final partial line after the read loop. |
| `mycp` hangs | Waiting for the child before reading a pipe/socket, or not closing a write end. | Drain, then wait; close every unused end. (Not typical for regular files.) |
| `read` returns `-1` and `errno` is `EINTR` | A signal interrupted the call. | Retry. |
| `write` returns fewer bytes | Normal short write. | Loop from the correct offset. |
| Permission denied on create | Directory permissions or `umask`; not necessarily the file mode. | Check parent directory, `umask`, and the requested mode. |
| `open` succeeds but `read` fails with `EISDIR` | Opened a directory. | Check `S_ISREG` via `fstat`, or report the error. |

## Q17. How does `umask` change the mode passed to `open`?

**Answer.** The kernel computes `mode & ~umask` for newly created files. The process inherits `umask` from its parent; the shell command `umask` shows it.

```text
requested mode 0666 = rw-rw-rw-
umask          0027 = ----w----
result         0640 = rw-r-----
```

- `open("f", O_CREAT, 0666)` with `umask 022` creates `0644`.
- `open("f", O_CREAT, 0777)` with `umask 077` creates `0700`.
- `umask` affects **creation**, not later `chmod` or `ftruncate`.
- If the file already exists, `O_CREAT` does not apply the mode again.

**Exam tip:** If asked “what permissions will this file have?”, show the binary AND, not just the octal mode. If the file already exists, say the mode argument is ignored.

## Q18. Write a minimal `cat` with low-level I/O.

```c
int fd = open(path, O_RDONLY);
if (fd < 0) { perror(path); return 1; }

char buf[4096];
for (;;) {
    ssize_t n = read_retry(fd, buf, sizeof buf);
    if (n < 0) { perror("read"); close(fd); return 1; }
    if (n == 0) break;
    if (write_all(STDOUT_FILENO, buf, n) < 0) {
        perror("write"); close(fd); return 1;
    }
}
if (close(fd) < 0) { perror("close"); return 1; }
```

This is binary-safe: it never treats the buffer as a C string and always writes exactly `n` bytes. `head5` is the same loop plus a newline scan and an early stop. `mycp` is the same loop with a destination descriptor.

## Q19. What is wrong or limited in the checked-in Lab 3 sources?

| File | Observation | Consequence / fix |
|---|---|---|
| [`head5.c`](../lab-3/assignment/head5.c) | Writes one byte per `write`; no `EINTR` retry on `read`. | Works but slow; a signal can produce a spurious read error. Use chunk prefix + `write_all`. |
| [`mycp.c`](../lab-3/assignment/mycp.c) | Opens destination with `O_TRUNC` before any same-file check; no `EINTR` retry. | `./mycp f f` destroys `f`. Open without `O_TRUNC`, compare `st_dev`/`st_ino`, then truncate. |
| [`mygrep.c`](../lab-3/assignment/mygrep.c) | Fixed 4096-byte line buffer; silently drops characters beyond it; GNU `strcasestr`; no `EINTR` retry. | Long lines are truncated. Use a growable buffer or explicitly report the limit. |
| [`fileinfo.c`](../lab-3/assignment/fileinfo.c) | Counts newlines, not “records”; `access()` is a snapshot. | Correct for `wc -l`; state the final-line convention. Use `fstat`/actual open for stronger permission evidence. |
| [`touch.c`](../lab-3/touch.c) | Uses `O_TRUNC`. | It erases an existing file; omit `O_TRUNC` for a true create-without-erasing behavior. |

**Exam strategy:** If the question says “use the checked-in source,” preserve its behavior and mention the limitation. If it says “implement safely,” use the improved version and explain the difference.

## Q20. Rapid fire: what happens in these edge cases?

| Situation | Answer |
|---|---|
| `read(fd, buf, 0)` | Returns 0; no data and no offset change. |
| `read` returns 0 on a regular file | EOF (for a nonzero request). |
| `read` returns 0 on a pipe | All write ends are closed; EOF. |
| `write` returns 0 | Treat as an error (`EIO`) in a loop; do not spin forever. |
| File has exactly five newlines | `head5` prints through the fifth and stops. |
| File has four newlines and then text | Prints all four lines and the trailing text. |
| File has no newline | Prints the whole file (assuming it fits the buffer loop). |
| Fifth newline is followed by more text in the same chunk | The extra text is not written. |
| Empty file | `head5`/`cat` produce no output; `fileinfo` prints zeros. |
| Directory passed to `mycp` as source | `open(O_RDONLY)` may succeed, but `read` fails with `EISDIR`; report the error. |
| Destination exists and is read-only | `open(O_WRONLY)` fails `EACCES`; do not touch the source. |
| `close` returns `-1` | Report it; a delayed write error may only appear here. |
| `access(path, W_OK)` succeeds but `open` fails | Possible race, ACL, or read-only filesystem; treat the `open` result as authoritative. |

## Last-minute checklist

- [ ] Can I explain why one `read` is not one record?
- [ ] Can I write `write_all` and `read_exact` from memory?
- [ ] Can I state the five operations and their return values?
- [ ] Can I handle the fifth newline in the middle of a chunk?
- [ ] Can I explain why `O_TRUNC` before a same-file check is destructive?
- [ ] Can I keep `in_word` across chunks?
- [ ] Can I test an empty file, a long line, and a file with no final newline?
