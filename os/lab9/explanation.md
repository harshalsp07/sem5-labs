# Process Synchronization Lab Handbook (Lab 9)

An end-to-end handbook and reference guide for understanding race conditions, critical section mechanisms, flaws in partial solutions, and Peterson's algorithm.

---

## 1. Core Theoretical Foundations

### 1.1 The Critical Section Problem
When two or more processes execute concurrently and access shared resources (such as memory mapped with `mmap`), interleaved execution can corrupt shared state. The section of code accessing the shared resource is called the **Critical Section (CS)**.

A valid solution to the critical section problem must satisfy three strict requirements:
1. **Mutual Exclusion**: If process $P_i$ is executing in its critical section, no other process can be executing in its critical section.
2. **Progress**: If no process is executing in its critical section and some processes wish to enter, only those processes that are not executing in their remainder section can participate in deciding which will enter next, and this selection cannot be postponed indefinitely.
3. **Bounded Waiting**: There exists a bound (limit) on the number of times that other processes are allowed to enter their critical sections after a process has made a request to enter and before that request is granted (prevents starvation).

---

## 2. Directory Structure and Programs Overview

All files are located in `/home/harshal/course/os/lab9/`:

| File | Purpose | Synchronization Mechanism | Status / Characteristic |
| :--- | :--- | :--- | :--- |
| `race_condition.c` | Hands-on 1 baseline | None (has `usleep` delay) | Severe race condition |
| `race_no_delay.c` | Hands-on 1 delay test | None (no delay) | Non-deterministic interleaving |
| `version_a.c` | Hands-on 2 Version A | Strict alternation (`turn`) | Mutual exclusion holds; Progress fails |
| `version_b.c` | Hands-on 2 Version B | Check-then-set (`flag`) | Flawed: Violates mutual exclusion |
| `version_c.c` | Hands-on 2 Version C | Set-then-wait (`flag`) | Flawed: Causes deadlock |
| `peterson.c` | Hands-on 3 complete | Peterson's (`flag` + `turn`) | Full mutual exclusion, progress, bounded waiting |
| `peterson_no_wait.c` | Hands-on 3 step 15 | Peterson without wait loop | Race condition occurs |

---

## 3. Section Mapping Across Implementations (Hands-On 2 Requirement 11)

In each program, the structure of the worker loop breaks down into four logical sections:

### Version A: Strict Alternation (`version_a.c`)
- **Entry Section**:
  ```c
  while (sh->turn != me) {}
  ```
- **Critical Section**:
  ```c
  int t = sh->cnt;
  sh->cnt = t + 1;
  ```
- **Exit Section**:
  ```c
  sh->turn = other;
  ```
- **Remainder Section**: Loop iteration / return.

### Version B: Check-Then-Set (`version_b.c`)
- **Entry Section**:
  ```c
  while (sh->flag[other]) {}
  sh->flag[me] = 1;
  ```
- **Critical Section**:
  ```c
  int t = sh->cnt;
  sh->cnt = t + 1;
  ```
- **Exit Section**:
  ```c
  sh->flag[me] = 0;
  ```
- **Remainder Section**: Loop iteration / return.

### Version C: Set-Then-Wait (`version_c.c`)
- **Entry Section**:
  ```c
  sh->flag[me] = 1;
  while (sh->flag[other]) {}
  ```
- **Critical Section**:
  ```c
  int t = sh->cnt;
  sh->cnt = t + 1;
  ```
- **Exit Section**:
  ```c
  sh->flag[me] = 0;
  ```
- **Remainder Section**: Loop iteration / return.

### Peterson's Algorithm (`peterson.c`)
- **Entry Section**:
  ```c
  sh->flag[me] = 1;
  sh->turn = other;
  while (sh->flag[other] && sh->turn == other) {}
  ```
- **Critical Section**:
  ```c
  int t = sh->cnt;
  sh->cnt = t + 1;
  ```
- **Exit Section**:
  ```c
  sh->flag[me] = 0;
  ```
- **Remainder Section**: Loop iteration / return.

---

## 4. Hands-On 1: Run and Investigate the Race-Condition Program

### 4.1 What is Happening?
`race_condition.c` sets up two processes sharing a single memory integer via `mmap`.
The increment operation `counter = temp + 1` is non-atomic (Read $\to$ Increment $\to$ Write). The `usleep(10)` artificially pauses between read and write, ensuring that the OS context switch interrupts one process while it holds a stale `temp`, causing lost updates.

### 4.2 Commands to Run
```bash
cd /home/harshal/course/os/lab9

# Compile baseline
gcc -Wall -Wextra race_condition.c -o race_condition

# Run three times (step 1)
./race_condition
./race_condition
./race_condition

# Test with ITERATIONS=100 (step 2)
# You can edit ITERATIONS to 100 in race_condition.c, recompile and run:
gcc -DITERATIONS=100 -Wall -Wextra race_condition.c -o race_condition_100
./race_condition_100

# Test without delay (step 3)
gcc -Wall -Wextra race_no_delay.c -o race_no_delay
./race_no_delay
```

### 4.3 Expected Observation Table (Hands-on 1)
| Run | Iterations/process | Expected total | Observed total | Notes |
| :---: | :---: | :---: | :---: | :--- |
| 1 | 1000 | 2000 | ~1000 to ~1050 | Severe lost updates due to `usleep` delay interleaving |
| 2 | 1000 | 2000 | ~1000 to ~1040 | Severe lost updates |
| 3 | 1000 | 2000 | ~1000 to ~1060 | Consistent race condition across runs |
| 4 | 100 | 200 | ~100 to ~110 | Lower iteration count still exhibits lost updates |
| 5 (No delay) | 1000 | 2000 | ~1200 to ~2000 | Interleaving depends entirely on OS scheduling |

### 4.4 Answer to Question 5
**Question**: *Does one correct run prove that the program is race-free? Explain in two sentences.*

**Answer**:
No, observing a correct result in a single run does not prove a program is race-free because race conditions are non-deterministic and timing-dependent. A program may yield the expected result simply because one process finished before the other started, but a slight change in CPU scheduling or load can trigger concurrent interleaving and corrupt the data.

---

## 5. Hands-On 2: Implement and Trace Three Approaches

### 5.1 Version A — Strict Alternation (`version_a.c`)
- **Mechanism**: Processes take strict turns governed by `sh->turn`. Process 0 can only enter when `turn == 0`, and process 1 when `turn == 1`.
- **Property**: Mutual exclusion is preserved.
- **Why it is flawed**: Violates **Progress**. If process 0 finishes all its work or halts in its remainder section while `turn == 0`, process 1 is permanently blocked from entering its critical section even though the critical section is completely free.

### 5.2 Version B — Check-Then-Set (`version_b.c`)
- **Mechanism**: A process loops until `flag[other] == 0`, and only then sets `flag[me] = 1`.
- **Why it is flawed**: Violates **Mutual Exclusion**. There is a time-of-check to time-of-use gap. If process 0 checks `flag[1]` and sees 0, but before it can write `flag[0] = 1`, process 1 checks `flag[0]` and also sees 0, *both* processes will proceed to set their flags to 1 and enter the critical section concurrently.
- **Why success in a single run is not proof**: If one process runs faster or gets an entire scheduling quantum, it may finish before the second process checks the flag, masking the race bug. Correctness requires safety under *all* possible interleavings.

### 5.3 Version C — Set-Then-Wait (`version_c.c`)
- **Mechanism**: A process signals intent first by setting `flag[me] = 1`, then waits until `flag[other] == 0`.
- **Why it is flawed**: Leads to **Deadlock**. If both process 0 and process 1 set their respective flags (`flag[0] = 1` and `flag[1] = 1`) simultaneously before either reaches the `while` loop, both enter the loop waiting for the other process to reset its flag to 0. Neither process can proceed to the exit section to reset its flag, causing an infinite busy-wait deadlock.
- **Tracing `flag[0] == 1` and `flag[1] == 1`**: When both flags are 1, both processes loop in `while (sh->flag[other]) {}` forever.

### 5.4 Commands to Run
```bash
cd /home/harshal/course/os/lab9

# Version A
gcc -Wall -Wextra version_a.c -o version_a
./version_a

# Version B
gcc -Wall -Wextra version_b.c -o version_b
./version_b

# Version C (Use timeout or Ctrl+C because it can deadlock!)
gcc -Wall -Wextra version_c.c -o version_c
timeout 3s ./version_c || echo "Process deadlocked as expected!"
```

### 5.5 Observation Table (Hands-on 2)
| Version | Description | Expected Total | Observed Total | Behavior / Analysis |
| :--- | :--- | :---: | :---: | :--- |
| **A** | Strict alternation | 2000 | 2000 | Correct count; forces lock-step execution, but lacks progress |
| **B** | Check then set | 2000 | < 2000 (e.g., 1850) | Race condition occurs when both check flag before either sets it |
| **C** | Set then wait | 2000 | Hangs / Timeout | Deadlock occurs when `flag[0] == 1` and `flag[1] == 1` concurrently |

---

## 6. Hands-On 3: Modify, Run, Compare (Peterson's Algorithm)

### 6.1 Why Peterson's Algorithm Works
Peterson's algorithm combines both ideas:
1. `flag[me] = 1`: Expresses intent to enter the critical section.
2. `turn = other`: Courteously yields priority to the other process if both compete simultaneously.
3. `while (flag[other] && turn == other)`: Waits only if the other process wants in AND it is the other process's turn.

This mathematically satisfies:
- **Mutual Exclusion**: If both compete, `turn` can only hold one value (either 0 or 1), so exactly one process is held back while the other enters.
- **Progress**: If only one process requests entry, `flag[other] == 0`, allowing immediate entry without waiting.
- **Bounded Waiting**: A process yields `turn` to the other process at most once before being guaranteed entry.

### 6.2 Peterson Without Wait (`peterson_no_wait.c`)
When the `while (sh->flag[other] && sh->turn == other)` check is omitted, setting `flag` and `turn` has no blocking effect. Both processes enter the critical section simultaneously, reproducing the race condition.

### 6.3 Commands to Run
```bash
cd /home/harshal/course/os/lab9

# Run complete Peterson
gcc -Wall -Wextra peterson.c -o peterson
./peterson

# Run Peterson with N=100
gcc -DN=100 -Wall -Wextra peterson.c -o peterson_100
./peterson_100

# Run Peterson without wait
gcc -Wall -Wextra peterson_no_wait.c -o peterson_no_wait
./peterson_no_wait
```

### 6.4 Master Comparison Table (Hands-on 3)
| Program / Version | N per process | Expected | Observed | Notes |
| :--- | :---: | :---: | :---: | :--- |
| **Race condition, run 1** | 1000 | 2000 | ~1000 | Severe lost updates with sleep delay |
| **Race condition, run 2** | 1000 | 2000 | ~1010 | Unsynchronized read-modify-write |
| **Strict alternation** | 1000 | 2000 | 2000 | Mutual exclusion holds; violates progress |
| **Check-then-set flags** | 1000 | 2000 | ~1800–1990 | Flawed; mutual exclusion violated |
| **Set-then-wait flags** | 1000 | 2000 | Deadlock | Hangs when both flags are set simultaneously |
| **Peterson** | 1000 | 2000 | 2000 | Fully synchronized; satisfies all 3 criteria |
| **Peterson (N=100)** | 100 | 200 | 200 | Fully synchronized across smaller workloads |
| **Peterson without wait (copy)** | 1000 | 2000 | ~1200–1700 | Lost updates occur because busy wait was removed |

### 6.5 Answer to Question 17
**Question**: *Explain why output alone is not a complete correctness proof.*

**Answer**:
Correct numerical output in one or more executions only demonstrates that an interleaving leading to corruption did not happen during those specific runs; it does not prove the absence of race conditions or deadlocks under all scheduling orders. A synchronization algorithm's correctness requires formal proof that safety (mutual exclusion) and liveness (progress and bounded waiting) invariants hold true for every possible interleaving and timing delay.
