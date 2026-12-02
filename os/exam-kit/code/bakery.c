#define _DEFAULT_SOURCE
#include <errno.h>
#include <sched.h>
#include <stdatomic.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/mman.h>
#include <sys/wait.h>
#include <unistd.h>

#ifndef NPROC
#define NPROC 3
#endif
#ifndef ITERATIONS
#define ITERATIONS 10000
#endif

typedef struct {
    atomic_int counter;
    atomic_int choosing[NPROC];
    atomic_int number[NPROC];
} SharedData;

static void lock(SharedData *sh, int i)
{
    sh->choosing[i] = 1;

    int max = 0;
    for (int j = 0; j < NPROC; ++j)
        if (sh->number[j] > max)
            max = sh->number[j];
    sh->number[i] = max + 1;
    sh->choosing[i] = 0;

    for (int p = 0; p < NPROC; ++p) {
#ifndef OMIT_CHOOSING_WAIT
        while (sh->choosing[p])
            sched_yield();
#endif
        int mine = sh->number[i], theirs;
        while ((theirs = sh->number[p]) != 0 &&
               (theirs < mine || (theirs == mine && p < i)))
            sched_yield();
    }
}

static void unlock(SharedData *sh, int i)
{
    sh->number[i] = 0;
}

int main(void)
{
    SharedData *sh = mmap(NULL, sizeof *sh, PROT_READ | PROT_WRITE,
                          MAP_SHARED | MAP_ANONYMOUS, -1, 0);
    if (sh == MAP_FAILED) {
        perror("mmap");
        return EXIT_FAILURE;
    }

    atomic_init(&sh->counter, 0);
    for (int i = 0; i < NPROC; ++i) {
        atomic_init(&sh->choosing[i], 0);
        atomic_init(&sh->number[i], 0);
    }
    if (!atomic_is_lock_free(&sh->counter)) {
        fputs("Lock-free atomic int required\n", stderr);
        munmap(sh, sizeof *sh);
        return EXIT_FAILURE;
    }
    pid_t pid[NPROC];
    for (int i = 0; i < NPROC; ++i) {
        pid[i] = fork();
        if (pid[i] < 0) {
            perror("fork");
            return EXIT_FAILURE;
        }
        if (pid[i] == 0) {
            for (int k = 0; k < ITERATIONS; ++k) {
                lock(sh, i);
                /* Separate atomic load/store, deliberately not an atomic increment. */
                int temp = sh->counter;
                sh->counter = temp + 1;
                unlock(sh, i);
            }
            _exit(EXIT_SUCCESS);
        }
    }

    for (int i = 0; i < NPROC; ++i)
        while (waitpid(pid[i], NULL, 0) < 0 && errno == EINTR) {}

    printf("Expected counter: %d\n", NPROC * ITERATIONS);
    printf("Observed counter: %d\n", sh->counter);
    munmap(sh, sizeof *sh);
    return EXIT_SUCCESS;
}
