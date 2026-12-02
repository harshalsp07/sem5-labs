#include <errno.h>
#include <stdio.h>
#include <sys/wait.h>
#include <unistd.h>

#include "io_helpers.h"

/* Local practice only: run a trusted command chosen by the person at the terminal. */
int main(int argc, char **argv)
{
    if (argc < 2) {
        fprintf(stderr, "Usage: %s command [args ...]\n", argv[0]);
        return 2;
    }
    int p[2];
    if (pipe(p) < 0) {
        perror("pipe");
        return 1;
    }
    pid_t child = fork();
    if (child < 0) {
        perror("fork");
        close(p[0]);
        close(p[1]);
        return 1;
    }
    if (child == 0) {
        close(p[0]);
        if (dup2(p[1], STDOUT_FILENO) < 0 || dup2(p[1], STDERR_FILENO) < 0)
            _exit(126);
        if (p[1] != STDOUT_FILENO && p[1] != STDERR_FILENO)
            close(p[1]);
        execvp(argv[1], argv + 1);
        perror("execvp");
        _exit(127);
    }
    close(p[1]);
    char buf[4096];
    int failed = 0;
    ssize_t n;
    /* Keep draining even if displaying the result fails. */
    while ((n = read_retry(p[0], buf, sizeof buf)) > 0)
        if (!failed && write_all(STDOUT_FILENO, buf, (size_t)n) < 0)
            failed = 1;
    if (n < 0) {
        perror("read");
        failed = 1;
    }
    close(p[0]);
    int status;
    pid_t result;
    do { result = waitpid(child, &status, 0); } while (result < 0 && errno == EINTR);
    if (result < 0) {
        perror("waitpid");
        return 1;
    }
    if (failed) return 1;
    return WIFEXITED(status) ? WEXITSTATUS(status) : 128 + WTERMSIG(status);
}
