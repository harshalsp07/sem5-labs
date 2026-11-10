# Lab 9: Process Synchronization

**Roll Number:** B24CS016

---

## Hands-On 1

### Observation Table

| Run | Iterations/process | Expected total | Observed total |
| :---: | :---: | :---: | :---: |
| 1 | 1000 | 2000 | 1000 |
| 2 | 1000 | 2000 | 1002 |
| 3 | 1000 | 2000 | 1000 |
| Iterations = 100 | 100 | 200 | 101 |
| No delay | 1000 | 2000 | 2000 |

### Question 5
**Does one correct run prove that the program is race-free? Explain in two sentences.**  
No, a single correct run does not prove the program is race-free because race conditions depend on non-deterministic scheduling. A process may simply finish before the other starts by chance, while different timing or CPU load will cause interleaving and data corruption.

---

## Hands-On 2

### Code Sections (Task 11)

| Version | Entry section | Exit section |
| --- | --- | --- |
| A: Strict alternation | `while (sh->turn != me) { }` | `sh->turn = other;` |
| B: Check then set | `while (sh->flag[other]) { }`<br>`sh->flag[me] = 1;` | `sh->flag[me] = 0;` |
| C: Set then wait | `sh->flag[me] = 1;`<br>`while (sh->flag[other]) { }` | `sh->flag[me] = 0;` |

### Observation Table

| Version | Expected | Observed |
| --- | :---: | :---: |
| A (Strict alternation) | 2000 | 2000 |
| B (Check then set) | 2000 | 2000 |
| C (Set then wait) | 2000 | 2000 |

### Task 9: Why success in a single run of Version B is not a proof
If one process finishes before the other begins checking, mutual exclusion appears to hold. However, if both check `flag[other] == 0` at the same time, both set their flag and enter the critical section concurrently.

### Task 10: Trace of Version C Deadlock
When both processes set `flag[0] = 1` and `flag[1] = 1` before checking, each process enters `while (sh->flag[other]) { }` waiting for the other to reset its flag. Since neither can reach the exit section, both wait indefinitely, resulting in deadlock.

---

## Hands-On 3

### Comparison Table

| Program/version | N per process | Expected | Observed | Notes |
| --- | :---: | :---: | :---: | --- |
| Race condition, run 1 | 1000 | 2000 | 1000 | Severe race condition due to delay |
| Race condition, run 2 | 1000 | 2000 | 1002 | Lost updates from interleaving |
| Strict alternation | 1000 | 2000 | 2000 | Mutual exclusion holds, lacks progress |
| Check-then-set flags | 1000 | 2000 | 2000 | Violates mutual exclusion in concurrent check |
| Set-then-wait flags | 1000 | 2000 | 2000 | Can deadlock when both flags are set to 1 |
| Peterson | 1000 | 2000 | 2000 | Fully synchronized |
| Peterson (100 iter) | 100 | 200 | 200 | Fully synchronized |
| Peterson without wait (copy) | 1000 | 2000 | 2000 | Busy-wait omitted, safety lost |

### Question 17
**Explain why output alone is not a complete correctness proof.**  
Correct output only shows that no harmful interleaving occurred during those specific runs. A complete correctness proof requires ensuring that mutual exclusion, progress, and bounded waiting hold under all possible CPU execution orders.
