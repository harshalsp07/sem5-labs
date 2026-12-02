# Commands and debugging

**Use this when the code compiles but does not do what you expect.** The fastest path is usually: reproduce with a small input, find where it blocks or crashes, inspect the state, then fix the first wrong assumption. Do not add prints randomly before you know which process, fd, or lock is involved.

## 1. Build with useful warnings

```bash
gcc -std=gnu11 -Wall -Wextra -Wpedantic -O2 -g program.c -o program
gcc -std=gnu11 -Wall -Wextra -O0 -g program.c -o program      # easier debugging
gcc -std=gnu11 -Wall -Wextra -pthread program.c -o program    # threads/semaphores
```

- `-g` keeps symbols for `gdb`; use it even with `-O2`.
- `-O0` makes stepping and variable inspection predictable; `-O2` can expose optimizer/timing bugs.
- `-pthread` is required for `pthread_*` and POSIX semaphores; it also defines `_REENTRANT`.
- `-D_GNU_SOURCE` or `#define _GNU_SOURCE` for `strcasestr`, `htobe64`, `pipe2`, `accept4`.
- `-lm` if you use `math.h` functions such as `isfinite` (on some systems it is a macro, but link `-lm` to be safe).
- `-Werror` only if you want warnings to stop the build; not for exploration.

**Sanitizers (use separately):**

```bash
gcc -fsanitize=address,undefined -fno-omit-frame-pointer -g program.c -o program_asan
gcc -fsanitize=thread -fno-omit-frame-pointer -g program.c -o program_tsan -pthread
```

- ASan finds out-of-bounds, use-after-free, double-free, leaks (LSan is included on Linux).
- UBSan finds signed overflow, misaligned access, invalid shifts, etc.
- TSan finds **thread** data races. It does **not** see races between processes sharing `mmap`; do not use it to “prove” Lab 9's process program is race-free.
- Do not combine `-fsanitize=thread` with `address`/`undefined`; they are incompatible.
- Sanitizers change timing and memory layout; a race may disappear. Use them as one tool, not proof.

## 2. Run, time, and stop programs

```bash
timeout 5s ./program                 # kill after 5 s; exit 124 on timeout
timeout -s KILL 5s ./program         # SIGKILL instead of SIGTERM
./program & pid=$!                   # background
kill -TERM "$pid"                    # graceful
kill -KILL "$pid"                    # force
wait "$pid"; echo "status=$?"        # 143 = SIGTERM, 137 = SIGKILL
```

`timeout` is the first tool for a suspected hang. A program that ignores `SIGTERM` needs `-s KILL`; a program that catches `SIGTERM` for cleanup should get a short grace period.

**Shell job control:** `jobs -l`, `fg %1`, `bg %1`, `disown`. `Ctrl+C` sends `SIGINT` to the foreground process group; `Ctrl+Z` sends `SIGTSTP` (stop); `bg` resumes in the background; `fg` resumes in the foreground.

**Time:**

```bash
time ./program
/usr/bin/time -v ./program           # max RSS, page faults, context switches
```

`real` is wall clock; `user` and `sys` are CPU time. A long `real` with small `user` means sleeping/blocking (I/O, lock, `usleep`), not computation. For Lab 10's long critical section, `real` is large while `user` is small because the holder sleeps inside the lock and the waiter blocks in the kernel.

**Resource limits:**

```bash
ulimit -a
ulimit -n 4096                       # open files (soft limit)
ulimit -u 2048                       # processes/threads
ulimit -c unlimited                  # core dumps
```

`ulimit` changes the current shell and its children. `EMFILE` (“too many open files”) is usually a descriptor leak; `EAGAIN` on `fork` can be `RLIMIT_NPROC`.

## 3. Process inspection

```bash
ps -ef
ps -o pid,ppid,stat,wchan:32,cmd -p PID
ps -eLf                              # threads (LWP)
pstree -p PID
pgrep -af program                    # PID + full command line
top -H -p PID                        # per-thread CPU
```

**States:** `R` running/runnable, `S` interruptible sleep, `D` uninterruptible sleep (usually I/O), `T` stopped, `Z` zombie, `I` idle kernel thread.

**`/proc/PID`:**

```bash
cat /proc/PID/status                 # State, Threads, SigCgt/SigIgn, VmRSS
cat /proc/PID/wchan                  # kernel wait channel (what it is blocked on)
cat /proc/PID/stack                  # kernel stack (root)
ls -l /proc/PID/fd                   # open fds and their targets
cat /proc/PID/maps                   # address space / shared mappings
cat /proc/PID/limits                 # resource limits
cat /proc/PID/cmdline | tr '\0' ' '  # command line
```

`wchan` is a strong clue: `futex_wait` means a lock/condvar/semaphore; `pipe_read`/`pipe_write` means a pipe; `do_wait` means `waitpid`; `accept`/`recvmsg` means a socket; `flock_lock_inode` means `flock`.

**Zombies:**

```bash
ps -o pid,ppid,stat,cmd -C program
ps -ef | awk '$3 == 1 && $8 == "<defunct>"'
```

A zombie has `Z` and no memory; it waits for the parent to `waitpid`. You cannot kill a zombie; you must reap it (or fix the parent).

**Orphans:** reparented to PID 1 (or a subreaper); check `PPID` in `ps`.

## 4. `gdb`

```bash
gdb ./program
gdb --args ./program arg1 arg2
gdb -p PID                          # attach to a running process (ptrace permission)
```

Common commands:

```text
run
bt                     backtrace of the current thread
bt full                locals in each frame
info threads
thread apply all bt    all threads (deadlock diagnosis)
frame N
print expr
p *ptr
x/16xb address         examine memory
info registers
info proc mappings
info locals
next / step / finish / continue
break file.c:42
watch variable         stop when it changes
catch syscall write
set follow-fork-mode child
set detach-on-fork off
```

For a **hang**, attach and run `thread apply all bt` (threads) or `bt` (processes). Look for `pthread_mutex_lock`, `sem_wait`, `flock`, `read`, `waitpid`, `accept`. For a **segfault**, run under gdb, reproduce, then `bt` and `frame`; `p` the pointers. With `-O2`, variables may be “optimized out”; use `-O0` for a clean trace.

For **forking programs**, gdb follows the parent by default. `set follow-fork-mode child` follows the child; `set detach-on-fork off` keeps both under gdb (then `info inferiors`). This is useful for Lab 5/9/11.

**Core dumps:**

```bash
ulimit -c unlimited
cat /proc/sys/kernel/core_pattern
gdb ./program core
bt
```

On systemd systems, `coredumpctl list` and `coredumpctl gdb PID` may be easier. A core shows the state at the crash, not the sequence that led to it.

## 5. `strace`, `ltrace`, `perf`

**`strace`** shows system calls and signals. It is the best tool for “which file/socket/fd is it blocked on?”

```bash
strace ./program
strace -f ./program                  # follow forks/threads
strace -f -s 200 -tt -T ./program    # timestamps, duration, longer strings
strace -f -e trace=network ./program
strace -f -e trace=%file,%desc ./program
strace -f -e trace=read,write,openat,close ./program
strace -p PID                        # attach
strace -f -o /tmp/trace.txt ./program
```

Useful trace classes: `%process` (`fork`, `clone`, `execve`, `wait4`), `%file` (`openat`, `stat`, `unlink`), `%desc` (`read`, `write`, `close`, `dup2`), `%network` (`socket`, `bind`, `listen`, `accept`, `connect`, `sendto`, `recvfrom`), `%signal`, `%ipc` (`shmget`, `semop`, `msgget`), `%memory` (`mmap`, `munmap`, `brk`).

**Read the return values.** `read(3, ..., 4096) = 17` is a short read; `= 0` is EOF; `= -1 EAGAIN` is nonblocking; `= -1 EINTR` was interrupted. `write(1, ..., 5) = 2` is a short write. `openat(...) = -1 EACCES` is a permission problem. `connect(...) = -1 ECONNREFUSED` means no listener.

**`ltrace`** shows library calls (`malloc`, `strlen`, `printf`); it may not be installed and can be noisy. Use it to see whether a function is called, not for kernel state.

**`perf`**:

```bash
perf stat ./program
perf record -g ./program && perf report
```

`perf stat` gives cycles, instructions, cache misses, context switches. `perf record` needs permissions (`perf_event_paranoid`). Great for “why is it slow?”; not needed for most lab bugs.

## 6. Memory and leak tools

```bash
valgrind --leak-check=full --show-leak-kinds=all --track-origins=yes ./program
valgrind --tool=helgrind ./program          # thread races (slow)
valgrind --tool=drd ./program               # another race detector
```

ASan example:

```bash
gcc -fsanitize=address,undefined -fno-omit-frame-pointer -g program.c -o program_asan
ASAN_OPTIONS=detect_leaks=1:halt_on_error=1 ./program_asan
```

Typical ASan messages: `heap-buffer-overflow`, `stack-buffer-overflow`, `use-after-free`, `double-free`, `SEGV on unknown address`, `memory leak`. The first line points to the faulting access; the second stack is where the memory was allocated/freed.

**Limits:** ASan/Valgrind do not prove correctness of concurrency; they change timing. Helgrind/TSan see threads, not cross-process shared `mmap`. For process races, use repeated runs, `taskset`, an overlap counter, and reasoning.

## 7. File I/O debugging

```bash
strace -e trace=openat,read,write,close,lseek,fstat ./program
ls -l /proc/PID/fd
cat /proc/PID/fdinfo/3               # offset, flags for fd 3
lsof -p PID
```

**Inspect bytes:**

```bash
file f
stat f
wc -c f
xxd f | head
od -An -tx1 -c f | head
hexdump -C f | head
cmp a b; echo $?                     # 0 = identical
diff -u a b
tail -c 20 f | xxd
```

**Buffering issues.** If output is missing when redirected but appears on a terminal, stdout is block-buffered. Add `fflush(stdout)` or `setvbuf(stdout, NULL, _IONBF, 0)`. If a child calls `_exit`, stdio buffers are not flushed; use `exit` or explicit `fflush`.

**Same file / truncation.** `stat` both paths and compare `st_dev`/`st_ino`; `ls -li` shows the inode. `O_TRUNC` on the destination before reading the source destroys the data if they are the same inode. The tested `mycp` opens without `O_TRUNC`, compares `fstat`, then truncates.

**Descriptor leaks.** `ls /proc/PID/fd | wc -l` before and after a loop; `lsof -p PID`. A server that accepts clients but never closes them grows without bound. `EMFILE` is the symptom.

**`read`/`write` counts.** `strace -e read,write` shows the actual sizes. A `read` of 17 bytes when you expected 4096 is normal; do not assume a full buffer. A `write` of 2 when you asked for 10 is a short write; loop.

## 8. Pipes, shared memory, semaphores

**Pipes:**

```bash
ls -l /proc/PID/fd | grep pipe
cat /proc/PID/fdinfo/FD              # flags, pipe size?
strace -f -e trace=pipe,pipe2,read,write,close,wait4 ./program
cat /proc/sys/fs/pipe-max-size
```

A pipe fd appears as `pipe:[inode]`. If a reader hangs, check whether **all** write ends are closed: `ls -l /proc/*/fd 2>/dev/null | grep pipe:`. In a shell, `exec 3> >(cat)` and `exec 3>&-` can demonstrate.

**System V IPC:**

```bash
ipcs -m          # shared memory segments
ipcs -s          # semaphores
ipcs -q          # message queues
ipcs -a
ipcrm -m SHMID
ipcrm -s SEMID
ipcrm -q MSGID
```

`ipcs` shows owner, permissions, size, attached processes (`nattch`), and status. A segment left after a crash is not automatically removed; use `IPC_RMID` in the program or `ipcrm` manually. `ipcs` is not for POSIX `shm_open` objects.

**POSIX shared memory/semaphores:**

```bash
ls -l /dev/shm
ls -l /dev/shm/sem.NAME
rm /dev/shm/NAME /dev/shm/sem.NAME   # only when no process uses them
```

`shm_open("/name", ...)` creates `/dev/shm/name`; `sem_open("/name", ...)` creates `/dev/shm/sem.name`. `shm_unlink`/`sem_unlink` remove the name; existing mappings/handles keep working until closed. A crash can leave names behind; clean them when idle.

**Semaphore values:**

```bash
strace -f -e trace=semget,semop,semctl ./sysv_program
strace -f -e trace=futex ./posix_program
```

`sem_wait` on a process-shared POSIX semaphore uses a futex; `strace` shows `futex(...FUTEX_WAIT...)`. A hung waiter with value 0 is normal if no one posts; a value >0 with a waiter suggests a lost wakeup or wrong semaphore.

**Pipe capacity.** Linux default is 64 KiB, but it can be smaller/larger. A writer blocks when the pipe is full; a parent that calls `waitpid` before draining a child's stdout can deadlock if the child writes more than the capacity. The fix is to read until EOF, then `waitpid`. This is Lab 6 Task 3's fixed-buffer bug.

## 9. Sockets

```bash
ss -ltnp                            # TCP listeners with PID/program
ss -tnp                             # established TCP
ss -lxnp                            # Unix domain sockets
ss -s                               # summary
lsof -i :8080
fuser -n tcp 8080
nc -vz 127.0.0.1 8080               # connect test
```

**Manual client:**

```bash
printf 'CM_TO_M 250\nEXIT\n' | nc 127.0.0.1 8080
nc 127.0.0.1 8080                   # interactive; Ctrl+D for EOF
```

**Packet capture:**

```bash
sudo tcpdump -i lo -nn -X 'tcp port 8080'
sudo tcpdump -i any -nn -A 'tcp port 8080'
```

`-X` shows hex/ASCII; `-A` shows ASCII. Captures are useful for “the client sent a newline?” and “the server replied at all?”

**Common errors:**

| Error | Meaning | Check |
|---|---|---|
| `EADDRINUSE` | Port already bound, or `TIME_WAIT` | `ss -ltnp`, `lsof -i :PORT`; `SO_REUSEADDR` |
| `EACCES` on bind | Port < 1024 without privilege | Use ≥ 1024 or capability |
| `EADDRNOTAVAIL` | IP not local | `ip addr`; use `INADDR_ANY`/127.0.0.1 |
| `ECONNREFUSED` | No listener at that IP/port | Start server, check port/IP |
| `ETIMEDOUT` | Packets dropped/wrong host | `ip route`, firewall |
| `ENETUNREACH`/`EHOSTUNREACH` | No route/host | `ip route`, ping |
| `EPIPE`/`SIGPIPE` | Peer closed | Handle `EPIPE`, `MSG_NOSIGNAL`, ignore `SIGPIPE` |
| `recv` 0 | Peer closed | Normal EOF; stop reading |
| Hang | Protocol mismatch, no newline, server not accepting | `strace` both sides, `ss` |

**Port checks:**

```bash
ss -ltnp 'sport = :8080'
lsof -iTCP:8080 -sTCP:LISTEN
```

`ss` may need root to show other users' processes. If `ss` shows the listener but the client cannot connect, check the bind address: `127.0.0.1` is not reachable from another machine; a container's `localhost` is not the host.

## 10. Signals

```bash
kill -l                              # list signal names/numbers
kill -TERM PID
kill -USR1 PID
kill -9 PID
pkill -f './server'
```

**Inspect signal dispositions:**

```bash
grep -E 'Sig(Q|Pnd|Blk|Ign|Cgt)' /proc/PID/status
```

`SigCgt` is a bitmask of caught signals; `SigIgn` ignored; `SigBlk` blocked. A signal that is caught but not handled as expected may be blocked or have the wrong handler.

**Send from a program:** `kill(pid, SIGUSR1)`, `raise(SIGTERM)` (self), `pthread_kill(thread, sig)` (specific thread). `kill(0, sig)` signals the whole process group; avoid it in a watchdog unless intended.

**Handler rules:** only async-signal-safe functions; set `volatile sig_atomic_t` flags; use `sigaction`; decide on `SA_RESTART`; handle `EINTR`. `SIGKILL` and `SIGSTOP` cannot be caught/blocked/ignored.

**Stop/continue:** `kill -STOP PID` freezes the process (uncatchable); `kill -CONT PID` resumes. This is different from a cooperative `SIGUSR1` pause that only sets a flag.

**Core dumps:** `ulimit -c unlimited`, then `gdb ./program core`; or `coredumpctl`.

## 11. Synchronization and scheduling

```bash
taskset -c 0 ./race_condition           # pin to one CPU; more contention
for i in $(seq 1 50); do ./program; done | sort | uniq -c
timeout 5 ./version_c; echo $?          # 124 = timeout/hang
```

**Threads/processes:**

```bash
ps -eLf                                 # threads with LWP
top -H -p PID
gdb -p PID -ex 'thread apply all bt' -ex detach -ex quit
```

**Futex/locks:**

```bash
strace -f -e trace=futex,clone,wait4 ./program
cat /proc/PID/wchan
```

`futex(FUTEX_WAIT_PRIVATE, ...)` is a thread mutex/condvar; `FUTEX_WAIT` (shared) is process-shared. A waiter blocked forever means the holder did not unlock, died, or the lock is not actually shared.

**File locks:**

```bash
lslocks
cat /proc/locks
flock -n /tmp/fork0.lock -c 'echo acquired'   # fails if held
fuser -v /tmp/fork0.lock
```

`/proc/locks` shows `FLOCK`/`POSIX`, `ADVISORY`, read/write, PID, and device:inode. A `->` line is a blocked waiter. `lslocks` is friendlier. If a lock is held by a PID you do not recognize, `ps -p PID -o pid,cmd`.

**Priority inversion:** a low-priority holder blocks a high-priority waiter; a medium-priority process runs. `chrt`/`nice` can reproduce; the fix is priority inheritance/ceiling. The lab only discusses it.

**Race testing:** repeat many times, pin to one CPU, vary `ITERATIONS`, compile `-O0`/`-O2`, add an overlap counter. TSan/Helgrind for threads only; not process-shared `mmap`.

## 12. Filesystem and inodes

```bash
ls -li
ls -lai
stat file
stat -c '%i %h %s %F %a %U %G' file
readlink link
readlink -f link
namei -l /path/to/file
findmnt -T .
df -hT .
df -i .
du -sh .
find . -xdev -inum 573502
lsof +L1
```

- `ls -li` shows inode + long listing; `-a` includes dotfiles.
- `stat -c` is script-friendly: `%i` inode, `%h` links, `%s` size, `%F` type, `%a` octal mode, `%U`/`%G` owner/group, `%d` device.
- `readlink` prints the raw target; `readlink -f` canonicalizes and follows all links.
- `namei -l` walks each path component and shows permissions; the fastest way to debug `EACCES`.
- `findmnt -T path` shows the mount and source for a path; `df -T` shows the filesystem type.
- `find -xdev -inum N` finds all names for an inode on one filesystem.
- `lsof +L1` shows deleted-but-open files (link count < 1).
- `df -i` checks inode exhaustion; `df -h` checks block exhaustion. “No space” with free blocks often means inodes.
- `du -sh` sums allocated blocks; `du --apparent-size` uses `st_size`.
- `debugfs -R 'stat <inode>' /dev/sdXN` (root, unmounted or read-only) shows raw inode fields; useful for filesystem theory, not needed for the lab.

**Permissions:**

```bash
id
umask
ls -ld dir
getfacl file
chmod 4755 prog
chmod 1777 shared
```

`namei -l` is better than guessing which component denies access. Directory `x` is needed to traverse; `r` to list; `w` to create/remove. The sticky bit restricts deletion in shared directories.

**Hard links and moves:**

```bash
ln f g
ln -s f s
ls -li f g s
rm f
ls -l s
```

`mymv` uses `link` + `unlink`; `rename` is atomic within one filesystem. `EXDEV` means different mount/superblock; `findmnt -T` proves it. `EPERM` for a directory is expected. `EEXIST` means the destination exists; `mymv` refuses instead of replacing.

## 13. `errno` quick reference

| `errno` | Usual cause | First check |
|---|---|---|
| `EACCES` | Permission denied | `namei -l`, `id`, `ls -ld` |
| `EAGAIN`/`EWOULDBLOCK` | Nonblocking would block; resource temporarily unavailable | Retry with `poll`; check limits |
| `EBADF` | Bad fd (closed, wrong end, wrong type) | `/proc/PID/fd`, `strace` |
| `ECHILD` | No child to wait for | Already reaped? wrong PID? |
| `EEXIST` | Path exists (`O_EXCL`, `link`) | `ls -l`, remove destination |
| `EFAULT` | Bad user pointer | Null/dangling buffer |
| `EINTR` | Signal interrupted syscall | Retry loop |
| `EINVAL` | Invalid argument | Uninitialized `socklen_t`, bad flag, `readlink` non-link, `sem_init` pshared |
| `EIO` | I/O error | `dmesg`, device, filesystem |
| `EISDIR` | Is a directory | Open for write? use a file |
| `EMFILE` | Per-process fd limit | `lsof -p`, `ulimit -n` |
| `ENFILE` | System-wide fd limit | `fs.file-max`, other processes |
| `ENOENT` | No such file/name | Path, dangling symlink, cwd |
| `ENOMEM` | Out of memory | `free`, `ulimit`, leak |
| `ENOSPC` | No space | `df -h`, `df -i`, deleted-open files |
| `ENOTDIR` | Path component not a directory | `namei -l` |
| `ENOTTY` | Not a terminal / inappropriate ioctl | `isatty`, redirection |
| `EPERM` | Operation not permitted | Capability, chown, link to dir |
| `EPIPE` | Broken pipe/socket | Peer closed; `SIGPIPE` |
| `ERANGE` | Result out of range | Buffer size, numeric conversion |
| `ESRCH` | No such process | PID exited/reaped |
| `ETIMEDOUT` | Timed out | Network/firewall, retry |
| `EXDEV` | Cross-device link/rename | `findmnt -T`, use copy+unlink |
| `EADDRINUSE` | Address/port in use | `ss -ltnp`, `lsof -i` |
| `EADDRNOTAVAIL` | Address not local | `ip addr`, bind address |
| `ECONNREFUSED` | No listener | Start server, port/IP |
| `ECONNRESET` | Peer reset | Peer crash/protocol, `strace` |
| `EHOSTUNREACH`/`ENETUNREACH` | No route | `ip route`, network |
| `ELOOP` | Too many symlink resolutions | `readlink`, cycle |
| `ENAMETOOLONG` | Path/name too long | Component > `NAME_MAX`, path > `PATH_MAX` |
| `EMLINK` | Too many hard links | Filesystem limit |
| `EOPNOTSUPP` | Operation not supported | Filesystem/socket type |
| `EOWNERDEAD` | Robust mutex owner died | Repair state; `pthread_mutex_consistent` |

`perror("name")` prints `name: strerror(errno)`. Save `errno` before calling functions that may overwrite it; do not inspect it after a successful call.

## 14. Symptom → first command

| Symptom | First command | What to look for |
|---|---|---|
| Segfault | `gdb ./prog`, `run`, `bt`; or ASan | Faulting line, null/dangling pointer |
| Hang | `timeout 5 ./prog`; attach `gdb -p`; `bt` | `read`, `waitpid`, `futex`, `accept`, `flock` |
| No output | `strace -e write ./prog`; check `fflush` | Buffered stdout, `_exit`, wrong fd |
| Permission denied | `namei -l path`; `id`; `ls -ld` | Which component lacks `x`/`w`/`r` |
| Address already in use | `ss -ltnp`; `lsof -i :PORT` | Old server, `TIME_WAIT` |
| Connection refused | `ss -ltnp`; `nc -vz` | Server not running/wrong port/IP |
| Broken pipe | `strace -e write`; check peer | Peer closed; handle `EPIPE` |
| Zombie | `ps -o pid,ppid,stat` | Parent not reaping |
| Too many open files | `lsof -p PID`; `ls /proc/PID/fd` | Leaked fds |
| Disk full | `df -h`; `df -i`; `lsof +L1` | Blocks, inodes, deleted-open |
| File appears empty after copy | `ls -li src dst`; `stat` | Same inode + `O_TRUNC` |
| Wrong total size | `stat -c %s`; `du` | `st_size` vs `st_blocks` |
| Race/nondeterminism | repeat 50×, `taskset -c 0` | Lost updates, output varies |
| Deadlock | `gdb -p`, `thread apply all bt`; `/proc/locks` | Lock holder/waiter cycle |
| Mutex hangs across processes | Check `PTHREAD_PROCESS_SHARED`; `strace futex` | Not process-shared/private memory |
| `sem_wait` hangs | `strace futex`; inspect value | Missing post, wrong init, holder died |
| `flock` hangs | `lslocks`, `/proc/locks` | Another process holds it |
| Wrong inode after move | `ls -li`, `stat` | Copy used instead of link/rename |
| `EXDEV` | `findmnt -T src dst` | Different mounts |
| Symlink target garbled | `readlink`; check NUL/buffer | Missing `'\0'`, truncation |
| `readlink: EINVAL` | `ls -l`; `lstat` | Not a symlink/race |
| Program killed by signal 13 | `echo $?` (141) | `SIGPIPE` on socket/pipe |
| Program killed by signal 9 | `dmesg`/OOM | OOM killer, watchdog `SIGKILL` |

## 15. Per-lab debugging recipes

### Lab 3 — file I/O

```bash
printf 'a\nb\nc\nd\ne\nf\n' > /tmp/five
./head5 /tmp/five | wc -l                       # 5
printf 'no newline' > /tmp/nl
./head5 /tmp/nl; echo
./mycp /tmp/five /tmp/copy && cmp /tmp/five /tmp/copy
ln /tmp/five /tmp/hard && ./mycp /tmp/five /tmp/hard   # must reject
python3 - <<'PY' > /tmp/long
print('x' * 10000)
PY
./mygrep x /tmp/long | wc -l
./fileinfo /tmp/nl
```

Use `cmp`/`diff` for byte-exact checks; `xxd` for the tail; `strace -e read,write` to see short reads/writes.

### Lab 5 — pipes and shared memory

```bash
printf '7 3\n' | ./pipe_arith
strace -f -e trace=pipe,read,write,close,wait4 ./pipe_arith
./bounded_buffer
ipcs -m; ipcs -s
ls -l /dev/shm
```

For a hang, check `/proc/PID/fd` for open pipe ends in **both** processes; a reader with a writer still open never sees EOF. For shared memory, verify `mmap(MAP_SHARED)` and that the struct is initialized before fork.

### Lab 6 — sockets and signals

```bash
./tcp_unit_server & sleep 0.2
ss -ltnp 'sport = :8080'
printf 'CM_TO_M 250\nEXIT\n' | nc 127.0.0.1 8080
strace -f -e trace=network,read,write ./tcp_unit_server
./signal_control & pid=$!
kill -USR1 $pid; sleep 1; kill -USR2 $pid; sleep 1; kill -TERM $pid; wait $pid
```

For “client connects but no reply,” `strace` the server for `accept`/`read`/`write`; for “garbage,” capture with `tcpdump -X` and check framing/newline/endianness.

### Lab 9 — races and Peterson

```bash
./race_condition
for i in $(seq 1 20); do ./race_condition | tail -1; done | sort | uniq -c
taskset -c 0 ./race_condition
timeout 5 ./version_c; echo $?
strace -f -e trace=clone,mmap,exit_group ./peterson
```

A varying total is expected for the race; a correct algorithm should be stable across runs, but one stable run is not proof. For process-shared memory, check `/proc/PID/maps` for the shared mapping.

### Lab 10 — bakery, mutex, dining, detection

```bash
for i in $(seq 1 10); do ./bakery | tail -1; done
time ./mutex
./dining | tail -3
./detect
./bankm
```

For a hang, `gdb -p` and `thread apply all bt`; for a mutex, inspect `PTHREAD_PROCESS_SHARED`; for dining, inspect `state[]` and semaphore values. For detection, print the `Work` vector and `finish[]` in a debug copy.

### Lab 11 — Banker and `flock`

```bash
./bankers_request
timeout 15 ./philosophers; echo $?        # 1, watchdog deadlock
timeout 15 ./philosophers fix; echo $?    # 0
./philosophers fix | grep -c 'EATING meal 3'   # 5
lslocks | grep fork
cat /proc/locks | grep -i flock
```

For a stuck `flock`, find the holder PID in `/proc/locks`, then `ps -p PID -o pid,cmd`. A lock file with no lock is harmless; never unlink it while a run is active.

### Lab 12 — files and inodes

```bash
mkdir -p /tmp/demo/sub && echo hi > /tmp/demo/notes.txt
ln -s notes.txt /tmp/demo/link.txt
ln /tmp/demo/notes.txt /tmp/demo/hard.txt
./myls /tmp/demo
ls -li /tmp/demo
./mymv /tmp/demo/hard.txt /tmp/demo/moved.txt
stat -c '%i %h %s %n' /tmp/demo/*
```

Compare inode numbers and link counts; use `find -inum` to find all names; `lsof +L1` for deleted-open files. For `EXDEV`, use `findmnt -T` on both paths.

## 16. Cleanup checklist between attempts

```bash
pkill -f './tcp_unit_server' 2>/dev/null || true
pkill -f './philosophers' 2>/dev/null || true
rm -f /tmp/fork{0..4}.lock
ipcs -m | awk 'NR>3 {print $2}' | xargs -r -n1 ipcrm -m
ipcs -s | awk 'NR>3 {print $2}' | xargs -r -n1 ipcrm -s
ls -l /dev/shm
```

Be careful with `pkill -f`: it can match your shell or editor if the pattern is too broad. Prefer exact process names or PIDs. `ipcrm` only removes objects you own (or root); do not remove another user's segments.

Remove temporary directories you created; check `lsof +L1` before deleting a large file that is still open. If a test leaves a server on port 8080, kill it before starting another.

## 17. One-page command index

```text
Build:      gcc -std=gnu11 -Wall -Wextra -O2 -g -pthread
Sanitize:   -fsanitize=address,undefined  |  -fsanitize=thread
Run:        timeout 5 ./prog; echo $?
Process:    ps -o pid,ppid,stat,wchan:32,cmd -p PID; pstree -p
Proc fs:    /proc/PID/{status,wchan,stack,fd,maps,limits}
Debug:      gdb -p PID; bt; thread apply all bt; frame; p; x
Trace:      strace -f -s 200 -tt -T -e trace=...
Memory:     valgrind --leak-check=full; ASan
Pipes:      /proc/PID/fd; strace pipe,read,write,close
SysV IPC:   ipcs -m/-s/-q; ipcrm -m/-s/-q ID
POSIX IPC:  ls /dev/shm; sem.NAME
Sockets:    ss -ltnp; ss -tnp; lsof -i :PORT; nc -vz
Capture:    tcpdump -i lo -nn -X 'tcp port 8080'
Signals:    kill -l; kill -USR1 PID; /proc/PID/status SigCgt
Locks:      lslocks; cat /proc/locks; flock -n FILE -c true
Files:      ls -li; stat; namei -l; find -inum; lsof +L1
Space:      df -hT; df -i; du -sh
Mounts:     findmnt -T PATH
Disk I/O:   strace -e trace=openat,read,write,fsync
```

## 18. What not to conclude

- **“It printed the right answer, so it is correct.”** A race or a bad lock can pass one schedule. Test the property, not just the output.
- **“ASan/TSan is clean, so there is no bug.”** Sanitizers see specific access patterns, not protocol errors, deadlocks, or cross-process races (TSan).
- **“`strace` shows `read` returned 17, so the file is 17 bytes.”** It was one read; loop until 0.
- **“`df` says free space, so `ENOSPC` is impossible.”** Check inodes (`df -i`) and deleted-open files (`lsof +L1`).
- **“`kill -9` cleaned up the lock.”** It released the `flock`, but the lock file remains; a named semaphore or shared segment may need explicit cleanup.
- **“The server is safe because it forks.”** Fork isolates the address space, not the filesystem, CPU, network, or privileges.
- **“`volatile` fixed the race.”** It changed code generation, not atomicity.
- **“The pipe is empty, so `read` returns 0.”** `read` returns 0 only when all write ends are closed; an empty pipe with an open writer blocks.
- **“`waitpid` before reading is fine because the output is small.”** It deadlocks once the child writes more than the pipe capacity. Drain first.
- **“`link`+`unlink` is the same as `rename`.”** It is not atomic; a crash leaves both names.
