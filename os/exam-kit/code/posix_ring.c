#define _DEFAULT_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <semaphore.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <sys/wait.h>
#include <unistd.h>

#define N 5
#define ITEMS 20

typedef struct {
    int buf[N];
    int in;
    int out;
    sem_t empty;
    sem_t full;
    sem_t mutex;
} Shared;

static void wait_sem(sem_t *s)
{
    while (sem_wait(s) < 0) {
        if (errno != EINTR)
            _exit(EXIT_FAILURE);
    }
}

int main(void)
{
    char name[64];
    snprintf(name, sizeof name, "/os_lab5_ring_%ld", (long)getpid());

    int fd = shm_open(name, O_CREAT | O_EXCL | O_RDWR, 0600);
    if (fd < 0) {
        perror("shm_open");
        return EXIT_FAILURE;
    }
    if (ftruncate(fd, sizeof(Shared)) < 0) {
        perror("ftruncate");
        close(fd);
        shm_unlink(name);
        return EXIT_FAILURE;
    }

    Shared *sh = mmap(NULL, sizeof *sh, PROT_READ | PROT_WRITE,
                      MAP_SHARED, fd, 0);
    close(fd);
    if (sh == MAP_FAILED) {
        perror("mmap");
        shm_unlink(name);
        return EXIT_FAILURE;
    }

    /* Children inherit the mapping; the name is no longer needed. */
    if (shm_unlink(name) < 0) {
        perror("shm_unlink");
        munmap(sh, sizeof *sh);
        return EXIT_FAILURE;
    }

    /* The second argument 1 makes each semaphore process-shared. */
    if (sem_init(&sh->empty, 1, N) < 0 ||
        sem_init(&sh->full, 1, 0) < 0 ||
        sem_init(&sh->mutex, 1, 1) < 0) {
        perror("sem_init");
        munmap(sh, sizeof *sh);
        return EXIT_FAILURE;
    }

    pid_t producer = fork();
    if (producer < 0) {
        perror("fork");
        return EXIT_FAILURE;
    }
    if (producer == 0) {
        for (int item = 1; item <= ITEMS; ++item) {
            wait_sem(&sh->empty);
            wait_sem(&sh->mutex);
            sh->buf[sh->in] = item;
            sh->in = (sh->in + 1) % N;
            sem_post(&sh->mutex);
            sem_post(&sh->full);
        }
        _exit(EXIT_SUCCESS);
    }

    pid_t consumer = fork();
    if (consumer < 0) {
        perror("fork");
        return EXIT_FAILURE;
    }
    if (consumer == 0) {
        long long sum = 0;
        for (int i = 0; i < ITEMS; ++i) {
            wait_sem(&sh->full);
            wait_sem(&sh->mutex);
            int item = sh->buf[sh->out];
            sh->out = (sh->out + 1) % N;
            sem_post(&sh->mutex);
            sem_post(&sh->empty);
            sum += item;
        }
        printf("POSIX shared-memory consumer sum = %lld\n", sum);
        fflush(stdout);
        _exit(EXIT_SUCCESS);
    }

    while (waitpid(producer, NULL, 0) < 0 && errno == EINTR) {}
    while (waitpid(consumer, NULL, 0) < 0 && errno == EINTR) {}

    sem_destroy(&sh->empty);
    sem_destroy(&sh->full);
    sem_destroy(&sh->mutex);
    munmap(sh, sizeof *sh);
    return EXIT_SUCCESS;
}
