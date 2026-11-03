# Lab 11: running the programs and taking screenshots

Submit `philosophers.c` and `bankers_request.c`. Both programs run the lab's
demonstrations automatically; there is no keyboard input to enter.

Open a terminal in this directory:

```bash
cd /home/harshal/course/os/lab11
```

## 1. Compile

```bash
gcc -std=c11 -Wall -Wextra -Wpedantic philosophers.c -o philosophers
gcc -std=c11 -Wall -Wextra -Wpedantic bankers_request.c -o bankers_request
```

Successful compilation produces no messages. If a compilation screenshot is
needed, capture both commands and the next terminal prompt.

## 2. Screenshot: deadlock and watchdog recovery

```bash
./philosophers
```

Wait about eight seconds before capturing the terminal. It should show all five
philosophers picking their left forks, followed by:

```text
Watchdog: 0 of 5 philosophers finished -> DEADLOCK
```

The order of philosopher messages can vary. No philosopher should eat. Exit
status 1 is intentional here: the watchdog detected deadlock, killed the child
processes and waited for them. A pipe barrier ensures all five left forks are
held before any philosopher tries its right fork. All supplied `usleep()` calls
are retained.

## 3. Screenshot: fixed version

```bash
./philosophers fix
```

Wait for the terminal prompt to return. The final line should be:

```text
All 5 philosophers ate 3 meals. No deadlock.
```

Capture the output including that line and the meal messages. There are 15
EATING messages: meals 1, 2 and 3 for each philosopher. Enlarge the terminal or
reduce its font size if necessary to fit all output. Run the two philosopher
versions one after another, since they use the same lock files.

## 4. Screenshot: Banker's resource requests

```bash
./bankers_request
```

Capture the command and all of this output:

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

## Explanations for the lab discussion

- **Deadlock:** each fork is exclusive, each philosopher holds one while waiting
  for another, resources are not preempted during normal operation, and the
  philosophers form a circular wait. The watchdog recovers by terminating the
  children; the operating system releases their file locks.
- **Fix:** taking the lower-numbered fork first imposes a global resource order
  and breaks circular wait. P4 takes fork 0 before fork 4.
- **Request 1:** the tentative allocation leaves a safe completion order, so it
  is kept. Available becomes `(2,3,0)`.
- **Request 2:** P4 requests three A instances, but only two are free. The state
  stays unchanged.
- **Request 3:** the tentative allocation would leave Available `(2,1,0)`.
  None of the five processes can then satisfy its remaining Need. The entire
  tentative allocation is rolled back. Unsafe means completion cannot be
  guaranteed under the declared maximum claims; it does not by itself mean the
  processes are already deadlocked.
- **Request 4:** P3's remaining Need is `(0,1,1)`. Asking for another A exceeds
  its declared maximum. The state stays unchanged.

Add your own name and roll number wherever your course requires them. The lab
sheet specifies the two C source files as submissions and does not prescribe a
separate report or screenshot layout.
