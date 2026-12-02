# OS lab exam: write-code question bank

**Labs 3, 5, 6, 9, 10, 11, 12 · Linux/GNU C · [Back to index](README.md)**

Every item below asks you to **write, complete, or repair C code**. The links go straight to full source files, not answer sketches. Assignment prompts are followed by likely changes an examiner could make. The bank covers the known handout patterns, not an unseen paper. Lab 6 Task 3 uses a local substitute for executing network uploads.

```bash
cd exam-kit/code
make
```

Run the commands below from `exam-kit/code` unless a command says otherwise. If writing a single `.c` file in the exam, inline the needed functions from the linked header; do not submit a reference to a header the grader does not have. To export a single-file reference, run `python3 standalone.py pipe_arith.c > /tmp/pipe_answer.c`. Use `-pthread` for shared mutex/semaphore programs. `make test` runs the [smoke tests](code/smoke_test.py); stop other kit servers before running it (port 8080). Test destructive file operations only on scratch files.

**Jump to:** [Lab 3](#lab-3-file-io) · [Lab 5](#lab-5-ipc) · [Lab 6](#lab-6-tcp-and-signals) · [Lab 9](#lab-9-process-synchronization) · [Lab 10](#lab-10-locks-and-deadlocks) · [Lab 11](#lab-11-flock-and-resource-requests) · [Lab 12](#lab-12-filesystems) · [Coding mocks](#coding-only-mocks)

## Lab 3: file I/O

| ID | Write this program | Complete solution and adaptation |
|---|---|---|
| 3.1 | Implement `head5 FILE` using `open`, `read`, `write`, `close`. Stop exactly at the fifth newline. | [`head5.c`](code/head5.c) + [`io_helpers.h`](code/io_helpers.h). Count across chunks. Write the prefix ending at the fifth newline, not the entire last chunk. |
| 3.2 | Extend `head5` to `head5 -n N FILE`. Handle zero, bad numbers and short files. | [`head5.c`](code/head5.c), `strtoumax` branch. As supplied, `-n 0` opens the file but emits nothing. |
| 3.3 | Implement `mycp SRC DST` using fixed-size reads and complete writes. | [`mycp.c`](code/mycp.c) + [`io_helpers.h`](code/io_helpers.h). Use the number of bytes actually read, not `sizeof buf`. |
| 3.4 | Repair `mycp` so `SRC` and `DST` can be two names for the same inode without destroying the source. | [`mycp.c`](code/mycp.c). Open without `O_TRUNC`, compare both open FDs with `fstat` (`st_dev` **and** `st_ino`), then truncate a distinct regular destination. |
| 3.5 | Write case-insensitive numbered `grep` with low-level reads. Handle matches across chunk boundaries and a last line without `\n`. | [`mygrep.c`](code/mygrep.c) + [`io_helpers.h`](code/io_helpers.h). Accumulate one logical line at a time; numbers advance even for nonmatching lines. For case-sensitive output use `strstr` instead of `strcasestr`. Assumes text input. |
| 3.6 | Implement `fileinfo`: lines, words, bytes, and readable/writable flags. | [`fileinfo.c`](code/fileinfo.c) + [`io_helpers.h`](code/io_helpers.h). Persist `in_word` and use `access`; lines use `wc -l` semantics. For logical lines, remember the last byte and add one at EOF only for nonempty input not ending in `\n`. |
| 3.7 | Implement `wc`, printing the three totals without access flags. | [`wc_mini.c`](code/wc_mini.c) + [`io_helpers.h`](code/io_helpers.h). Test with a single word longer than 4096 bytes. |
| 3.8 | Implement `cat FILE` and make its write loop handle `EINTR` and short writes. | [`cat_mini.c`](code/cat_mini.c) + [`io_helpers.h`](code/io_helpers.h). If the question permits stdin, select `STDIN_FILENO` for `-` and reuse the same loop. |
| 3.9 | Create `student.txt`, write student details, close, reopen and print it using low-level I/O. | [`student_file.c`](code/student_file.c) + [`io_helpers.h`](code/io_helpers.h). Use `O_APPEND` instead of `O_TRUNC` if asked to preserve earlier records. |
| 3.10 | Implement `touch` without deleting previous contents; implement `pwd` without a fixed path limit. | [`touch_mini.c`](code/touch_mini.c), [`pwd_mini.c`](code/pwd_mini.c). `futimens` updates timestamps; `getcwd` retries with a larger buffer on `ERANGE`. |
| 3.11 | Implement `mkdir`, empty-directory `rmdir`, and nonrecursive `rm`. | [`mkdir_mini.c`](code/mkdir_mini.c), [`rmdir_mini.c`](code/rmdir_mini.c), [`rm_mini.c`](code/rm_mini.c). Use `unlink` for a name, not for a directory. |
| 3.12 | Write a program showing that `dup` shares an offset but another `open` doesn't. | [`fd_offsets.c`](code/fd_offsets.c). For input starting `ABC`, expect `A`, `B`, `A`. Add `lseek(b,0,SEEK_SET)` before another `read(a,...)` to show that seeking `b` also rewinds `a`. |

**Quick test:** In a scratch directory create a file with `printf 'a\nb\nc\nd\ne\nf' > sample`. `head5 sample` emits through `e`; `head5 -n 2 sample` emits `a` and `b`. Create `ln sample same_inode`, then run `mycp sample same_inode`; it must fail and leave the input unchanged. Use `cmp SRC DST` for a successful binary copy.

## Lab 5: IPC

| ID | Write this program | Complete solution and adaptation |
|---|---|---|
| 5.1 | Parent sends two integers; child returns sum, difference and product over a second pipe. | [`pipe_arith.c`](code/pipe_arith.c) + [`io_helpers.h`](code/io_helpers.h). Parent keeps request writer/reply reader; child keeps request reader/reply writer. Use small integers whose results fit `long long` unless you add explicit overflow checks. |
| 5.2 | Repair an IPC program that processes an incomplete request or hangs waiting for EOF. | Same [pipe solution](code/pipe_arith.c). For a fixed record, `read_exact` until all bytes arrive or reject early EOF. For streamed results, close **all** inherited writers that aren't needed and drain before `waitpid`. |
| 5.3 | Implement separate job generator and scheduler executables with at most five jobs in a System V segment. Highest numeric priority first; stable ties. | [`job_generator.c`](code/job_generator.c), [`job_scheduler.c`](code/job_scheduler.c), [`job_common.h`](code/job_common.h). Generator exits before scheduler starts. Scheduler uses `SHM_RDONLY`, marks completion locally and removes the segment with `IPC_RMID`. |
| 5.4 | Modify the scheduler to run lowest burst first, breaking ties by arrival order. | Start with the same [complete scheduler](code/job_scheduler.c); replace its strict comparison with `shared->jobs[i].cpu_burst_time < shared->jobs[best].cpu_burst_time`. For highest priority then shortest burst, use this comparison only when priorities are equal. |
| 5.5 | Implement a capacity-five producer/consumer ring with no polling. | [`bounded_buffer.c`](code/bounded_buffer.c). `sem_init(...,1,...)` in a shared mapping before `fork`; wait for a slot/item **before** taking the mutex. |
| 5.6 | Replace anonymous mapping with `shm_open`, `ftruncate`, `mmap` and `shm_unlink`. | [`posix_ring.c`](code/posix_ring.c). Both children inherit the live mapping, so the parent can unlink the name before forking. If asked for independent executables, publish the name only after initialization, and unlink after the consumer has opened it. |

```bash
printf '7 3\n' | ./pipe_arith                       # sum 10, difference 4, product 21
printf '4\n101 2 1\n102 9 1\n103 5 1\n104 9 1\n' | ./job_generator
./job_scheduler                                    # IDs 102, 104, 103, 101
./bounded_buffer                                   # sum 210
./posix_ring                                       # sum 210
```

The scheduler uses the checked-in `shmfile` key file in its current working directory. If copying the two programs into a new directory, create it with `touch shmfile`. If a run was interrupted, inspect `ipcs -m` and remove **only** the segment for that run, using the ID the generator printed.

## Lab 6: TCP and signals

| ID | Write this program | Complete solution and adaptation |
|---|---|---|
| 6.1 | Implement a persistent TCP unit converter with four conversions, invalid-request handling and `EXIT`. | [`tcp_unit_server.c`](code/tcp_unit_server.c), [`tcp_unit_client.c`](code/tcp_unit_client.c), [`net_helpers.h`](code/net_helpers.h). Outer `accept` loop, inner newline-framed request loop. `EXIT` closes the accepted connection, not the listening socket. |
| 6.2 | Turn the converter into a text command service or repair it when two requests arrive in one TCP read. | Use the same [server](code/tcp_unit_server.c); change only `make_response`. Keep `recv_line`, `send_line`, and session loop. For echo, replace the conversion function call with `send_line(client,line)` and retain the separate `EXIT` branch. |
| 6.3 | Write menu-driven upload, download, exit, and multiple binary transfers per connection. | [`file_server.c`](code/file_server.c), [`file_client.c`](code/file_client.c), [`net_helpers.h`](code/net_helpers.h), [`io_helpers.h`](code/io_helpers.h). Loopback teaching demo, not an authenticated service. Test both endpoints together: its protocol is not the original starter's wire format. |
| 6.4 | Complete `send_all`, `recv_all`, and fixed-width length framing. Repair early EOF and lost frame boundaries. | [`net_helpers.h`](code/net_helpers.h) and the [file endpoints](code/file_server.c). Count remaining bytes; retry `EINTR`; never seek EOF to find the end of a frame on a persistent connection. Close the session if it can't recover from a partial frame. |
| 6.5 | Write the `fork`/`exec`/`pipe` piece of Task 3: capture compiler diagnostics or a program's output, then check child status. | [`capture_child.c`](code/capture_child.c) + [`io_helpers.h`](code/io_helpers.h). **Local trusted-input substitute**, not an implementation of executing arbitrary network uploads. `dup2` both output streams, close unused ends, drain to EOF, then call `waitpid`. Use the transfer exercise separately for framed bytes. |
| 6.6 | Write a process printing PID and state; handle pause, resume, Ctrl+C without exit, and graceful terminate. | [`signal_control.c`](code/signal_control.c). Build `signal_task4` for the handout's `signal()` API or `signal_control` for `sigaction()`. A paused worker still reports its state. No `printf` in the handler. |

**Converter:** In terminal 1 run `./tcp_unit_server`; in terminal 2 run `printf 'CM_TO_M 250\nINVALID 1\nEXIT\n' | ./tcp_unit_client 127.0.0.1`. Expect `2.50 m`, an error and session termination. Stop the converter before starting the file server; both use port 8080. Test only on a trusted machine.

**File transfer:** Run the server from a fresh scratch directory; it creates `server_storage/` there. Run the client in a different scratch directory, upload a binary file larger than 4096 bytes, download a missing name, then download the uploaded file over the same connection. Compare the original and `downloaded_NAME` with `cmp`. Also try a zero-byte file. The wire format is:

```text
UPLOAD\n   → name length (u32) | name bytes | size (u64) | size bytes
DOWNLOAD\n → name length (u32) | name bytes
response   ← status (u8) | message length (u32) | message bytes
download OK response continues with size (u64) | size bytes
EXIT\n     → close the session
```

**Local capture with trusted fixtures:** `./capture_child gcc -Wall -Wextra -o /path/to/scratch/hello /path/to/scratch/hello.c`; only on compiler success run `./capture_child /path/to/scratch/hello`. Try a syntax-error fixture and output larger than the pipe buffer (e.g. `./capture_child seq 1 30000 | wc -l`, expected `30000`). Neither fixture uses a network service.

**Signals:** `./signal_task4` in one terminal; from another send `kill -USR1 PID`, `kill -USR2 PID`, `kill -INT PID`, then `kill -TERM PID`, pausing between each so you can observe the states.

## Lab 9: process synchronization

| ID | Write or modify this program | Complete solution and adaptation |
|---|---|---|
| 9.1 | Parent and child each increment a shared counter `N` times without a lock. Print expected and actual totals. | [`race_condition.c`](code/race_condition.c). Put both load and store on opposite sides of the demo delay. `waitpid` comes after the parent's loop. |
| 9.2 | Change to 100 increments; remove the delay in a separate build and repeat. | Same [source](code/race_condition.c), compile with `-DITERATIONS=100` and then with `-DITERATIONS=100 -DDELAY_US=0`. [`race_no_delay.c`](code/race_no_delay.c) is a ready-to-run larger-workload extra. A matching count doesn't prove correctness. |
| 9.3 | Write Version A using `turn`. Mark entry, critical and exit sections. | [`version_a.c`](code/version_a.c). Hand off after the update. To exercise failure of progress, let only P0 request two entries: it cannot get the turn back. |
| 9.4 | Write Version B exactly: check the other flag, then set your own. | [`version_b.c`](code/version_b.c). The code is deliberately wrong: both processes can pass the condition before either sets a flag. |
| 9.5 | Write Version C exactly: set your flag, then wait for the other flag to clear. | [`version_c.c`](code/version_c.c). Deliberately wrong. Use `timeout 2s ./version_c`; it may exit normally if the bad schedule does not occur. |
| 9.6 | Repair the two flags solution with Peterson. Run at two workloads. | [`peterson.c`](code/peterson.c). Use `flag[me]=1; turn=other; while(flag[other] && turn==other) {}`; clear your own flag on exit. Sequentially consistent, lock-free atomics on the shared Linux mapping; `volatile` is not a substitute. |
| 9.7 | Remove only Peterson's waiting condition and compare several runs. | [`peterson_no_wait.c`](code/peterson_no_wait.c). Set flags and turn as before, but no instruction gates entry. This is not a lock even if a run prints the expected total. |

```bash
for i in 1 2 3; do ./race_condition; done
cc -std=gnu11 -Wall -Wextra -O2 -DITERATIONS=100 peterson.c -o /tmp/peterson100
/tmp/peterson100       # expected and observed: 200
```

## Lab 10: locks and deadlocks

| ID | Write or modify this program | Complete solution and adaptation |
|---|---|---|
| 10.1 | Implement Bakery for N processes sharing a counter. Break equal-ticket ties by lower index. | [`bakery.c`](code/bakery.c). Publish `choosing`, scan for max and claim a ticket, clear `choosing`, wait in `(ticket,index)` order, reset ticket to 0 on exit. |
| 10.2 | Run Bakery with 5 then 8 processes; change to 100 increments; make a broken build without the choosing wait. | Same [source](code/bakery.c). Build with `-DNPROC=5` or `-DNPROC=8`, `-DITERATIONS=100`, and separately `-DOMIT_CHOOSING_WAIT`. A clean run is not proof for the broken build. |
| 10.3 | Implement a process-shared mutex. Compare short and long critical sections. | [`mutex_counter.c`](code/mutex_counter.c), `-pthread`. Set `PTHREAD_PROCESS_SHARED` before initializing in shared memory. Short build: `-DITERATIONS=100000 -DCS_DELAY_US=0`; default long build: `1000`/`1000`. Run `time` on both. |
| 10.4 | Implement semaphore dining philosophers and count meals and peak concurrent eaters. | [`dining_sem.c`](code/dining_sem.c), `-pthread`. State reservation under mutex, private semaphore wait **outside** mutex, test both neighbors on release. Build with `-DMEALS=5` and with `-DMEALS=20`. |
| 10.5 | Implement matrix deadlock detection with Work/Finish; rerun when P3 requests another scanner. | [`deadlock_detect.c`](code/deadlock_detect.c). Baseline finishes `P3 P2 P1`; `./deadlock_detect scanner` reports `P1 P2 P3` stuck. Use **current Request**, not Max/Need. |
| 10.6 | Add simulated victim selection and recovery to the three-process scenario. | [`deadlock_recovery.c`](code/deadlock_recovery.c), `make deadlock_recovery3`. P1 holds the fewest resources; return them to real Available, clear both rows, skip the victim, and rerun detection. |
| 10.7 | Encode the seven-process graph in A/C/R; report the blocked set then recover. | Same [source](code/deadlock_recovery.c), `./deadlock_recovery detect` (just report) or `./deadlock_recovery` (recover). G wants U as in the handout. Stuck set: P2/P4/P5/P7. P2 holds nothing; it is blocked by the cycle, not part of it. Under literal fewest-held selection it is removed first, then P4. |
| 10.8 | Write one-resource Banker, run B asking 2, then A asking 1, then change A's allocation to 4 with 2 free. | [`bankers_safety.c`](code/bankers_safety.c): `./bankers_safety`, `./bankers_safety 0 1`, `./bankers_safety unsafe`. Respectively grant, postpone, postpone. |
| 10.9 | Extend the safety test to four resource columns. Commit B's first request and test E's request from the new state. | [`bankers_multi.c`](code/bankers_multi.c). Use per-resource subtraction and comparisons. B granted, E denied; Available stays `(1,0,1,0)` after rollback. |

**Bench checks:** `./bakery` → `30000`; `./mutex_counter` → `2000`; `./dining_sem | tail -n 3` → 100 expected/observed meals and at most 2 eaters. `./deadlock_recovery3` should show P1 removed and survivors P2/P3 finishing. Trace `Work += Allocation[i]` separately from the actual recovery/commit.

## Lab 11: flock and resource requests

| ID | Write this program | Complete solution and adaptation |
|---|---|---|
| 11.1 | Fork five philosophers using exclusive `flock` on five files. Guarantee the left-first deadlock. | [`philosophers_flock.c`](code/philosophers_flock.c). Each child independently opens its lock files. Only in the bad mode, a first-meal barrier ensures all five have their left fork before any asks for its right fork. |
| 11.2 | Add a `fix` argument: take the lower-numbered fork first and eat three meals each. | Same [complete source](code/philosophers_flock.c); swap fork order if needed and disable the bad-mode barrier. P4 locks 0 before 4. |
| 11.3 | Add an eight-second watchdog, kill only remaining children and reap them. | Same [source](code/philosophers_flock.c), `main` and `stop_children`. Clear stored PIDs immediately after reaping. `waitpid(...,WNOHANG)` returning 0 is not a child PID. |
| 11.4 | Implement `request_resources` and `is_safe`. Run the four assigned requests in order. | [`bankers_request.c`](code/bankers_request.c). Compute Need, check entire claim before availability, apply trial changes, commit if safe, roll back all three arrays if not. |
| 11.5 | Modify Banker to try a different order and show that denial does not mutate state. | Start with [full Banker](code/bankers_request.c). Move the `request_resources(0, r3)` call to the beginning (move it, don't duplicate it). It then grants on the initial state. For a rollback test, save copies of the three arrays immediately before a request known to be unsafe and compare them afterward. |

**Checks:** `./philosophers_flock` exits `1` and reports zero of five finished; `./philosophers_flock fix` prints 15 `EATING` lines and exits `0`. Run one instance at a time; the handout-style ports of `flock` use the same five `/tmp/forkN.lock` names. `./bankers_request` shows `GRANTED`, `WAIT`, `DENIED`, `ERROR`, first safe order `P1 P3 P4 P0 P2`, final `(2,3,0)`.

## Lab 12: filesystems

| ID | Write this program | Complete solution and adaptation |
|---|---|---|
| 12.1 | Implement `myls [DIR]` like a simplified `ls -li`, including permission bits, owner, group, size, inode and hard-link count. | [`myls.c`](code/myls.c). Skip dot names. Use `lstat` rather than `d_type` or `stat`; map UIDs and GIDs with a numeric fallback. |
| 12.2 | Extend `myls` to print every symlink's stored target and a total of entry sizes. | Same [source](code/myls.c). Put `'\0'` after bytes returned by `readlink`. Count `st_size` from `lstat`; a symlink's size describes the path, not the target file. Don't hard-code directory sizes or filesystem iteration order. |
| 12.3 | Implement `mymv SRC DST` using `link()` then `unlink()`. Handle existing destination, directories and crossing mounts. | [`mymv.c`](code/mymv.c). Never unlink the source after a failed `link`. Check `EEXIST`, `EXDEV`, and `EPERM` with a directory source. If the second step fails, report both names may remain. |
| 12.4 | Write a demo of hard links, symlinks, `stat` versus `lstat`, and unlinking the original name. | [`links_demo.c`](code/links_demo.c) + [`io_helpers.h`](code/io_helpers.h). The hard link survives and its count drops; `stat` on the dangling symlink fails but `lstat` and `readlink` still work. |
| 12.5 | Recursively count regular files and bytes without following directory symlinks. | [`recursive_count.c`](code/recursive_count.c). Use `fdopendir`, `fstatat(...,AT_SYMLINK_NOFOLLOW)` and `openat` with `O_NOFOLLOW`. Counts names, not distinct inodes; hard-linked entries can count twice. |

**Quick test:** `./myls ../../lab12/demo` should show 3 visible entries and an arrow for a symlink; the sum depends on directory `st_size`. For `mymv`, make two separate scratch paths and compare inode numbers before and after. Try a destination that already exists and confirm the source is unchanged.

## Coding-only mocks

No trace or viva-only questions. Write complete code, then compile and demonstrate each requirement.

| Paper | Time | Coding tasks | Mark allocation |
|---|---:|---|---|
| A | 90 min | 3.2: low-level `head -n`; 5.1: two-pipe arithmetic; 11.4: Banker resource request | 20 + 25 + 25 |
| B | 90 min | 6.1: persistent TCP converter; 9.6: Peterson counter; 12.3: inode-preserving move | 30 + 20 + 20 |
| C | 90 min | 5.3: shared-memory scheduler; 10.5/10.6: detection and recovery; 6.6: signal control | 25 + 25 + 20 |
| D | 90 min | 3.5: numbered grep; 10.4: semaphore philosophers; 12.1/12.2: directory listing | 20 + 25 + 25 |

**Self-grade each program:** about half the marks for the core algorithm, a quarter for setup/protocol, and a quarter for errors, cleanup and runnable tests. Useful failures to rehearse: fifth newline in mid-buffer, EOF during a pipe record, a missing download followed by a valid request, aborted Banker grant, and a dangling symlink.
