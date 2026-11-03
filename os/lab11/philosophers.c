#define _DEFAULT_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/file.h>
#include <sys/wait.h>
#include <unistd.h>

#define N 5

/* A first-meal barrier makes the demonstration deadlock deterministic.
 * Children report that they hold their left forks, then wait for the parent.
 * The fixed version does not use this barrier. */
static int ready_pipe[2], start_pipe[2];

static void fail(const char *operation) {
    perror(operation);
    exit(EXIT_FAILURE);
}

static void lock_fork(int fd, int operation) {
    while (flock(fd, operation) == -1) {
        if (errno != EINTR) fail("flock");
    }
}

void philosopher(int id, int fixed) {
    int left = id, right = (id + 1) % N;
    int first = left, second = right;
    if (fixed && first > second) {
        int temp = first;
        first = second;
        second = temp;
    }

    if (!fixed) {
        close(ready_pipe[0]);
        close(start_pipe[1]);
    }

    char path[64];
    snprintf(path, sizeof(path), "/tmp/fork%d.lock", first);
    int f1 = open(path, O_RDWR | O_CREAT, 0644);
    if (f1 == -1) fail("open first fork");
    snprintf(path, sizeof(path), "/tmp/fork%d.lock", second);
    int f2 = open(path, O_RDWR | O_CREAT, 0644);
    if (f2 == -1) fail("open second fork");

    for (int meal = 1; meal <= 3; meal++) {
        usleep(100000);                 /* thinking */
        lock_fork(f1, LOCK_EX);
        printf("P%d picked fork %d\n", id, first);

        if (!fixed && meal == 1) {
            char token = 'R';
            ssize_t result;
            do { result = write(ready_pipe[1], &token, 1); }
            while (result == -1 && errno == EINTR);
            if (result != 1) fail("barrier write");
            do { result = read(start_pipe[0], &token, 1); }
            while (result == -1 && errno == EINTR);
            if (result != 1) exit(EXIT_FAILURE);
            close(ready_pipe[1]);
            close(start_pipe[0]);
        }

        usleep(300000);                 /* widen the deadlock window */
        lock_fork(f2, LOCK_EX);
        printf("P%d picked fork %d -> EATING meal %d\n", id, second, meal);
        usleep(100000);
        lock_fork(f2, LOCK_UN);
        lock_fork(f1, LOCK_UN);
    }
    close(f1);
    close(f2);
    exit(EXIT_SUCCESS);
}

/* Only positive, unreaped child PIDs are signalled. */
static void stop_children(pid_t pid[]) {
    for (int i = 0; i < N; i++) {
        if (pid[i] > 0 && kill(pid[i], SIGKILL) == -1 && errno != ESRCH)
            perror("kill");
    }
    for (int i = 0; i < N; i++) {
        if (pid[i] > 0) {
            while (waitpid(pid[i], NULL, 0) == -1 && errno == EINTR) {}
        }
    }
}

int main(int argc, char *argv[]) {
    if (argc > 2 || (argc == 2 && strcmp(argv[1], "fix") != 0)) {
        fprintf(stderr, "Usage: %s [fix]\n", argv[0]);
        return EXIT_FAILURE;
    }
    int fixed = (argc == 2);
    pid_t pid[N] = {0};
    setvbuf(stdout, NULL, _IONBF, 0);

    if (!fixed) {
        if (pipe(ready_pipe) == -1 || pipe(start_pipe) == -1) fail("pipe");
        int flags = fcntl(ready_pipe[0], F_GETFL);
        if (flags == -1 || fcntl(ready_pipe[0], F_SETFL, flags | O_NONBLOCK) == -1)
            fail("fcntl");
    }

    for (int i = 0; i < N; i++) {
        pid[i] = fork();
        if (pid[i] == -1) {
            perror("fork");
            stop_children(pid);
            return EXIT_FAILURE;
        }
        if (pid[i] == 0) philosopher(i, fixed);
    }
    if (!fixed) {
        close(ready_pipe[1]);
        close(start_pipe[0]);
    }

    int finished = 0, ready = 0;
    /* Poll for eight seconds, including a final check at the deadline. */
    for (int tick = 0; tick <= 80; tick++) {
        if (!fixed && ready < N) {
            char token;
            while (read(ready_pipe[0], &token, 1) == 1) ready++;
            if (ready == N) {
                if (write(start_pipe[1], "SSSSS", N) != N) {
                    perror("barrier release");
                    stop_children(pid);
                    return EXIT_FAILURE;
                }
                close(start_pipe[1]);
            }
        }

        int status;
        pid_t child;
        while ((child = waitpid(-1, &status, WNOHANG)) > 0) {
            for (int i = 0; i < N; i++) {
                if (pid[i] == child) pid[i] = 0;
            }
            if (!WIFEXITED(status) || WEXITSTATUS(status) != 0) {
                fprintf(stderr, "A philosopher failed; stopping remaining children.\n");
                stop_children(pid);
                return EXIT_FAILURE;
            }
            finished++;
        }
        if (finished == N) break;
        if (tick < 80) usleep(100000);
    }

    if (finished < N) {
        printf("Watchdog: %d of %d philosophers finished -> DEADLOCK\n", finished, N);
        stop_children(pid);
        if (!fixed && ready < N) close(start_pipe[1]);
        if (!fixed) close(ready_pipe[0]);
        return EXIT_FAILURE;
    }
    printf("All %d philosophers ate 3 meals. No deadlock.\n", N);
    return EXIT_SUCCESS;
}
