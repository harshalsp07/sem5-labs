#define _DEFAULT_SOURCE
#include <stdio.h>
#include <stdlib.h>
#include <sys/mman.h>
#include <sys/wait.h>
#include <unistd.h>

#define N 1000

typedef struct {
    volatile int cnt;
    volatile int flag[2];
    volatile int turn;
} shared_t;

static void worker(shared_t *sh, int me) {
    int other = 1 - me;
    for (int i = 0; i < N; i++) {
        sh->flag[me] = 1;
        sh->turn = other;
        while (sh->flag[other] && sh->turn == other) {}
        int t = sh->cnt;
        sh->cnt = t + 1;
        sh->flag[me] = 0;
    }
}

int main(void) {
    shared_t *sh = mmap(NULL, sizeof(*sh), PROT_READ | PROT_WRITE, MAP_SHARED | MAP_ANONYMOUS, -1, 0);
    if (sh == MAP_FAILED) {
        perror("mmap");
        return 1;
    }

    sh->cnt = 0;
    sh->flag[0] = 0;
    sh->flag[1] = 0;
    sh->turn = 0;

    pid_t pid = fork();
    if (pid < 0) {
        perror("fork");
        munmap(sh, sizeof(*sh));
        return 1;
    }

    if (pid == 0) {
        worker(sh, 1);
        munmap(sh, sizeof(*sh));
        _exit(0);
    }

    worker(sh, 0);

    waitpid(pid, NULL, 0);

    printf("Expected: %d\n", 2 * N);
    printf("Observed: %d\n", sh->cnt);

    munmap(sh, sizeof(*sh));
    return 0;
}
