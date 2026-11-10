#define _DEFAULT_SOURCE
#include <stdio.h>
#include <stdlib.h>
#include <sys/mman.h>
#include <sys/wait.h>
#include <unistd.h>

#define N 1000

typedef struct {
    volatile int cnt;
} shared_t;

static void worker(shared_t *sh) {
    for (int i = 0; i < N; i++) {
        int t = sh->cnt;
        sh->cnt = t + 1;
    }
}

int main(void) {
    shared_t *sh = mmap(NULL, sizeof(*sh), PROT_READ | PROT_WRITE, MAP_SHARED | MAP_ANONYMOUS, -1, 0);
    if (sh == MAP_FAILED) {
        perror("mmap");
        return 1;
    }

    sh->cnt = 0;

    pid_t pid = fork();
    if (pid < 0) {
        perror("fork");
        munmap(sh, sizeof(*sh));
        return 1;
    }

    if (pid == 0) {
        worker(sh);
        munmap(sh, sizeof(*sh));
        _exit(0);
    }

    worker(sh);

    waitpid(pid, NULL, 0);

    printf("Expected: %d\n", 2 * N);
    printf("Observed: %d\n", sh->cnt);

    munmap(sh, sizeof(*sh));
    return 0;
}
