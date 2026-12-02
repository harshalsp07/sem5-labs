# OS Lab Exam — Open-Book Kit

**CSL301 · Labs 3, 5, 6, 9, 10, 11 and 12**

**Writing code in the lab exam? Start with the [Coding Question Bank](13-coding-question-bank.md).** It links each prompt to complete C source, build instructions and checks. The topic banks below are optional background.

This folder is built for an **open-book lab exam**. It contains the concepts, the questions that can be made from each lab, worked answers, code you can adapt, and a command/debugging reference. The question bank is deliberately larger than one paper: use the index to jump to a topic instead of reading every page in order.

> This is study material, not a prediction of the actual paper. Your assignment PDF and the checked-in source files remain the authority for what your submission must contain.

## Start here

| Time you have | Best path |
|---|---|
| **10 minutes** | Read [the one-page cheat sheet](11-one-page-cheatsheet.md), then look at the [highest-yield questions](#highest-yield-questions). |
| **1 hour** | [Lab 11 Banker](06-lab11-banker-flock.md), [Lab 12 links](07-lab12-filesystem.md), [Lab 5 pipes](02-lab5-ipc.md), and [Lab 9 Peterson](04-lab9-synchronization.md). |
| **3 hours** | Work through files 01–07 in order, copying each code skeleton once without looking, then answer the [mock papers](12-mock-papers.md). |
| **Night before** | Read the cheat sheet, the cross-lab viva page, and the “common wrong answer” boxes in each topic file. |
| **In the exam** | Open the [Coding Question Bank](13-coding-question-bank.md) and search by lab, question ID, or syscall. |

## Folder map

| File | What it covers | Best used for |
|---|---|---|
| [13 — Coding Question Bank](13-coding-question-bank.md) | Write/complete/repair prompts, complete C sources, expected outputs and four coding-only mocks | Main index for the practical exam |
| [01 — Lab 3: file I/O](01-lab3-file-io.md) | FDs, `open`/`read`/`write`/`close`, `head5`, `mycp`, `mygrep`, `fileinfo`, errors, offsets | Code-writing questions on file utilities |
| [02 — Lab 5: IPC](02-lab5-ipc.md) | Pipes, two-pipe arithmetic, FD tables, shared memory, priority scheduler, bounded buffer, semaphores | “Draw the pipe table” and producer–consumer questions |
| [03 — Lab 6: TCP and signals](03-lab6-sockets-signals.md) | Socket lifecycle, persistent converter, framed file transfer, remote compile/exec, signal handling | Protocol design, framing, fork/exec/pipe, signal questions |
| [04 — Lab 9: synchronization](04-lab9-synchronization.md) | Races, lost updates, critical-section requirements, flawed A/B/C, Peterson, memory model | Explain-why-it-fails and small synchronization code |
| [05 — Lab 10: locks and deadlock](05-lab10-locks-philosophers-deadlock.md) | Bakery, process-shared mutex, dining philosophers, detection, recovery, Banker safety | Lab 10 hands-on questions and traces |
| [06 — Lab 11: Banker and `flock`](06-lab11-banker-flock.md) | Full request algorithm, WAIT/DENIED/ERROR, `flock` philosophers, watchdog, deadlock conditions | The most likely long lab question |
| [07 — Lab 12: filesystem](07-lab12-filesystem.md) | Inodes, hard/soft links, `myls`, `mymv`, permissions, `readdir`, mount points | `ls -li` and inode-preserving move questions |
| [08 — Cross-lab viva](08-cross-lab-viva.md) | Comparisons, rapid-fire answers, code-reading traps, “what happens if…” | Oral/viva and short-answer sections |
| [09 — Code library](09-code-library.md) | Tested programs for every major pattern | Copy, compile, adapt during the exam |
| [10 — Commands and debugging](10-commands-debugging.md) | Compile flags, `strace`, `gdb`, `ss`, `ipcs`, signals, common errno values, cleanup | When code compiles but does not work |
| [11 — One-page cheat sheet](11-one-page-cheatsheet.md) | Condensed algorithms, orders, exact traces, last-minute recall | Final 10 minutes |
| [12 — Mock papers](12-mock-papers.md) | Two timed papers plus a rapid viva set, with answer pointers | Practice under time pressure |

## Question bank at a glance

| Lab | Core question types | Worked questions |
|---|---|---:|
| 3 | Implement `head`/`cp`/`grep`/`fileinfo`; explain short reads, EOF, flags, offsets, metadata | 20 |
| 5 | Draw two-pipe FD table; priority scheduler; shared-memory lifecycle; bounded buffer; semaphore order | 19 |
| 6 | Socket setup; persistent protocol; framing; file transfer; remote compile/exec; signals; port errors | 21 |
| 9 | Lost update; critical-section properties; flawed A/B/C; Peterson; memory ordering; test evidence | 20 |
| 10 | Bakery; choosing; mutex; philosophers; detection; recovery; graph; Banker traces | 22 |
| 11 | Full request algorithm; exact four requests; rollback; `flock` deadlock/fix; watchdog | 20 |
| 12 | Inode vs name vs FD; hard/soft links; `myls`; `mymv`; permissions; `readdir` | 19 |
| Cross-lab | Comparisons, viva, debugging, code reading | 40+ |

The numbers are approximate because some questions have multiple parts. Each topic file starts with a short map so you can find the right cluster quickly.

## Highest-yield questions

If you can write these without looking, you can attempt most of the paper.

1. **Banker request algorithm and the four Lab 11 requests** — [Lab 11 Q1–Q4](06-lab11-banker-flock.md). Know `ERROR → WAIT → tentative grant → safety → GRANTED/DENIED/rollback`.
2. **Safety trace with `Need`, `Work`, and `Work += Allocation`** — [Lab 10 Q17–Q18](05-lab10-locks-philosophers-deadlock.md), [Lab 11 Q5](06-lab11-banker-flock.md).
3. **`head5` with chunks and the fifth newline** — [Lab 3 Q2](01-lab3-file-io.md). Be able to explain what happens if the fifth newline is in the middle of a read.
4. **Safe `mycp` with short writes and same-inode protection** — [Lab 3 Q3](01-lab3-file-io.md).
5. **Two-pipe arithmetic and the FD table** — [Lab 5 Q1–Q2](02-lab5-ipc.md). Include close order, exact-size reads, and `waitpid` after draining.
6. **Bounded buffer with `empty`, `full`, `mutex`** — [Lab 5 Q9](02-lab5-ipc.md). Capacity wait **before** mutex wait.
7. **TCP is a byte stream: one `read` is not one request** — [Lab 6 Q3](03-lab6-sockets-signals.md), plus [length-prefixed file transfer](03-lab6-sockets-signals.md).
8. **Signal handler rules** — [Lab 6 Q8–Q12](03-lab6-sockets-signals.md). `volatile sig_atomic_t`; do work in `main`; `SIGKILL`/`SIGSTOP` cannot be caught.
9. **Lost-update schedule and why each flawed lock fails** — [Lab 9 Q1, Q5–Q7](04-lab9-synchronization.md).
10. **Peterson’s entry/exit and its three properties** — [Lab 9 Q8–Q9](04-lab9-synchronization.md).
11. **Bakery’s ticket order and why `choosing[]` matters** — [Lab 10 Q1–Q4](05-lab10-locks-philosophers-deadlock.md).
12. **Process-shared mutex setup** — [Lab 10 Q5](05-lab10-locks-philosophers-deadlock.md). `PTHREAD_PROCESS_SHARED` before `pthread_mutex_init`; lock around the whole read–modify–write.
13. **Dining philosophers with state + private semaphores** — [Lab 10 Q7–Q9](05-lab10-locks-philosophers-deadlock.md).
14. **Detection uses current `Request`; safety uses `Need`** — [Lab 10 Q11–Q12](05-lab10-locks-philosophers-deadlock.md), [Lab 11 Q19](06-lab11-banker-flock.md).
15. **`flock` deadlock version and lower-number-first fix** — [Lab 11 Q9–Q12](06-lab11-banker-flock.md).
16. **`myls` loop with `opendir`/`readdir`/`lstat`/`readlink`** — [Lab 12 Q3–Q5](07-lab12-filesystem.md).
17. **`mymv`: `link` then `unlink`, link-count trace 1 → 2 → 1** — [Lab 12 Q6–Q7](07-lab12-filesystem.md).
18. **Hard link vs symbolic link** — [Lab 12 Q2](07-lab12-filesystem.md). Same inode vs separate inode containing a path.
19. **Why `waitpid` before draining a pipe can deadlock** — [Lab 5 Q5](02-lab5-ipc.md), [Lab 6 Q7](03-lab6-sockets-signals.md).
20. **What “unsafe” means in Banker’s algorithm** — [Lab 10 Q19](05-lab10-locks-philosophers-deadlock.md). Unsafe is not the same as currently deadlocked.

## Answer template for almost any lab question

Use these six boxes even when the question only asks for code. They earn method marks and prevent most mistakes.

1. **Objects:** Which processes/threads exist? What is shared, and what is private after `fork()`?
2. **State:** For pipes/sockets, draw the FD table. For synchronization, list shared variables and initial values. For filesystems, list inode/name/FD state.
3. **Order:** What must happen before what? Close unused ends; wait for capacity before mutex; acquire locks in a global order; drain a pipe before `waitpid`.
4. **Failure:** What does each syscall return on failure? What is `errno`? What happens on partial `read`/`write`, EOF, `EINTR`, or a dead peer?
5. **Code:** Write the smallest correct core first, then add headers, argument checks, cleanup, and output.
6. **Evidence:** Which edge case proves it? Empty input, fifth newline, short write, binary file, malformed request, timeout, or repeated run.

## Code library

All programs below are in [`code/`](code/). Run `make` in that directory to compile all of them.

| Program | File | Compile/run | What it demonstrates |
|---|---|---|---|
| `head5` | [`code/head5.c`](code/head5.c) | `make head5` | Chunked output through the fifth newline |
| `mycp` | [`code/mycp.c`](code/mycp.c) | `make mycp` | Short-write loop and same-inode guard |
| `mygrep` | [`code/mygrep.c`](code/mygrep.c) | `make mygrep` | Dynamic line buffer; final unterminated line |
| `fileinfo` | [`code/fileinfo.c`](code/fileinfo.c) | `make fileinfo` | Bytes/lines/words across read boundaries |
| `pipe_arith` | [`code/pipe_arith.c`](code/pipe_arith.c) | `make pipe_arith` | Two pipes, exact-size messages, FD ownership |
| `bounded_buffer` | [`code/bounded_buffer.c`](code/bounded_buffer.c) | `make bounded_buffer` | Process-shared semaphores; `empty → mutex` order |
| `tcp_unit_server` | [`code/tcp_unit_server.c`](code/tcp_unit_server.c) | `make tcp_unit_server` | Persistent newline-framed TCP converter |
| `tcp_unit_client` | [`code/tcp_unit_client.c`](code/tcp_unit_client.c) | `make tcp_unit_client` | Client side of the same protocol |
| `signal_control` | [`code/signal_control.c`](code/signal_control.c) | `make signal_control` | Safe flags for pause/resume/terminate |
| `bankers_request` | [`code/bankers_request.c`](code/bankers_request.c) | `make bankers_request` | Full request checks, safety, rollback |
| `myls` | [`code/myls.c`](code/myls.c) | `make myls` | Directory listing with inode/mode/link/symlink |
| `mymv` | [`code/mymv.c`](code/mymv.c) | `make mymv` | `link` + `unlink`, link-count proof |

The original lab sources are still linked from each topic file. Some checked-in demos have deliberate teaching flaws or simplified assumptions; the code library points out the differences instead of pretending the original is production-ready.

## How to use this in an open-book exam

- **Search by symptom.** “Hangs”, “truncated”, “permission denied”, “address already in use”, “not enough resources” each appear in the command/debugging file.
- **Search by syscall.** `pipe`, `shmget`, `sem_wait`, `accept`, `sigaction`, `lstat`, `link` all have a short entry.
- **Do not paste blindly.** Change file names, buffer sizes, port, struct fields, and error messages to match the question. Examiners notice hard-coded course data, and a mismatched struct size is a real bug.
- **State assumptions.** If the question does not specify a frame count, line length, or whether EOF counts as a line, say what you assumed.
- **Prefer a correct small program over a half-written menu.** A clean core with argument checks and one demonstrated edge case scores better than 200 lines of unfinished UI.

## Accuracy and source notes

- The lab PDFs and checked-in source files were used for the exact prompts and outputs.
- The Lab 11 Banker program produces `GRANTED → WAIT → DENIED → ERROR`, with final `Available = (2,3,0)`.
- The Lab 10 single-resource Banker source has **stale comments**: its data actually tests **A asks 1**, not B asks 2. The alternate copy tests B asks 2. Follow the arrays, not the comment.
- The Lab 10 handout and the current checked-in seven-process array have **G requesting U**. Follow the matrix in the question you are given.
- The checked-in `mycp` lacks same-inode protection; `mygrep` truncates long lines; `touch.c` uses `O_TRUNC`; the Lab 6 demos assume one `read` equals one request. The topic files call these out.
- Code in `code/` was compiled with `gcc -std=gnu11 -Wall -Wextra`; concurrency demos were run repeatedly, and the file utilities were tested with empty files, long lines, no final newline, and binary copies.

## Related material outside this folder

- [Lab-by-lab README with fuller explanations](../README.md)
- [Previous 2-hour mock and solved question bank](../OS_LAB_EXAM_QUESTIONS.md)
- [Written end-sem notes: virtual memory, page replacement, TLB, filesystem theory](../notes/END_SEM_EXAM_NOTES.md)

The folder is self-contained for Labs 3, 5, 6, 9, 10, 11 and 12. The external links are for extra theory, not required reading.
