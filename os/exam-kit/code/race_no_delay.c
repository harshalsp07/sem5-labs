#define _DEFAULT_SOURCE
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/mman.h>
#include <sys/wait.h>
#include <unistd.h>

#define ITERATIONS 100000

typedef struct {
    volatile int counter;
} SharedData;

static void increment_without_lock(SharedData *sh)
{
    for (int i = 0; i < ITERATIONS; ++i)
        sh->counter = sh->counter + 1; /* still a non-atomic read-modify-write */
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

    pid_t pid = fork();
    if (pid < 0) {
        perror("fork");
        munmap(sh, sizeof *sh);
        return EXIT_FAILURE;
    }

    if (pid == 0) {
        increment_without_lock(sh);
        _exit(EXIT_SUCCESS);
    }

    increment_without_lock(sh);
    while (waitpid(pid, NULL, 0) < 0 && errno == EINTR) {}

    printf("Expected counter: %d\n", 2 * ITERATIONS);
    printf("Observed counter: %d\n", sh->counter);
    munmap(sh, sizeof *sh);
    return EXIT_SUCCESS;
}
