# Lab 6 — TCP sockets, file transfer and signals

**Sources:** [Lab 6 assignment](../lab-6/OS_LAB6_final.pdf), [Task 1 server](../lab-6/task1/server_task1.c), [Task 1 client](../lab-6/task1/client_task1.c), [Task 2 server](../lab-6/task2/server_task2.c), [Task 2 client](../lab-6/task2/client_task2.c), [Task 3 server](../lab-6/task3/server_task3.c), [Task 3 client](../lab-6/task3/client_task3.c), [Task 4 signals](../lab-6/task4/signal_task4.c), and the [tutorial examples](../lab-6/tutorial/).

**What this lab is really testing:** a TCP connection is a **byte stream**, not a sequence of messages. Every protocol must define where a message ends. The second theme is that a signal handler is not an ordinary function: it runs asynchronously and may interrupt the program anywhere.

## Concept map

```text
SERVER                                  CLIENT
socket()                                socket()
  │                                       │
setsockopt(SO_REUSEADDR)                  │
bind(IP, port)                            │
listen(backlog)                           │
accept() ────── new connected fd ─────── connect(IP, port)
  │                                       │
recv()/send()  ◄──── TCP byte stream ────► send()/recv()
  │                                       │
close(client)                             close()
  │
close(listening socket)
```

| Idea | What to remember |
|---|---|
| Listening socket | Waits for new connections. `accept` returns a **new** descriptor for one client; the listening socket stays open. |
| Connected socket | A full-duplex byte stream. `read`/`write` work on it just like a file descriptor. |
| Framing | The receiver must know the message length: newline delimiter, fixed-size struct, or length prefix. |
| `send`/`recv` | May transfer fewer bytes than requested. Loop. `0` means the peer closed. |
| Byte order | Network protocols use big-endian. `htonl`/`ntohl` for 32-bit, `htons`/`ntohs` for 16-bit, `htobe64`/`be64toh` for 64-bit. |
| Signal | Asynchronous notification. The handler runs between two machine instructions of the main program. |

## Question map

| Questions | Topic |
|---|---|
| Q1–Q5 | Socket lifecycle, Task 1 converter, byte-stream framing, endianness |
| Q6–Q10 | File-transfer protocol, partial I/O, security, multiple clients |
| Q11–Q13 | Remote compile/execute, `fork`/`exec`/`pipe`, cleanup and safety |
| Q14–Q17 | Signals, handler rules, `sigaction`, unmaskable signals |
| Q18–Q21 | Ports, debugging, tests, rapid fire |

## Q1. Write the TCP server and client skeletons from memory.

**Server.**

```c
int server = socket(AF_INET, SOCK_STREAM, 0);
if (server < 0) { perror("socket"); return 1; }

int one = 1;
setsockopt(server, SOL_SOCKET, SO_REUSEADDR, &one, sizeof one);

struct sockaddr_in addr;
memset(&addr, 0, sizeof addr);
addr.sin_family = AF_INET;
addr.sin_addr.s_addr = htonl(INADDR_ANY);  /* all local interfaces */
addr.sin_port = htons(8080);

if (bind(server, (struct sockaddr *)&addr, sizeof addr) < 0) { perror("bind"); }
if (listen(server, 5) < 0) { perror("listen"); }

for (;;) {
    struct sockaddr_in peer;
    socklen_t peer_len = sizeof peer;
    int client = accept(server, (struct sockaddr *)&peer, &peer_len);
    if (client < 0) {
        if (errno == EINTR) continue;
        perror("accept");
        continue;
    }
    /* serve one client until EOF or EXIT */
    serve(client);
    close(client);
}
```

**Client.**

```c
int sock = socket(AF_INET, SOCK_STREAM, 0);
struct sockaddr_in server_addr;
memset(&server_addr, 0, sizeof server_addr);
server_addr.sin_family = AF_INET;
server_addr.sin_port = htons(8080);
if (inet_pton(AF_INET, argv[1], &server_addr.sin_addr) != 1) { /* bad IP */ }
if (connect(sock, (struct sockaddr *)&server_addr, sizeof server_addr) < 0) {
    perror("connect");
}
```

**Order on the server:** `socket → setsockopt → bind → listen → accept`. On the client: `socket → connect`. `bind` on the client is optional; the kernel chooses an ephemeral local port.

**Why `SO_REUSEADDR`?** After a server restarts, the old connection may be in `TIME_WAIT`; without the option, `bind` can fail with `EADDRINUSE`. It does **not** let two live servers bind the same port without `SO_REUSEPORT`.

**Why `INADDR_ANY`?** It accepts on every local IPv4 address. `127.0.0.1` would accept only localhost connections. For a lab on one machine either works; for another machine only `INADDR_ANY` works.

**Why `socklen_t`?** `accept` needs the size of the address buffer and may write back the actual length. Initialize it before every `accept` call if you reuse the variable.

## Q2. Implement the Task 1 unit converter and explain the protocol.

**Prompt.** Client sends `CM_TO_M 250`, `C_TO_F -40`, etc. Server replies. Multiple requests use the same connection. `EXIT` ends the session. Invalid input must not crash the server.

**Server core.**

```c
char line[1024];
while (recv_line(client, line, sizeof line) == 1) {
    if (strcmp(line, "EXIT") == 0) {
        send_line(client, "Session terminated");
        break;
    }

    char op[32], extra;
    double value;
    if (sscanf(line, "%31s %lf %c", op, &value, &extra) != 2) {
        send_line(client, "ERR bad request");
        continue;
    }

    if (strcmp(op, "CM_TO_M") == 0)
        snprintf(reply, sizeof reply, "%g cm = %.2f m", value, value / 100.0);
    else if (strcmp(op, "M_TO_KM") == 0)
        snprintf(reply, sizeof reply, "%g m = %.2f km", value, value / 1000.0);
    else if (strcmp(op, "C_TO_F") == 0)
        snprintf(reply, sizeof reply, "%g C = %.2f F", value, value * 9.0 / 5.0 + 32.0);
    else if (strcmp(op, "KG_TO_G") == 0)
        snprintf(reply, sizeof reply, "%g kg = %.2f g", value, value * 1000.0);
    else
        snprintf(reply, sizeof reply, "ERR unknown operation");

    send_line(client, reply);
}
```

`%31s` bounds the operation string. The trailing `%c` catches a third token: `CM_TO_M 250 junk` would otherwise parse as a valid request because `sscanf` returns 2 and ignores the rest. With `%c`, it returns 3 and is rejected.

**Values to know:** `250 cm = 2.50 m`; `-40 C = -40.00 F`; `0 C = 32.00 F`; `100 C = 212.00 F`; `1 kg = 1000.00 g`; `1000 m = 1.00 km`.

**Why a line protocol?** It is easy to test by hand and with `nc`. The newline is the frame boundary. The server must keep a buffer across `recv` calls because a line may arrive in pieces, and one `recv` may contain several lines. See Q3.

**Checked-in behavior.** [`server_task1.c`](../lab-6/task1/server_task1.c) uses one `read` per request and assumes the whole request is in that read. It strips `\r\n` with `strcspn`, parses with `%lf`, and sends with a newline. It works for the interactive client, but it is not a correct stream protocol. It also does not retry `EINTR` or check `send` for partial writes.

**Client behavior.** [`client_task1.c`](../lab-6/task1/client_task1.c) reads a line with `fgets`, removes the newline, sends it, and reads one response. It breaks immediately after sending `EXIT` without reading the server's acknowledgment. That is acceptable for closing, but the reply may be discarded.

**Complete tested versions:** [`code/tcp_unit_server.c`](code/tcp_unit_server.c), [`code/tcp_unit_client.c`](code/tcp_unit_client.c).

## Q3. Why is “one `read` equals one request” wrong? Show a correct framing loop.

**Answer.** TCP delivers an ordered **byte stream**, with no preserved `send` boundaries. For a client that sends `CM_TO_M 250\nC_TO_F 30\n`, the server might see:

```text
recv #1: "CM_TO_M 250\nC_TO_F 3"
recv #2: "0\n"
```

or one `recv` containing both lines, or `"CM_"` followed by `"TO_M 250\n"`. A short read is normal, not an error. If the server parses the first buffer as one request, the second request is lost or corrupted.

**Newline framing.** Keep a dynamic buffer; append every received byte; whenever you see `'\n'`, remove an optional `'\r'`, NUL-terminate, and process exactly one line. Keep the remainder for the next call.

```c
/* Return 1 = line, 0 = clean EOF, -1 = error, -2 = line too long. */
static int recv_line(int fd, char *out, size_t cap)
{
    size_t n = 0;
    for (;;) {
        char ch;
        ssize_t r = recv(fd, &ch, 1, 0);
        if (r == 0) return n == 0 ? 0 : -1;
        if (r < 0) {
            if (errno == EINTR) continue;
            return -1;
        }
        if (ch == '\n') {
            if (n > 0 && out[n - 1] == '\r') --n;
            out[n] = '\0';
            return 1;
        }
        if (n + 1 >= cap) {
            /* Drain the rest of this line so the next one starts clean. */
            do {
                r = recv(fd, &ch, 1, 0);
            } while (r > 0 && ch != '\n');
            return -2;
        }
        out[n++] = ch;
    }
}
```

Reading one byte at a time is simple but slow. A production server reads a block into a per-connection buffer and scans it, like the `mygrep` line buffer. The logic is the same.

**Other framing choices.**

| Method | Example | Trade-off |
|---|---|---|
| Newline | Text commands | Cannot contain a newline in the payload; easy to debug. |
| Fixed size | `struct Request` | Both sides must agree on layout, padding, and integer sizes. |
| Length prefix | `uint32_t len` then `len` bytes | Handles binary data; must validate `len` and read exactly that many bytes. |
| Close to mark end | Send file until `shutdown(SHUT_WR)` | One message per connection; no reuse. |

**Exam sentence:** “TCP preserves byte order, not message boundaries. The application protocol must add framing.”

## Q4. What are the concrete bugs in Task 1, and how do you fix them?

| Bug | Consequence | Fix |
|---|---|---|
| One `read` assumed to be one request | Partial request is rejected; two requests in one read lose the second | Buffer until newline; process every complete line |
| `send` return value ignored | A short send truncates the reply | `send_all` loop |
| No `EINTR` retry | A signal can produce a spurious failure | Retry on `EINTR` |
| `sscanf("%lf")` accepts `nan`/`inf` | Nonsense conversions may propagate | Check `isfinite(value)` |
| No length limit on a line | Memory exhaustion if the buffer grows without bound | Cap line length, drain the remainder, reply with an error |
| `EXIT` reply not read by client | Harmless here, but the ack is not part of the client’s state machine | Read the ack or document `close` immediately |
| Server handles one client at a time | A slow client blocks everyone else | Fork/thread per client, or `poll`/`select`; see Q10 |
| `inet_ntoa` in a log | Not thread-safe; static buffer | `inet_ntop` |
| `send` can raise `SIGPIPE` | Server terminates if the client disappeared | Ignore `SIGPIPE` or use `MSG_NOSIGNAL` |

**A subtle parsing bug.** `sscanf(buffer, "%31s %lf", ...) != 2` rejects a missing value, but accepts trailing junk. If the exam asks for strict validation, use `%c` as in Q2, or parse with `strtod` and check `*end == '\0'`.

**A subtle `EXIT` bug.** If the client sends `EXIT` without a newline, a newline-framed server waits forever. Either always send a newline, or have the server treat EOF as end of session. The checked-in client sends no newline, and the checked-in server uses `read` rather than a line reader, so the two agree by accident. Mixing the two implementations breaks.

## Q5. When do you need `htonl`/`htons`, and what happens if you forget?

**Answer.** The network byte order is big-endian. Host byte order may be little-endian (x86) or big-endian. For multi-byte binary header fields:

```c
uint32_t cmd = htonl(CMD_UPLOAD);
uint32_t name_len = htonl(filename_len);
uint64_t size = htobe64(file_size);   /* <endian.h> */
```

On the receiver:

```c
uint32_t cmd = ntohl(net_cmd);
uint64_t size = be64toh(net_size);
```

`htons`/`ntohs` are for 16-bit values such as `sin_port`. Text protocols do not need these calls for the payload; the characters are bytes. `sin_addr` is filled by `inet_pton`, which already produces network order.

**If you forget:** on two little-endian machines the values may still match, so the bug is invisible in the lab. On a mixed-endian pair, the server reads a huge filename length, a wrong command, or a wrong file size. It may reject the request, allocate too much, or wait for bytes that never arrive. The exam answer should say “works on same-endian pair by accident; not portable.”

**Do not use `htobe64` without `<endian.h>`**, and do not assume `long` is 64 bits. Use `uint64_t` and `htobe64`/`be64toh` (glibc) or encode the 8 bytes manually for portability.

**Task 3 inconsistency.** The Task 3 protocol sends `int name_len`, `long file_size`, and `int type/len` in **host byte order**. It works because both programs run on the same machine and architecture, but it is not a network protocol. State this limitation in an exam answer.

## Q6. Design the Task 2 upload/download protocol. What goes on the wire?

**Answer.** The server and client keep one TCP connection open and exchange a sequence of framed operations.

```text
Client → Server:  uint32 cmd             (1 = upload, 2 = download, 3 = exit)
Upload:
  uint32 name_len
  bytes  name[name_len]                  (no NUL on the wire)
  uint64 file_size
  bytes  file_data[file_size]

Download request:
  uint32 name_len
  bytes  name[name_len]

Server → Client:
  uint32 status                          (0 = OK, 1 = error)
  if OK:
    uint64 file_size
    bytes  file_data[file_size]
```

**Why length-prefixed?** File contents are binary; a newline delimiter would corrupt any file containing `0x0A`. The length prefix also lets the receiver allocate or stream exactly the right number of bytes.

**Upload server logic.**

```c
uint32_t net_len; recv_all(client, &net_len, sizeof net_len);
uint32_t name_len = ntohl(net_len);
if (name_len == 0 || name_len > MAX_FILENAME) { /* error, stay in sync */ }

char name[MAX_FILENAME + 1];
recv_all(client, name, name_len);
name[name_len] = '\0';

uint64_t net_size; recv_all(client, &net_size, sizeof net_size);
uint64_t size = be64toh(net_size);

/* Reject path components; use only the base name. */
const char *base = basename(name);
char path[...]; snprintf(path, sizeof path, "server_storage/%s", base);

FILE *fp = fopen(path, "wb");
uint64_t left = size;
while (left > 0) {
    size_t chunk = left < BUFSZ ? (size_t)left : BUFSZ;
    if (recv_all(client, buf, chunk) < 0) { /* delete partial file */ }
    if (fwrite(buf, 1, chunk, fp) != chunk) { /* error */ }
    left -= chunk;
}
fclose(fp);
uint32_t status = htonl(STATUS_OK);
send_all(client, &status, sizeof status);
```

**Download server logic.** Open the requested file, get its size (`fstat` or `fseek`/`ftell`), send `STATUS_OK`, send the 64-bit size, then stream exactly that many bytes. If the file is missing, send `STATUS_ERROR` and **no size**; the client must not try to read a size in that case.

**Important state-machine rule:** every error path must send a response of the shape the client expects, or close the connection. If the server returns without sending anything, the client blocks in `recv_all` forever. This is a real bug in the checked-in `handle_upload` when `filename_len` is invalid.

**File-size handling.** `fseek(fp, 0, SEEK_END); long size = ftell(fp);` works for regular files on 64-bit Linux, but `long` is 32-bit on some platforms. Prefer `fstat` and `st_size` (`off_t`), or use `uint64_t` consistently. Do not use `strlen` on binary data.

**Empty files.** `file_size == 0`: skip the data loop, create/truncate the destination, send status. Both sides must handle it; a loop `while (left > 0)` naturally does.

## Q7. Implement `send_all` and `recv_all` correctly. What about `EINTR`, `SIGPIPE`, and peer close?

```c
static int send_all(int fd, const void *buf, size_t len)
{
    const char *p = buf;
    while (len > 0) {
        ssize_t n = send(fd, p, len, MSG_NOSIGNAL);
        if (n < 0) {
            if (errno == EINTR) continue;
            return -1;
        }
        if (n == 0) { errno = EPIPE; return -1; }
        p += (size_t)n;
        len -= (size_t)n;
    }
    return 0;
}

static int recv_all(int fd, void *buf, size_t len)
{
    char *p = buf;
    size_t done = 0;
    while (done < len) {
        ssize_t n = recv(fd, p + done, len - done, 0);
        if (n == 0) { errno = ECONNRESET; return -1; }  /* early EOF */
        if (n < 0) {
            if (errno == EINTR) continue;
            return -1;
        }
        done += (size_t)n;
    }
    return 0;
}
```

**Peer close.** `recv` returns `0` only when the peer has performed an orderly shutdown and all buffered data has been read. In `recv_all`, `0` before `len` bytes is an error: the message is incomplete. In a line reader, `0` at the start of a line is a clean EOF.

**`SIGPIPE`.** Writing to a socket whose peer has closed raises `SIGPIPE`, whose default action is to terminate the process. `MSG_NOSIGNAL` suppresses it per call; alternatively `signal(SIGPIPE, SIG_IGN)` and handle `EPIPE`. A server should not die because one client disconnected.

**Partial writes.** `send` may accept fewer bytes, especially when the socket buffer is full. Advancing `p` and decreasing `len` is mandatory. `send` returning `0` for a nonzero request is unusual; treat it as an error, not as success.

**Timeouts.** A blocking `recv` can wait forever if a peer neither sends nor closes. For a robust server set `SO_RCVTIMEO`/`SO_SNDTIMEO`, or use `poll` with a deadline. The lab does not require it, but mentioning it is a strong answer.

## Q8. How do you transfer a file larger than the buffer, and how do you know when to stop?

**Answer.** Send the exact size first, then loop until that many bytes have been transferred. Do not stop at the first short `fread` or `recv`; a short transfer is normal.

**Sender.**

```c
uint64_t left = size;
while (left > 0) {
    size_t want = left < sizeof buf ? (size_t)left : sizeof buf;
    size_t got = fread(buf, 1, want, fp);
    if (got == 0) {
        if (ferror(fp)) { /* read error */ }
        break;  /* unexpected EOF: the file shrank */
    }
    if (send_all(sock, buf, got) < 0) { /* peer gone */ }
    left -= got;
}
```

**Receiver.**

```c
uint64_t left = size;
while (left > 0) {
    size_t want = left < sizeof buf ? (size_t)left : sizeof buf;
    if (recv_all(sock, buf, want) < 0) { /* incomplete */ }
    if (fwrite(buf, 1, want, fp) != want) { /* disk error */ }
    left -= want;
}
```

**Why not `while (!feof(fp))`?** `feof` becomes true only **after** a read attempts to go past the end. A loop that checks `feof` before reading can process one extra stale buffer. Check the return value of `fread`/`recv` instead.

**What if the file grows or shrinks during transfer?** The size is a snapshot. If it shrinks, the sender hits EOF early; the receiver must treat that as an error and delete the partial file. If it grows, the extra bytes are not sent; that is acceptable for a snapshot, but say so. A more robust protocol sends a checksum and verifies it.

**Disk-full / write error.** `fwrite` can write fewer elements. Check its return value, `fclose` (which can flush and fail), and remove the partial destination on failure. The checked-in Task 2 client does check `fwrite`; the server does too.

**Binary mode.** On Linux `"rb"` and `"r"` are the same; on other systems binary mode prevents newline translation. Use `"rb"`/`"wb"` for file transfer so the code is portable.

## Q9. What are the security and robustness problems in Task 2?

| Problem | Why it matters | Fix |
|---|---|---|
| Trusting `filename_len` / `file_size` | A huge value causes a huge allocation or a long stall | Cap filename length and file size; validate before allocating |
| Path traversal | A name such as `../../etc/passwd` could escape the storage directory | Use `basename`, reject `/`, and verify the final path stays under the storage root |
| `basename()` may modify its argument | Later messages print a changed name; behavior is easy to misread | Copy the string before calling `basename` |
| Download fallback to the current directory | Exposes files outside `server_storage` and makes behavior depend on the server’s CWD | Remove the fallback; use one storage directory |
| No overwrite policy | A client can silently overwrite another client’s file | Use `O_CREAT|O_EXCL`, a per-user directory, or an explicit replace flag |
| No disk quota | A client can fill the disk | Enforce a maximum size and check free space |
| Partial file left on error | Junk appears as a valid upload | Write to a temp file and `rename` on success; unlink on failure |
| No authentication | Anyone who can connect can upload/download | Lab scope only; mention it |
| Single-threaded server | One slow client blocks all others | Fork/thread per connection, or an event loop |
| No timeouts | A client that connects and sends nothing holds a worker forever | Socket timeouts or `poll` |
| Error path may not send status | Client blocks in `recv_all` | Always send a status or close the connection |
| `send_all` ignores `SIGPIPE` | Server dies when a client disconnects | `MSG_NOSIGNAL` or ignore `SIGPIPE` |

**Path check that is easy to state:**

```c
if (strchr(name, '/') != NULL || strcmp(name, ".") == 0 || strcmp(name, "..") == 0) {
    /* reject */
}
```

Better: open the storage directory once and use `openat(dirfd, name, ...)` with a name that contains no `/`. `openat` also avoids a race where the directory is replaced between check and open.

**Exam framing:** “The lab protocol is trusted-LAN code. For an exam answer, I would add length caps, path sanitization, a temp-file-plus-rename commit, timeouts, and per-connection isolation.”

## Q10. How do you handle multiple clients? Compare fork, threads, and `poll`.

**Answer.** The checked-in server accepts one client and serves it to completion before accepting the next. A second client waits in the listen backlog. If the first client is slow or idle, everyone waits.

| Model | How | Advantages | Problems |
|---|---|---|---|
| Fork per connection | `accept`, `fork`, child serves and `_exit`, parent closes client fd and loops | Simple isolation; a crash affects one child | Process overhead; shared state needs IPC; must reap children (`SIGCHLD`/`waitpid`) |
| Thread per connection | `pthread_create` with the client fd | Shared memory; cheaper than processes | Data races; need locking; thread limits |
| Event loop | `poll`/`select`/`epoll` over listening + client fds | Scales to many idle clients; one process | Nonblocking state machines are harder; one slow handler blocks all |
| Pre-fork pool | Fork N workers before `accept` | Bounded concurrency; no per-request fork | Load balancing; shared listening socket |

**Fork pattern.**

```c
for (;;) {
    int client = accept(...);
    pid_t pid = fork();
    if (pid == 0) {
        close(server);          /* child does not need the listener */
        serve(client);
        close(client);
        _exit(0);               /* not exit(): do not flush parent's stdio twice */
    }
    close(client);              /* parent does not need the connected fd */
}
```

**Critical fork details.** The child inherits the listening socket and every open descriptor. Close what it does not need. Use `_exit` in the child after `fork` to avoid running the parent’s `atexit` handlers and flushing duplicated stdio buffers. The parent must reap children or they become zombies; `signal(SIGCHLD, SIG_IGN)` or a `waitpid(-1, ..., WNOHANG)` loop works.

**What about shared state?** After `fork`, ordinary variables are private (copy-on-write). A counter updated by children is not visible to the parent unless it is in `mmap(MAP_SHARED)` or System V shared memory, and even then it needs synchronization. This is the same lesson as Lab 9.

**Thread pattern.** Pass a heap-allocated client fd to each thread, detach it or join it, and close the fd in the thread. Do not pass the address of a loop variable; every thread would see the same changing value.

**Exam tip:** State the trade-off, not just “use threads.” For a lab file server, fork-per-client is the smallest correct improvement. For hundreds of idle clients, `poll` is better.

## Q11. Explain the Task 3 flow: client sends C source, server compiles, executes, and returns output.

**Answer.** The protocol is a file upload followed by a result message.

```text
Client → Server:
  int name_len
  bytes filename[name_len]
  long file_size
  bytes source[file_size]

Server:
  save as received_source.c
  system("gcc received_source.c -o executed_program 2> compile_error.txt")

  if compile failed:
      Client ← int type=0, int len, bytes compiler_error[len]
  else:
      pipe()
      fork()
      child: dup2(pipe_write, STDOUT); dup2(pipe_write, STDERR);
             close both pipe fds; execl("./executed_program", ...); _exit(127)
      parent: close write end; read until EOF; waitpid(child);
              Client ← int type=1, int len, bytes output[len]

  remove received_source.c, executed_program, compile_error.txt
```

**Why `fork` + `exec` + `pipe`?** `system()` would run a shell and give you the exit status but not a clean way to capture output without redirection files. `fork` creates a child; `exec` replaces it with the compiled program; `pipe` carries the child’s `stdout`/`stderr` back to the parent. The parent reads the pipe and sends the bytes over the socket.

**Why `dup2` before `exec`?** The child’s `stdout` and `stderr` must refer to the pipe’s write end. `dup2(pipefd[1], STDOUT_FILENO)` closes the old stdout and duplicates the pipe fd onto descriptor 1. After that, `printf` in the executed program writes into the pipe.

**Why close the unused ends?** The parent must close the write end, or its `read` never sees EOF. The child must close the read end and the original write end after `dup2`; otherwise the pipe remains open in the child and the parent can wait forever for EOF.

**Why `_exit(127)` after a failed `execl`?** `execl` only returns on error. `_exit` avoids flushing inherited stdio buffers and gives a conventional “command not found” status. `perror` before `_exit` writes to stderr, which is the pipe, so the parent captures it.

**Compile errors.** `system` returns an encoded wait status. `status != 0` means the shell command failed, which includes a compile error. The checked-in code redirects stderr to `compile_error.txt`, reads it into a buffer, and sends it with `type=0`. It does not distinguish “gcc not found” from “syntax error”; both are reported as compiler errors.

**Cleanup.** Remove the source, executable, and error file after each request. If the server crashes, stale files remain. A per-request temporary directory (`mkdtemp`) is safer than fixed names, especially with concurrent clients.

## Q12. What can go wrong in the `fork`/`exec`/`pipe` output capture?

| Problem | Consequence | Fix |
|---|---|---|
| Parent waits for child before reading | Child fills the pipe and blocks; parent waits forever | Read until EOF, then `waitpid` |
| Parent does not close write end | `read` never sees EOF | Close `pipefd[1]` in the parent |
| Child does not close read end | The pipe stays open; leaked descriptor | Close `pipefd[0]` in the child |
| Fixed output buffer fills | Parent stops reading; child blocks; `waitpid` hangs | Drain and discard, or grow the buffer, or stream chunks to the client |
| Child inherits the client socket | The socket stays open after the parent closes; peer may not see EOF | Set `FD_CLOEXEC` on the client fd or close it in the child |
| `exec` fails | Child continues running parent code | Check `execl` return; `perror`; `_exit(127)` |
| No timeout | An infinite-loop program runs forever | `alarm`/`SIGALRM`, `setrlimit(RLIMIT_CPU)`, or a supervisor |
| No resource limits | Program forks, allocates, or writes without bound | `setrlimit` for CPU, memory, file size, processes; run unprivileged |
| Shell injection in `system` | A crafted filename becomes shell syntax | Use fixed filenames or `fork`/`exec` with an argument vector; never interpolate untrusted text into `system` |

**The fixed-buffer deadlock in the checked-in server.** `exec_output[BUF * 8]` is 32 KiB. The parent reads until `total_out` reaches `sizeof(exec_output) - 1`; if the child writes more, the parent stops reading and calls `waitpid`. The child is blocked writing to a full pipe (the pipe capacity is typically 64 KiB), so it never exits, and `waitpid` blocks. The server hangs. The fix is to keep reading and either grow the buffer or send/discard chunks. Also note the read loop calls `read` with size `sizeof - 1 - total_out`; when that reaches 0, `read(fd, ptr, 0)` returns 0, so the loop exits even if the child is still writing.

**Correct pattern.**

```c
close(pipefd[1]);
char buf[4096];
ssize_t n;
while ((n = read(pipefd[0], buf, sizeof buf)) > 0) {
    /* append, or send to client as a chunk */
}
close(pipefd[0]);
waitpid(pid, &status, 0);
```

**Even better:** send a length-prefixed result after collecting, or stream chunks with a type tag so the client knows when output ends. The lab’s `type, len, bytes` message is fine if `len` is bounded.

## Q13. What are the safety problems in Task 3, and how would you fix them?

**Answer.** Task 3 is a **remote code execution service by design**. It compiles and runs arbitrary C from the client. It must only be used on a trusted local machine, in a sandbox, with resource limits.

| Risk | Detail | Mitigation |
|---|---|---|
| Arbitrary code execution | The uploaded program runs with the server’s privileges | Run as an unprivileged user; container/namespace/seccomp; never expose to a network |
| Compile-time code execution | `gcc` plugins, `#include` of local files, huge templates, `#pragma` | Disable plugins, limit include paths, use a disposable sandbox |
| Fork bomb | `fork()` in a loop | `setrlimit(RLIMIT_NPROC)`, cgroup pids limit |
| CPU/memory exhaustion | Infinite loop or huge allocation | `RLIMIT_CPU`, `RLIMIT_AS`, wall-clock timeout |
| Disk fill | Program writes a huge file | `RLIMIT_FSIZE`, read-only filesystem except temp |
| Network access | Program connects out or listens | Network namespace with no interfaces |
| Fixed filenames | Two clients overwrite each other | `mkdtemp` per request; unique names |
| No output cap | Child output can exhaust memory/disk | Stream and cap; kill on limit |
| `system()` shell | Shell metacharacters if any user text reaches the command | Use `fork`/`exec` with fixed argv; never interpolate |
| Native-endian header | Not portable | `htonl`/`htobe64` |
| Unchecked `len` from server | Client `malloc(len + 1)` with a negative/huge `len` | Validate `0 <= len <= MAX`; check `malloc` |
| No cleanup on crash | Stale source/executable files | Temp dir; `atexit`/signal cleanup; remove after each request |

**A good exam answer:** “The lab version is acceptable only for a trusted local demonstration. A safe design runs each submission in a fresh unprivileged sandbox with CPU, memory, process, file-size, and wall-clock limits, a read-only root, no network, a per-request temp directory, and a strict output cap. Compilation and execution are separate time-limited steps.”

**Do not claim “the server is safe because it uses fork.”** Fork isolates the address space, not the filesystem, CPU, or network. The child still runs as the same user and can read/write the same files.

## Q14. Implement Task 4: pause, resume, warn on `SIGINT`, terminate on `SIGTERM`.

**Answer.** Use `volatile sig_atomic_t` flags set by the handlers; do the real work in the main loop. The checked-in [`signal_task4.c`](../lab-6/task4/signal_task4.c) uses `signal()` and prints inside handlers; the version below uses `sigaction()` and keeps handlers minimal.

```c
static volatile sig_atomic_t paused;
static volatile sig_atomic_t stopping;

static void on_signal(int sig)
{
    if (sig == SIGUSR1)      paused = 1;
    else if (sig == SIGUSR2) paused = 0;
    else if (sig == SIGTERM) stopping = 1;
    else if (sig == SIGINT) {
        static const char msg[] = "SIGINT: continuing\n";
        (void)write(STDERR_FILENO, msg, sizeof msg - 1);
    }
}

static int install(int sig, void (*fn)(int))
{
    struct sigaction sa;
    memset(&sa, 0, sizeof sa);
    sa.sa_handler = fn;
    sigemptyset(&sa.sa_mask);
    sa.sa_flags = 0;   /* no SA_RESTART: let blocking calls return EINTR */
    return sigaction(sig, &sa, NULL);
}

int main(void)
{
    install(SIGUSR1, on_signal);
    install(SIGUSR2, on_signal);
    install(SIGINT,  on_signal);
    install(SIGTERM, on_signal);

    printf("Program started\nPID: %ld\n", (long)getpid());
    fflush(stdout);

    while (!stopping) {
        printf("State: %s\n", paused ? "PAUSED" : "RUNNING");
        fflush(stdout);
        sleep(1);
    }
    printf("Terminating gracefully...\nProgram exited\n");
    return 0;
}
```

**Testing.**

```bash
./signal_control &          # or ./signal_task4 &
pid=$!
kill -USR1 "$pid"           # pause
kill -USR2 "$pid"           # resume
kill -INT  "$pid"           # warning, still running
kill -TERM "$pid"           # graceful exit
wait "$pid"
```

**Expected sequence:** `RUNNING`, then `PAUSED` after `SIGUSR1`, then `RUNNING` after `SIGUSR2`, a warning after `SIGINT` but the loop continues, then `Terminating gracefully...` and `Program exited` after `SIGTERM`.

**The checked-in handlers.** They call `printf` and `fflush` inside the handler, which are not async-signal-safe; they call `signal()` again inside the handler to reinstall, which is unnecessary on glibc and racy on implementations with SysV semantics. The flags are correctly `volatile sig_atomic_t`. For an exam, say “the flags are right; move the printing to the main loop and use `sigaction`.”

**What does “pause” mean here?** The program’s only activity is printing its state, so pausing means it keeps printing `State: PAUSED` and does no simulated work. If the program had a work loop, the loop would check `paused` and skip the work (or block in `sigsuspend`). Do not busy-spin while paused; that wastes CPU.

## Q15. What may a signal handler safely do? Why are `printf` and `malloc` unsafe?

**Answer.** A handler runs asynchronously, possibly in the middle of `printf`, `malloc`, or `read`. If it calls the same non-reentrant function, it can deadlock or corrupt state.

**Async-signal-safe operations include:** `write`, `read` (careful with shared buffers), `open`, `close`, `_exit`, `kill`, `signal`/`sigaction` (with care), `sigprocmask`, `alarm`, `sleep` (not strictly async-signal-safe in all standards), `waitpid` (with care), `sem_post` (POSIX semaphores are safe in handlers). The list is in `signal-safety(7)`.

**Not safe:** `printf`, `fprintf`, `malloc`, `free`, `exit`, `abort` (it may flush), `strerror`, `getpwnam`, `pthread_mutex_lock` (unless it is a specific async-safe type), most stdio.

**Correct pattern.**

```c
static volatile sig_atomic_t got_sig;

static void handler(int sig) { got_sig = 1; }  /* only a flag */

int main(void) {
    install(SIGTERM, handler);
    while (!got_sig) {
        /* normal work */
    }
    printf("cleaning up\n");   /* safe: main context */
}
```

**If you must log from a handler:** use `write(STDERR_FILENO, msg, sizeof msg - 1)` with a precomputed static string. `write` is async-signal-safe. Do not call `strlen` on a changing buffer, and do not use `printf`.

**`volatile sig_atomic_t`.** It guarantees that the main program and handler see the same object and that the read/write is atomic for the signal type. It does **not** make a large struct atomic, and it does not synchronize threads. For a counter shared by threads, use `_Atomic` or a mutex.

**`errno` in a handler.** A handler can change `errno`; save it at entry and restore it before returning if the interrupted code might inspect it.

**Reentrancy rule of thumb:** if the function uses a global buffer or a lock, assume it is unsafe unless the standard says otherwise.

## Q16. Compare `signal()` and `sigaction()`. What is `SA_RESTART`? What is `EINTR`?

**Answer.** `signal()` is the old, portable-but-unspecified interface. Its semantics vary: on some systems the handler is reset to `SIG_DFL` before the handler runs (SysV), so the handler must reinstall itself; on others it stays installed (BSD). Glibc's `signal` provides BSD semantics (handler stays installed, `SA_RESTART`), but relying on that is not portable. `sigaction()` is the modern interface: it lets you choose the handler, the signal mask during the handler, and flags such as `SA_RESTART`, `SA_NOCLDSTOP`, and `SA_SIGINFO`.

```c
struct sigaction sa;
memset(&sa, 0, sizeof sa);
sa.sa_handler = handler;
sigemptyset(&sa.sa_mask);
sa.sa_flags = 0;             /* or SA_RESTART */
sigaction(SIGUSR1, &sa, NULL);
```

**`SA_RESTART`.** If a blocked system call is interrupted by a signal whose handler has `SA_RESTART`, the kernel restarts the call automatically (for calls that support restart). Without it, the call returns `-1` with `errno == EINTR`. `read`, `write`, `accept`, `wait`, `waitpid`, `sem_wait`, `recv`, and `send` can all be interrupted.

**`EINTR`.** “Interrupted system call.” It is not a fatal error. Retry the operation, but be careful: for `read`/`write`, some bytes may already have been transferred; retry from the updated offset/count. For `accept`, retry. For `sem_wait`, retry. For `sleep`, it returns the remaining seconds.

```c
while ((n = read(fd, buf, len)) < 0 && errno == EINTR) { }
```

**Which to use in the exam?** `sigaction` with explicit flags. Say whether you want blocking calls restarted or interrupted. For a server that must react to `SIGTERM` promptly, `SA_RESTART` may delay the reaction; for a simple signal demo, either is fine if you handle `EINTR`.

**Handler mask.** `sa_mask` lists signals blocked **while the handler runs**. The signal being handled is blocked automatically (unless `SA_NODEFER`). Blocking related signals prevents a handler from interrupting itself.

**`SA_SIGINFO`.** Gives a `siginfo_t` with the sender PID, signal code, and fault address. Useful for debugging, not needed for Task 4.

## Q17. Which signals cannot be caught, blocked, or ignored? How do `SIGSTOP`/`SIGCONT` differ from `SIGUSR1`/`SIGUSR2`?

**Answer.** `SIGKILL` (9) and `SIGSTOP` (19 on Linux x86-64) cannot be caught, blocked, or ignored. They always act. `SIGTERM` (15) is the polite “please terminate” signal and can be caught for cleanup. `SIGINT` (2) is Ctrl+C and can be caught. `SIGQUIT` (3) is Ctrl+\; its default action is terminate with a core dump. `SIGTSTP` (20) is Ctrl+Z and can be caught; `SIGSTOP` is the uncatchable stop.

| Signal | Default | Catchable? | Typical use |
|---|---|---|---|
| `SIGINT` | Terminate | Yes | Ctrl+C; ask the program to stop |
| `SIGTERM` | Terminate | Yes | Graceful shutdown |
| `SIGKILL` | Terminate | **No** | Forced kill; last resort |
| `SIGSTOP` | Stop | **No** | Forced pause |
| `SIGCONT` | Continue | Yes | Resume a stopped process |
| `SIGUSR1` | Terminate | Yes | User-defined; Task 4 pause |
| `SIGUSR2` | Terminate | Yes | User-defined; Task 4 resume |
| `SIGCHLD` | Ignore | Yes | Child state change |
| `SIGPIPE` | Terminate | Yes | Write to closed pipe/socket |
| `SIGALRM` | Terminate | Yes | Timer |

**`SIGSTOP` vs `SIGUSR1`.** `SIGSTOP` freezes the process in the kernel; it executes no instructions until `SIGCONT`. `SIGUSR1` is delivered to the process, the handler runs, and the process continues (possibly with a flag set). The Task 4 “pause” is cooperative: the loop keeps running and prints `PAUSED`; it does not freeze the process. The shell's `kill -STOP`/`kill -CONT` is an OS-level freeze/resume.

**Exam trap:** “Catch `SIGKILL` to clean up” is impossible. Design cleanup around `SIGTERM`/`SIGINT`, and accept that `SIGKILL` leaves no chance to run code. For shared memory and lock files, a later run must clean up stale state (`ipcs`, `/tmp/fork*.lock`).

**Signal numbers.** The numbers above are Linux x86-64 conventions. Use the macros (`SIGKILL`, `SIGSTOP`, ...) in code; do not hard-code 9 or 19 in portable answers.

## Q18. Diagnose `bind`, `listen`, `accept`, and `connect` failures.

| Symptom / `errno` | Meaning | Fix |
|---|---|---|
| `bind: Address already in use` (`EADDRINUSE`) | Another process is listening on the port, or a socket is in `TIME_WAIT` | Find it with `ss -ltnp`/`lsof -i :8080`; kill it or use another port; set `SO_REUSEADDR` before `bind` |
| `bind: Permission denied` (`EACCES`) | Port < 1024 and not root, or a restricted port range | Use port ≥ 1024 or grant `CAP_NET_BIND_SERVICE` |
| `bind: Cannot assign requested address` (`EADDRNOTAVAIL`) | The IP is not local | Use `INADDR_ANY` or a real local address |
| `listen: Invalid argument` | Bad backlog or socket not bound | Bind first; use a positive backlog |
| `accept: Invalid argument` | `addr_len` not initialized, or the socket is not listening | Set `socklen_t len = sizeof addr`; call `listen` first |
| `accept: Too many open files` (`EMFILE`) | Descriptor leak | Close clients; raise `RLIMIT_NOFILE`; see `lsof -p` |
| `connect: Connection refused` (`ECONNREFUSED`) | No process listening on that IP/port, or a firewall rejects | Start the server; check the port; check `ss -ltnp` |
| `connect: Connection timed out` (`ETIMEDOUT`) | Packets dropped or wrong host | Check IP, route, firewall |
| `connect: Network is unreachable` (`ENETUNREACH`) | No route | Check `ip route`; use localhost for the lab |
| `connect: No route to host` (`EHOSTUNREACH`) | ARP/routing failure | Check the network |
| Server accepts but client sees nothing | Server crashed, or `accept` not reached, or protocol expects more bytes | `strace` both sides; check logs; check framing |
| `send: Broken pipe` (`EPIPE`) / `SIGPIPE` | Peer closed the read side | Handle `EPIPE`; `MSG_NOSIGNAL`; ignore `SIGPIPE` |
| `recv` returns 0 | Peer performed an orderly close | Stop; this is EOF, not an error |

**`TIME_WAIT`.** The side that closes first waits in `TIME_WAIT` (typically 2×MSL) to absorb delayed segments. The port is not immediately reusable for a listener without `SO_REUSEADDR`. This is normal TCP behavior, not a leak you must “fix” by killing processes.

**Testing on one machine.** The server binds `INADDR_ANY` or `127.0.0.1`; the client connects to `127.0.0.1`. If the client uses the machine's LAN IP but the server binds only `127.0.0.1`, `connect` is refused. If a container is involved, `localhost` inside the container is not the host; publish the port or use the container IP.

**Port 8080.** It is a common alternate HTTP port. Check for an existing service before assuming your server is the one answering. A stray `python3 -m http.server 8080` will accept your client and reply with HTTP, producing confusing parse errors.

**Command cheat sheet.**

```bash
ss -ltnp 'sport = :8080'
lsof -i :8080
fuser -n tcp 8080
nc -vz 127.0.0.1 8080
printf 'CM_TO_M 250\nEXIT\n' | nc 127.0.0.1 8080
```

## Q19. How do you debug a TCP program that hangs or returns garbage?

**Answer.** Work from the outside in.

1. **Is the server listening?** `ss -ltnp`, `lsof -i :8080`, `nc -vz 127.0.0.1 8080`.
2. **Is the client connecting?** `ss -tnp`, server log, `strace -f -e trace=network ./client`.
3. **What bytes are on the wire?** `strace -f -e trace=read,write,recvfrom,sendto -s 200 ./server` and the same for the client. Or `tcpdump -i lo -nn -X port 8080` (root).
4. **Where is it blocked?** `gdb -p PID`, `thread apply all bt`; `cat /proc/PID/wchan`; `strace -p PID`.
5. **Is the protocol in sync?** Compare the sizes and order of sends/receives. A missing status after an error path leaves the client waiting for bytes that will never come.
6. **Is a pipe/fd still open?** `lsof -p PID`; check for a write end that should have been closed.
7. **Is the process dead?** `ps -o stat`, `dmesg` for a crash, exit status via `waitpid`.
8. **Is it a partial read?** Add logging of `n` for every `recv`; do not assume one call equals one message.
9. **Is it a signal?** `strace -e trace=signal`; `SIGPIPE` kills the server when a client disconnects.
10. **Reproduce with a script.** A deterministic `printf ... | nc` or a small Python client is easier than typing into an interactive menu.

**Common garbage causes.** Missing NUL terminator; sending `sizeof buf` instead of `n`; parsing a fixed struct with the wrong endianness; leftover bytes from the previous message; client and server disagree on whether a newline is included; `%s` on binary data; `recv` into a buffer that is not cleared and then printing it as a string.

**Common hang causes.** Server waits for a newline the client never sends; client waits for a status the server never sends; parent waits before draining a pipe; listener not accepting because it is serving another client; firewall drops; `accept` without `listen`; connecting to the wrong port.

**A useful minimal test.**

```bash
# Terminal 1
strace -f -s 200 -e trace=network,read,write ./tcp_unit_server

# Terminal 2
printf 'CM_TO_M 250\nC_TO_F -40\nEXIT\n' | nc 127.0.0.1 8080
```

If `nc` works but the C client does not, compare the exact bytes: the C client may not send a newline, may send the length in the wrong byte order, or may close before reading the reply.

## Q20. What test cases should you run for Lab 6?

| Task | Tests |
|---|---|
| Task 1 | Every conversion; negative/zero/large values; invalid operation; missing value; trailing junk; multiple requests on one connection; `EXIT` then a new client; two requests sent in one `send`; a request split across two `send`s; client disconnect mid-request |
| Task 2 | Upload/download text, binary, empty, exactly buffer-size, larger than buffer; missing file; overwrite; path with `/`; huge filename length; zero filename length; disconnect during upload/download; multiple operations on one connection; second client while first is idle |
| Task 3 | Valid program; syntax error; warning-only program; program with no output; program with lots of output (>32 KiB); infinite loop (timeout); program that reads stdin; `execl` failure; two clients in a row; cleanup files removed |
| Task 4 | `SIGUSR1`, `SIGUSR2`, `SIGINT`, `SIGTERM` in that order; signal before the loop starts; repeated `SIGUSR1`; `SIGTERM` while paused; `SIGKILL` (no cleanup); `Ctrl+C` in the terminal |

**Concrete commands.**

```bash
# Task 1
printf 'CM_TO_M 250\nM_TO_KM 1500\nC_TO_F -40\nKG_TO_G 2.5\nBAD 1\nEXIT\n' | nc 127.0.0.1 8080

# Task 2
head -c 100000 /dev/urandom > big.bin
./client_task2 127.0.0.1    # upload big.bin, then download it
cmp big.bin downloaded_big.bin

# Task 3
./client_task3 127.0.0.1    # send hello.c, then a file with a syntax error
# Task 4
./signal_task4 & pid=$!
kill -USR1 $pid; sleep 2; kill -USR2 $pid; sleep 2
kill -INT $pid; sleep 1; kill -TERM $pid; wait $pid
```

**Why one successful run is not proof.** TCP segmentation, scheduling, and signal timing vary. A protocol that assumes one read per message can pass a hundred interactive tests and fail when two requests arrive together. Test the boundaries: empty, exact-size, one-byte-over, split, coalesced, and disconnected.

**Exit codes.** A server killed by `SIGPIPE` exits with signal 13, not a normal status. Check `WIFSIGNALED`/`WTERMSIG` in the parent. A client that gets `ECONNREFUSED` should print a clear message and return nonzero, not hang.

## Q21. Rapid fire.

| Question | Answer |
|---|---|
| Order of server calls? | `socket`, `setsockopt`, `bind`, `listen`, `accept`. |
| Order of client calls? | `socket`, `connect`. |
| What does `accept` return? | A new connected socket descriptor, or `-1`. |
| Does `accept` remove the listening socket? | No; it stays open for more connections. |
| What is the listen backlog? | A hint for the queue of pending connections; not a hard maximum guarantee. |
| What is `INADDR_ANY`? | Bind to all local IPv4 addresses. |
| `htons` applies to? | A 16-bit value such as a port. |
| `htonl` applies to? | A 32-bit value such as a command or length. |
| `htobe64` applies to? | A 64-bit value such as a file size. |
| Does TCP preserve message boundaries? | No; it preserves byte order. |
| What does `recv` return 0 mean? | Orderly peer close (EOF). |
| What does `send` return 0 mean? | For a nonzero request, treat as an error. |
| What is a short write? | Fewer bytes accepted than requested; loop. |
| What is `SIGPIPE`? | Signal raised on write to a closed pipe/socket; default terminates. |
| How to suppress `SIGPIPE` per call? | `MSG_NOSIGNAL`. |
| What is `EINTR`? | A signal interrupted a blocking call; retry. |
| `SA_RESTART`? | Automatically restart certain interrupted calls. |
| `SIGKILL` catchable? | No. |
| `SIGSTOP` catchable? | No. |
| `SIGTERM` catchable? | Yes; graceful shutdown. |
| `SIGINT` from? | Ctrl+C. |
| `SIGQUIT` from? | Ctrl+\; core dump by default. |
| `SIGTSTP` from? | Ctrl+Z; catchable stop. |
| `SIGCONT`? | Continue a stopped process. |
| `volatile sig_atomic_t` enough for a flag? | Yes, for one flag shared with a handler. |
| Is `printf` async-signal-safe? | No. |
| Is `write` async-signal-safe? | Yes. |
| How to capture child stdout? | `pipe`, `fork`, `dup2`, `exec`; parent reads. |
| Why close pipe write end in parent? | Otherwise `read` never sees EOF. |
| Why `_exit` after failed `exec`? | Avoid flushing parent stdio buffers. |
| Why `waitpid` after draining? | Avoid child blocking on a full pipe while parent waits. |
| What is `SO_REUSEADDR` for? | Rebind a port in `TIME_WAIT`; not two live listeners. |
| How to see listeners? | `ss -ltnp`, `lsof -i :8080`. |
| Why is Task 3 dangerous? | It runs arbitrary uploaded code. |
| How to make file transfer binary-safe? | Length-prefixed bytes and `read`/`write` with counts, not `%s`. |
| Why length-prefix a filename? | The name can contain spaces and the stream has no message boundaries. |
| What if the server sends no status on an error? | The client blocks; always send a status or close. |
| One correct run proves correctness? | No. |

## Last-minute checklist

- [ ] Can I write the server and client skeletons without looking?
- [ ] Can I explain why one `read` is not one request, and write a line reader?
- [ ] Can I write `send_all`/`recv_all` with `EINTR` and peer-close handling?
- [ ] Can I design the Task 2 header and state machine, including error paths?
- [ ] Can I trace Task 3’s `pipe`/`fork`/`dup2`/`exec` and the close order?
- [ ] Can I explain why the parent must drain before `waitpid`?
- [ ] Can I write Task 4 with `sigaction` and flags?
- [ ] Can I list async-signal-safe functions and the unsafe ones?
- [ ] Can I explain `SIGKILL`/`SIGSTOP` versus `SIGTERM`/`SIGUSR1`?
- [ ] Can I diagnose `EADDRINUSE`, `ECONNREFUSED`, `EPIPE`, and a hang?
- [ ] Can I name the tests that expose framing and partial-I/O bugs?
