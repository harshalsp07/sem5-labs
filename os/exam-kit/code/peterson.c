#define _DEFAULT_SOURCE
#include <errno.h>
#include <stdatomic.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/mman.h>
#include <sys/wait.h>
#include <unistd.h>

#ifndef ITERATIONS
#define ITERATIONS 1000
#endif

typedef struct {
    int counter;
    atomic_int flag[2];
    atomic_int turn;
} SharedData;

static void worker(SharedData *sh, int me)
{
    int other = 1 - me;
    for (int i = 0; i < ITERATIONS; ++i) {
        sh->flag[me] = 1;   /* entry: I want to enter */
        sh->turn = other;   /* if both want in, the last writer yields */

        while (sh->flag[other] && sh->turn == other) {
            /* wait only when the other wants in and did not yield */
        }

        int temp = sh->counter; /* critical section */
        sh->counter = temp + 1;

        sh->flag[me] = 0;   /* exit */
    }
}

int main(void)
{
    SharedData *sh = mmap(NULL, sizeof *sh, PROT_READ | PROT_WRITE,
                          MAP_SHARED | MAP_ANONYMOUS, -1, 0);
    if (sh == MAP_FAILED) {
        perror("mmap");
        return EXIT_FAILURE;
    }
    sh->counter = 0;
    atomic_init(&sh->flag[0], 0);
    atomic_init(&sh->flag[1], 0);
    atomic_init(&sh->turn, 0);
    /* Use lock-free atomics in this shared Linux mapping. */
    if (!atomic_is_lock_free(&sh->flag[0]) || !atomic_is_lock_free(&sh->turn)) {
        fputs("Lock-free atomic int required\n", stderr);
        munmap(sh, sizeof *sh);
        return EXIT_FAILURE;
    }

    pid_t pid = fork();
    if (pid < 0) {
        perror("fork");
        munmap(sh, sizeof *sh);
        return EXIT_FAILURE;
    }
    if (pid == 0) {
        worker(sh, 1);
        _exit(EXIT_SUCCESS);
    }

    worker(sh, 0);
    while (waitpid(pid, NULL, 0) < 0 && errno == EINTR) {}

    printf("Expected: %d\nObserved: %d\n", 2 * ITERATIONS, sh->counter);
    munmap(sh, sizeof *sh);
    return EXIT_SUCCESS;
}
