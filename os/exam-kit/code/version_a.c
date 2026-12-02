#define _DEFAULT_SOURCE
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/mman.h>
#include <sys/wait.h>
#include <unistd.h>

#define ITERATIONS 1000

/* Version A: strict alternation. Correct exclusion, but no progress. */
typedef struct {
    volatile int counter;
    volatile int turn;
} SharedData;

static void worker(SharedData *sh, int me)
{
    int other = 1 - me;
    for (int i = 0; i < ITERATIONS; ++i) {
        while (sh->turn != me) {
            /* entry: wait until it is my turn */
        }

        int temp = sh->counter; /* critical section */
        sh->counter = temp + 1;

        sh->turn = other; /* exit: hand the turn to the other process */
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
    sh->turn = 0;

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
