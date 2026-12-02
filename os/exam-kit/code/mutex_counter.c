#define _DEFAULT_SOURCE
#include <errno.h>
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/mman.h>
#include <sys/wait.h>
#include <unistd.h>

#ifndef ITERATIONS
#define ITERATIONS 1000
#endif
#ifndef CS_DELAY_US
#define CS_DELAY_US 1000
#endif

typedef struct {
    int counter;
    pthread_mutex_t mutex; /* initialized as process-shared */
} SharedData;

static void worker(SharedData *sh)
{
    for (int i = 0; i < ITERATIONS; ++i) {
        pthread_mutex_lock(&sh->mutex);

        int temp = sh->counter;
        if (CS_DELAY_US > 0) usleep(CS_DELAY_US);
        sh->counter = temp + 1;

        pthread_mutex_unlock(&sh->mutex);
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

    pthread_mutexattr_t attr;
    if (pthread_mutexattr_init(&attr) != 0 ||
        pthread_mutexattr_setpshared(&attr, PTHREAD_PROCESS_SHARED) != 0 ||
        pthread_mutex_init(&sh->mutex, &attr) != 0) {
        fprintf(stderr, "mutex initialization failed\n");
        return EXIT_FAILURE;
    }
    pthread_mutexattr_destroy(&attr);

    pid_t pid = fork();
    if (pid < 0) {
        perror("fork");
        return EXIT_FAILURE;
    }
    if (pid == 0) {
        worker(sh);
        _exit(EXIT_SUCCESS);
    }

    worker(sh);
    while (waitpid(pid, NULL, 0) < 0 && errno == EINTR) {}

    printf("Expected counter: %d\n", 2 * ITERATIONS);
    printf("Observed counter: %d\n", sh->counter);

    pthread_mutex_destroy(&sh->mutex);
    munmap(sh, sizeof *sh);
    return EXIT_SUCCESS;
}
