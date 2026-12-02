#include <errno.h>
#include <pthread.h>
#include <semaphore.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/mman.h>
#include <sys/wait.h>
#include <unistd.h>

#define N 5
#define ITEMS 20

typedef struct {
    int buf[N];
    int in;
    int out;
    sem_t empty;   /* number of free slots, starts at N */
    sem_t full;    /* number of ready items, starts at 0 */
    sem_t mutex;   /* serializes the ring indices, starts at 1 */
} Shared;

static void wait_sem(sem_t *s)
{
    while (sem_wait(s) < 0) {
        if (errno != EINTR)
            _exit(EXIT_FAILURE);
    }
}

static void wait_for(pid_t pid)
{
    for (;;) {
        if (waitpid(pid, NULL, 0) >= 0)
            return;
        if (errno != EINTR)
            return;
    }
}

int main(void)
{
    Shared *sh = mmap(NULL, sizeof *sh, PROT_READ | PROT_WRITE,
                      MAP_SHARED | MAP_ANONYMOUS, -1, 0);
    if (sh == MAP_FAILED) {
        perror("mmap");
        return EXIT_FAILURE;
    }

    /* The middle argument 1 means the semaphore is shared by processes. */
    if (sem_init(&sh->empty, 1, N) < 0 ||
        sem_init(&sh->full, 1, 0) < 0 ||
        sem_init(&sh->mutex, 1, 1) < 0) {
        perror("sem_init");
        munmap(sh, sizeof *sh);
        return EXIT_FAILURE;
    }
    sh->in = sh->out = 0;

    pid_t producer = fork();
    if (producer < 0) {
        perror("fork producer");
        return EXIT_FAILURE;
    }
    if (producer == 0) {
        for (int item = 1; item <= ITEMS; ++item) {
            wait_sem(&sh->empty);      /* reserve a slot before the lock */
            wait_sem(&sh->mutex);
            sh->buf[sh->in] = item;
            sh->in = (sh->in + 1) % N;
            sem_post(&sh->mutex);
            sem_post(&sh->full);       /* publish one item */
        }
        _exit(EXIT_SUCCESS);
    }

    pid_t consumer = fork();
    if (consumer < 0) {
        perror("fork consumer");
        return EXIT_FAILURE;
    }
    if (consumer == 0) {
        long long total = 0;
        for (int k = 0; k < ITEMS; ++k) {
            wait_sem(&sh->full);       /* wait for an item before the lock */
            wait_sem(&sh->mutex);
            int item = sh->buf[sh->out];
            sh->out = (sh->out + 1) % N;
            sem_post(&sh->mutex);
            sem_post(&sh->empty);      /* publish one free slot */
            total += item;
        }
        printf("consumer total = %lld\n", total);
        fflush(stdout);
        _exit(EXIT_SUCCESS);
    }

    wait_for(producer);
    wait_for(consumer);

    sem_destroy(&sh->empty);
    sem_destroy(&sh->full);
    sem_destroy(&sh->mutex);
    munmap(sh, sizeof *sh);
    return EXIT_SUCCESS;
}
