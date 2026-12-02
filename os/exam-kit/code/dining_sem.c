#define _DEFAULT_SOURCE
#include <errno.h>
#include <semaphore.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/mman.h>
#include <sys/wait.h>
#include <unistd.h>

#define N 5
#ifndef MEALS
#define MEALS 20
#endif

#define LEFT(i)  (((i) + N - 1) % N)
#define RIGHT(i) (((i) + 1) % N)

enum { THINKING, HUNGRY, EATING };

typedef struct {
    int state[N];
    int meals;
    int eating_now;
    int max_eating;
    sem_t mutex;  /* protects state[] */
    sem_t s[N];   /* philosopher i may eat when s[i] has a permit */
} SharedData;

static void down(sem_t *s)
{
    while (sem_wait(s) < 0)
        if (errno != EINTR) {
            perror("sem_wait");
            _exit(EXIT_FAILURE);
        }
}

static void test(SharedData *sh, int i)
{
    if (sh->state[i] == HUNGRY &&
        sh->state[LEFT(i)] != EATING &&
        sh->state[RIGHT(i)] != EATING) {
        sh->state[i] = EATING;
        sem_post(&sh->s[i]);
    }
}

static void take_forks(SharedData *sh, int i)
{
    down(&sh->mutex);
    sh->state[i] = HUNGRY;
    test(sh, i);
    sem_post(&sh->mutex);
    down(&sh->s[i]); /* block here, not while holding mutex */
}

static void put_forks(SharedData *sh, int i)
{
    down(&sh->mutex);
    sh->state[i] = THINKING;
    test(sh, LEFT(i));
    test(sh, RIGHT(i));
    sem_post(&sh->mutex);
}

static void philosopher(SharedData *sh, int i)
{
    for (int m = 0; m < MEALS; ++m) {
        usleep(1000);
        take_forks(sh, i);

        down(&sh->mutex);
        int now = ++sh->eating_now;
        if (now > sh->max_eating) sh->max_eating = now;
        sem_post(&sh->mutex);
        printf("Philosopher %d eats, eating now: %d\n", i + 1, now);
        usleep(1000);
        down(&sh->mutex);
        --sh->eating_now;
        ++sh->meals;
        sem_post(&sh->mutex);

        put_forks(sh, i);
    }
}

int main(void)
{
    setbuf(stdout, NULL);

    SharedData *sh = mmap(NULL, sizeof *sh, PROT_READ | PROT_WRITE,
                          MAP_SHARED | MAP_ANONYMOUS, -1, 0);
    if (sh == MAP_FAILED) {
        perror("mmap");
        return EXIT_FAILURE;
    }

    if (sem_init(&sh->mutex, 1, 1) < 0) {
        perror("sem_init mutex");
        return EXIT_FAILURE;
    }
    for (int i = 0; i < N; ++i)
        if (sem_init(&sh->s[i], 1, 0) < 0) {
            perror("sem_init s");
            return EXIT_FAILURE;
        }

    pid_t pid[N];
    for (int i = 0; i < N; ++i) {
        pid[i] = fork();
        if (pid[i] < 0) {
            perror("fork");
            return EXIT_FAILURE;
        }
        if (pid[i] == 0) {
            philosopher(sh, i);
            _exit(EXIT_SUCCESS);
        }
    }

    for (int i = 0; i < N; ++i)
        while (waitpid(pid[i], NULL, 0) < 0 && errno == EINTR) {}

    printf("Expected meals: %d\n", N * MEALS);
    printf("Observed meals: %d\n", sh->meals);
    printf("Largest eating-now value: %d\n", sh->max_eating);
    for (int i = 0; i < N; ++i) sem_destroy(&sh->s[i]);
    sem_destroy(&sh->mutex);
    munmap(sh, sizeof *sh);
    return EXIT_SUCCESS;
}
